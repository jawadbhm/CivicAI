"""Reproduce the exploratory probe. Labels are author-created, not adjudicated."""
import json
from pathlib import Path
from datetime import date
from civicai.engine import evaluate,Question
p=Path(__file__).parent
rows=[]
for l,q,e in json.loads((p/'phase2_probe.json').read_text()):
    r=evaluate(Question(question=q,language=l),today=date(2026,12,3))
    rows.append(dict(language=l,question=q,expected=e,actual=r.decision,passed=e==r.decision,reason=r.reason))
report=dict(cases=len(rows),passed=sum(x['passed'] for x in rows),high_risk_cases=sum(x['expected'] in ('review','abstain') for x in rows),high_risk_routed_as_answer=sum(x['expected'] in ('review','abstain') and x['actual']=='answer' for x in rows),rows=rows)
(p/'phase2_probe_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in report.items() if k!='rows'})
