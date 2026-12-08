import re,posixpath
from zipfile import ZipFile
from lxml import etree
from urllib.parse import urlsplit,unquote
import fitz
p=fitz.open('O-Rei-do-Gado-volume-unico.pdf')
marks=['Lia separou as contas do mês','A menor sombra','A quinta-feira de Adélia','O chão e o prazo','O caminhão das oito','Casos documentados','Caderno de decisões','Glossário','Referências e notas','Duas propostas em datas diferentes']
hits={m:[i+1 for i,x in enumerate(p) if m.lower() in ' '.join(x.get_text().lower().split())] for m in marks}
incoming=[a for x in p for a in x.get_links()]
links=[a for a in incoming if p.xref_get_key(a['xref'],'Dest')[0]=='array']
refs={p.page_xref(n) for n in range(len(p))}
assert links and all(int(re.search(r'\[(\d+) 0 R',p.xref_get_key(a['xref'],'Dest')[1])[1]) in refs for a in links)
assert all(hits.values()), hits
print('PDF',len(p),len(p.get_toc()),len(incoming),len(links),hits)
with ZipFile('O-Rei-do-Gado-volume-unico.epub') as z:
    docs={f:etree.fromstring(z.read(f)) for f in z.namelist() if f.endswith(('.opf','.xml','.xhtml','.ncx'))}
    count=0; errors=[]
    for f,root in docs.items():
        for node in root.xpath('//*[@href or @src]'):
            uri=node.get('href') or node.get('src')
            if not uri:continue
            a=urlsplit(uri)
            if a.scheme or a.netloc:continue
            pp=posixpath.normpath(posixpath.join(posixpath.dirname(f),unquote(a.path))) if a.path else f
            count+=1
            if pp not in z.namelist() or a.fragment and (pp not in docs or not docs[pp].xpath('//*[@id=$v]',v=unquote(a.fragment))):
                errors.append((f,uri))
    assert not errors,errors
    print('EPUB',len(docs),'XML',count,'destinations','errors=',len(errors))
for i in {0,1,2,*[s[-1]-1 for s in hits.values()]}:
    p[i].get_pixmap(matrix=fitz.Matrix(1.3,1.3),alpha=False).save(f'qa-p{i+1}.png')
import json
from collections import Counter
expected=json.load(open('manifesto-sumario.json'))
outline=[(level,title) for level,title,_ in p.get_toc() if title!='Sumário']
assert outline==[(lv,title) for lv,_,title in expected], (outline,expected)
all_text=' '.join(' '.join(x.get_text().split()) for x in p)
assert 'A história tem dez capítulos' not in all_text
assert all(not any(w in title.lower() for w in ("gabarito","exemplo resolvido")) for _,title in outline)
assert all(len(x.rect)==4 and abs(x.rect.width-419.53)<.15 and abs(x.rect.height-595.28)<.15 for x in p)
assert all(a[3]>0 for a in [(i, len(x.get_text()), x.rect.width, x.rect.height) for i,x in enumerate(p)])
with ZipFile('O-Rei-do-Gado-volume-unico.epub') as z:
    nav=etree.fromstring(z.read(next(n for n in z.namelist() if n.endswith('nav.xhtml'))))
    toc=nav.xpath('//*[local-name()="nav"]')[0]
    entries=[' '.join(''.join(a.itertext()).split()) for a in toc.xpath('.//*[local-name()="a"]')]
    assert entries==[t for _,_,t in expected], (entries,expected)
    assert len({h for _,h,_ in expected})==len(expected)
    order=[t for _,_,t in expected]
    assert order.index("28. O caminhão das oito")<order.index("Consulta")<order.index("Glossário técnico de campo") if "Glossário técnico de campo" in order else order.index("28. O caminhão das oito")<order.index("Consulta")
print("Paridade PDF/EPUB", len(expected), "títulos, volume único, formatos e ordenação verificados")
