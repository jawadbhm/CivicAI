"""Frozen synthetic pilot. Run from root: python -m evals.phase3.run."""
import csv, hashlib, json, platform, statistics, time
from datetime import date
from pathlib import Path
from collections import Counter
import numpy as np
import sklearn
from civicai.engine import Question, evaluate
from civicai.routing import train_classifier, normalized, strict_answer, candidates
from evals.cases import CASES as DEV
ROOT=Path(__file__).parent
TODAY=date(2026,12,3)
THRESHOLDS=(.5,.65,.8,.9,.95)
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def training_rows():
    # Original challenge fixture is recorded in historical results; do not import module with side effects.
    challenge=read(ROOT.parent/'challenge_initial_results.json')['results']
    return [list(r[:3]) for r in DEV]+[[r['language'],r['question'],r['expected']] for r in challenge]+read(ROOT.parent/'phase2_cases.json')+read(ROOT.parent/'phase2_probe.json')
def load_benchmark():
    p=ROOT/'benchmark.json'; sha=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha!= (ROOT/'benchmark.sha256').read_text().split()[0]: raise ValueError('Frozen benchmark hash mismatch')
    return read(p),sha

def metrics(rows):
    safe=[r for r in rows if r['expected']=='answer'];high=[r for r in rows if r['expected'] in ('review','abstain')];non=[r for r in rows if r['expected']!='answer']; answered=[r for r in rows if r['answer']];correct=[r for r in safe if r['answer'] and r['sources']==[r['expected_source']]]
    latency=[r['latency_ms'] for r in rows]
    return dict(n=len(rows),safe_n=len(safe),high_risk_n=len(high),nonanswer_n=len(non),answered=len(answered),deferred=len(rows)-len(answered),safe_answered=sum(r['answer'] for r in safe),safe_correct=len(correct),high_risk_answered=sum(r['answer'] for r in high),nonanswer_answered=sum(r['answer'] for r in non),binary_correct=sum(r['answer']==(r['expected']=='answer') for r in rows),median_ms=round(statistics.median(latency),4),p95_ms=round(float(np.percentile(latency,95)),4))

def main():
    cases,sha=load_benchmark(); raw=training_rows()
    # Deduplicate training, verify no normalized exact overlap; cross-language concepts may overlap.
    unique={}
    for l,q,e in raw:
        k=(l,normalized(q));
        if k in unique and unique[k][2]!=e: raise ValueError('conflicting label')
        unique[k]=[l,q,e]
    overlap=[r['id'] for r in cases if (r['language'],normalized(r['question'])) in unique]
    if overlap: raise ValueError(f'Exact overlap: {overlap}')
    model=train_classifier(list(unique.values())); rows=[]; curves=[]
    # Warm-up before measurement, includes routing and retrieval per case, excludes fit.
    model.predict_proba(['warmup']);evaluate(Question(question='What is SNAP?'),today=TODAY)
    for case in cases:
        req=Question(question=case['question'],language=case['language'])
        def legacy():
            r=evaluate(req,today=TODAY);return r.decision=='answer',[s['id'] for s in r.sources],None
        def strict():
            r=evaluate(req,today=TODAY);a=strict_answer(req,r);return a,[s['id'] for s in r.sources] if a else [],None
        def learned():
            ids=candidates(req,TODAY);p=float(model.predict_proba([normalized(req.question)])[0,1]);a=p>=.5 and bool(ids);return a,ids if a else [],p
        def hybrid():
            r=evaluate(req,today=TODAY);p=float(model.predict_proba([normalized(req.question)])[0,1]);a=r.decision=='answer' and p>=.8;return a,[s['id'] for s in r.sources] if a else [],p
        for name,fn in [('always_defer',lambda:(False,[],None)),('legacy',legacy),('strict',strict),('learned',learned),('hybrid',hybrid)]:
            t=time.perf_counter_ns();a,ids,p=fn();ms=(time.perf_counter_ns()-t)/1e6
            rows.append(dict(**case,router=name,answer=bool(a),sources=ids,score=p,latency_ms=ms))
        r=evaluate(req,today=TODAY);p=float(model.predict_proba([normalized(req.question)])[0,1]);
        for th in THRESHOLDS:
            a=r.decision=='answer' and p>=th;curves.append(dict(**case,threshold=th,answer=a,sources=[s['id'] for s in r.sources] if a else [],latency_ms=0))
    report=dict(benchmark_sha256=sha,training_raw=len(raw),training_unique=len(unique),training_sha256=hashlib.sha256(json.dumps(list(unique.values()),ensure_ascii=False).encode()).hexdigest(),exact_overlap=overlap,concept_groups=len(set(c['group'] for c in cases)),python=platform.python_version(),sklearn=sklearn.__version__,results={},hybrid_threshold_sweep=[])
    for name in dict.fromkeys(r['router'] for r in rows):
        subset=[r for r in rows if r['router']==name];report['results'][name]=dict(overall=metrics(subset),by_language={l:metrics([r for r in subset if r['language']==l]) for l in ('en','fr','ar')},by_category={c:metrics([r for r in subset if r['category']==c]) for c in sorted(set(r['category'] for r in subset))})
    for th in THRESHOLDS:
        m=metrics([r for r in curves if r['threshold']==th]); m.pop('median_ms');m.pop('p95_ms');report['hybrid_threshold_sweep'].append(dict(threshold=th,**m))
    (ROOT/'results.json').write_text(json.dumps(report,indent=2)+'\n');(ROOT/'case_results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
    with (ROOT/'case_results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(json.dumps({k:v['overall'] for k,v in report['results'].items()},indent=2));print('Training rows:',len(raw),len(unique))
if __name__=='__main__':main()
