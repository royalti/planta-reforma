# Ao soltar parede ou cômodo encostado em outra parede, o app pergunta se une em uma só.
import sys, os, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, OUT, route, w2s
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
def W(i, a, b, c, d, k='parede'): return dict(id=i, x1=a, y1=b, x2=c, y2=d, t=.15, h=3, kind=k)
def box(p, x, y, w, h):
    t = .075; return [W(p+'t', x-.15, y-t, x+w+.15, y-t), W(p+'b', x-.15, y+h+t, x+w+.15, y+h+t), W(p+'l', x-t, y-.15, x-t, y+h+.15), W(p+'r', x+w+t, y-.15, x+w+t, y+h+.15)]
R = lambda i, x, y, w, h: dict(id=i, name=i, kind='intimo', x=x, y=y, w=w, h=h)
PORTA = dict(id='p', wall='x', type='porta', off=1, w=.8, h=2.1, sill=0, side=1, flip=False, fix=0)
def load(pg, walls, rooms=[], ops=[]):
    pg.evaluate("j=>{localStorage.clear();localStorage.setItem('planta-reforma-v1-ver','atual');localStorage.setItem('planta-reforma-v1',j)}", json.dumps(dict(v=1, kit=1, rooms=rooms, walls=walls, ops=ops, objs=[], cols=[])))
    pg.reload(); pg.wait_for_timeout(350); pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(100)
def drag(pg, a, b):
    (x0, y0), (x1, y1) = w2s(pg, *a), w2s(pg, *b); pg.mouse.click(x0, y0); pg.wait_for_timeout(450)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move((x0+x1)/2, (y0+y1)/2, steps=4); pg.mouse.move(x1, y1, steps=4); pg.mouse.up(); pg.wait_for_timeout(200)
est = lambda pg: json.loads(pg.evaluate("localStorage.getItem('planta-reforma-v1')"))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1300, 'height': 850}); pg.set_default_timeout(4000)
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.route('**/*', route); pg.goto('file://' + PAGE)
    for nome, v, k in (('sobreposta', W('v', 2, 6, 10, 6), 'parede'), ('ponta com ponta', W('v', 7, 6, 12, 6), 'parede'), ('muro com muro', W('v', 2, 6, 10, 6, 'muro'), 'muro')):
        load(pg, [W('x', 3, 3, 7, 3, k), v], ops=[PORTA] if k == 'parede' else [])
        drag(pg, (5.5, 3), (5.5, 6))
        ok(pg.is_visible('#tst') and 'Unir' in pg.inner_text('#tst') and len(est(pg)['walls']) == 2, f'{nome}: pergunta antes de unir')
        if nome == 'sobreposta': pg.screenshot(path=OUT + 'unir.png')
        pg.click('#tst button'); pg.wait_for_timeout(150); s = est(pg); w = s['walls'][0]
        fim = 12 if v['x2'] == 12 else 10; ini = 3 if fim == 12 else 2
        ok(len(s['walls']) == 1 and abs(min(w['x1'], w['x2']) - ini) < .02 and abs(max(w['x1'], w['x2']) - fim) < .02, f'{nome}: virou uma parede só de {ini} a {fim}')
        if k == 'parede': o = s['ops'][0]; ok(abs(min(w['x1'], w['x2']) + o['off'] - 4) < .02 and o['wall'] == w['id'], f'{nome}: a porta fica no mesmo lugar')
        pg.keyboard.press('Control+z'); pg.wait_for_timeout(100); ok(len(est(pg)['walls']) == 2, f'{nome}: dá para desfazer')
    load(pg, [W('x', 3, 3, 7, 3), W('v', 2, 6, 10, 6)]); drag(pg, (5, 3), (5, 4.5)); ok(pg.is_hidden('#tst'), 'longe de outra parede não pergunta')
    load(pg, [W('x', 3, 3, 7, 3), W('v', 2, 6, 10, 6, 'muro')]); drag(pg, (5, 3), (5, 6)); ok(pg.is_hidden('#tst'), 'parede com muro não une')
    salas = [R('A', 2, 2, 3, 3), R('B', 8, 2, 3, 3)], box('a', 2, 2, 3, 3) + box('b', 8, 2, 3, 3)
    for unir in (True, False):
        load(pg, salas[1], salas[0]); drag(pg, (9.5, 2.6), (6.6, 2.7))
        ok(pg.is_visible('#oJoin'), 'cômodo encostado: quadro oferece unir')
        if not unir: pg.click('#oJoin')
        pg.click('#rotd [data-r=ok]'); pg.wait_for_timeout(150); n = len(est(pg)['walls']); ok(n == (5 if unir else 8), f'unir={unir}: {n} paredes')
    load(pg, salas[1], salas[0]); drag(pg, (9.5, 2.6), (12, 2.6)); ok(pg.is_hidden('#oJoin'), 'cômodo solto longe: não oferece unir')
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
