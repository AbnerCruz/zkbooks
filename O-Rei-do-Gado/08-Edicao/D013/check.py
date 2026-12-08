"""Static, content-parity, and geometry checks. Browsers run in reader_qa.py."""
import argparse, hashlib, itertools, json, posixpath, re, unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile, ZIP_STORED

import fitz
from lxml import etree,html
from pypdf import PdfReader

BOOK='O-Rei-do-Gado'
MARK=re.compile(r'\[\^[^]]+\]|github\.com/AbnerCruz/zkbooks|\bD01[0123]\b|\bG(?:9|10|11)\b|candidata integral|prova editorial|\(unspecified\)',re.I)
def check(x,msg): 
    if not x: raise AssertionError(msg)
def normal(s): return ' '.join(unicodedata.normalize('NFC',s).replace('\u00ad','').replace('\u200b','').split())
def label(x): return normal(''.join(x.itertext()))
def tag(x): return etree.QName(x).localname
def semantic(node):
    """Flatten visible text. Reflowed tables count headers just once and keep all cell values."""
    def walk(x):
        if not isinstance(x.tag,str): return
        if {'quadro-leitura'} & set(x.get('class','').split()):
            rows=[v for v in x if tag(v)=='dl']
            if rows:
                yield ' '.join(label(v) for v in rows[0] if tag(v)=='dt')
                for row in rows: yield ' '.join(label(v) for v in row if tag(v)=='dd')
            return
        # Do not introduce whitespace between mixed inline content.
        if tag(x) in ('p','h1','h2','h3','h4','h5','h6','th','td','dt','dd','pre'):
            yield label(x)
            return
        elif tag(x)=='li' and all(tag(c) not in ('p','ul','ol','table','dl','div','blockquote') for c in x):
            yield label(x)
            return
        else:
            if x.text and x.text.strip(): yield x.text
            for c in x:
                yield from walk(c)
                if c.tail and c.tail.strip(): yield c.tail
    return normal(' '.join(walk(node)))
def compare(expected,actual,name):
    if expected==actual: return
    k=next((k for k,(a,b) in enumerate(zip(expected,actual)) if a!=b),min(len(expected),len(actual)))
    raise AssertionError(f'{name} divergence @{k}: fonte {expected[max(0,k-38):k+70]!r}; export {actual[max(0,k-38):k+70]!r}')
def locate(name,target):
    u=urlsplit(target)
    if u.scheme or u.netloc: return None
    fr=unquote(u.fragment)
    base=posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(u.path))) if u.path else name
    return base,fr

def inspect_epub(epub,root,headings):
    with ZipFile(epub) as z:
        info=z.infolist()
        check(info and info[0].filename=='mimetype' and info[0].compress_type==ZIP_STORED,'mimetype inválido')
        check(z.read('mimetype')==b'application/epub+zip','mimetype inesperado')
        check(z.testzip() is None,'ZIP corrompido')
        names=set(z.namelist()); check(len(names)==len(z.namelist()),'ZIP com entradas duplicadas')
        xml={n:etree.fromstring(z.read(n)) for n in names if n.endswith(('.xhtml','.xml','.opf','.ncx'))}
        check(len([n for n in xml if n.endswith('.opf')])==1,'múltiplos pacotes')
        pn=next(n for n in xml if n.endswith('.opf')); package=xml[pn]
        ids={n:set(r.xpath('//@id')) for n,r in xml.items()}
        for n,r in xml.items(): check(len(ids[n])==len(r.xpath('//@id')),f'IDs duplicados em {n}')
        count=0
        for n,r in xml.items():
            for edge in r.xpath('//@href | //@src | //@*[local-name()="href"]'):
                found=locate(n,edge)
                if not found:continue
                file,anchor=found
                check(file in names and (not anchor or anchor in ids.get(file,set())),f'link EPUB inválido {n} -> {edge}')
                count+=1
        manifest={x.get('id'):locate(pn,x.get('href'))[0] for x in package.xpath('//*[local-name()="manifest"]/*')}
        spine=[manifest[x.get('idref')] for x in package.xpath('//*[local-name()="spine"]/*')]
        check(len(spine)==len(set(spine)),'espinha duplicada')
        content=[xml[x] for x in spine if not x.endswith(('/cover.xhtml','/nav.xhtml'))]
        body=[v for r in content for v in r.xpath('//*[local-name()="body"]')]
        body_txt=normal(' '.join(semantic(x) for x in body))
        check(not MARK.search(body_txt),'marcas internas no miolo EPUB')
        compare(semantic(root),body_txt,'HTML/EPUB, conteúdo integral')
        check(len([x for x in package.xpath('//*[local-name()="creator"]') if label(x)])==0,'autor não autorizado')
        check(package.xpath('//*[local-name()="title"]/text()')==['O Rei do Gado'],'título EPUB inesperado')
        check(package.xpath('//*[local-name()="language"]/text()')==['pt-BR'],'idioma EPUB inesperado')
        navname=next(n for n in xml if n.endswith('/nav.xhtml')); nav=xml[navname]
        links=nav.xpath('//*[local-name()="nav"][@*[local-name()="type"]="toc"]//*[local-name()="a"]')
        compare(normal(' | '.join(x['label'] for x in headings if x['level']<=2)),normal(' | '.join(label(x) for x in links)),'sumário do EPUB')
        nav_way={}
        for x in links:
            dest=locate(navname,x.get('href')); check(dest[0] in spine,'sumário fora da espinha')
            nav_way[label(x)]=dest
        return {'xml':len(xml),'spine':len(spine),'links_internos':count,'destinos':nav_way,'quadros_reflow':sum(len(x.xpath('//*[@class="quadro-leitura"]')) for x in body),'paridade_visivel_integral':True}

def inspect_pdf(pdf,root,headings,visual):
    d=fitz.open(pdf); p=PdfReader(pdf)
    check(d.metadata['title']=='O Rei do Gado' and not d.metadata['author'],'metadados PDF inesperados')
    toc=d.get_toc()
    exp=['Sumário']+[x['label'] for x in headings if x['level']<=2 and x['anchor']!='colofao']
    check([x[1] for x in toc]==exp,'sumário de marcadores PDF diverge do original')
    covered=Counter(); diag=[]
    page_refs={page.indirect_reference.idnum:i+1 for i,page in enumerate(p.pages)}
    good_hrefs=Counter(); uri_count=0; uri_dest=set(); consultation=[]; clipped=[]; blanks=[]; sparse=[]
    expected_parts=[x for x in headings if x['level']==1 and re.match(r'^(I|II|III|IV)\. ',x['label'])]
    first=next(pg for _,label_,pg in toc if label_==expected_parts[0]['label'])
    last=next((pg for _,label_,pg in toc if label_==next(x['label'] for x in headings if x['level']==1 and x['anchor'] not in {'colofao',*[y['anchor'] for y in expected_parts]}) ),len(d)+1)
    narrative=[]
    for idx, page in enumerate(d,1):
        check(abs(page.rect.width-419.528)<.02 and abs(page.rect.height-595.276)<.02,f'Página {idx} não é A5')
        txt=page.get_text('text',clip=fitz.Rect(0,0,page.rect.width,page.rect.height-38))
        if not txt.strip(): blanks.append(idx)
        if idx>=first and len(txt.split())<45: sparse.append((idx,len(txt.split())))
        if first<=idx<last:narrative.append(txt)
        if idx>=last: consultation.append(txt)
        if MARK.search(txt) or '\ufffd' in txt or '\x00' in txt: diag.append(idx)
        for b in page.get_text('dict')['blocks']:
            for line in b.get('lines',[]):
                for span in line['spans']:
                    a,y,b_,h=span['bbox']
                    if min(a,y,page.rect.width-b_,page.rect.height-h)<10: clipped.append((idx,span['text']))
        for a in p.pages[idx-1].get('/Annots',[]):
            x=a.get_object()
            if '/Dest' in x:
                dest=x['/Dest']
                check(dest[0].idnum in page_refs,f'link PDF sem página: {idx}')
                good_hrefs[(idx,page_refs[dest[0].idnum])]+=1
            if '/A' in x and '/URI' in x['/A']:
                uri_count+=1
                uri_dest.add(unquote(str(x['/A']['/URI'])))
    check(not blanks,f'páginas vazias: {blanks}')
    check(not clipped and not diag,f'PDF com recorte ou marcas internas: {clipped[:5]} {diag}')
    sumario=next(pg for _,k,pg in toc if k=='Sumário')
    for _,title,target in toc[1:]:
        display=normal(' '.join(d[p-1].get_text() for p in range(sumario,first)))
        check(title in display,f'item do sumário visível faltando: {title}')
        check(any(good_hrefs[(pn,target)]>0 for pn in range(sumario,first)),f'link sem destino no sumário PDF: {title} -> {target}')
        covered[target]+=1
    for target,n in covered.items():
        check(sum(good_hrefs[(pn,target)] for pn in range(sumario,first))>=n,
              f'menos links anotados que itens para {target}')
    body_list=list(root)
    vi=next(i for i,x in enumerate(body_list) if x.get('id')==expected_parts[0]['anchor'])
    vf=next((i for i in range(vi+1,len(body_list)) if body_list[i].tag=='h1' and body_list[i].get('id') not in [o['anchor'] for o in expected_parts]),len(body_list))
    box=html.Element('article')
    for x in body_list[vi:vf]: box.append(etree.fromstring(etree.tostring(x)))
    compare(semantic(box),normal(' '.join(narrative)),'HTML/PDF, narrativa integral')
    resources={unquote(h) for h in root.xpath('.//a/@href') if h.startswith(('http://','https://'))}
    check(uri_dest==resources,f'URLs da fonte e do PDF divergem: faltam {resources-uri_dest}; sobram {uri_dest-resources}')
    extracted=normal(' '.join(consultation))
    compared=0; missing=[]
    for b in body_list[vf:]:
        for v in [b,*b.iterdescendants()]:
            if v.tag in ['p','dt','dd','th','td','h1','h2','h3','h4','h5','h6'] or v.tag=='li' and not v.xpath('./p|./ul|./ol'):
                a=label(v)
                compared+=1
                if a and a not in extracted: missing.append((v.tag,a[:150]))
    check(not missing,f'Blocos da consulta/bibliografia faltantes no PDF: {missing[:6]}')
    visual.mkdir(parents=True,exist_ok=True)
    reps={1,2,first,last-1,last,len(d),*range(sumario,first)}
    reps|={i for i,x in enumerate(d,1) if "420 − 260" in normal(x.get_text())}
    reps|={pg for lev,title,pg in toc if lev==1}
    reps|={pg for lev,title,pg in toc if lev==2 and (title.startswith(('4. ','9. ','16. ','18. ')) or pg>=last)}
    for n in sorted(reps):
        if 1<=n<=len(d):
            d[n-1].get_pixmap(matrix=fitz.Matrix(1.36,1.36),alpha=False).save(visual/f'pdf-{n:03}.png')
    return {'paginas':len(d),'tamanho':'A5','marcadores':len(toc),'sumario_paginas':list(range(sumario,first)),
            'links_internos':sum(good_hrefs.values()),'urls':uri_count,'paginas_menos_45_palavras':sparse,
            'renderizadas':sorted(reps),'paridade_narrativa_integral':True,'blocos_consulta_conferidos':compared,'urls_distintas_conferidas':len(uri_dest)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);a=ap.parse_args();p=a.out
    m=json.loads((p/'manifesto.json').read_text())
    def verify(n):
        f=p/n; check(hashlib.sha256(f.read_bytes()).hexdigest()==m['artefatos'][n]['sha256'],f'hash incorreto {n}')
        return f
    pdf=verify(BOOK+'.pdf');epub=verify(BOOK+'.epub')
    root=html.fragment_fromstring((p/'interno/livro.html').read_text(encoding='utf-8'),create_parent='article')
    x={'sha_git':m['sha_git'],'sha_original':m['sha_original_com_colofao'],'artefatos':m['artefatos'],
       'epub':inspect_epub(epub,root,m['titulos']),'pdf':inspect_pdf(pdf,root,m['titulos'],p/'visual')}
    (p/'verificacao.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({**x,'epub':{k:v for k,v in x['epub'].items() if k!='destinos'}},ensure_ascii=False))
if __name__=='__main__':main()
