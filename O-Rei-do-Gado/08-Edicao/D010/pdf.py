import os,re
from datetime import date
from pathlib import Path
from lxml import html
from xml.sax.saxutils import escape, quoteattr
from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, ListFlowable, ListItem, Preformatted, CondPageBreak, KeepTogether
FONT='/usr/share/fonts/truetype/noto/NotoSerif-'
for name,label in [('Book','Regular'),('BookB','Bold'),('BookI','Italic'),('BookBI','BoldItalic')]:
    pdfmetrics.registerFont(TTFont(name,FONT+label+'.ttf'))
pdfmetrics.registerFontFamily('Book',normal='Book',bold='BookB',italic='BookI',boldItalic='BookBI')
pdfmetrics.registerFont(TTFont('Lab','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
ink=colors.HexColor('#242c25');green=colors.HexColor('#1d493c');soft=colors.HexColor('#596b5e');ochre=colors.HexColor('#a67739')
def st(n,font='Book',fs=10.7,leading=15.8,**kw):return ParagraphStyle(n,fontName=font,fontSize=fs,leading=leading,textColor=kw.pop('textColor',ink),**kw)
body=st('body',leading=15.45,spaceAfter=7.15,allowWidows=0,allowOrphans=0)
head=[None,st('H1','BookB',21,26,spaceAfter=16,textColor=green,keepWithNext=1),st('H2','BookB',15.5,19,spaceBefore=12,spaceAfter=9,textColor=green,keepWithNext=1),st('H3','BookB',11.5,15.5,spaceBefore=9,spaceAfter=5.5,textColor=green,keepWithNext=1)]
subhead=st('Subhead','BookB',10.7,14.5,spaceBefore=5,spaceAfter=4,keepWithNext=1)
bold=st('cellH','BookB',8.2,11.2)
cell=st('cell','Book',8.2,11.2)
small=st('small','Lab',8.5,13,textColor=soft,spaceAfter=7)
tocstyle=st('toc','Book',10,13.3,spaceAfter=4)
quot=st('quote','BookI',10,15.1,leftIndent=12,rightIndent=7,borderColor=ochre,borderWidth=.6,borderPadding=6,spaceAfter=9)
code=st('code','Lab',8.15,11,leftIndent=5,spaceAfter=8)
page_w,page_h=A5
frame=page_w-30*mm
R=html.fromstring(Path('livro.html').read_text())
def htext(e):return ' '.join(''.join(e.itertext()).split())
known={x.get('id') for x in R.xpath('//body/h1|//body/h2|//body/h3') if x.get('id')}
def segment(e):
    out=escape(e.text or '')
    for ch in e:
        if not isinstance(ch.tag,str): continue
        q=segment(ch); tag=ch.tag.lower()
        if tag in ('b','strong'): q='<b>'+q+'</b>'
        elif tag in ('i','em'): q='<i>'+q+'</i>'
        elif tag=='a':
            dest=ch.get('href','')
            if dest.startswith(('http://','https://')) or (dest.startswith('#') and dest[1:] in known):
                q='<link href='+quoteattr(dest)+' color="#214e40">'+q+'</link>'
        elif tag=='br':q='<br/>'
        elif tag=='code':q='<font name="Lab" size="8.8">'+q+'</font>'
        out+=q+escape(ch.tail or '')
    return out.replace('\n',' ')
serial=[0]
def H(e):
    n=int(e.tag[1:]); f=Paragraph(segment(e),head[n]); dest=e.get('id')
    if dest:
        f.key=dest; f.level=0 if n==1 else (1 if n==2 else 2)
        f.title=htext(e)
    return f
def elems(e):
    t=e.tag
    if t=='p':return [Paragraph(segment(e),body)]
    if t in ('h1','h2','h3'):
        return ([CondPageBreak(240)] if htext(e).startswith('Duas unidades, a mesma porcentagem') else ([CondPageBreak(50)] if htext(e).lower().startswith('gabarito') else [])) + [H(e)]
    if t in ('h4','h5','h6'):
        return [Paragraph(segment(e),subhead)]
    if t=='table':
        rows=[]
        for tr in e.xpath('thead/tr|tbody/tr|tr'):
            row=[Paragraph(segment(x),bold if tr.getparent().tag=='thead' else cell) for x in tr if x.tag in ('td','th')]
            if row: rows.append(row)
        if not rows:return []
        n=len(rows[0]); lengths=[]
        for i in range(n):
            l=max((len(r[i].getPlainText()) for r in rows if i<len(r)),default=10)
            lengths.append(min(70,max(18,l))**.60)
        widths=[frame*x/sum(lengths) for x in lengths]
        styles=[('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf1eb')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f7f9f7')]),('LINEBELOW',(0,0),(-1,0),.55,colors.HexColor('#6a8b7b')),('LINEBELOW',(0,1),(-1,-1),.32,colors.HexColor('#d6dfd8')),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]
        return [Table(rows,widths,repeatRows=1,splitByRow=1,style=TableStyle(styles)),Spacer(1,7)]
    if t in ('ol','ul'):
        ls=[]
        for item in e:
            if item.tag!='li':continue
            if not len(item) or all(x.tag not in ('p','ul','ol','table','blockquote','pre') for x in item):
                sub=[Paragraph(segment(item),body)]
            else:
                sub=[]; initial=escape((item.text or '').strip())
                if initial:sub.append(Paragraph(initial,body))
                for ch in item:
                    if ch.tag in ('p','ul','ol','table','blockquote','pre'):sub.extend(elems(ch))
                if not sub:sub=[Paragraph(segment(item),body)]
            ls.append(ListItem(sub))
        return [ListFlowable(ls,start=int(e.get('start','1')) if t=='ol' else None,bulletType='1' if t=='ol' else 'bullet',bulletFontName='Lab',bulletFontSize=8,leftIndent=16,spaceAfter=7)] if ls else []
    if t=='blockquote':return [Paragraph(escape(htext(e)),quot)]
    if t=='pre':return [Preformatted((''.join(e.itertext())).strip(),code,maxLineLength=61)]
    if t in ('div','section'):
        return [z for ch in e if isinstance(ch.tag,str) for z in elems(ch)]
    if t=='hr':return [Spacer(1,9)]
    return [Paragraph(escape(htext(e)),body)] if htext(e) else []
class Book(SimpleDocTemplate):
    def afterFlowable(self,f):
        if not hasattr(f,'key'):return
        self.canv.bookmarkPage(f.key)
        if f.level==0:self.canv.addOutlineEntry(f.title,f.key,level=0,closed=False)
        if f.level==1 and getattr(self,'has_part',False):self.canv.addOutlineEntry(f.title,f.key,level=1,closed=True)
        if f.level==0:self.has_part=True
def footer(c,d):
    c.setStrokeColor(colors.HexColor('#dce3dc')); c.line(15*mm,13*mm,page_w-15*mm,13*mm)
    c.setFont('Lab',7.9);c.setFillColor(soft);c.drawString(15*mm,9*mm,'O REI DO GADO');c.drawRightString(page_w-15*mm,9*mm,str(d.page))
def cover(c,d):
    c.setFillColor(colors.HexColor('#f3f2e9'));c.rect(0,0,page_w,page_h,fill=1,stroke=0)
    c.setStrokeColor(ochre);c.setLineWidth(1);c.rect(10*mm,11*mm,page_w-20*mm,page_h-22*mm,stroke=1,fill=0)
    c.line(19*mm,150*mm,44*mm,150*mm)
edition_stamp="CANDIDATA INTEGRAL EM REVISÃO<br/>7 de dezembro de 2026"
if os.environ.get("BOOK_EDITION") == "D011":
    edition_date=date.fromisoformat(os.environ["BOOK_DATE"])
    month_pt=("janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro")
    edition_stamp=f"D011 | PROVA EDITORIAL EM REVISÃO<br/>{edition_date.day} de {month_pt[edition_date.month-1]} de {edition_date.year}"

flow=[Spacer(1,34*mm),Paragraph("FICÇÃO DE FORMAÇÃO",st('k','Lab',10,16,textColor=soft,leftIndent=4*mm)),Spacer(1,8*mm),
    Paragraph("O Rei<br/>do Gado",st('title','BookB',42,44,textColor=green,leftIndent=4*mm)),Spacer(1,8*mm),
    Paragraph("Do primeiro trabalho à terra e à empresa.<br/>Uma formação em ficção.",st('subtitle','Book',12.7,19,leftIndent=4*mm)),
    Spacer(1,17*mm),Paragraph(edition_stamp,st('stamp','Lab',8.5,14,textColor=soft,leftIndent=4*mm)),PageBreak()]
h=Paragraph('Sumário',head[1]);h.key='sumario';h.title='Sumário';h.level=0;flow.append(h)
ss=R.xpath('//body/h1|//body/h2')
in_part=False
for e in ss:
    if e.tag=='h1': in_part=e.get('id','').startswith('parte-')
    if e.tag=='h1' or (e.tag=='h2' and in_part and re.match(r'^\d+[A-Z]?\. ',htext(e))):
        title=escape(htext(e));id=e.get('id','')
        if id:flow.append(Paragraph(('<font size="9">&nbsp;&nbsp;</font>' if e.tag=='h2' else '')+'<link href='+quoteattr('#'+id)+' color="#214e40">'+title+'</link>',tocstyle))
flow.append(PageBreak())
seen=False
ending=None
for e in R.xpath('//body')[0]:
    if e.tag=='p' and htext(e).startswith('Mais tarde Cida apareceu no depósito'):
        ending=[]
    if e.tag=='h1' and e.get('id'):
        if ending is not None:
            flow.append(KeepTogether(ending)); ending=None
        if seen:flow.append(PageBreak())
        seen=True
    if seen and isinstance(e.tag,str):
        (flow if ending is None else ending).extend(elems(e))
if ending is not None:flow.append(KeepTogether(ending))
Path('build-info.txt').write_text(f'{len(flow)} flowables\n')
Book('O-Rei-do-Gado-volume-unico.pdf',pagesize=A5,leftMargin=15*mm,rightMargin=15*mm,topMargin=16*mm,bottomMargin=17*mm,title='O Rei do Gado — Candidata integral',author='O Rei do Gado').build(flow,onFirstPage=cover,onLaterPages=footer)
