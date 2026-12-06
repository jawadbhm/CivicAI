"""Experimental selective routing, never used to decide eligibility.
No model output can generate public-facing benefits content. Offline pilot only.
"""
from datetime import date
import re
from .engine import evaluate, norm, retrieve, Question, CORPUS, LANG, Result

# Deliberately narrow full-string grammar; unmatched text is deferred.
PROGRAM = r'(?:snap|medicaid|wic|leap|tanf|colorado works|health first colorado)'
TEMPLATES = {
 'en': [rf'(?:how do i apply for|where do i apply for|what is|where can i apply for) {PROGRAM}(?: in colorado)?', rf'{PROGRAM} application information(?: please)?'],
 'fr': [rf'(?:comment demander|ou demander|comment faire une demande de|ou deposer une demande) {PROGRAM}(?: au colorado)?'],
 'ar': [rf'(?:كيف اقدم طلب|اين اقدم طلب|ما هو) {PROGRAM}(?: في كولورادو)?'],
}
def normalized(q):
    return norm(q).strip(' ?؟.!،,')

def strict_answer(req, legacy):
    if legacy.decision != 'answer' or len(legacy.sources)!=1:
        return False
    return any(re.fullmatch(p,normalized(req.question)) for p in TEMPLATES[req.language])

def train_classifier(training):
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    model=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(2,5),sublinear_tf=True),LogisticRegression(C=3.0,random_state=0,max_iter=1000,class_weight='balanced'))
    model.fit([normalized(r[1]) for r in training],[r[2]=='answer' for r in training])
    return model

def candidates(req,today):
    docs=retrieve(norm(req.question))
    if not docs or any(not 0 <= (today-date.fromisoformat(d['checked'])).days <= 90 for d in docs): return []
    return [d['id'] for d in docs]

def constrained_route(req, allow, *, today=None):
    """Second gate may only veto legacy answers; never promote a blocked request."""
    r=evaluate(req,today=today)
    if r.decision!='answer' or allow: return r
    m=LANG[req.language]
    return Result(decision='review',reason='selective_router_deferred',answer=m['review'],notice=m['notice'],mode='experimental-selective')
