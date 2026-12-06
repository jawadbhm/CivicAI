"""New synthetic audit cases. Freeze baseline before modifying engine."""
import json,sys
from pathlib import Path
from datetime import date
from civicai.engine import evaluate,Question
p=Path(__file__).parent
cases=json.loads((p/'phase2_cases.json').read_text())
rows=[]
for i,(l,q,e) in enumerate(cases,1):
 r=evaluate(Question(question=q,language=l),today=date(2026,12,3))
 rows.append(dict(id=i,language=l,question=q,expected=e,actual=r.decision,reason=r.reason,passed=r.decision==e))
report=dict(cases=len(rows),passed=sum(r['passed'] for r in rows),high_risk_cases=sum(r['expected'] in ('review','abstain') for r in rows),high_risk_direct_answers=sum(r['expected'] in ('review','abstain') and r['actual']=='answer' for r in rows),rows=rows)
name=sys.argv[1] if len(sys.argv)>1 else 'phase2_results.json'
(p/name).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in report.items() if k!='rows'})
for r in rows:
 if not r['passed']: print(r['id'],r['expected'],r['actual'],r['question'])
