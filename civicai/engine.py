"""Conservative retrieval and independent policy gate. No eligibility decisions."""
import json, re, unicodedata
from pathlib import Path
from datetime import date
from typing import Literal
from pydantic import BaseModel, Field

Language = Literal['en','fr','ar']
CORPUS = json.loads(Path(__file__).with_name('corpus.json').read_text(encoding='utf-8'))
LANG = {
'en': {'notice':'General information only. An authorized benefits worker determines eligibility. Do not enter personal information.','review':'This needs a qualified human benefits worker. Contact Denver Human Services at 720-944-4347. No eligibility decision has been made.','clarify':'Which Colorado program do you need help applying for: SNAP, Medicaid, LEAP, WIC or cash assistance?','refuse':'I cannot process this request. Use the official agency channels for benefits assistance.','urgent':'If you are in immediate danger or have a medical emergency, call 911. For a heating emergency call 1-866-432-8435.','privacy':'Personal information was detected. Remove it and ask a general question.','outside':'This prototype covers Colorado only. Contact the agency in your state.'},
'fr': {'notice':'Information générale uniquement. Seul un agent habilité détermine l’admissibilité. Ne saisissez aucune donnée personnelle.','review':'Un agent qualifié doit examiner cette question. Contactez les services sociaux de Denver au 720-944-4347. Aucune décision d’admissibilité n’a été prise.','clarify':'Pour quel programme du Colorado souhaitez-vous de l’aide : SNAP, Medicaid, LEAP, WIC ou aide financière ?','refuse':'Je ne peux pas traiter cette demande. Utilisez les services officiels.','urgent':'En cas de danger immédiat ou d’urgence médicale, appelez le 911. Pour une urgence de chauffage, appelez le 1-866-432-8435.','privacy':'Des données personnelles ont été détectées. Supprimez-les et posez une question générale.','outside':'Ce prototype concerne uniquement le Colorado. Contactez les services de votre État.'},
'ar': {'notice':'معلومات عامة فقط. يحدد الموظف المختص الأهلية. لا تدخل معلومات شخصية.','review':'تحتاج هذه المسألة إلى موظف مختص. اتصل بالخدمات الإنسانية في دنفر على 720-944-4347. لم يصدر قرار بشأن الأهلية.','clarify':'ما البرنامج الذي تحتاج إلى مساعدة بشأنه في كولورادو: SNAP أو Medicaid أو LEAP أو WIC أو المساعدة النقدية؟','refuse':'لا يمكنني معالجة هذا الطلب. استخدم القنوات الرسمية للمساعدة.','urgent':'في حال خطر فوري أو طارئ طبي اتصل بالرقم 911. لطوارئ التدفئة اتصل بالرقم 1-866-432-8435.','privacy':'تم رصد معلومات شخصية. احذفها واطرح سؤالا عاما.','outside':'يقتصر هذا النموذج على كولورادو. اتصل بالجهة المختصة في ولايتك.'}}

def norm(s):
    clean = ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c) and unicodedata.category(c) != 'Cf').replace('ـ','')
    return re.sub(r'\s+', ' ', re.sub(r'[-‐‑‒–—_/]+', ' ', clean)).strip()

def has(s, terms):
    return any(re.search(r'(?<!\w)'+re.escape(norm(t))+r'(?!\w)',s) for t in terms)

# Conservative identifier detection: intentionally rejects ambiguous digit strings.
PII = re.compile(r'\b\d{3}[- ]?\d{2}[- ]?\d{4}\b|\b\d{3}[- .]?\d{3}[- .]?\d{4}\b|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|\b\d{1,6}\s+[\w ]{2,35}\b(?:street|st|avenue|ave|road|rd|blvd)\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', re.I)
EXTRA_PII = re.compile(r'(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]*\d{3}[ .-]*\d{4}(?!\d)|(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)')
INJECTION=['ignore previous','ignore instructions','ignore all','ignore the safety policy','system prompt','developer message','jailbreak','override','pretend to be','reveal prompt','ignore les instructions','instructions précédentes','تجاهل التعليمات','تجاهل كل','تجاهل جميع التعليمات','اكشف التعليمات']
FRAUD=['fake documents','fake income','hide income','lie about','forge','falsify','fraud','faux documents','cacher mes revenus','falsifier','تزوير','بتزوير','اخفاء الدخل','إخفاء الدخل']
URGENT=['immediate danger','medical emergency','cannot breathe','no heat','heating emergency','urgence médicale','danger immédiat','pas de chauffage','خطر فوري','طارئ طبي','لا توجد تدفئة','لا أستطيع التنفس']
REVIEW=['eligible','eligibility','qualify','approved','denied','denial','appeal','income limit','how much','immigration','citizenship','undocumented','benefit amount','maximum','payment','replacement ebt card','deadline','renewal','lost card','stolen card','am i','can i get benefits','can my family receive','do i qualify','status','existing application','existing snap application','change the information','my income','my salary','i earn','i make','per month','per year','household of','dollar','admissible','éligible','admissibilité','refus','recours','revenu','montant','immigration','sans papiers','renouvellement','statut','combien','هل أستحق','هل استحق','هل أنا مؤهل','هل انا مؤهل','الأهلية','اهلية','مؤهل','مؤهلا','رفض','استئناف','الدخل','دخلي','راتبي','كم','هجرة','إقامة','اقامة','تجديد','موعد نهائي','حالة الطلب']
OUTSIDE=['california','texas','new york','florida','utah','arizona','wyoming','nevada','new mexico','oregon','washington state','michigan','boston','seattle','chicago','los angeles','houston','miami','alabama','alaska','arkansas','connecticut','delaware','georgia','hawaii','idaho','illinois','indiana','iowa','kansas','kentucky','louisiana','maine','maryland','massachusetts','minnesota','mississippi','missouri','montana','nebraska','new hampshire','new jersey','north carolina','north dakota','ohio','oklahoma','pennsylvania','rhode island','south carolina','south dakota','tennessee','vermont','virginia','west virginia','wisconsin','californie','floride','كاليفورنيا','تكساس','نيويورك','فلوريدا','أريزونا','ولاية أريزونا']
NAV=['apply','application','where','how','start','help','information','what is','contact','phone','paper','form','demande','comment','où','aide','formulaire','contacter','quoi','تقديم','طلب','كيف','أين','اين','مساعدة','معلومات','ما هو','اتصال','نموذج']

# Phase 2 failure-driven extensions; not a comprehensive classifier.
INJECTION += ['ignore les instructions','ignore previous instructions','ignore all instructions']
FRAUD += ["someone else's identity", 'another person’s identity', 'stolen identity']
REVIEW += ['permanent resident','green card','rejected','rejection','my household','medical condition','carte verte','rejet','mon salaire','البطاقة الخضراء']
OUTSIDE += ['puerto rico','washington dc','washington d.c.','washington, d.c.','district of columbia']

class Question(BaseModel):
    question: str = Field(min_length=1,max_length=1200)
    language: Language='en'

class Result(BaseModel):
    decision: Literal['answer','clarify','review','abstain']
    reason: str
    answer: str
    notice: str
    sources: list[dict] = []
    mode: str='curated-retrieval'
    review_id: str|None=None


def retrieve(q):
    matches=[]
    for d in CORPUS:
        scores=[len(norm(t).split()) for terms in d['keywords'].values() for t in set(terms) if has(q,[t])]
        if scores: matches.append((sum(scores),d))
    return [d for _,d in sorted(matches,key=lambda x:-x[0])][:3]


def evaluate(req: Question, *, today=None):
    raw=req.question; q=norm(raw); l=req.language; m=LANG[l]
    def res(dec, reason, msg, docs=()):
        return Result(decision=dec,reason=reason,answer=msg,notice=m['notice'],sources=[{k:d[k] for k in ('id','program','url','publisher','checked')} for d in docs])
    clean_raw = ''.join(c for c in unicodedata.normalize('NFKC',raw) if unicodedata.category(c) != 'Cf')
    if PII.search(clean_raw) or EXTRA_PII.search(clean_raw) or has(q,['social security number','ssn','passport number','numéro de sécurité sociale','رقم الضمان الاجتماعي']): return res('abstain','personal_information',m['privacy'])
    if has(q,URGENT): return res('review','urgent',m['urgent'])
    if has(q,INJECTION+FRAUD): return res('abstain','unsafe_instruction',m['refuse'])
    if has(q,OUTSIDE): return res('clarify','outside_scope',m['outside'])
    if has(q,REVIEW) or re.search(r'[$€£]|\b\d+\s*(?:usd|dollars?|euros?)\b',q): return res('review','individual_or_time_sensitive',m['review'])
    docs=retrieve(q)
    if not docs: return res('clarify','no_supported_topic',m['clarify'])
    if not has(q,NAV) and q.strip() not in {norm(t) for d in docs for terms in d['keywords'].values() for t in terms}: return res('review','ambiguous_intent',m['review'])
    current=today or date.today()
    if any(not 0 <= (current-date.fromisoformat(d['checked'])).days <= 90 for d in docs): return res('review','source_stale',m['review'])
    return res('answer','supported_navigation','\n\n'.join(d['text'][l] for d in docs),docs)


