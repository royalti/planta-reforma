import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, w2s, PAGE  # noqa

errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
def st(pg, key): return pg.evaluate(f"JSON.parse(localStorage.getItem('{key}')||'null')")
def click(pg, x, y): sx, sy = w2s(pg, x, y); pg.mouse.click(sx, sy); pg.wait_for_timeout(450)
def drag(pg, x0, y0, x1, y1):
    a, b = w2s(pg, x0, y0); c, d = w2s(pg, x1, y1); pg.mouse.move(a, b); pg.mouse.down(); pg.mouse.move(c, d, steps=8); pg.mouse.up(); pg.wait_for_timeout(450)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 1400, 'height': 900})
    pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')")
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(500)
    K = 'planta-reforma-v1'

    # cantos: desenha um L no quintal e confere que a parede avança até a face externa
    pg.click('[data-tool=parede]'); drag(pg, 20, 2, 22, 2)
    if pg.is_visible('#side [data-a=close]'): pg.click('#side [data-a=close]'); pg.click('[data-tool=parede]')
    drag(pg, 22, 2, 22, 4)
    pg.click('[data-tool=sel]')
    pts = pg.evaluate("[...document.querySelectorAll('#svg polygon')].map(p=>p.getAttribute('points'))")
    xs = [float(c.split(',')[0]) for p0 in pts for c in p0.split()]
    ys = [float(c.split(',')[1]) for p0 in pts for c in p0.split()]
    ok(any(abs(x - 22.075) < 1e-3 for x in xs) and any(abs(y - 1.925) < 1e-3 for y in ys), 'canto em L fechado (paredes chegam a 22,075 e 1,925)')

    # cozinha da foto incluída
    s = st(pg, K); kit = [o['type'] for o in s['objs']] if s else []
    ok(all(t in kit for t in ['cristaleira', 'geladeira', 'balcao_pia', 'bancada_madeira', 'ilha']), f'cozinha da foto na planta atual {kit}')

    # todos os novos objetos
    pg.click('[data-a=objs]'); pg.wait_for_timeout(100)
    ok(pg.locator('#catM button').count() == 8 and pg.locator('#catC button').count() == 7, 'catálogo: 8 móveis e 7 de cozinha')
    pg.click('[data-o=close]')
    spots = {'cama_solteiro': (20.5, 6.5), 'cama_casal': (22.5, 6.5), 'cama_queen': (20.5, 8.6), 'cama_king': (22.8, 8.6),
             'sofa': (9.0, 2.0), 'sofa_ret': (9.0, 4.2), 'poltrona': (12.5, 2.5), 'mesa': (20.8, .9)}
    for t, (x, y) in spots.items():
        pg.click('[data-a=objs]'); pg.click(f'[data-t={t}]'); click(pg, x, y)
    s = st(pg, K); types = [o['type'] for o in s['objs']]
    ok(all(t in types for t in spots), 'todos os móveis inseridos')
    # mesa: 8 cadeiras
    click(pg, 20.8, .9)
    pg.select_option('#side select[data-k=n]', '8'); pg.wait_for_timeout(150)
    m = [o for o in st(pg, K)['objs'] if o['type'] == 'mesa'][0]
    ok(m['n'] == 8 and abs(m['w'] - 2.0) < 1e-6, f"mesa com 8 cadeiras e 2,00 m ({m['n']}, {m['w']})")
    nch = pg.evaluate("document.querySelector('#svg').innerHTML.split('rotate(').length")
    pg.select_option('#side select[data-k=n]', '10'); pg.wait_for_timeout(150)
    nch2 = pg.evaluate("document.querySelector('#svg').innerHTML.split('rotate(').length")
    ok(nch2 - nch == 2, f'10 cadeiras desenham 2 a mais ({nch2 - nch})')
    pg.evaluate("document.querySelector('[data-a=close]').click()"); pg.wait_for_timeout(450)
    # sofá retrátil aberto
    click(pg, 9.0, 4.2)
    pg.select_option('#side select[data-k=open]', '1'); pg.wait_for_timeout(150)
    so = [o for o in st(pg, K)['objs'] if o['type'] == 'sofa_ret'][0]
    ok(so['open'] and abs(so['d'] - 1.7) < 1e-6, f"sofá retrátil aberto ({so['d']} m)")
    pg.screenshot(path=OUT+'moveis_2d.png')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d'); pg.wait_for_timeout(1000)
    pg.screenshot(path=OUT+'moveis_3d.png')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b2d')
    # proposta 3 também com a cozinha
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver', 'proposta3'); pg.wait_for_timeout(300)
    s = pg.evaluate("document.querySelector('#svg').innerHTML")
    ok('GEL' in s, 'cozinha aparece na proposta 3')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d'); pg.wait_for_timeout(1000)
    pg.screenshot(path=OUT+'cozinha_3d_p3.png')
    b.close()
print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
