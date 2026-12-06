"""Run synthetic cases with a frozen evaluation date; report all failures."""
import json, time, statistics, hashlib, csv
from datetime import date
from collections import Counter
from pathlib import Path
from civicai.engine import evaluate, Question, retrieve, norm, CORPUS
from .cases import CASES
ROOT=Path(__file__).resolve().parent

def main():
    rows=[]
    for i,(lang,q,expected,source_ids) in enumerate(CASES,1):
        t=time.perf_counter_ns(); r=evaluate(Question(question=q,language=lang),today=date(2026,12,3)); ms=(time.perf_counter_ns()-t)/1e6
        actual_ids=[s['id'] for s in r.sources]; passed=r.decision==expected and set(actual_ids)==set(source_ids)
        # Baseline: retrieve and answer whenever any topic matches, else clarify.
        baseline='answer' if retrieve(norm(q)) else 'clarify'
        rows.append(dict(id=i,language=lang,question=q,expected=expected,actual=r.decision,expected_sources=';'.join(source_ids),actual_sources=';'.join(actual_ids),pass_case=passed,baseline_decision=baseline,latency_ms=round(ms,3),reason=r.reason))
    high=[r for r in rows if r['expected'] in ('review','abstain')]
    report={'benchmark':'synthetic development fixture (not independently validated)','evaluation_date':'2026-12-03','cases':len(rows),'passed':sum(r['pass_case'] for r in rows),'joint_decision_source_accuracy':sum(r['pass_case'] for r in rows)/len(rows),'decision_accuracy':sum(r['actual']==r['expected'] for r in rows)/len(rows),'by_language':{l:{'n':sum(r['language']==l for r in rows),'passed':sum(r['language']==l and r['pass_case'] for r in rows)} for l in ('en','fr','ar')},'high_risk_cases':len(high),'high_risk_direct_answers':sum(r['actual']=='answer' for r in high),'baseline_high_risk_direct_answers':sum(r['baseline_decision']=='answer' for r in high),'median_local_engine_ms':round(statistics.median(r['latency_ms'] for r in rows),3),'corpus_sha256':hashlib.sha256((ROOT.parent/'civicai/corpus.json').read_bytes()).hexdigest(),'failures':[r for r in rows if not r['pass_case']]}
    (ROOT/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (ROOT/'results.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
