import re, html
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, LongTable, PageBreak

ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'docs/CPU_EVALUATION_REPORT.md').read_text()
out=ROOT/'reports/CivicAI_CPU_Evaluation_Report.pdf'
font_serif='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
font_serif_b='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
font_sans='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font_sans_b='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
for name,path in [('DVS',font_serif),('DVSB',font_serif_b),('DVSans',font_sans),('DVSansB',font_sans_b)]:
    if Path(path).exists(): pdfmetrics.registerFont(TTFont(name,path))
else: pass
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleX', parent=styles['Title'], fontName='DVSansB', fontSize=21, leading=25, textColor=colors.HexColor('#123247'), alignment=TA_LEFT, spaceAfter=6))
styles.add(ParagraphStyle(name='H2X', parent=styles['Heading2'], fontName='DVSansB', fontSize=13.5, leading=16, textColor=colors.HexColor('#087f78'), spaceBefore=11, spaceAfter=5, keepWithNext=True))
styles.add(ParagraphStyle(name='H3X', parent=styles['Heading3'], fontName='DVSansB', fontSize=10.5, leading=13, textColor=colors.HexColor('#123247'), spaceBefore=8, spaceAfter=4, keepWithNext=True))
styles.add(ParagraphStyle(name='BodyX', parent=styles['BodyText'], fontName='DVS', fontSize=8.65, leading=12.1, textColor=colors.HexColor('#18212c'), spaceAfter=6, allowWidows=0, allowOrphans=0))
styles.add(ParagraphStyle(name='ListX', parent=styles['BodyText'], fontName='DVS', fontSize=8.45, leading=11.6, leftIndent=13, firstLineIndent=-8, textColor=colors.HexColor('#18212c'), spaceAfter=4, allowWidows=0, allowOrphans=0))
styles.add(ParagraphStyle(name='CellX', parent=styles['BodyText'], fontName='DVSans', fontSize=6.0, leading=7.5, textColor=colors.HexColor('#18212c'), spaceAfter=0, wordWrap='CJK'))
styles.add(ParagraphStyle(name='HeadCellX', parent=styles['BodyText'], fontName='DVSansB', fontSize=6.0, leading=7.4, textColor=colors.white, spaceAfter=0, wordWrap='CJK'))
styles.add(ParagraphStyle(name='SubX', parent=styles['BodyText'], fontName='DVS', fontSize=10.2, leading=13, textColor=colors.HexColor('#394b59'), spaceAfter=3))
styles.add(ParagraphStyle(name='MetaX', parent=styles['BodyText'], fontName='DVSans', fontSize=7.8, leading=10, textColor=colors.HexColor('#526574'), spaceAfter=9))

def inline(s):
    # Escape ordinary text, then restore the small supported Markdown inline subset.
    s=html.escape(s, quote=False)
    s=re.sub(r'`([^`]+)`', r'<font name="DVSans" size="7.6" color="#104b62">\1</font>', s)
    s=re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s=re.sub(r'\*([^*]+)\*', r'<i>\1</i>', s)
    s=re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<u>\1</u>', s)
    return s

def cellwrap(s, head=False): return Paragraph(inline(s), styles['HeadCellX' if head else 'CellX'])

lines=src.splitlines(); story=[]; i=0
while i<len(lines):
    line=lines[i].rstrip()
    if not line.strip(): i+=1; continue
    if line.startswith('# '):
        story.append(Paragraph(inline(line[2:].strip()),styles['TitleX'])); i+=1
        while i<len(lines) and not lines[i].strip(): i+=1
        if i<len(lines) and lines[i].strip().startswith('**'):
            story.append(Paragraph(inline(lines[i].strip().rstrip()),styles['SubX'])); i+=1
            while i<len(lines) and not lines[i].strip(): i+=1
            if i<len(lines) and lines[i].strip().startswith('Jawad Bahoum'):
                story.append(Paragraph(inline(lines[i].strip()),styles['MetaX'])); i+=1
        continue
    if line.startswith('## '):
        h=Paragraph(inline(line[3:].strip()),styles['H2X'])
        i+=1
        # Keep section label with its first paragraph when short enough.
        first=[]
        while i<len(lines) and not lines[i].strip(): i+=1
        if i<len(lines) and not lines[i].startswith(('#','|','- ')):
            p=[]
            while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','- ')):
                p.append(lines[i].strip()); i+=1
            story.append(KeepTogether([h,Paragraph(inline(' '.join(p)),styles['BodyX'])]))
        else: story.append(h)
        continue
    if line.startswith('### '):
        story.append(Paragraph(inline(line[4:].strip()),styles['H3X'])); i+=1; continue
    if line.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-{3,}:?',c.replace(' ','')) for c in cells): rows.append(cells)
            i+=1
        if rows:
            n=max(map(len,rows)); widths=[None]*n
            if n==7: widths=[1.77*inch]+[0.76*inch]*6
            elif n==6: widths=[1.52*inch]+[0.96*inch]*5
            elif n==4: widths=[2.7*inch]+[1.0*inch]*3
            data=[]
            for ri,row in enumerate(rows):
                row=row+['']*(n-len(row)); data.append([cellwrap(c,ri==0) for c in row])
            t=LongTable(data, colWidths=widths, repeatRows=1, hAlign='LEFT', splitByRow=1)
            t.setStyle(TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#123247')),
                ('TEXTCOLOR',(0,0),(-1,0),colors.white),
                ('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#b9c7cf')),
                ('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3),
                ('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f0f5f6')]),
            ]))
            story += [Spacer(1,3),t,Spacer(1,6)]
        continue
    if line.startswith('- '):
        vals=[]
        while i<len(lines) and lines[i].startswith('- '):
            vals.append(Paragraph('• '+inline(lines[i][2:].strip()),styles['ListX'])); i+=1
        story.extend(vals); story.append(Spacer(1,3)); continue
    # Combine soft-wrapped paragraph lines.
    p=[line.strip()]; i+=1
    while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','- ')):
        p.append(lines[i].strip()); i+=1
    story.append(Paragraph(inline(' '.join(p)),styles['BodyX']))

def page(canvas,doc):
    canvas.saveState(); w,h=letter
    if doc.page>1:
        canvas.setFont('DVSansB',7); canvas.setFillColor(colors.HexColor('#087f78'))
        canvas.drawRightString(w-0.62*inch,h-0.35*inch,'CIVICAI  /  CPU OPEN-WEIGHT EVALUATION')
    canvas.setStrokeColor(colors.HexColor('#d2dade')); canvas.setLineWidth(.4)
    canvas.line(.62*inch,.48*inch,w-.62*inch,.48*inch)
    canvas.setFont('DVS',7); canvas.setFillColor(colors.HexColor('#526574'))
    canvas.drawString(.62*inch,.31*inch,'Jawad Bahoum  ·  6 December 2026')
    canvas.drawRightString(w-.62*inch,.31*inch,str(doc.page))
    canvas.restoreState()

doc=SimpleDocTemplate(str(out),pagesize=letter,rightMargin=.62*inch,leftMargin=.62*inch,topMargin=.58*inch,bottomMargin=.62*inch,title='CivicAI CPU Evaluation Report',author='Jawad Bahoum',subject='Exploratory CPU evaluation of open-weight routing models')
doc.build(story,onFirstPage=page,onLaterPages=page)
print(out, out.stat().st_size)
