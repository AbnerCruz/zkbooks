"""Exercise actual Foliate navigation with an offline-served EPUB in Chromium."""
import argparse,contextlib,hashlib,json,re,subprocess,sys
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote
from zipfile import ZipFile
from lxml import etree
from playwright.sync_api import sync_playwright

VIS=r"""label=>{
  const v=document.querySelector('foliate-view');
  const clean=x=>x.replace(/\s+/g,' ').trim();
  for(const {doc} of v.renderer.getContents()){
    for(const el of doc.querySelectorAll('h1,h2,h3,h4')){
      if(clean(el.textContent)!==label)continue;
      const fr=doc.defaultView.frameElement.getBoundingClientRect(),r=el.getBoundingClientRect();
      if(r.width>0&&r.height>0&&r.left+fr.left<innerWidth-1&&r.right+fr.left>1&&r.top+fr.top<innerHeight-1&&r.bottom+fr.top>1)
        return [r.width,r.height,fr.left+r.left,fr.top+r.top];
    }
  }
  return false;
}"""
TABLE_VISIBLE=r"""()=>{
  const v=document.querySelector('foliate-view');
  for(const {doc} of v.renderer.getContents()){
    for(const data of doc.querySelectorAll('.linha-quadro dd, table td')){
      const f=doc.defaultView.frameElement.getBoundingClientRect(), a=data.getBoundingClientRect();
      if(a.width>0 && a.height>0 && a.right+f.left>0 && a.left+f.left<innerWidth
          && a.bottom+f.top>20 && a.top+f.top<innerHeight-25)
        return data.textContent.trim();
    }
  }
  return false;
}"""
METRICS="""()=>{
  const v=document.querySelector('foliate-view');
  return v.renderer.getContents().map(({doc})=>{
    return [...doc.querySelectorAll('.linha-quadro,table')].map(el=>{
      const r=el.getBoundingClientRect();
      const w=doc.documentElement.clientWidth;
      return {kind:el.tagName,width:r.width,view:w, scroll:el.scrollWidth,client:el.clientWidth,
              labels:[...el.querySelectorAll('dt')].map(x=>x.textContent.trim()),
              data:[...el.querySelectorAll('dd')].map(x=>x.textContent.trim())};
    }).flat();
  }).flat();
}"""
# Avoid capturing/requiring network. Explicit test path points to pre-existing Foliate source.
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    apt=argparse.ArgumentParser()
    apt.add_argument('out',type=Path);apt.add_argument('--reader',type=Path,default=Path('../gado-d010-r4/foliate-js'))
    apt.add_argument('--chromium',type=Path,default=Path('../gado-d010-r4/reader-chromium'))
    a=apt.parse_args()
    bdir=a.out.resolve(); reader=a.reader.resolve(); chrome=a.chromium.resolve()
    manifest=json.loads((bdir/'manifesto.json').read_text())
    text_titles=manifest['titulos']
    e=bdir/'O-Rei-do-Gado.epub'
    assert manifest['artefatos'][e.name]['sha256']==hashlib.sha256(e.read_bytes()).hexdigest()
    assert (reader/'reader.html').exists() and chrome.is_file()
    names={x['label']:x for x in text_titles}; heads=[x for x in text_titles if x['level']<=2]
    parent={}; top=None
    for x in heads:
        if x['level']==1:top=x['label']
        parent[x['label']]=top if x['level']==2 else None
    def start(prefix):
        return next((k for k in names if k.startswith(prefix)),None)
    consult=next((x['label'] for x in heads if x['level']==1 and x['anchor'] not in ('colofao','referências','referencias') and not re.match(r'^(I|II|III|IV)\. ',x['label'])),None)
    exercise=next((x['label'] for x in heads if x['level']==1 and re.search(r'prati[cq]|exerc|decis',x['label'],re.I) and x['label']!=consult),None)
    labels=list(dict.fromkeys(k for k in [start('1. '),start('8. '),start('16. '),start('18. '),
                                          consult,exercise,start('Para conferir suas respostas'),start('Referências')] if k))
    assert len(labels)>=5,labels
    table_sec=None
    with ZipFile(e) as z:
        for n in sorted(z.namelist()):
            if not n.endswith('.xhtml'):continue
            d=etree.fromstring(z.read(n))
            tables=d.xpath('//*[@class="quadro-leitura"]|//*[local-name()="table"]')
            if not tables:continue
            t=tables[0]
            prev=t.xpath('preceding::*[local-name()="h2" or local-name()="h1"][1]')
            if prev:table_sec=' '.join(''.join(prev[0].itertext()).split())
            if table_sec in parent:break
            table_sec=None
    if table_sec and table_sec not in labels: labels.append(table_sec)
    reports={}; page_errors=[]
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(reader)))
    Thread(target=server.serve_forever,daemon=True).start()
    def pick(pg,k):
        sb=pg.locator('#side-bar-button')
        sb.click()
        tree=pg.locator('#toc-view [role=treeitem]')
        item=tree.filter(has_text=re.compile('^'+re.escape(k)+'$'))
        if not item.is_visible() and parent[k]: tree.filter(has_text=re.compile('^'+re.escape(parent[k])+'$')).locator('svg').click()
        item.click()
    try:
        with sync_playwright() as w:
            b=w.chromium.launch(executable_path=str(chrome),args=['--no-sandbox','--disable-gpu'])
            browser_version=b.version
            for xx,yy,pct in [(320,680,125),(390,770,100),(770,390,100),(1100,820,100)]:
                c=b.new_context(viewport={'width':xx,'height':yy})
                c.route(re.compile(r'^https?://(?!127\.0\.0\.1:)'),lambda r:r.abort())
                p=c.new_page()
                p.on('pageerror',lambda y:page_errors.append(str(y)))
                p.goto(f'http://127.0.0.1:{server.server_port}/reader.html')
                p.locator('#file-button').wait_for()
                p.locator('#file-input').set_input_files(e)
                p.locator('#side-bar-button').wait_for()
                assert p.locator('#toc-view [role=treeitem]').count()==len(heads)
                if pct!=100:p.evaluate("pts=>document.querySelector('foliate-view').renderer.setStyles('html {font-size: '+pts+'% !important}')",pct)
                positions={}; tables=[]; traversal=None
                for k in labels:
                    pick(p,k)
                    try: positions[k]=p.wait_for_function(VIS,arg=k,timeout=10000).json_value()
                    except Exception:
                        p.screenshot(path=str(bdir/'visual'/f'epub-{xx}-falha.png'))
                        raise
                    if k==start('18. ') and consult:
                        read_end_marker=False
                        for count in range(100):
                            if p.evaluate(VIS,consult): break
                            v=p.evaluate("() => {const f=document.querySelector('foliate-view'); return [f.lastLocation?.cfi,f.renderer.page,f.renderer.start]}")
                            if p.evaluate('''()=>{const view=document.querySelector('foliate-view'); return view.renderer.getContents().some(({doc})=>{const p=[...doc.querySelectorAll('p')].find(e=>e.textContent.includes('levantasse a cabeça')); if(!p)return false;const r=p.getBoundingClientRect(),f=doc.defaultView.frameElement.getBoundingClientRect();return r.top+f.top<innerHeight&&r.bottom+f.top>0&&r.left+f.left<innerWidth&&r.right+f.left>0})}'''):
                                read_end_marker=True
                            after=p.evaluate("async () => {const f=document.querySelector('foliate-view'); await f.goRight(); return [f.lastLocation?.cfi,f.renderer.page,f.renderer.start]}")
                            if after==v and not p.evaluate(VIS,consult):
                                p.screenshot(path=str(bdir/'visual'/f'epub-{xx}-falha-virada.png'))
                                raise AssertionError(('Virada sem progresso',xx,count,v))
                        else: raise AssertionError('A próxima seção não abriu por virada de página')
                        assert read_end_marker,('A última frase não ficou visível',xx)
                        traversal={'viradas':count,'chegou_consulta':bool(p.evaluate(VIS,consult)),
                                   'ultima_frase_vista':read_end_marker}
                        if xx in (320,390): p.screenshot(path=str(bdir/'visual'/f'epub-{xx}-travessia.png'),animations='disabled')
                        pick(p,k)
                        p.wait_for_function(VIS,arg=k,timeout=10000)
                    if xx in (320,390):
                        i=labels.index(k)
                        p.screenshot(path=str(bdir/'visual'/f'epub-{xx}-{i:02}.png'),animations='disabled')
                    if k==table_sec:
                        tables=p.evaluate(METRICS)
                        for j in range(30):
                            first_entry=p.evaluate(TABLE_VISIBLE)
                            if first_entry:break
                            await_right="async () => { const v=document.querySelector('foliate-view'); await v.goRight(); }"
                            p.evaluate(await_right)
                        else:raise AssertionError(f'Valores do quadro não entraram em tela: {xx}')
                        if xx in (320,390):
                            p.screenshot(path=str(bdir/'visual'/f'epub-{xx}-quadro.png'),animations='disabled')
                        positions['primeiro_valor_do_quadro_visivel']=first_entry
                        assert tables and any(x['data'] or x['kind']=='TABLE' for x in tables),tables
                        assert all(x['scroll']<=x['client']+2 for x in tables),tables
                reports[str(xx)]={'altura':yy,'texto_pct':pct,'navegacao':positions,'tabelas':tables,'fim_para_consulta':traversal}
                c.close()
            b.close()
    finally:
        server.shutdown();server.server_close()
    assert not page_errors,page_errors
    data={'arquivo_sha256':manifest['artefatos'][e.name]['sha256'],'foliate':subprocess.check_output(['git','-C',str(reader),'rev-parse','HEAD'],text=True).strip(),'chromium':browser_version,'navegacoes':reports,'erros_js':page_errors}
    (bdir/'verificacao-leitor.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'dimensoes':list(reports),'destinos':labels,'tabela_testada':table_sec,'erros_js':page_errors},ensure_ascii=False))
if __name__=='__main__':main()
