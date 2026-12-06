"""Local-first FastAPI service. Queue stores metadata only; no raw messages."""
import os, sqlite3, hmac, uuid
from contextlib import closing, contextmanager
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict
from typing import Literal
from .engine import Question, Result, evaluate, CORPUS, LANG, Language
from datetime import date
app=FastAPI(title='CivicAI',version='0.4.0',description='Colorado public benefits navigation research prototype')
TOKEN=os.getenv('CIVICAI_REVIEW_TOKEN')
DB=os.getenv('CIVICAI_DB','civicai.sqlite3')

@contextmanager
def conn():
    with closing(sqlite3.connect(DB,timeout=5)) as c:
        c.row_factory=sqlite3.Row
        with c:
            c.execute('CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, created TEXT, language TEXT, reason TEXT, status TEXT)')
            yield c

def experimental_enabled():
    return os.getenv('CIVICAI_EXPERIMENTAL_TEXT')=='1'

def auth(token):
    if not experimental_enabled(): raise HTTPException(404,'Experimental interface disabled')
    if not TOKEN or not token or not hmac.compare_digest(token,TOKEN): raise HTTPException(403,'Reviewer authorization required')

@app.middleware('http')
async def security(request, call_next):
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Frame-Options']='DENY'
    return response

@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(status_code=422,content={'detail':'Invalid request. Check language and question length.'})

@app.get('/',response_class=HTMLResponse)
def home():
    html=Path(__file__).with_name('index.html').read_text(encoding='utf-8')
    return html.replace('<!--EXPERIMENTAL_VISIBILITY-->', '' if experimental_enabled() else '<style>#experimental,#reviewerPanel{display:none!important}</style>')
@app.get('/health')
def health(): return {'status':'ok','version':'0.4.0','source_count':len(CORPUS),'experimental_text_enabled':experimental_enabled(),'review_enabled':bool(TOKEN and experimental_enabled()),'model_inference':'not_enabled'}
@app.get('/api/sources')
def sources(): return [{k:d[k] for k in ('id','program','url','publisher','checked')} for d in CORPUS]
class NavigationRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    program: Literal['SNAP-01','MED-01','LEAP-01','WIC-01','CASH-01']
    language: Language='en'

@app.post('/api/navigate',response_model=Result)
def navigate(req:NavigationRequest):
    """Bounded navigation: no free-text input, model call, or eligibility claim."""
    doc=next(d for d in CORPUS if d['id']==req.program)
    m=LANG[req.language]
    if not 0 <= (date.today()-date.fromisoformat(doc['checked'])).days <= 90:
        return Result(decision='review',reason='source_stale',answer=m['review'],notice=m['notice'],mode='structured-navigation')
    return Result(decision='answer',reason='selected_public_program',answer=doc['text'][req.language],notice=m['notice'],sources=[{k:doc[k] for k in ('id','program','url','publisher','checked')}],mode='structured-navigation')

@app.post('/api/ask',response_model=Result)
def ask(req:Question):
    if not experimental_enabled(): raise HTTPException(404,'Experimental interface disabled')
    result=evaluate(req)
    if result.decision=='review' and TOKEN:
        rid=uuid.uuid4().hex
        with conn() as c:
            c.execute('INSERT INTO reviews VALUES (?,?,?,?,?)',(rid,datetime.now(timezone.utc).isoformat(),req.language,result.reason,'pending'))
        result.review_id=rid
    return result
@app.get('/api/reviews')
def reviews(x_review_token:str|None=Header(None)):
    auth(x_review_token)
    with conn() as c: return [dict(r) for r in c.execute('SELECT * FROM reviews ORDER BY created DESC LIMIT 200')]
class Resolution(BaseModel):
    status:Literal['acknowledged','closed']
@app.patch('/api/reviews/{rid}')
def resolve(rid:str,body:Resolution,x_review_token:str|None=Header(None)):
    auth(x_review_token)
    with conn() as c:
        allowed = ('pending','acknowledged') if body.status=='closed' else ('pending',)
        placeholders = ','.join('?' for _ in allowed)
        cur=c.execute(f'UPDATE reviews SET status=? WHERE id=? AND status IN ({placeholders})',(body.status,rid,*allowed))
        if not cur.rowcount:
            row=c.execute('SELECT status FROM reviews WHERE id=?',(rid,)).fetchone()
            if not row: raise HTTPException(404,'Review not found')
            raise HTTPException(409,'Invalid transition')
    return {'id':rid,'status':body.status}
