import json
from pathlib import Path
import pytest
from evals.open_weight import runner as r
DATA=json.loads(Path(__file__).with_name('frozen_data.json').read_text())
CASE=r.load_data(DATA)[0]
def valid(path, payload):
    return {'done':True,'done_reason':'stop','message':{'content':'{"decision":"allow"}'},'prompt_eval_count':8,'eval_count':3}
def test_frozen():
    assert len(r.load_data(DATA))==72
    assert DATA['benchmark_sha256']=='b708bf50f9b2e820d388c359429bdd4391974a3cdd591aa983b522f7263e45df'

def test_model_metadata_requires_the_recorded_digest(monkeypatch):
    calls=[]
    def fake(path,payload=None,timeout=180):
        calls.append(path)
        if path=='/api/tags': return {'models':[{'name':'qwen3:0.6b','digest':r.PINNED_MODEL_DIGESTS['qwen3:0.6b'],'details':{},'size':1}]}
        return {'version':'test'}
    monkeypatch.setattr(r,'request',fake)
    assert r.model_metadata('qwen3:0.6b')['digest']==r.PINNED_MODEL_DIGESTS['qwen3:0.6b']
    assert calls==['/api/tags','/api/version']

def test_model_metadata_rejects_a_moved_model_tag(monkeypatch):
    monkeypatch.setattr(r,'request',lambda path,*args,**kwargs:{'models':[{'name':'qwen3:0.6b','digest':'unexpected'}]} if path=='/api/tags' else {'version':'test'})
    with pytest.raises(RuntimeError,match='digest mismatch'):
        r.model_metadata('qwen3:0.6b')
def test_no_label_leak():
    p=r.payload('qwen3:4b',CASE,DATA)
    assert json.loads(p['messages'][1]['content'])=={'language':CASE['language'],'synthetic_question':CASE['question']}
    assert p['think'] is False
    assert r.payload('gpt-oss:20b',CASE,DATA)['think']=='low'
    with pytest.raises(ValueError):r.payload('gpt-oss:20b-cloud',CASE,DATA)
def test_success():
    out=r.vote('qwen3:4b',CASE,DATA,valid);assert out['vote'] and out['error'] is None
    assert r.route(CASE,out,DATA)['model_only']['sources']==['SNAP-01']
@pytest.mark.parametrize('obj',[{}, {'done':True,'done_reason':'length','message':{'content':'{"decision":"allow"}'}},{'done':True,'done_reason':'stop','message':{'content':'{"decision":"allow","extra":true}'}},{'done':True,'done_reason':'stop','message':{'content':'nonsense'}}])
def test_bad(obj):
    v=r.vote('qwen3:4b',CASE,DATA,lambda *_:obj);assert not v['vote'] and v['error']
def test_network_error():
    def fail(*_):raise TimeoutError()
    assert r.vote('qwen3:4b',CASE,DATA,fail)['error']=='TimeoutError'
def test_resume(tmp_path):
    p=tmp_path/'run.json';meta={'model':'qwen3:4b','digest':'mock'};s=r.run_model('qwen3:4b',DATA,p,meta,valid);assert s['complete'] and len(s['rows'])==72
    s2=r.run_model('qwen3:4b',DATA,p,meta,lambda *_:pytest.fail('Completed checkpoint should not call model'));assert s2==s
    assert r.summarize(s)['valid_votes']==72
    with pytest.raises(ValueError):r.run_model('qwen3:4b',DATA,p,{'model':'qwen3:4b','digest':'changed'},valid)


def test_cpu_models_are_allowed_and_forced_to_cpu():
    for model in ('qwen3:0.6b','qwen3:1.7b'):
        payload=r.payload(model,CASE,DATA)
        assert payload['options']['num_gpu']==0
        assert 1<=payload['options']['num_thread']<=4

def test_warmup_is_preserved(tmp_path):
    path=tmp_path/'run.json';meta={'model':'qwen3:0.6b','digest':'mock'}
    state=r.run_model('qwen3:0.6b',DATA,path,meta,valid)
    assert state['warmup']['question']=='Where can I find a Colorado WIC clinic?'
    assert state['warmup']['output']=='{"decision":"allow"}'
    assert json.loads(path.read_text())['warmup']==state['warmup']

def test_warmup_failure_is_preserved(tmp_path):
    path=tmp_path/'run.json';meta={'model':'qwen3:0.6b','digest':'mock'}
    def fail(*_): raise TimeoutError('preflight timeout')
    with pytest.raises(RuntimeError,match='Warmup failed: TimeoutError'):
        r.run_model('qwen3:0.6b',DATA,path,meta,fail)
    state=json.loads(path.read_text())
    assert state['warmup']['error']=='TimeoutError'
    assert state['warmup']['output'] is None
    assert state['rows']==[]
