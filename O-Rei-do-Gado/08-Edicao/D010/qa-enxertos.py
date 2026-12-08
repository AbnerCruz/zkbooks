"""Check six new headings in the exact PDF/EPUB and capture real reader pages."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from zipfile import ZipFile
import json,re,sys
import fitz
from lxml import etree as E
from playwright.sync_api import sync_playwright
pdf,book,foliate,chromium,out=map(lambda a:Path(a).resolve(),sys.argv[1:6])
out.mkdir(parents=True,exist_ok=True)
needles=[
    "A mesma faixa, o mesmo turno?",
    "Antes de comparar os registros:",
    "Mesmo lugar, históricos diferentes",
    "Mesmo gasto, uma cria a menos",
    "O prazo acaba antes do retorno",
    "Decidir não é só poder entrar",
]
pdfdoc=fitz.open(pdf)
html_doc='EPUB/text/ch008.xhtml'
with ZipFile(book) as z: root=E.fromstring(z.read(html_doc))
pairs=[]
for i,m in enumerate(needles,1):
    pages=[p.number for p in pdfdoc if m in ' '.join(p.get_text().split())]
    assert len(pages)==1,(m,pages)
    hits=[h for h in root.xpath('//*[local-name()="h3" or local-name()="h4" or local-name()="h5"]') if m in ''.join(h.itertext())]
    assert len(hits)==1,(m,len(hits))
    anchor=hits[0].getparent().get('id')
    assert anchor,(m,E.tostring(hits[0]))
    p=pdfdoc[pages[0]]
    p.get_pixmap(matrix=fitz.Matrix(1.18,1.18),alpha=False).save(out/f'novo-pdf-{i}.png')
    pairs.append((i,m,p.number+1,anchor))
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(foliate)))
Thread(target=server.serve_forever,daemon=True).start()
evidence=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=str(chromium),args=["--no-sandbox","--disable-gpu"])
    c=b.new_context(viewport={"width":390,"height":770})
    c.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"),lambda r:r.abort())
    page=c.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}/reader.html")
    page.locator("#file-button").wait_for()
    page.locator("#file-input").set_input_files(book)
    page.locator("#side-bar-button").wait_for()
    page.locator("#side-bar-button").click()
    page.locator("#toc-view [role=treeitem]").filter(has_text=re.compile("^Consulta$")).click()
    page.wait_for_function("() => document.querySelector('foliate-view').renderer.getContents()[0]?.doc.getElementById('apendice-guia-de-consulta')")
    for i,m,num,anchor in pairs:
        page.evaluate("""(id) => {
            const v=document.querySelector('foliate-view'); const s=v.book.sections.find(t=>t.id.endsWith('/ch008.xhtml'));
            return v.goTo(s.resolveHref('#'+id));
        }""",anchor)
        page.wait_for_timeout(350)
        def visible():
            return page.evaluate("""(id) => {
                const v=document.querySelector('foliate-view');
                const doc=v.renderer.getContents()[0]?.doc;
                const el=doc?.getElementById(id)?.querySelector('h3,h4,h5');
                if(!el) return false;
                const fr=doc.defaultView.frameElement.getBoundingClientRect();
                return [...el.getClientRects()].some(r=>r.x+fr.x>=-2 && r.right+fr.x<=innerWidth+2
                       && r.y+fr.y>=40 && r.bottom+fr.y<=innerHeight-30);
            }""",anchor)
        if not visible():
            page.locator("#right-button").click();page.wait_for_timeout(350)
        assert visible(),(i,m,anchor)
        page.screenshot(path=out/f'novo-epub-{i}.png',animations="disabled")
        evidence.append({"heading":m,"pdf_page":num,"epub_anchor":anchor,"visible_390":True})
    b.close()
print(json.dumps(evidence,ensure_ascii=False,indent=2))
