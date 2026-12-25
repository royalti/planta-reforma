# Segurar a seta 1 s liga a seleção múltipla: toque soma/tira móveis, arrastar no vazio seleciona por área
# (só o cômodo com mais itens alcançados, sem paredes e portas) e arrastar um item move todos.
import sys, os, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, OUT, route, w2s
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
def W(i, a, b, c, d): return dict(id=i, x1=a, y1=b, x2=c, y2=d, t=.15, h=3, kind='parede')
def J(i, x, y): return dict(id=i, type='mesa', x=x, y=y, w=.8, d=.8, a=0, n=4)
PROJ = dict(v=1, kit=1, rooms=[dict(id='a', name='Sala', kind='social', x=0, y=0, w=6, h=6), dict(id='b', name='Quarto', kind='intimo', x=6, y=0, w=6, h=6)],
            walls=[W('m', 6, 0, 6, 6), W('n', 0, 0, 12, 0)], ops=[dict(id='p', wall='m', type='porta', off=3, w=.8, h=2.1, sill=0, side=1, flip=False, fix=0)],
            objs=[J('a1', 3, 2), J('a2', 5, 2), J('b1', 7.5, 2), J('longe', 1, 5)], cols=[dict(id='c1', x=4, y=4, w=.3, d=.3, a=0, h=3)])
def est(pg): return json.loads(pg.evaluate("localStorage.getItem('planta-reforma-v1')"))
pos = lambda s: {o['id']: (round(o['x'], 2), round(o['y'], 2)) for o in s['objs'] + s['cols']}
def arrasta(pg, a, b, solta=True):
    (x0, y0), (x1, y1) = w2s(pg, *a), w2s(pg, *b)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, steps=4); pg.mouse.move(x1, y1, steps=4)
    if solta: pg.mouse.up(); pg.wait_for_timeout(150)
def toque(pg, *p): x, y = w2s(pg, *p); pg.mouse.click(x, y); pg.wait_for_timeout(120)
def segura(pg, ms):
    r = pg.locator('[data-tool=sel]').bounding_box(); pg.mouse.move(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2)
    pg.mouse.down(); pg.wait_for_timeout(ms); pg.mouse.up(); pg.wait_for_timeout(120)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1200, 'height': 800}); pg.set_default_timeout(4000)
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.route('**/*', route); pg.goto('file://' + PAGE)
    pg.evaluate("j=>{localStorage.clear();localStorage.setItem('planta-reforma-v1-ver','atual');localStorage.setItem('planta-reforma-v1',j)}", json.dumps(PROJ))
    pg.reload(); pg.wait_for_timeout(500); pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(150)
    segura(pg, 300); ok(pg.locator('#ms').count() == 1 and pg.is_hidden('#ms'), 'toque rápido na seta não liga a seleção múltipla')
    segura(pg, 1200); ok(pg.is_visible('#ms'), 'segurar 1 s na seta liga (e soltar não desliga)')
    n = lambda: pg.inner_text('#msn')
    arrasta(pg, (2, .8), (8.3, 4.6), False); pg.screenshot(path=OUT + 'ms_area.png'); pg.mouse.up(); pg.wait_for_timeout(150)
    ok(n().startswith('3 '), f'área pega só os 3 itens da Sala, sem o do Quarto, paredes ou porta ({n()!r})')
    antes = est(pg); arrasta(pg, (3, 2), (3.5, 2.5)); s = est(pg); A, D = pos(antes), pos(s)
    ok(all(abs(D[i][0] - A[i][0] - .5) < .03 and abs(D[i][1] - A[i][1] - .5) < .03 for i in ('a1', 'a2', 'c1')), f'os 3 andam juntos ({D})')
    ok(D['b1'] == A['b1'] and D['longe'] == A['longe'] and s['walls'] == antes['walls'] and s['ops'] == antes['ops'], 'o resto da planta não muda')
    pg.keyboard.press('Control+z'); pg.wait_for_timeout(150); ok(pos(est(pg)) == A, 'um Desfazer volta todos de uma vez')
    toque(pg, 5, 2); ok(n().startswith('2 '), 'toque num item selecionado tira ele')
    toque(pg, 7.5, 2); ok(n().startswith('3 '), 'toque num item de fora soma ele')
    toque(pg, 1.5, 3.2); ok(n().startswith('0 ') or 'Toque' in n(), 'toque no vazio limpa a seleção')
    pg.click('#ms button'); ok(pg.is_hidden('#ms'), 'Concluir sai do modo')
    segura(pg, 1200); pg.click('[data-tool=sel]'); pg.wait_for_timeout(100); ok(pg.is_hidden('#ms'), 'tocar na seta também sai')
    # toque: dois dedos movem a tela sem mexer nos móveis
    cx = b.new_context(viewport={'width': 390, 'height': 780}, has_touch=True, is_mobile=True); t = cx.new_page(); t.set_default_timeout(4000); t.on('pageerror', lambda e: errs.append(str(e))); t.route('**/*', route)
    t.goto('file://' + PAGE); t.evaluate("j=>{localStorage.clear();localStorage.setItem('planta-reforma-v1-ver','atual');localStorage.setItem('planta-reforma-v1',j)}", json.dumps(PROJ)); t.reload(); t.wait_for_timeout(500)
    c = cx.new_cdp_session(t); T = lambda k, *q: c.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [dict(x=x, y=y, id=i) for i, (x, y) in enumerate(q)]})
    r = t.locator('[data-tool=sel]').bounding_box(); T('touchStart', (r['x'] + 20, r['y'] + 20)); t.wait_for_timeout(1200); T('touchEnd'); t.wait_for_timeout(200)
    ok(t.is_visible('#ms'), 'liga por toque no celular')
    antes = pos(est(t)); a0 = w2s(t, 3, 2); q = w2s(t, 2, .8); z = w2s(t, 5.6, 4.6)
    T('touchStart', q); T('touchMove', ((q[0] + z[0]) / 2, (q[1] + z[1]) / 2)); T('touchMove', z); T('touchEnd'); t.wait_for_timeout(150)
    ok(t.inner_text('#msn').startswith('3 '), f"área por toque ({t.inner_text('#msn')!r})"); t.screenshot(path=OUT + 'ms_mobile.png')
    T('touchStart', (100, 300)); T('touchStart', (100, 300), (200, 300)); T('touchMove', (130, 340), (230, 340)); T('touchEnd'); t.wait_for_timeout(150)
    a1 = w2s(t, 3, 2); ok(abs(a1[0] - a0[0] - 30) < 3 and abs(a1[1] - a0[1] - 40) < 3 and pos(est(t)) == antes, 'dois dedos movem a tela, não os móveis')
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
