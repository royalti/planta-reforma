import json, sys, os
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, VENDOR, OUT
errs = []

def route(r):
    u = r.request.url
    if 'three.min.js' in u:
        r.fulfill(path=VENDOR + '/three.min.js', content_type='text/javascript')
    elif 'OrbitControls.js' in u:
        r.fulfill(path=VENDOR + '/OrbitControls.js', content_type='text/javascript')
    elif u.startswith('file://'):
        r.continue_()
    else:
        r.fulfill(body='', status=200)

def ok(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: errs.append(msg)

def state(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1')||'null')")

def w2s(pg, x, y):
    # coordenada do mundo -> tela, a partir do transform do grupo
    return pg.evaluate("""([x,y])=>{const g=document.querySelector('#svg>g');const m=g.getAttribute('transform').match(/translate\\(([-\\d.]+) ([-\\d.]+)\\) scale\\(([-\\d.]+)\\)/);
      const r=document.querySelector('#svg').getBoundingClientRect();return [r.left+(+m[1])+x*(+m[3]), r.top+(+m[2])+y*(+m[3])]}""", [x, y])

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    # ---- Mac (mouse) ----
    pg = b.new_page(viewport={'width': 1280, 'height': 800})
    pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')"); pg.route('**/*', route)
    pg.goto('file://' + PAGE)
    pg.wait_for_timeout(500)
    ok(pg.locator('#svg polygon').count() > 30, 'paredes desenhadas')
    ok('Área útil' in pg.inner_text('#stat'), 'status mostra área: ' + pg.inner_text('#stat'))
    pg.screenshot(path=OUT+'mac_2d.png')

    # seleciona e arrasta a parede a3 (topo da suíte, y=5.925) 0,5 m para baixo
    x, y = w2s(pg, 4.5, 5.925)
    pg.mouse.move(x, y); pg.mouse.down()
    x2, y2 = w2s(pg, 4.5, 6.425)
    pg.mouse.move(x2, y2, steps=6); pg.mouse.up()
    st = state(pg)
    a3 = [w for w in st['walls'] if w['id'] == 'a3'][0]
    suite = [r for r in st['rooms'] if r['id'] == 'r10'][0]
    gar = [r for r in st['rooms'] if r['id'] == 'r2'][0]
    a4 = [w for w in st['walls'] if w['id'] == 'a4'][0]
    ok(abs(a3['y1'] - 6.425) < 1e-6, f"parede a3 moveu para 6.425 ({a3['y1']})")
    ok(abs(suite['y'] - 6.5) < 1e-6 and abs(suite['h'] - 2.14) < 1e-6, f"suíte acompanhou (y={suite['y']}, h={suite['h']})")
    ok(abs(gar['h'] - 6.2) < 1e-6, f"garagem esticou (h={gar['h']})")
    ok(abs(a4['y1'] - 6.5) < 1e-6, f"parede perpendicular a4 acompanhou (y1={a4['y1']})")
    o4 = [o for o in st['ops'] if o['id'] == 'o4'][0]
    ok(abs(o4['off'] - (-0.1)) > 0.01 and o4['off'] >= o4['w'] / 2 - 1e-6, f"porta o4 continua dentro da parede (off={o4['off']})")
    ok(pg.locator('#side input[data-k=L]').count() == 1, 'painel da parede aberto')

    # desfazer
    pg.click('[data-a=undo]')
    st = state(pg)
    ok(abs([w for w in st['walls'] if w['id'] == 'a3'][0]['y1'] - 5.925) < 1e-6, 'desfazer restaurou a parede')

    # editar cômodo pelo painel
    x, y = w2s(pg, 5, 7.5)
    pg.mouse.click(x, y)
    pg.fill('#side input[data-k=w]', '5,00'); pg.press('#side input[data-k=w]', 'Enter')
    pg.locator('#side input[data-k=name]').click()
    st = state(pg)
    suite = [r for r in st['rooms'] if r['id'] == 'r10'][0]
    ok(abs(suite['w'] - 5.0) < 1e-6, f"largura digitada com vírgula aplicada ({suite['w']})")

    # nova parede e janela
    pg.click('#side [data-a=close]')
    pg.click('[data-tool=parede]')
    x, y = w2s(pg, 20, 2); x2, y2 = w2s(pg, 20, 6)
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x2, y2, steps=5); pg.mouse.up()
    st = state(pg)
    ok(len(st['walls']) == 22, f"parede nova criada ({len(st['walls'])})")
    if pg.is_visible('#side [data-a=close]'): pg.click('#side [data-a=close]')
    pg.click('[data-tool=janela]')
    x, y = w2s(pg, 20, 4); pg.mouse.click(x, y)
    st = state(pg)
    ok(len(st['ops']) == 20, f"janela nova criada ({len(st['ops'])})")

    # 3D
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d'); pg.wait_for_timeout(800)
    ok(pg.locator('#three canvas').count() == 1, 'canvas 3D criado')
    n = pg.evaluate("(()=>{let n=0;return n})()")
    pg.screenshot(path=OUT+'mac_3d.png')
    pg.fill('#cut', '1.2'); pg.dispatch_event('#cut', 'input'); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT+'mac_3d_corte.png')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b2d')

    # exportar imagem
    pg.click('[data-a=menu]'); pg.click('[data-m=png]'); pg.wait_for_timeout(1500)
    src = pg.get_attribute('#out img', 'src') or ''
    ok(src.startswith('data:image/png'), 'imagem PNG gerada (' + src[:22] + ')')
    if src.startswith('data:image/png'):
        import base64
        open(OUT+'export.png', 'wb').write(base64.b64decode(src.split(',')[1]))
    # importar projeto inválido não quebra
    pg.fill('#imp', '{"x":1}'); pg.click('[data-m=imp]')
    ok(len(state(pg)['walls']) == 22, 'import inválido ignorado')
    # restaurar original (2 toques)
    pg.click('[data-m=reset]'); pg.click('[data-m=reset]')
    ok(len(state(pg)['walls']) == 21, 'restaurar original')

    # ---- iPhone (toque) ----
    ctx = b.new_context(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True, device_scale_factor=2)
    pm = ctx.new_page(); pm.on('pageerror', lambda e: errs.append('pageerror mobile ' + str(e)))
    pm.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')"); pm.route('**/*', route); pm.goto('file://' + PAGE); pm.wait_for_timeout(500)
    pm.screenshot(path=OUT+'iphone_2d.png')
    x, y = w2s(pm, 9, 3); pm.touchscreen.tap(x, y); pm.wait_for_timeout(200)
    ok('Sala' in pm.inner_html('#side'), 'toque seleciona a sala no iPhone')
    pm.screenshot(path=OUT+'iphone_sel.png')
    pm.evaluate("document.body.classList.add('hdr')");pm.click('#b3d'); pm.wait_for_timeout(800)
    pm.screenshot(path=OUT+'iphone_3d.png')
    b.close()

print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
