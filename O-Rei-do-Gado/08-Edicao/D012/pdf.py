import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from lxml import html
from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, KeepTogether, ListFlowable,
                              ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                              Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

FONTS = Path('/usr/share/fonts/truetype/noto')
for label, name in [('Regular','Book'),('Bold','BookB'),('Italic','BookI'),('BoldItalic','BookBI')]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS / f'NotoSerif-{label}.ttf')))
for label, name in [('NotoSerifDisplay-Bold','Display'),('NotoSans-Regular','Sans'),('NotoSans-Bold','SansB')]:
    pdfmetrics.registerFont(TTFont(name, str(FONTS / f'{label}.ttf')))
pdfmetrics.registerFont(TTFont('Symbols','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFontFamily('Book',normal='Book',bold='BookB',italic='BookI',boldItalic='BookBI')
W,H=A5
L=16*mm
R=16*mm
T=16*mm
B=17*mm
WIDTH=W-L-R
INK=colors.HexColor('#222722')
GREEN=colors.HexColor('#244338')
MUTED=colors.HexColor('#4b6156')
GOLD=colors.HexColor('#d3a257')
PALE=colors.HexColor('#f0e7ce')
def style(name,font='Book',size=10.65,line=15.25,**kw):
    return ParagraphStyle(name,fontName=font,fontSize=size,leading=line,textColor=kw.pop('textColor',INK),**kw)
BODY=style('Body',spaceAfter=6,allowWidows=0,allowOrphans=0)
REF=style('Reference',size=9.9,line=13.6,spaceAfter=4,allowWidows=0,allowOrphans=0)
COL=style('Colophon',size=9.8,line=14.6,spaceAfter=7,textColor=MUTED)
CELL=style('Cell',size=9.1,line=13.2,spaceAfter=0)
CELL_H=style('CellH','BookB',8.9,12.4)
HEAD={1:style('Part','Display',22,27.5,spaceAfter=13,textColor=GREEN,keepWithNext=1),
      2:style('Chapter','Display',15.4,20,spaceBefore=12,spaceAfter=8,textColor=GREEN,keepWithNext=1),
      3:style('Minor','BookB',11.5,15.4,spaceBefore=9,spaceAfter=5,textColor=GREEN,keepWithNext=1),
      4:style('Smallhead','BookB',10.65,15,spaceBefore=7,spaceAfter=4,keepWithNext=1)}
QUOTE=style('Quote','BookI',10.4,15.1,leftIndent=10*mm,rightIndent=5*mm,spaceAfter=7)
FIXED=style('Code','Sans',8.55,12,spaceAfter=7)
TOC_STYLES=[style('TocPart','BookB',10.15,12.6,spaceBefore=4,spaceAfter=2,textColor=GREEN),
            style('TocChapter','Book',9.5,11.8,leftIndent=12,spaceAfter=1)]
TOC_TITLE=style('TocTitle','Display',25,31,spaceAfter=10,textColor=GREEN,keepWithNext=1)

def htext(e): return ' '.join(''.join(e.itertext()).split())

SERIF_GLYPHS=set.intersection(*(set(pdfmetrics.getFont(f).face.charWidths) for f in ['Book','BookB','BookI','BookBI','Display']))
FALLBACK=set(pdfmetrics.getFont('Symbols').face.charWidths)
def glyphs(text):
    def stamp(m):
        s=m.group()
        if all(ord(c) in SERIF_GLYPHS for c in s): return escape(s)
        if any(ord(c) not in FALLBACK for c in s): raise ValueError(f'Sem glifo: {s!r}')
        return '<font name="Symbols">'+escape(s)+'</font>'
    return re.sub(r'[^\x00-\x7f]',stamp,escape(text or ''))

def segment(e):
    out=glyphs(e.text)
    for ch in e:
        if not isinstance(ch.tag,str):
            raise ValueError('Comentário não permitido no livro')
        q=segment(ch); tag=ch.tag.lower()
        if tag in ('b','strong'): q='<b>'+q+'</b>'
        elif tag in ('i','em'): q='<i>'+q+'</i>'
        elif tag=='a':
            dest=ch.get('href','')
            if not dest.startswith(('https://','http://','#')): raise ValueError(f'Link não permitido: {dest}')
            q='<link href='+quoteattr(dest)+' color="#244338"><u>'+q+'</u></link>'
        elif tag=='br': q='<br/>'
        elif tag=='sub': q='<sub>'+q+'</sub>'
        elif tag=='sup': q='<super>'+q+'</super>'
        elif tag=='code': q='<font name="Sans" size="9">'+q+'</font>'
        elif tag not in ('span','p','li','dt','dd'): raise ValueError(f'Inline não suportado: {tag}')
        out+=q+glyphs(ch.tail)
    return out.replace('\n',' ')

class Cue(Flowable):
    def __init__(self):
        super().__init__()
        self.height=16
    def draw(self):
        self.canv.saveState()
        self.canv.setStrokeColor(GOLD)
        self.canv.setLineWidth(.9)
        self.canv.line(WIDTH/2-10,8,WIDTH/2+10,8)
        self.canv.restoreState()

def elems(e, col=False, bib=False):
    prose=COL if col else REF if bib else BODY
    t=e.tag
    if not isinstance(t,str): raise ValueError('Comentário não pode entrar na edição')
    if t=='p': return [Paragraph(segment(e),prose)]
    if t in ('h1','h2','h3','h4','h5','h6'):
        n=int(t[1])
        f=Paragraph(segment(e),HEAD[min(n,4)])
        dest=e.get('id')
        if not dest: raise ValueError(f'Sem âncora: {htext(e)}')
        f.key=dest; f.title=htext(e); f.toc_level=n-1 if n<=2 and not col else None
        return ([CondPageBreak(76)] if n==2 else [])+[f]
    if t=='hr': return [Cue()]
    if t=='pre': return [Preformatted(htext(e),FIXED,maxLineLength=58)]
    if t in ('blockquote','div','section'):
        if t=='blockquote':
            if all(x.tag=='p' for x in e): return [Paragraph(segment(x),QUOTE) for x in e]
            return [Paragraph(escape(htext(e)),QUOTE)]
        return [p for x in e for p in elems(x,col,bib)]
    if t in ('ol','ul'):
        items=[]
        for x in e:
            if x.tag!='li': raise ValueError('Lista inválida')
            if all(y.tag not in ('p','ul','ol','table','blockquote','pre','dl') for y in x):
                ls=[Paragraph(segment(x),prose)]
            else:
                ls=[]
                if x.text and x.text.strip(): ls.append(Paragraph(escape(x.text),prose))
                for y in x:
                    ls+=elems(y,col,bib)
                    if y.tail and y.tail.strip(): ls.append(Paragraph(escape(y.tail),prose))
            items.append(ListItem(ls))
        return [ListFlowable(items,start=int(e.get('start','1')) if t=='ol' else None,
                    bulletType='1' if t=='ol' else 'bullet',bulletFontName='Sans',bulletFontSize=8.6,
                    leftIndent=16,spaceBefore=2,spaceAfter=5)] if items else []
    if t=='dl':
        return [Paragraph(segment(x),HEAD[4] if x.tag=='dt' else BODY) for x in e]
    if t=='table':
        table=[]
        for tr in e.xpath('./thead/tr|./tbody/tr|./tr'):
            table.append([Paragraph(segment(c),CELL_H if c.tag=='th' else CELL) for c in tr if c.tag in ('th','td')])
        if not table or not table[0]: raise ValueError('Tabela vazia')
        n=len(table[0])
        if n>5 or any(len(r)!=n for r in table): raise ValueError('Tabela complexa deve ser convertida em quadros')
        sizes=[min(52,max(12,max(len(row[i].getPlainText()) for row in table)))**.58 for i in range(n)]
        widths=[WIDTH*k/sum(sizes) for k in sizes]
        ts=TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#edf2ec')),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f7f8f5')]),
            ('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#9aafa1')),
            ('LINEBELOW',(0,1),(-1,-1),.35,colors.HexColor('#d6ddd4')),
            ('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),
            ('TOPPADDING',(0,0),(-1,-1),4.5),('BOTTOMPADDING',(0,0),(-1,-1),4.5)])
        return [Table(table,widths,repeatRows=1 if e.xpath('./thead') else 0,style=ts,splitByRow=1),Spacer(1,7)]
    raise ValueError(f'Elemento não suportado no PDF: {t}')

def cover(c, doc):
    c.saveState()
    c.setFillColor(GREEN); c.rect(0,0,W,H,fill=1,stroke=0)
    c.setStrokeColor(colors.HexColor('#998760')); c.setLineWidth(.7)
    c.rect(10*mm,10*mm,W-20*mm,H-20*mm,fill=0,stroke=1)
    c.setFillColor(GOLD); c.setFont('SansB',10.5)
    c.drawString(20*mm,H-33*mm,'ZK BOOKS')
    c.setFillColor(PALE); c.setFont('Display',42)
    c.drawString(20*mm,H-65*mm,'O Rei')
    c.drawString(20*mm,H-83*mm,'do Gado')
    c.setFont('Book',12); c.drawString(20*mm,H-96*mm,'Romance de formação')
    for i,k in enumerate(('#718770','#90a07f','#b8ae83')):
        c.setStrokeColor(colors.HexColor(k)); c.setLineWidth(1+i*.28)
        y=38*mm+i*7.8*mm
        p=c.beginPath(); p.moveTo(10.4*mm,y); p.curveTo(42*mm,y+18*mm,65*mm,y-19*mm,96*mm,y+2*mm)
        p.curveTo(113*mm,y+17*mm,123*mm,y+7*mm,W-10.4*mm,y+17*mm)
        c.drawPath(p)
    c.setStrokeColor(GOLD); c.setLineWidth(1.3)
    for i in range(4):
        x=(64+i*13)*mm; y=(45-i*.8)*mm
        c.line(x,y,x,y+10.5*mm)
    c.line(64*mm,52.5*mm,103*mm,50.1*mm)
    c.line(64*mm,48.2*mm,103*mm,45.8*mm)
    c.restoreState()

def footer(c,doc):
    c.saveState()
    c.setFillColor(MUTED); c.setFont('Sans',8)
    c.drawCentredString(W/2,9*mm,str(doc.page))
    c.restoreState()

class PrintBook(BaseDocTemplate):
    def afterFlowable(self,f):
        if not getattr(f,'key',None): return
        self.canv.bookmarkHorizontalAbsolute(f.key,self.frame._y+f.height+3,left=L)
        if getattr(f,'toc_level',None) is not None:
            level=f.toc_level
            self.canv.addOutlineEntry(f.title,f.key,level=level,closed=(level==1))
            self.notify('TOCEntry',(level,f.title,self.page,f.key))
        elif f.key=='sumario':
            self.canv.addOutlineEntry(f.title,f.key,0)

def build(html_path, out):
    R=html.fromstring(Path(html_path).read_bytes())
    content=R.xpath('//body')[0] if R.xpath('//body') else R
    frame=lambda: Frame(L,B,WIDTH,H-B-T,leftPadding=0,rightPadding=0,bottomPadding=0,topPadding=0)
    doc=PrintBook(str(out),pagesize=A5,title='O Rei do Gado',author='',subject='Romance de formação',
                  lang='pt-BR',pageCompression=1,invariant=1)
    doc.addPageTemplates([PageTemplate('cover',[frame()],onPage=cover),
                          PageTemplate('front',[frame()]),
                          PageTemplate('text',[frame()],onPage=footer)])
    flow=[NextPageTemplate('front'),Spacer(1,1),PageBreak(),Spacer(1,34*mm)]
    body=[]
    col=True
    bib=False
    for e in content:
        if e.tag=='h1' and e.get('id')!='colofao':
            col=False
            bib=htext(e)=='Referências'
            if body:
                # Keep the closing thought on one leaf before a numbered part.
                if re.match(r'^(II|III|IV)\. ',htext(e)) and len(body)>=3 and all(isinstance(f,Paragraph) and not getattr(f,'key',None) for f in body[-3:]):
                    body[-3:]=[KeepTogether(body[-3:])]
                body.append(PageBreak())
        (flow if col else body).extend(elems(e,col,bib))
    flow+=[PageBreak()]
    h=Paragraph('Sumário',TOC_TITLE); h.key='sumario'; h.title='Sumário'
    toc=TableOfContents(levelStyles=TOC_STYLES,dotsMinLevel=0)
    flow.extend([h,toc,NextPageTemplate('text'),PageBreak()])
    flow+=body
    doc.multiBuild(flow, maxPasses=8)
