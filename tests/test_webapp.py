import sys, json, subprocess, time, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
srv=subprocess.Popen([sys.executable,'-m','http.server','8765','-d',__import__('os').path.join(ROOT,'dist','webapp')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(1)
U='http://localhost:8765/'
try:
  with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist'])
    c=b.new_context(viewport={'width':844,'height':390},has_touch=True,is_mobile=True,accept_downloads=True)
    c.route(lambda u:'fonts.g' in u,lambda r:r.fulfill(body='',status=200))
    pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(U);pg.wait_for_timeout(1200)
    ok('Exportar' in pg.inner_text('[data-a=save]'),'botão Salvar vira Exportar no webapp')
    ok(pg.evaluate("!!document.querySelector('link[rel=manifest]')&&document.querySelector('meta[name=apple-mobile-web-app-capable]').content==='yes'"),'manifest e meta da tela de início')
    ok(pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!r)"),'service worker registrado')
    pg.evaluate("navigator.serviceWorker.ready");pg.wait_for_timeout(800)
    # exportar
    with pg.expect_download() as d: pg.click('[data-a=save]')
    path=d.value.path();j=json.load(open(path))
    ok(j.get('app')=='planta-reforma' and j['dados']['rooms'],f'exporta arquivo com o projeto ({d.value.suggested_filename})')
    # importar como versão nova
    j['nome']='Teste importada';j['dados']['rooms'][0]['name']='Importadoxyz';open('/tmp/imp.json','w').write(json.dumps(j))
    pg.evaluate("document.body.classList.add('hdr')");pg.click('[data-a=menu]');pg.wait_for_timeout(150)
    ok(pg.is_visible('#fileSec') and not pg.is_visible('#cloudSec'),'menu mostra Arquivos e esconde Versões online')
    pg.set_input_files('#fileNew','/tmp/imp.json');pg.wait_for_timeout(400)
    ok(pg.evaluate("document.querySelector('#ver').selectedOptions[0].textContent")=='Teste importada','importado vira versão nova e abre')
    ok(pg.evaluate("(()=>{const l=JSON.parse(localStorage.getItem('planta-reforma-v1-lista')||'[]');const it=l.find(x=>x.nome==='Teste importada');return it&&localStorage.getItem('planta-reforma-v1-'+it.id).includes('Importadoxyz')})()"),'projeto importado fica guardado na versão nova')
    # 3D com bibliotecas locais
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d');pg.wait_for_timeout(1500)
    ok(pg.evaluate("!!document.querySelector('#three canvas')"),'3D funciona com three.js local')
    pg.screenshot(path=OUT+'webapp_3d.png')
    # sem internet
    c.set_offline(True);pg.reload();pg.wait_for_timeout(1200)
    ok(pg.is_visible('#svg') and 'Teste importada' in pg.inner_text('#ver'),'abre sem internet e mantém as versões do aparelho')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b2d');pg.wait_for_timeout(300);pg.evaluate("document.body.classList.remove('hdr')")
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(300);pg.screenshot(path=OUT+'webapp_land.png')
    b.close()
finally:
  srv.terminate()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
