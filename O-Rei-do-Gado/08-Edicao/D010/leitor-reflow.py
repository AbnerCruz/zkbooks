from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib, json, re, sys
from playwright.sync_api import sync_playwright
if len(sys.argv) < 5:
    raise SystemExit("uso: leitor-foliate.py ARQUIVO.epub FOLIATE_JS CHROMIUM SAIDA [SHA256]")
book, reader, chromium, root = (Path(arg).resolve() for arg in sys.argv[1:5])
root.mkdir(parents=True, exist_ok=True)
digest=hashlib.sha256(book.read_bytes()).hexdigest()
expected=sys.argv[5] if len(sys.argv)>5 else "643dcc999e1bc409d9ccb0f18f93bbc89e5c9ae51f5efc2d517705418a6efcb0"
assert digest==expected,(digest,expected)
class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(reader)))
Thread(target=server.serve_forever, daemon=True).start()
errors, observations = [], {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=str(chromium), args=["--no-sandbox","--disable-gpu"])
    for w,h in [(320,680),(390,770),(770,390),(1100,820)]:
        ctx=b.new_context(viewport={"width":w, "height":h})
        # The book and app are local. Do not fetch any resources outside the local renderer.
        ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1:)"), lambda r:r.abort())
        page = ctx.new_page()
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/reader.html")
        page.locator("#file-button").wait_for()
        page.locator("#file-input").set_input_files(book)
        page.locator("#side-bar-button").wait_for()
        assert "Rei do Gado" in page.title()
        page.evaluate("""() => {
          window.locations=[]; const v=document.querySelector('foliate-view');
          v.addEventListener('relocate',e=>locations.push({label:e.detail.tocItem?.label, loc:e.detail.fraction}));
        }""")
        nav=page.locator("#toc-view [role=treeitem]")
        assert nav.count()==46,nav.count()
        ch=nav.filter(has_text="28. O caminhão das oito")
        page.locator("#side-bar-button").click()
        part=nav.filter(has_text="Parte VI")
        if not ch.is_visible(): part.locator("svg").click()
        ch.click()
        page.wait_for_function("() => locations.at(-1)?.label?.includes('caminhão das oito')")
        page.screenshot(path=root / f"r2-{w}-cap28.png",animations="disabled")
        page.locator("#right-button").click()
        page.wait_for_function("() => locations.length>=2")
        page.locator("#side-bar-button").click()
        nav.filter(has_text=re.compile("^Consulta$")).click()
        page.wait_for_function("() => locations.at(-1)?.label==='Consulta'")
        # Activate the book's own relative hyperlink in its loaded frame.
        page.wait_for_function("""() => Array.from(document.querySelector('foliate-view').renderer.getContents()).some(({doc})=>doc.querySelector('a[href$="#ficha-quanto-custa-uma-cria"]'))""")
        page.evaluate("""() => {
            const v=document.querySelector('foliate-view');
            for (const {doc} of v.renderer.getContents()){
               const link=doc.querySelector('a[href$="#ficha-quanto-custa-uma-cria"]');
               if(link){ link.click(); return true; }
            }
            throw new Error('link missing');
        }""")
        page.wait_for_timeout(550)
        info=page.evaluate("""() => {
          const v=document.querySelector('foliate-view');const {doc}=v.renderer.getContents()[0];
          const el=doc.getElementById('ficha-quanto-custa-uma-cria');
          const frame=doc.defaultView.frameElement;const fr=frame.getBoundingClientRect();
          const rr=el.getBoundingClientRect();
          return {tag: el.tagName,heading:el.textContent.trim().slice(0,150),
            visible: rr.right+fr.x>0&&rr.x+fr.x<innerWidth&&rr.y+fr.y<innerHeight,
            from: locations.at(-2),to:locations.at(-1)};
        }""")
        assert info['visible'] and info['from']['loc']<info['to']['loc'], info
        page.screenshot(path=root / f"r2-{w}-consulta.png", animations="disabled")
        observations[w]={"toc":nav.count(),"consulta_link":info,"progress_events":len(page.evaluate("locations"))}
        page.evaluate("""() => {
           const v=document.querySelector('foliate-view');
           return v.goTo(v.book.sections.find(s=>s.id.endsWith('/ch008.xhtml')).resolveHref('#ficha-escala-e-continuidade--primeira-rodada-dois-volumes-e-três-caminhos'));
        }""")
        page.wait_for_timeout(500)
        if w == 320:
            page.evaluate("""() => {
                document.querySelector('foliate-view').renderer.setStyles('html {font-size: 125% !important}');
            }""")
            page.wait_for_timeout(550)
        def measure():
            return page.evaluate("""() => {
                const v=document.querySelector('foliate-view');
                const {doc}=v.renderer.getContents()[0];
                const width=innerWidth;
                const get = css => Array.from(doc.querySelectorAll(css));
                const cards=get('.quadro-leitura'), small=get('table');
                const rects=css=>get(css).flatMap(e=>Array.from(e.getClientRects())).map(r=>r.width);
                const max=(arr)=>arr.length?Math.max(...arr):0;
                return {window: width, cards:cards.length, small:small.length,
                  max_label:max(rects('.linha-quadro dt')), max_value:max(rects('.linha-quadro dd')),
                  max_small:max(rects('table')), rows:get('.quadro-leitura dl').length,
                  wrappers:cards.length>0, scale:doc.defaultView.getComputedStyle(doc.documentElement).fontSize};
            }""")
        allfiles={}
        for fname in ('ch008.xhtml','ch009.xhtml','ch012.xhtml'):
            if fname != 'ch008.xhtml':
                page.evaluate("""(f) => {
                    const v=document.querySelector('foliate-view');
                    return v.goTo(v.book.sections.find(s=>s.id.endsWith('/'+f)).id);
                }""",fname)
                page.wait_for_timeout(400)
            info2=measure()
            assert info2["cards"] and info2["rows"],info2
            assert max(info2["max_label"],info2["max_value"],info2["max_small"])<=w,info2
            page.screenshot(path=root / f"reflow-{w}-{fname}.png", animations="disabled")
            allfiles[fname]=info2
            if w==390 and fname=='ch008.xhtml':
                for step in (1,2):
                    page.locator("#right-button").click()
                    page.wait_for_timeout(380)
                    page.screenshot(path=root/f"reflow-{w}-continua-{step}.png",animations="disabled")
        observations[w]["reflow"]=allfiles
        ctx.close()
    b.close()
assert not errors,errors
print(json.dumps(observations,ensure_ascii=False,indent=2))
