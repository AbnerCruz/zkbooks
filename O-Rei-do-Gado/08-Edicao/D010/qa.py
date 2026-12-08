import argparse,json,re,posixpath
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from urllib.parse import urlsplit,unquote
import fitz
parser=argparse.ArgumentParser()
parser.add_argument("--edition", choices=("R8","D011"), default="R8")
parser.add_argument("--expected-toc", type=Path)
args=parser.parse_args()
generated_toc=Path("manifesto-sumario.json")
if args.edition=="D011":
    if not args.expected_toc or not args.expected_toc.is_file() or args.expected_toc.samefile(generated_toc):
        parser.error("D011 exige um manifesto esperado externo e independente da saída")
    assert json.loads(args.expected_toc.read_text())==json.loads(generated_toc.read_text()), "sumário diverge da expectativa congelada"
p=fitz.open('O-Rei-do-Gado-volume-unico.pdf')
marks=['Lia separou as contas do mês','A menor sombra','A quinta-feira de Adélia','O chão e o prazo','O caminhão das oito','Casos documentados','Caderno de decisões','Glossário','Referências e notas','Duas propostas em datas diferentes']
if args.edition=='D011':
    marks[0]='entre a porta e um banco de madeira'
    marks += ['Silvano sabia de cor a ordem','Mais tarde Cida apareceu no depósito']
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
expected=json.loads((args.expected_toc or generated_toc).read_text())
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
if args.edition=="D011":
    private_markers=("d010 | pontes editoriais únicas","d010 | rastreio de integração; não imprimir","interface d010 para unificação, não imprimir","rastreio editorial d008 c19")
    def normalized(s):
        return " ".join(s.casefold().split())
    for s in (Path("miolo.md").read_text(),all_text):
        assert all(x not in normalized(s) for x in private_markers), "rastreio no miolo ou PDF"
    assert "<!--" not in Path("miolo.md").read_text()
    expected_pages={title:page for _,title,page in p.get_toc()}
    sil=hits["Silvano sabia de cor a ordem"]
    case_title=next(t for _,_,t in expected if t.startswith("Casos documentados"))
    assert len(sil)==1 and expected_pages["Consulta"]<=sil[0]<=expected_pages[case_title]
    body=normalized(all_text)
    order_markers=["silvano sabia de cor a ordem","estes são recortes de fontes, não biografias completas","escreva uma decisão, a razão"]
    assert all(body.count(x)==1 for x in order_markers), "marcador ausente ou repetido"
    assert [body.index(x) for x in order_markers]==sorted(body.index(x) for x in order_markers), "ensaio não vem entre Consulta e Casos"
    assert all(any(w[3]<page.rect.height-40 for w in page.get_text("words")) for page in p), "página sem texto útil acima do rodapé"
    assert "d011 | prova editorial em revisão" in normalized(p[0].get_text()), "identificação editorial da capa"
    with ZipFile('O-Rei-do-Gado-volume-unico.epub') as z:
        docs=[etree.fromstring(z.read(n)) for n in z.namelist() if n.endswith(('.xhtml','.opf','.ncx'))]
        assert any(d.xpath('//*[@id="ensaio-narrativo-a-primeira-responsabilidade"]') and d.xpath('//*[@id="apendice-guia-de-consulta"]') for d in docs), "ensaio fora da Consulta"
        for d in docs:
            payload=" ".join(d.itertext())+" "+" ".join(c.text or "" for c in d.xpath('//comment()'))
            assert all(x not in normalized(payload) for x in private_markers), "rastreio no EPUB"
print("Paridade PDF/EPUB", len(expected), "títulos, volume único, formatos e ordenação verificados")
