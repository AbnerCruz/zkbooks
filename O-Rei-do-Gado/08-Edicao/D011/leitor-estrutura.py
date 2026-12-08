import hashlib, json, re, sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from zipfile import ZipFile
from lxml import etree
from playwright.sync_api import sync_playwright

book, reader, chrome, out = (Path(x).resolve() for x in sys.argv[1:5])
expected=sys.argv[5]
assert hashlib.sha256(book.read_bytes()).hexdigest()==expected
out.mkdir(parents=True, exist_ok=True)
targets={
 'primeiro':'parte-i--1-o-papel-em-branco',
 'conta-pasto':'parte-ii--4a-o-pasto-que-dá-para-contar',
 'conta-prazo':'parte-iv--9a-do-outro-lado-do-caderno',
 'fecho':'parte-vi-terra-e-empresa--28-o-caminhão-das-oito',
 'consulta':'apendice-guia-de-consulta',
 'silvano':'ensaio-narrativo-a-primeira-responsabilidade',
 'caderno':'caderno-de-decisoes',
}
with ZipFile(book) as z:
    doc={Path(f).name:etree.fromstring(z.read(f)) for f in z.namelist() if f.endswith('.xhtml') and not f.endswith('nav.xhtml')}
    files={}
    for key, anchor in targets.items():
        matches=[name for name,root in doc.items() if root.xpath('//*[@id=$p]',p=anchor)]
        assert len(matches)==1, (key,matches)
        files[key]=matches[0]
class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Silent,directory=str(reader)))
Thread(target=server.serve_forever,daemon=True).start()
bridge="""([name,id])=>{
    const v=document.querySelector('foliate-view');
    const section=v.book.sections.find(s=>s.id.split('/').at(-1)===name);
    if(!section) throw Error('Missing '+name);
    return v.goTo(section.resolveHref('#'+id));
}"""
visible="""id=>{
    const v=document.querySelector('foliate-view');
    for(const {doc} of v.renderer.getContents()){
        const el=doc.getElementById(id); if(!el) continue;
        const fr=doc.defaultView.frameElement.getBoundingClientRect(),r=el.getBoundingClientRect();
        if(r.width>0&&r.height>0&&r.left+fr.left<innerWidth&&r.right+fr.left>0&&r.top+fr.top<innerHeight&&r.bottom+fr.top>0) return el.textContent.trim();
    }
    return false;
}"""
click_link="""id=>{
    const v=document.querySelector('foliate-view');
    for(const {doc} of v.renderer.getContents()){
        const link=[...doc.querySelectorAll('a[href]')].find(a=>a.getAttribute('href').endsWith('#'+id));
        if(link){link.click();return link.textContent.trim()}
    }
    throw Error('Missing linked target '+id)
}"""
labels={
 'primeiro':('Parte I — Antes da porteira','1. O papel em branco'),
 'conta-pasto':('Parte II — O que sustenta a promessa','4A. O pasto que dá para contar'),
 'conta-prazo':('Parte IV — O que fica','9A. Do outro lado do caderno'),
 'fecho':('Parte VI — O lugar e quem fica','28. O caminhão das oito'),
 'consulta':(None,'Consulta'),
}
def pick(pg,k):
    root,label=labels[k]
    pg.locator('#side-bar-button').click()
    nav=pg.locator('#toc-view [role=treeitem]')
    node=nav.filter(has_text=re.compile('^'+re.escape(label)+'$'))
    if not node.is_visible() and root:
        nav.filter(has_text=re.compile('^'+re.escape(root)+'$')).locator('svg').click()
    node.click()

data={}
errors=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=str(chrome),args=["--no-sandbox","--disable-gpu"])
    for w,h in ((320,680),(390,770),(770,390),(1100,820)):
        ctx=b.new_context(viewport={"width":w,"height":h})
        ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"),lambda route:route.abort())
        pg=ctx.new_page()
        pg.on("pageerror",lambda e:errors.append(str(e)))
        pg.goto(f"http://127.0.0.1:{server.server_port}/reader.html")
        pg.locator("#file-button").wait_for()
        pg.locator("#file-input").set_input_files(book)
        pg.locator("#side-bar-button").wait_for()
        assert pg.locator("#toc-view [role=treeitem]").count()==46
        if w==320:
            pg.evaluate("document.querySelector('foliate-view').renderer.setStyles('html {font-size: 125% !important}')")
        row={}
        for k in ("primeiro","conta-pasto","conta-prazo","fecho","consulta"):
            pick(pg,k)
            try:
                row[k]=pg.wait_for_function(visible,arg=targets[k],timeout=9000).json_value()
            except Exception:
                pg.screenshot(path=out/f'falha-{w}-{k}.png')
                print(w,k, pg.title(), file=sys.stderr)
                raise
            if w in (320,390):
                pg.screenshot(path=out/f"d011-{w}-{k}.png",animations="disabled")
        row["link_silvano"]=pg.evaluate(click_link,targets["silvano"])
        row["silvano"]=pg.wait_for_function(visible,arg=targets["silvano"],timeout=12000).json_value()
        if w in (320,390): pg.screenshot(path=out/f"d011-{w}-silvano.png",animations="disabled")
        pick(pg,"consulta")
        pg.wait_for_function(visible,arg=targets["consulta"],timeout=12000)
        row["link_caderno"]=pg.evaluate(click_link,targets["caderno"])
        row["caderno"]=pg.wait_for_function(visible,arg=targets["caderno"],timeout=12000).json_value()
        data[str(w)]={"h":h,"fonte_ampliada":w==320,**row}
        ctx.close()
    b.close()
assert not errors,errors
print(json.dumps({"sha256":expected,"targets":files,"provas":data,"page_errors":errors},ensure_ascii=False,indent=2))
