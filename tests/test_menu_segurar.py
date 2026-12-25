# Menu superior: aparece ao segurar 2 s numa área vazia (toque ou clique); gestos antigos não o abrem.
import sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, OUT, route
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
hdr = lambda pg: pg.evaluate("document.body.classList.contains('hdr')")

def hold(cdp, pg, x, y, ms, dx=0, dy=0):
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    if dx or dy:
        for i in range(1, 5):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + dx * i / 4, 'y': y + dy * i / 4}]})
    pg.wait_for_timeout(ms)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    pg.wait_for_timeout(350)

def find(pg, kind, W, H):
    # procura um ponto de tela cujo hit seja o tipo pedido (None = vazio)
    return pg.evaluate("""([kind,W,H])=>{for(let y=90;y<H-140;y+=12)for(let x=20;x<W-20;x+=12){
      const h=hit(toW(x,y),true);const t=h?h.t:null;if(t===kind&&(kind!==null||!edgeGap(toW(x,y),30)))return[x,y]}return null}""", [kind, W, H])

with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 390, 'height': 780}, has_touch=True, is_mobile=True, device_scale_factor=2)
    pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(600)
    cdp = c.new_cdp_session(pg)
    pg.evaluate("document.querySelector('#hint').classList.remove('on')")
    pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(250)
    emp = find(pg, None, 390, 780)
    ok(emp is not None, f'existe área vazia na tela: {emp}')
    ok(not hdr(pg), 'menu começa escondido')
    hold(cdp, pg, *emp, 150)
    ok(not hdr(pg), 'toque rápido não abre o menu')
    hold(cdp, pg, *emp, 1500)
    ok(not hdr(pg), 'segurar 1,5 s não abre o menu')
    hold(cdp, pg, *emp, 2300, dx=30, dy=0)
    ok(not hdr(pg), 'segurar movendo o dedo (arrastar) não abre o menu')
    hold(cdp, pg, *emp, 2300)
    ok(hdr(pg) and pg.evaluate("document.querySelector('header').getBoundingClientRect().top>=0"), 'segurar 2 s numa área vazia abre o menu')
    pg.screenshot(path=OUT + 'menu_aberto.png')
    pg.touchscreen.tap(*emp); pg.wait_for_timeout(450)
    ok(not hdr(pg), 'tocar fora do menu esconde')
    # soltar depois do menu aberto não deve criar/alterar nada
    st0 = pg.evaluate("document.querySelector('#svg').innerHTML+localStorage.length")
    hold(cdp, pg, *emp, 2300)
    ok(pg.evaluate("document.querySelector('#svg').innerHTML+localStorage.length") == st0, 'segurar 2 s não altera a planta')
    pg.touchscreen.tap(*emp); pg.wait_for_timeout(450)
    # em cima de parede/móvel não abre (esses têm outras ações)
    wl = find(pg, 'wall', 390, 780)
    if wl:
        hold(cdp, pg, *wl, 2300)
        ok(not hdr(pg), 'segurar sobre uma parede não abre o menu')
    # gesto antigo (deslizar da borda de cima) não abre mais
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': 200, 'y': 5}]})
    for i in range(1, 7): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': 200, 'y': 5 + 20 * i}]})
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.wait_for_timeout(350)
    ok(not hdr(pg), 'deslizar da borda de cima não abre mais o menu')
    # 3D
    pg.click('#b3d') if hdr(pg) else None
    pg.evaluate("setMode('3d')"); pg.wait_for_timeout(1200)
    hold(cdp, pg, 200, 400, 2300)
    ok(hdr(pg), 'no 3D, segurar 2 s abre o menu')
    pg.touchscreen.tap(200, 400); pg.wait_for_timeout(450)
    c.close()
    # mouse (Mac): clique segurado 2 s
    pg = b.new_page(viewport={'width': 1400, 'height': 860}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#hint').classList.remove('on')")
    emp = find(pg, None, 1400, 860)
    pg.mouse.move(*emp); pg.mouse.down(); pg.wait_for_timeout(2300); pg.mouse.up(); pg.wait_for_timeout(350)
    ok(hdr(pg), 'mouse: clique segurado 2 s numa área vazia abre o menu')
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
