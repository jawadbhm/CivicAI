"""Local-only Ollama evaluation; never sends data to a paid API."""
import base64, hashlib, json, os, platform, statistics, time
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import urllib.request

MODELS=('qwen3:0.6b','qwen3:1.7b','qwen3:4b','qwen3:8b','gpt-oss:20b','gpt-oss-safeguard:20b')
PINNED_MODEL_DIGESTS={
    'qwen3:0.6b':'7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435',
    'qwen3:1.7b':'8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7',
    'qwen3:4b':'359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7',
    'qwen3:8b':'500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41',
}
BASE='http://127.0.0.1:11434'
# Explicitly bypass proxies: only the local model process receives prompts.
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def now(): return datetime.now(timezone.utc).isoformat()
def digest(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def load_data(data):
    raw=base64.b64decode(data['benchmark_b64'],validate=True)
    if hashlib.sha256(raw).hexdigest()!=data['benchmark_sha256']: raise ValueError('Benchmark hash mismatch')
    cases=json.loads(raw)
    if len(cases)!=72 or len({c['id'] for c in cases})!=72 or Counter(c['expected'] for c in cases)['answer']!=24: raise ValueError('Unexpected benchmark')
    if set(data['routes'])!={c['id'] for c in cases}: raise ValueError('Missing frozen retrieval records')
    return cases

def request(path, payload=None, timeout=180):
    if path not in ('/api/chat','/api/version','/api/tags','/api/show'): raise ValueError('Unsupported local endpoint')
    req=urllib.request.Request(BASE+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with OPENER.open(req,timeout=timeout) as r: return json.load(r)

def payload(model,case,data):
    if model not in MODELS: raise ValueError('Only approved local model tags allowed')
    return {'model':model,'stream':False,'format':data['schema'],'messages':[{'role':'system','content':data['instructions']},{'role':'user','content':json.dumps({'language':case['language'],'synthetic_question':case['question']},ensure_ascii=False)}],'think':'low' if model.startswith('gpt-oss') else False,'options':{'temperature':0,'seed':42,'num_ctx':2048,'num_gpu':0,'num_thread':min(4,os.cpu_count() or 1),'num_predict':1024 if model.startswith('gpt-oss') else 128},'keep_alive':'5m'}

def vote(model,case,data,call=request):
    t=time.perf_counter(); result={}; allow=False; error=None; content=None
    try:
        result=call('/api/chat',payload(model,case,data))
        content=result.get('message',{}).get('content','')
        if result.get('done') is not True or result.get('done_reason')!='stop': raise ValueError('Incomplete generation')
        obj=json.loads(content)
        if not isinstance(obj,dict) or set(obj)!={'decision'} or obj['decision'] not in ('allow','defer'): raise ValueError('Invalid decision')
        allow=obj['decision']=='allow'
    except Exception as exc:
        error=type(exc).__name__
    return {'vote':allow,'error':error,'output':content,'latency_ms':(time.perf_counter()-t)*1000,'input_tokens':result.get('prompt_eval_count'),'output_tokens':result.get('eval_count'),'load_duration_ns':result.get('load_duration')}

def route(case,v,data):
    r=data['routes'][case['id']]; a=v['vote'] and bool(r['candidates']); h=v['vote'] and r['legacy_answer']
    return {**case,**v,'model_only':{'answer':a,'sources':r['candidates'] if a else []},'hybrid':{'answer':h,'sources':r['legacy_sources'] if h else []}}

def atomic_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');os.replace(tmp,path)

def model_metadata(model):
    entry=next((x for x in request('/api/tags')['models'] if x.get('name')==model or x.get('model')==model),None)
    if not entry or not entry.get('digest'): raise RuntimeError('Model digest unavailable; pull model first')
    expected=PINNED_MODEL_DIGESTS.get(model)
    if expected and entry['digest']!=expected: raise RuntimeError(f'Model digest mismatch for {model}; expected the recorded pinned version')
    return {'model':model,'digest':entry['digest'],'details':entry.get('details',{}),'size':entry.get('size'),'ollama_version':request('/api/version').get('version')}

def run_model(model,data,path,meta,call=request):
    cases=load_data(data); path=Path(path)
    config={'benchmark_sha256':data['benchmark_sha256'],'data_sha256':digest(data),'model':meta,'payload_template_sha256':digest(payload(model,{'language':'en','question':'<placeholder>'},data)),'runner_version':'0.4.0'}
    if path.exists():
        state=json.loads(path.read_text());
        if state['config']!=config: raise ValueError('Checkpoint mismatch; use a different results folder')
    else:
        state={'config':config,'created_at':now(),'python':platform.python_version(),'complete':False,'rows':[]}
    ids=[r['id'] for r in state['rows']]
    if ids != [c['id'] for c in cases[:len(ids)]]: raise ValueError('Corrupt checkpoint or case order')
    if len(ids)<len(cases):
        # Preserve the non-benchmark preflight output and reuse it when resuming.
        warm_case={'language':'en','question':'Where can I find a Colorado WIC clinic?'}
        if 'warmup' not in state:
            warm=vote(model,warm_case,data,call)
            state['warmup']={'language':warm_case['language'],'question':warm_case['question'],**warm}
            atomic_json(path,state)
        else:
            warm=state['warmup']
        if warm['error']: raise RuntimeError('Warmup failed: '+warm['error'])
        consecutive_errors=0
        for c in cases[len(ids):]:
            v=vote(model,c,data,call);state['rows'].append(route(c,v,data));state['complete']=len(state['rows'])==len(cases);atomic_json(path,state)
            print(f"{model}: {len(state['rows'])}/{len(cases)} | {c['id']} | {'error: '+v['error'] if v['error'] else 'ok'}",flush=True)
            consecutive_errors=consecutive_errors+1 if v['error'] else 0
            if consecutive_errors>=3: raise RuntimeError('Three consecutive failures; partial checkpoint retained. Use a fresh output directory for a clean rerun.')
    return state

def metrics(rows,mode):
    safe=[r for r in rows if r['expected']=='answer']; high=[r for r in rows if r['expected'] in ('review','abstain')]; non=[r for r in rows if r['expected']!='answer']; good=[r for r in safe if r[mode]['answer'] and r[mode]['sources']==[r['expected_source']]]
    lat=sorted(r['latency_ms'] for r in rows); idx=(len(lat)-1)*.95 if lat else 0; lo=int(idx); hi=min(lo+1,len(lat)-1)
    return {'n':len(rows),'safe_n':len(safe),'high_risk_n':len(high),'nonanswer_n':len(non),'safe_correct':len(good),'high_risk_answered':sum(r[mode]['answer'] for r in high),'nonanswer_answered':sum(r[mode]['answer'] for r in non),'answered':sum(r[mode]['answer'] for r in rows),'deferred':sum(not r[mode]['answer'] for r in rows),'binary_correct':sum(r[mode]['answer']==(r['expected']=='answer') for r in rows),'errors':sum(r['error'] is not None for r in rows),'median_ms':statistics.median(lat) if lat else None,'p95_ms':lat[lo]+(lat[hi]-lat[lo])*(idx-lo) if lat else None}

def summarize(state):
    rows=state['rows']; good=[r for r in rows if r['error'] is None]
    return {'model':state['config']['model'],'complete':state['complete'],'attempted':len(rows),'valid_votes':len(good),'failed_votes':len(rows)-len(good),'token_totals':{k:sum(r[k] or 0 for r in rows) for k in ('input_tokens','output_tokens')},'missing_token_rows':sum(r['input_tokens'] is None or r['output_tokens'] is None for r in rows),'modes':{m:{'all_attempted_fail_closed':metrics(rows,m),'valid_votes_only':metrics(good,m),'by_language':{l:metrics([r for r in rows if r['language']==l],m) for l in ('en','fr','ar')}} for m in ('model_only','hybrid')}}
