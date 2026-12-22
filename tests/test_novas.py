import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, w2s, PAGE  # noqa

errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)

def st(pg, key='planta-reforma-v1'):
    return pg.evaluate(f"JSON.parse(localStorage.getItem('{key}')||'null')")
def selname(pg): return pg.evaluate("(()=>{const s=document.querySelector('#side b');return s?s.textContent:''})()")
def click(pg, x, y): sx, sy = w2s(pg, x, y); pg.mouse.click(sx, sy); pg.wait_for_timeout(450)
def close_sel(pg): pg.evaluate("document.querySelector('[data-a=close]')&&document.querySelector('[data-a=close]').click()"); pg.wait_for_timeout(50)
def drag(pg, x0, y0, x1, y1):
    a, b = w2s(pg, x0, y0); c, d = w2s(pg, x1, y1)
    pg.mouse.move(a, b); pg.mouse.down(); pg.mouse.move(c, d, steps=8); pg.mouse.up(); pg.wait_for_timeout(80)
def hold(pg, x, y, ms=1150):
    a, b = w2s(pg, x, y); pg.mouse.move(a, b); pg.mouse.down(); pg.wait_for_timeout(ms); pg.mouse.up(); pg.wait_for_timeout(80)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 1400, 'height': 900})
    pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')")
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(500)

    # --- dividir parede (segurar sobre a parede a11, y=8,715) e mover só um trecho
    n0 = len(st(pg)['walls']) if st(pg) else 21
    hold(pg, 3.5, 8.715)
    s = st(pg); ok(len(s['walls']) == n0 + 1, f'segurar na parede divide ({len(s["walls"])})')
    a = [w for w in s['walls'] if w['id'] == 'a11'][0]
    ok(abs(a['x2'] - 3.5) < .04, f"quebra no ponto tocado (x2={a['x2']})")
    xq = a['x2']
    close_sel(pg); click(pg, 2.0, 8.715); drag(pg, 2.0, 8.715, 2.0, 9.215)
    s = st(pg); a = [w for w in s['walls'] if w['id'] == 'a11'][0]; seg2 = [w for w in s['walls'] if abs(w['x1'] - xq) < 1e-6 and abs(w['y1'] - 8.715) < 1e-6]
    ok(abs(a['y1'] - 9.215) < 1e-6 and len(seg2) == 1, f"trecho 1 moveu sozinho (y={a['y1']}, trecho 2 parado={len(seg2)==1})")
    pg.click('[data-a=undo]'); pg.click('[data-a=undo]'); pg.wait_for_timeout(100); close_sel(pg)

    # --- ímã de 30 cm: ponta da parede a14 (fim em y=3,88) perto de a13 (y=3,955)
    click(pg, 10.755, 2.5); ok(selname(pg) == 'Parede', 'seleciona a14')
    drag(pg, 10.755, 3.88, 10.755, 3.68)
    y2 = [w for w in st(pg)['walls'] if w['id'] == 'a14'][0]['y2']
    ok(abs(y2 - 3.955) < 1e-6, f'ponta a 27 cm se alinha ao eixo da outra parede (y2={y2})')
    drag(pg, 10.755, 3.955, 10.755, 3.45)
    y2 = [w for w in st(pg)['walls'] if w['id'] == 'a14'][0]['y2']
    ok(abs(y2 - 3.45) < .02, f'longe (>30 cm) não puxa (y2={y2})')
    pg.click('[data-a=undo]'); pg.click('[data-a=undo]'); close_sel(pg); pg.wait_for_timeout(100)

    # --- preencher área vazia: apaga o Quarto 1 e toca no meio -> cômodo retangular
    click(pg, 12.6, 2.4); pg.click('#side [data-a=del]'); pg.wait_for_timeout(100)
    nr = len(st(pg)['rooms'])
    click(pg, 12.6, 2.4); pg.wait_for_timeout(500)
    s = st(pg); r = s['rooms'][-1]
    ok(len(s['rooms']) == nr + 1 and 'loops' not in r and abs(r['w'] * r['h'] - 10.49) < .2, f"área vazia vira cômodo retangular ({r['x']},{r['y']} {r['w']}×{r['h']})")
    close_sel(pg)
    # L: apaga sala e circulação e toca na sala
    click(pg, 9.0, 2.5); pg.click('#side [data-a=del]'); pg.wait_for_timeout(80)
    click(pg, 12.6, 4.9); pg.click('#side [data-a=del]'); pg.wait_for_timeout(80)
    nr = len(st(pg)['rooms'])
    click(pg, 9.0, 2.5); pg.wait_for_timeout(500)
    s = st(pg); r = s['rooms'][-1]
    area = None
    if 'loops' in r:
        l = r['loops'][0]; area = abs(sum(l[i][0] * l[(i + 1) % len(l)][1] - l[(i + 1) % len(l)][0] * l[i][1] for i in range(len(l)))) / 2
    ok(len(s['rooms']) == nr + 1 and area and 21.5 < area < 22.6, f'área em L vira cômodo de formato livre (área={area}, vértices={len(r.get("loops",[[]])[0])})')
    pg.screenshot(path=OUT+'novas_fill.png')
    close_sel(pg)

    # --- objetos: vaso no banho social, girar e redimensionar
    pg.click('[data-a=objs]'); pg.wait_for_timeout(100)
    ok(pg.locator('#catB button').count() == 4 and pg.locator('#catP button').count() == 6, 'catálogo com 4 louças e 6 plantas')
    pg.click('#catB [data-t=vaso]'); click(pg, 11.3, 7.0)
    s = st(pg); o = s['objs'][-1] if s.get('objs') else None
    ok(o and o['type'] == 'vaso' and selname(pg) == 'Vaso sanitário', f'vaso colocado {o}')
    hx, hy = 11.3 + max(.6, .2 + .35), 7.0
    drag(pg, hx, hy, 11.3, 7.0 + .8)
    ok(st(pg)['objs'][-1]['a'] == 90, f"girou pela haste (a={st(pg)['objs'][-1]['a']})")
    pg.click('[data-a=objs]'); pg.click('#catP [data-t=arvore]'); click(pg, 21.0, 4.0)
    ok(st(pg)['objs'][-1]['type'] == 'arvore', 'árvore colocada')
    pg.screenshot(path=OUT+'novas_objs.png')

    # --- proposta 3: comparar, pivotante, 3D
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver', 'proposta3'); pg.wait_for_timeout(300)
    pg.click('[data-a=cmp]'); pg.wait_for_timeout(200)
    html = pg.evaluate("document.querySelector('#svg').innerHTML")
    ok(html.count('#fff2a8') > 5 and html.count('#1f6fe0') > 5, f"comparação: {html.count('#fff2a8')} trechos a demolir, {html.count('#1f6fe0')} novos")
    ok(pg.evaluate("getComputedStyle(document.querySelector('.legend')).display") != 'none', 'legenda visível')
    pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(150)
    pg.screenshot(path=OUT+'novas_cmp.png')
    click(pg, 3.92, 5.925)
    ok(selname(pg) == 'Porta pivotante' and 'Vão total: 2,30 m' in pg.inner_text('#side'), f'porta pivotante selecionável ({selname(pg)})')
    sx, sy = w2s(pg, 3.92, 5.925)
    pg.screenshot(path=OUT+'novas_pivot.png', clip={'x': max(0, sx - 250), 'y': max(0, sy - 200), 'width': 500, 'height': 400})
    pg.click('[data-a=cmp]')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d'); pg.wait_for_timeout(1000)
    pg.screenshot(path=OUT+'novas_3d.png')
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b2d'); pg.wait_for_timeout(100)
    b.close()
print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
