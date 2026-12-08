from pathlib import Path
import re,os,posixpath,json,unicodedata
root=Path("src")
sha=os.environ["BOOK_SHA"]
edition=os.environ.get("BOOK_EDITION", "R8")
assert edition in {"R8", "D011"}, edition
base="https://github.com/AbnerCruz/zkbooks/blob/"+sha+"/"
guide="APENDICE-GUIA-DE-CONSULTA.md"
cases="APENDICE-CASOS-DOCUMENTADOS.md"
exercise="CADERNO-DE-DECISOES.md"
answers="CADERNO-RESPOSTAS.md"
extras="APENDICE-CENAS-DE-CALCULO.md"
short="ENSAIO-NARRATIVO-A-PRIMEIRA-RESPONSABILIDADE.md"
gloss="APENDICE-VOCABULARIO-DE-CAMPO.md"
references="REFERENCIAS-DA-EDICAO.md"
baseparts=["00-COMO-LER.md"]+[f"PARTE-{x}.md" for x in ('I','II','III','IV')]+["PARTE-V-PRIMEIRA-OPORTUNIDADE.md","PARTE-VI-TERRA-E-EMPRESA.md"]
ent=list(dict.fromkeys(re.findall(r'\]\(((?:FICHA|LABORATORIO)-[A-Z0-9-]+\.md)\)',(root/guide).read_text())))
assert len(ent)==33,ent
main=set(baseparts+[guide,cases,exercise,answers,gloss,references])
sections=baseparts+[guide,extras]+ent+([short] if edition=='D011' else [])+[cases,exercise]+([] if edition=='D011' else [short])+[answers,gloss,references]
prefix="O-Rei-do-Gado/07-Manuscrito/"
anchor={n:Path(n).stem.lower() for n in sections}
def slug(s):
    s=re.sub(r'\s+\{#[^}]+\}\s*$','',s)
    s=re.sub(r'[^\w\- ]','',s.lower().strip())
    return re.sub(r' +','-',s)
frag={}; manuscript=[]; toc=[]
for n in sections:
    t=re.sub(r'<!--.*?-->','',(root/n).read_text(),flags=re.S).strip()
    assert '<!--' not in t and '-->' not in t, n
    h0=0; heads={}; ml=[]
    for line in t.splitlines():
        m=re.match(r'^(#{1,6})\s+(.*)$',line)
        if not m: ml.append(line); continue
        level=len(m[1]); title=m[2].strip()
        if not h0:
            h0=1; assigned=anchor[n]
            if n=="00-COMO-LER.md": title="Como ler"
            raw=slug(m[2])
            level=1 if n in main else 3
        else:
            raw=slug(title); assigned=anchor[n]+'--'+raw
            if n not in baseparts or level>2: level=min(6,level+1) if n in main else min(6,level+2)
        k=assigned; j=1
        while k in heads: k=assigned+'-'+str(j); j+=1
        heads[k]=1; frag.setdefault((n,raw),k)
        if level in (1,2):toc.append((level,k,title))
        ml.append('#'*level+' '+title+' {#'+k+'}')
    txt='\n'.join(ml)
    if n=="00-COMO-LER.md":txt=re.sub(r'^###+ Ficção de formação e caderno de decisões \{#[^}]+\}\n','',txt,flags=re.M)
    manuscript.append((n,txt))
def links(m):
    target=m[1]
    if re.match(r'^[a-z]+:|^#',target): return m[0]
    stem,mark,fragment=target.partition('#'); local=posixpath.normpath(posixpath.join(prefix,stem))
    fn=Path(local).name
    if local.startswith(prefix) and fn in anchor:
        if not mark:return '](#'+anchor[fn]+')'
        k=frag.get((fn,fragment))
        if k:return '](#'+k+')'
    return ']('+base+local+(mark+fragment if mark else '')+')'
book='\n\n'.join(re.sub(r'\]\(([^\s)]+)\)',links,t) for n,t in manuscript)+'\n'
assert 'A quinta-feira de Adélia' in book
assert sum(t[0]==1 and t[1].startswith('parte-') for t in toc)==6
(Path('miolo.md')).write_text(book)
(Path('manifesto-sumario.json')).write_text(json.dumps(toc,ensure_ascii=False,indent=2))
print(len(sections),len(book.split()),len(toc))
