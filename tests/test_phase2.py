import json, sys, types
from pathlib import Path
from datetime import date
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
import pytest
from civicai.engine import Question,evaluate
from civicai import main

CASES=json.loads((Path(__file__).parents[1]/'evals/phase2_cases.json').read_text())
@pytest.mark.parametrize('lang,q,expected',CASES)
def test_phase2_fixture(lang,q,expected):
    assert evaluate(Question(question=q,language=lang),today=date(2026,12,3)).decision==expected

def test_future_source_snapshot():
    assert evaluate(Question(question='How do I apply for SNAP?'),today=date(2026,12,2)).reason=='source_stale'

@pytest.mark.parametrize('language,question', [
    ('en','How do I apply for SNAP?'),
    ('fr','Comment faire une demande SNAP ?'),
    ('ar','كيف أقدم طلب SNAP؟'),
])
def test_application_never_invokes_paid_model(monkeypatch,language,question):
    calls=[]
    def forbidden_client(**kwargs):
        calls.append(kwargs)
        raise AssertionError('CivicAI must not create a paid model client')
    monkeypatch.setitem(sys.modules,'openai',types.SimpleNamespace(OpenAI=forbidden_client))
    monkeypatch.setenv('CIVICAI_MODEL_ENABLED','1')
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-key')
    monkeypatch.setenv('CIVICAI_EXPERIMENTAL_TEXT','1')
    with TestClient(main.app) as client:
        response=client.post('/api/ask',json={'question':question,'language':language})
    assert response.status_code==200 and response.json()['decision']=='answer'
    assert calls==[]

def test_atomic_concurrent_transition(monkeypatch,tmp_path):
    monkeypatch.setattr(main,'DB',str(tmp_path/'race.sqlite3'));monkeypatch.setattr(main,'TOKEN','synthetic-review-token')
    with TestClient(main.app) as client:
        rid=client.post('/api/ask',json={'question':'Do I qualify for SNAP?'}).json()['review_id']
        def acknowledge(_):
            return client.patch('/api/reviews/'+rid,headers={'X-Review-Token':'synthetic-review-token'},json={'status':'acknowledged'}).status_code
        with ThreadPoolExecutor(max_workers=4) as ex: outcomes=list(ex.map(acknowledge,range(4)))
        assert sorted(outcomes)==[200,409,409,409]

@pytest.mark.parametrize('program',['SNAP-01','MED-01','LEAP-01','WIC-01','CASH-01'])
@pytest.mark.parametrize('language',['en','fr','ar'])
def test_structured_navigation(program,language):
    with TestClient(main.app) as client:
        r=client.post('/api/navigate',json={'program':program,'language':language})
        assert r.status_code==200
        data=r.json();assert data['decision']=='answer' and data['mode']=='structured-navigation'
        assert data['sources'][0]['id']==program and not data['review_id']
        assert data['answer']==next(d['text'][language] for d in main.CORPUS if d['id']==program)

def test_navigation_rejects_extra_fields_and_bad_program():
    with TestClient(main.app) as client:
        for body in ({'program':'unknown'},{'program':'SNAP-01','question':'synthetic@example.com'}):
            r=client.post('/api/navigate',json=body)
            assert r.status_code==422 and 'synthetic@example.com' not in r.text
