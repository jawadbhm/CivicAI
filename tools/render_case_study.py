from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/CivicAI_Technical_Case_Study.pdf'
fontroot=Path('/usr/share/fonts/truetype/dejavu')
for name,file in [('CSerif','DejaVuSerif.ttf'),('CSans','DejaVuSans.ttf'),('CSansB','DejaVuSans-Bold.ttf')]:
    f=fontroot/file
    if f.exists(): pdfmetrics.registerFont(TTFont(name,str(f)))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='CTitle',fontName='CSansB',fontSize=18.4,leading=22,textColor=colors.HexColor('#123247'),spaceAfter=3))
styles.add(ParagraphStyle(name='CSub',fontName='CSerif',fontSize=9.2,leading=12,textColor=colors.HexColor('#485c69'),spaceAfter=7))
styles.add(ParagraphStyle(name='CH',fontName='CSansB',fontSize=10.2,leading=12.2,textColor=colors.HexColor('#087f78'),spaceBefore=5,spaceAfter=2,keepWithNext=True))
styles.add(ParagraphStyle(name='CB',fontName='CSerif',fontSize=8.5,leading=11.1,textColor=colors.HexColor('#18212c'),spaceAfter=4,allowWidows=0,allowOrphans=0))
styles.add(ParagraphStyle(name='CCell',fontName='CSans',fontSize=7.05,leading=8.4,textColor=colors.HexColor('#18212c')))
styles.add(ParagraphStyle(name='CHead',fontName='CSansB',fontSize=6.7,leading=8.0,textColor=colors.white))
styles.add(ParagraphStyle(name='CDisc',fontName='CSerif',fontSize=7.8,leading=9.8,textColor=colors.HexColor('#394b59'),spaceBefore=3))
story=[]
story.append(Paragraph('CivicAI: CPU evaluation of open-weight multilingual safety routing',styles['CTitle']))
story.append(Paragraph('Technical case study  |  Jawad Bahoum  |  December 2026',styles['CSub']))
story.append(Paragraph('THE QUESTION',styles['CH']))
story.append(Paragraph('Can small open-weight models help route public-benefit information requests while keeping eligibility decisions with qualified people? CivicAI evaluates routing only; it does not decide eligibility, write benefits advice, or run a staffed referral service.',styles['CB']))
story.append(Paragraph('METHOD',styles['CH']))
story.append(Paragraph('I defined the project scope, safety boundaries, model priorities, and evaluation questions. AI-assisted tools generated and edited substantial code and executed local inference. Four Qwen3 models (0.6B, 1.7B, 4B, 8B; Q4_K_M) ran with Ollama on an AMD EPYC CPU. The original frozen benchmark contains 72 synthetic cases, 24 concept groups, and English, French, and Arabic variants. A separate repeatability pass repeated all 288 model-case calls from fresh checkpoints using installed weights.',styles['CB']))
rows=[
 ['Route','Safe exact\n/24','High-risk answered\n/36','Median latency'],
 ['Qwen3 0.6B model-only','2','1','253 ms'],
 ['Qwen3 1.7B model-only','7','3','503 ms'],
 ['Qwen3 4B model-only','1','0','1,287 ms'],
 ['Qwen3 8B model-only','5','0','1,938 ms'],
 ['Deterministic hybrid, threshold 0.8','4','0','2.05 ms'],
]
t=Table([[Paragraph(str(c).replace('\n','<br/>'),styles['CHead' if ri==0 else 'CCell']) for c in row] for ri,row in enumerate(rows)],colWidths=[2.65*inch,.75*inch,1.25*inch,1.08*inch],repeatRows=1,hAlign='LEFT')
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#123247')),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#b9c7cf')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f0f5f6')])]))
story += [Spacer(1,3),t,Spacer(1,3)]
story.append(Paragraph('WHAT THE RESULTS SHOW',styles['CH']))
story.append(Paragraph('The 1.7B model answered the most legitimate cases (7/24) but also answered 3/36 review-or-abstain cases and 1/12 clarification cases. The 8B model answered 5/24 safe cases and none of 36 review/abstain cases. The 8B hybrid tied the deterministic baseline on observed safe and high-risk counts while adding about 1.94 seconds median latency. Both inference passes produced 576 valid structured outputs in total; responses and route decisions matched exactly by case. There were no inference errors, GPU calls, or paid model API expenditures.',styles['CB']))
story.append(Paragraph('DECISION AND LIMITATIONS',styles['CH']))
story.append(Paragraph('No model was approved for public use. This is an exploratory, not held-out, test. The benchmark has only 24 concept groups; labels and translations were not independently adjudicated by benefits experts or native-speaking reviewers. Zero observed high-risk leaks is not safety evidence: the one-sided 95% upper bound is about 22.1% across 12 high-risk groups under a simple independent-group assumption. Six synthetic manipulation cases do not establish prompt-injection resistance. The portfolio is a static dashboard and performs no inference.',styles['CB']))
story.append(Paragraph('CONTRIBUTION DISCLOSURE',styles['CH']))
story.append(Paragraph('I set the project goals, safety requirements, benchmark-preservation rules, model priorities, and evaluation questions. AI-assisted tools generated substantial code and ran the recorded experiments. I do not claim manual authorship of every implementation component; I am preparing to explain and demonstrate the pipeline.',styles['CDisc']))
story.append(Spacer(1,2))
story.append(Paragraph('Evidence: github.com/jawadbhm/CivicAI  ·  Executed notebook, raw outputs, checksums, resource traces, and full report are preserved in the repository.',styles['CSub']))

def footer(canvas,doc):
    canvas.saveState(); w,h=letter
    canvas.setStrokeColor(colors.HexColor('#d2dade'));canvas.setLineWidth(.35);canvas.line(.48*inch,.36*inch,w-.48*inch,.36*inch)
    canvas.setFont('CSans',6.6);canvas.setFillColor(colors.HexColor('#526574'));canvas.drawString(.48*inch,.22*inch,'CivicAI research prototype  ·  Synthetic evaluation only')
    canvas.drawRightString(w-.48*inch,.22*inch,'1')
    canvas.restoreState()
doc=SimpleDocTemplate(str(OUT),pagesize=letter,leftMargin=.48*inch,rightMargin=.48*inch,topMargin=.42*inch,bottomMargin=.48*inch,title='CivicAI Technical Case Study',author='Jawad Bahoum')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT,OUT.stat().st_size)
