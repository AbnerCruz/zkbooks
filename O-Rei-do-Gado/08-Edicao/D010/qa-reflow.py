"""Compare the packaged raw/final books and exercise hard cases."""
from copy import deepcopy
from importlib.machinery import SourceFileLoader
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
import sys
from lxml import etree as E
r=SourceFileLoader("reflow",str(Path(__file__).with_name("epub-reflow.py"))).load_module()
q=r.q
s=f'<div xmlns="{r.NS}"><table id="tab"><thead><tr><th>Identificação</th><th>Nota</th><th>Valor</th></tr></thead><tbody><tr id="linha"><td id="alvo"><strong>Estrela</strong> e <em>Tuca</em></td><td><a title="leia" href="ch008.xhtml#alvo">Outra seção</a><sup><a href="#nota">1</a></sup><a href="https://example.org">fonte</a></td><td>0</td></tr><tr><td></td><td>—</td><td></td></tr></tbody></table><p id="nota">Nota <a href="#linha">voltar</a></p></div>'
synthetic=E.fromstring(s.encode())
assert r.reflow(synthetic.find(q('table')))==(2,6)
assert sorted(synthetic.xpath('//@id'))==["alvo","linha","nota","tab"]
assert synthetic.xpath('//@href')==["ch008.xhtml#alvo","#nota","https://example.org","#linha"]
assert synthetic.xpath('//@title')==["leia"]
assert synthetic.find('.//'+q('strong')).text=='Estrela' and synthetic.find('.//'+q('em')).text=='Tuca'
assert [r.plain(x) for x in synthetic.findall('.//'+q('dd'))]==["Estrela e Tuca","Outra seção1fonte","0","","—",""]
for complex_case in [s.replace('<th>Valor','<th colspan="2">Valor'),
                     s.replace('<th>Valor','<th id="v">Valor'),
                     s.replace('<th>Valor','<th>Nota')]:
    tree=E.fromstring(complex_case.encode())
    before=E.tostring(tree)
    try:
        r.reflow(tree.find(q('table')))
        raise AssertionError("estrutura complexa aceita")
    except ValueError:
        assert E.tostring(tree)==before
print("Sintético: links, âncoras, ênfase, nota/retorno, vazio/zero/traço, rejeição de mescla/cabeçalho id/rótulo duplicado.")

def sem(n):
    return n.tag, (n.text or "").strip(), (n.tail or "").strip(), dict(n.attrib), tuple(map(sem,n))
def child_sig(e):
    return (e.text or "").strip(),tuple(map(sem,e))

with ZipFile(sys.argv[1]) as raw,ZipFile(sys.argv[2]) as new:
    assert raw.namelist()==new.namelist()
    assert new.infolist()[0].filename=='mimetype' and new.infolist()[0].compress_type==ZIP_STORED
    assert new.testzip() is None
    count=[0,0,0,0]
    for f in raw.namelist():
        a,b=raw.read(f),new.read(f)
        if not f.endswith('.xhtml'):
            assert a==b
            continue
        src,dst=E.fromstring(a),E.fromstring(b)
        assert sorted(src.xpath('//@id'))==sorted(dst.xpath('//@id'))
        assert len(set(dst.xpath('//@id')))==len(dst.xpath('//@id'))
        assert src.xpath('//@href|//@src')==dst.xpath('//@href|//@src')
        orig=src.findall('.//'+q('table'))
        unchanged=[t for t in orig if len(t.find(f'./{q("thead")}/{q("tr")}'))<3]
        kept=dst.findall('.//'+q('table'))
        assert list(map(sem,unchanged))==list(map(sem,kept))
        count[3]+=len(kept)
        expanded=dst.xpath('//*[@class="quadro-leitura"]')
        wide=[t for t in orig if t not in unchanged]
        assert len(wide)==len(expanded)
        for table,card in zip(wide,expanded):
            rows=table.findall(f'./{q("tbody")}/{q("tr")}')
            head=[r.plain(c) for c in table.find(f'./{q("thead")}/{q("tr")}')]
            groups=card.findall(q('dl'))
            assert len(rows)==len(groups)
            count[0]+=1; count[1]+=len(rows)
            for row,group in zip(rows,groups):
                assert [r.plain(x) for x in group.findall(q('dt'))]==head
                assert list(map(child_sig,row))==list(map(child_sig,group.findall(q('dd'))))
                count[2]+=len(head)
    print("Comparação pacote: quadros=%d linhas=%d células=%d tabelas mantidas=%d" % tuple(count))
