import argparse, datetime as dt, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
from lxml import etree,html

from pdf import build as pdf
from epub_reflow import build as reflow

VERSION='2'
HERE=Path(__file__).resolve().parent
FORMAT='markdown+pipe_tables+header_attributes-smart-raw_html-raw_tex'
COLOPHON="""# Colofão {#colofao}

*Nesta obra de ficção, pessoas, acontecimentos e valores da história são inventados. Os estudos e casos documentados aparecem separadamente na consulta.*

ZK Books
"""
BOOK='O-Rei-do-Gado'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args,**kw): return subprocess.run(args,check=True,**kw)
def walk(x):
    if isinstance(x,dict):
        yield x
        for v in x.values(): yield from walk(v)
    elif isinstance(x,list):
        for v in x: yield from walk(v)
def canon_epub(src,dst,day):
    stamp=(*map(int,day.split('-')),0,0,0)
    with ZipFile(src) as read,ZipFile(dst,'w') as out:
        ordered=['mimetype']+sorted(name for name in read.namelist() if name!='mimetype')
        for name in ordered:
            z=ZipInfo(name,stamp); z.external_attr=0o100644<<16
            if name!='mimetype': z.compress_type=ZIP_DEFLATED
            data=read.read(name)
            if name.endswith('.opf'):
                opf=etree.fromstring(data)
                for meta in opf.xpath('//*[local-name()="meta" and @property="dcterms:modified"]'):
                    meta.text=day+'T00:00:00Z'
                # Pandoc releases may default to an empty creator. Suppress it, never guess a writer.
                for meta in opf.xpath('//*[local-name()="creator"]'):
                    if (meta.text or '').strip(): raise ValueError('A autoria não foi autorizada')
                    meta.getparent().remove(meta)
                data=etree.tostring(opf,encoding='UTF-8',xml_declaration=True)
            out.writestr(z,data)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    ap.add_argument('date')
    ap.add_argument('git_sha')
    ap.add_argument('source',type=Path,nargs='+')
    a=ap.parse_args()
    if dt.date.fromisoformat(a.date).isoformat()!=a.date: raise ValueError('Data ISO obrigatória')
    if not re.fullmatch(r'[0-9a-f]{40}',a.git_sha): raise ValueError('SHA Git de 40 hexadecimais obrigatório')
    expected=['NARRATIVA.md','CONSULTA-ACESSO.md','CONSULTA-ANIMAIS.md','CONSULTA-OPERACAO.md','CONSULTA-EXERCICIOS.md','REFERENCIAS.md']
    if [p.name for p in a.source]!=expected: raise ValueError('Ordem ou lista de fontes divergente')
    evidence=a.source[0].parent/'source-lock.json'
    lock=json.loads(evidence.read_text(encoding='utf-8'))
    if lock.get('git_commit')!=a.git_sha: raise ValueError('O SHA declarado diverge do lock de fontes')
    for p in a.source:
        raw=p.read_bytes()
        blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if blob!=lock['blobs'][p.name]: raise ValueError(f'O conteúdo não corresponde ao blob congelado: {p.name}')
    out=a.output.resolve(); out.mkdir(parents=True,exist_ok=True)
    w=out/'interno'; w.mkdir(exist_ok=True)
    sources=[p.read_text(encoding='utf-8') for p in a.source]
    assert re.search(r'^# Referências\b',sources[-1],flags=re.M), 'Bibliografia sem título Referências'
    assert len(re.findall(r'^# ',sources[0],flags=re.M))==4 and len(re.findall(r'^## [0-9]+\. ',sources[0],flags=re.M))==18,'Estrutura inesperada do primeiro arquivo'
    for p,s in zip(a.source,sources):
        if not s.strip() or re.search(r'<!--|\[\^[^\]\n]+\]|github\.com/AbnerCruz/zkbooks|,?\bD01[0123]\b|\bR8\b|\bG(?:9|10|11)\b|\bprova editorial\b|\bCHANGEME\b',s,re.I):
            raise ValueError(f'Seção contém rodapé, comentário, rótulo interno ou texto vazio: {p.name}')
    joined='\n\n'.join([COLOPHON.strip()]+[s.strip() for s in sources])+'\n'
    (w/'livro.md').write_text(joined,encoding='utf-8')
    sid=sha(w/'livro.md')
    md={'title':'O Rei do Gado','lang':'pt-BR','date':a.date,'publisher':'ZK Books',
        'identifier':{'text':'urn:sha256:'+sid,'scheme':'URI'}}
    (w/'metadata.json').write_text(json.dumps(md,ensure_ascii=False),encoding='utf-8')
    env={**os.environ,'SOURCE_DATE_EPOCH':str(int(dt.datetime.fromisoformat(a.date).replace(tzinfo=dt.timezone.utc).timestamp()))}
    def pandoc(fmt,*args,**kwargs):
        return run('pandoc','-f',FORMAT,'-t',fmt,str(w/'livro.md'),*args,env=env,**kwargs)
    ast=json.loads(pandoc('json',stdout=subprocess.PIPE).stdout)
    disallowed={'Note','RawBlock','RawInline','Image','Figure','Math','Cite'}
    found={node['t'] for node in walk(ast) if node.get('t') in disallowed}
    if found: raise ValueError(f'Elementos que requerem roteiro editorial explícito: {sorted(found)}')
    pandoc('html5','-o',str(w/'livro.html'))
    span=html.fragment_fromstring((w/'livro.html').read_text(encoding='utf-8'),create_parent='article')
    headings=[{'label':' '.join(''.join(x.itertext()).split()),'anchor':x.get('id'),'level':int(x.tag[1:])}
              for x in span.xpath('.//h1|.//h2|.//h3|.//h4|.//h5|.//h6')]
    ids=[x.get('id') for x in span.xpath('.//*[@id]')]
    if any(x.get('anchor') is None for x in headings) or len(set(ids))!=len(ids):
        raise ValueError('Âncora vazia ou duplicada')
    for dest in span.xpath('.//a/@href'):
        if dest.startswith('#') and dest[1:] not in ids: raise ValueError(f'Link interno sem destino: {dest}')
        if not dest.startswith(('#','https://','http://')): raise ValueError(f'URL inválida para publicação: {dest}')
    htmlwrap=b'<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><body>'+ (w/'livro.html').read_bytes()+b'</body></html>'
    (w/'pdf.html').write_bytes(htmlwrap)
    pdf(w/'pdf.html',out/(BOOK+'.pdf'))
    run('pdftoppm','-f','1','-l','1','-r','160','-singlefile','-png',str(out/(BOOK+'.pdf')),str(w/'capa'))
    pandoc('epub3','--toc','--toc-depth=2','--split-level=1','--epub-title-page=false',
           '--css='+str(HERE/'epub.css'),'--epub-cover-image='+str(w/'capa.png'),
           '--metadata-file='+str(w/'metadata.json'),'-o',str(w/'bruto.epub'))
    reflow(w/'bruto.epub',w/'reflow.epub')
    canon_epub(w/'reflow.epub',out/(BOOK+'.epub'),a.date)
    m={'pipeline':VERSION,'sha_git':a.git_sha,'data':a.date,'sha_original_com_colofao':sid,
       'fontes':[{'nome':p.name,'sha256':sha(p)} for p in a.source],
       'titulos':headings,'artefatos':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)}
                              for p in (out/(BOOK+'.pdf'),out/(BOOK+'.epub'))}}
    (out/'manifesto.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'source':sid,'headings':len(headings),'output':m['artefatos']},ensure_ascii=False))
if __name__=='__main__': main()
