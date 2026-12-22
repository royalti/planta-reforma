import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, w2s, PAGE  # noqa

errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)

EV = """([t,x,y,id,prim])=>{const s=document.querySelector('#svg');(t==='pointerdown'?s:window).dispatchEvent(new PointerEvent(t,{pointerId:id,isPrimary:prim,pointerType:'touch',clientX:x,clientY:y,bubbles:true}))}"""
def ev(pg, t, x, y, id, prim=True): pg.evaluate(EV, [t, x, y, id, prim])
def tf(pg): return pg.evaluate("document.querySelector('#svg>g').getAttribute('transform')")
def st(pg): return pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1-proposta3')||'null')")
def vis(pg, q): return pg.evaluate(f"(()=>{{const e=document.querySelector('{q}');return !!e&&getComputedStyle(e).display!=='none'}})()")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(500)
    h_antes = pg.evaluate("document.querySelector('#svg').getBoundingClientRect().height")
    pg.click('[data-z=view]'); pg.wait_for_timeout(200)
    ok(not vis(pg, 'header') and not vis(pg, '.tools') and not vis(pg, '.zoom'), 'barras escondidas')
    ok(vis(pg, '#vmx'), 'botão de sair visível')
    h_dep = pg.evaluate("document.querySelector('#svg').getBoundingClientRect().height")
    ok(h_dep >= h_antes and h_dep >= 700, f'planta ocupa a tela toda ({h_antes:.0f} -> {h_dep:.0f}px)')
    pg.screenshot(path=OUT+'vm_iphone.png')
    t0 = tf(pg)
    # toque simples, duplo toque e toque longo não mudam nada
    x, y = w2s(pg, 13.3, 6.3)
    ev(pg, 'pointerdown', x, y, 1); ev(pg, 'pointerup', x, y, 1); pg.wait_for_timeout(100)
    ev(pg, 'pointerdown', x, y, 2); ev(pg, 'pointerup', x, y, 2); pg.wait_for_timeout(100)
    x2, y2 = w2s(pg, 2.2, 3.0); ev(pg, 'pointerdown', x2, y2, 3); pg.wait_for_timeout(1200); ev(pg, 'pointerup', x2, y2, 3)
    ok(st(pg) is None, 'toques não criaram coluna nem parede')
    ok(pg.evaluate("document.querySelector('#side').className").endswith('empty'), 'nada selecionado')
    # arrastar com um dedo não move
    ev(pg, 'pointerdown', 200, 400, 4)
    for i in range(1, 6): ev(pg, 'pointermove', 200 + i * 20, 400, 4)
    ev(pg, 'pointerup', 300, 400, 4)
    ok(tf(pg) == t0, 'um dedo não move a planta')
    # pinça abre: aproxima
    ev(pg, 'pointerdown', 180, 400, 5, True); ev(pg, 'pointerdown', 220, 400, 6, False)
    for i in range(1, 6): ev(pg, 'pointermove', 180 - i * 15, 400, 5, True); ev(pg, 'pointermove', 220 + i * 15, 400, 6, False)
    ev(pg, 'pointerup', 105, 400, 5, True); ev(pg, 'pointerup', 295, 400, 6, False)
    s0 = float(t0.split('scale(')[1][:-1]); s1 = float(tf(pg).split('scale(')[1][:-1])
    ok(s1 > s0 * 2, f'pinça aproxima ({s0:.1f} -> {s1:.1f})')
    pg.screenshot(path=OUT+'vm_iphone_zoom.png')
    # sair
    pg.click('#vmx'); pg.wait_for_timeout(200)
    ok(vis(pg, 'header') and vis(pg, '.tools') and not vis(pg, '#vmx'), 'sair restaura as barras')
    # Mac: Esc sai
    pm = b.new_page(viewport={'width': 1280, 'height': 800}); pm.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pm.route('**/*', route); pm.goto('file://' + PAGE); pm.wait_for_timeout(400)
    pm.click('[data-z=view]'); pm.wait_for_timeout(150)
    ok(not vis(pm, 'header'), 'Mac: entra no modo')
    pm.keyboard.press('Meta+z'); pm.keyboard.press('Escape'); pm.wait_for_timeout(150)
    ok(vis(pm, 'header'), 'Mac: Esc sai do modo')
    b.close()
print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
