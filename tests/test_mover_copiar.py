# Soltar cômodo: quadro sempre abre; Mover/Criar cópia; paredes sobrepostas são cortadas; móveis acompanham.
import sys, os, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, route, w2s
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
def W(i, a, b, c, d): return dict(id=i, x1=a, y1=b, x2=c, y2=d, t=.15, h=3, kind='parede')
PROJ = dict(v=1, rooms=[dict(id='a', name='Quarto', kind='intimo', x=0, y=0, w=3, h=3)],
            walls=[W('n', 0, 0, 3, 0), W('s', 0, 3, 3, 3), W('l', 0, 0, 0, 3), W('e', 3, 0, 3, 3), W('x', 5, 6, 13, 6)],
            ops=[], objs=[dict(id='j1', type='mesa', x=1.5, y=1.5, w=1, d=1, a=0, n=6)], cols=[])
def carrega(pg):
    pg.click('[data-a=menu]'); pg.fill('#imp', json.dumps(PROJ)); pg.click('[data-m=imp]'); pg.wait_for_timeout(500)
def est(pg):
    return pg.evaluate("(()=>{const v=localStorage.getItem('planta-reforma-v1-ver')||'proposta3';return JSON.parse(localStorage.getItem('planta-reforma-v1-'+v))})()")
def arrasta(pg):
    (x0, y0), (x1, y1) = w2s(pg, 1.5, .8), w2s(pg, 7.5, 5.3)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, steps=6); pg.mouse.move(x1, y1, steps=6); pg.mouse.up(); pg.wait_for_timeout(400)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1200, 'height': 800}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#hint').classList.remove('on')")
    carrega(pg)
    pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(200)
    # --- mover ---
    arrasta(pg)
    ok(pg.is_hidden('#rotKeep') and pg.is_hidden('#rotDirs'), 'sem porta para soldar, não mostra opções de giro')
    ok(pg.is_visible('#rotd'), 'o quadro abre sempre ao soltar o cômodo (mesmo sem encostar em nada)')
    ok(pg.is_visible('#mvseg') and pg.evaluate("document.querySelector('#mvseg .on').dataset.mv") == 'move', 'tem a opção Mover/Criar cópia, com Mover marcado')
    pg.click('#rotd [data-r=ok]'); pg.wait_for_timeout(400)
    s = est(pg); r = s['rooms'][0]
    ok(len(s['rooms']) == 1 and r['x'] > 5, f"mover: um cômodo só, no novo lugar (x={r['x']})")
    ok(abs(s['objs'][0]['x'] - (r['x'] + 1.5)) < .01, 'mover: o móvel acompanha o cômodo')
    xs = [w for w in s['walls'] if abs(w['y1'] - 6) < .01 and abs(w['y2'] - 6) < .01]
    dentro = [w for w in xs if min(w['x1'], w['x2']) < r['x'] + r['w'] - .1 and max(w['x1'], w['x2']) > r['x'] + .1]
    ok(len(xs) >= 2 and not dentro, f"parede que atravessava foi cortada nas bordas do cômodo ({len(xs)} trechos, {len(dentro)} dentro)")
    # --- cancelar ---
    pg.keyboard.press('Control+z'); pg.wait_for_timeout(300)
    arrasta(pg) if est(pg)['rooms'][0]['x'] < 1 else None
    pg.click('#rotd [data-r=cancel]'); pg.wait_for_timeout(300)
    ok(est(pg)['rooms'][0]['x'] < 1 and pg.is_hidden('#rotd'), 'cancelar deixa tudo como estava')
    # --- copiar ---
    arrasta(pg)
    pg.click('#mvseg [data-mv=copy]'); pg.click('#rotd [data-r=ok]'); pg.wait_for_timeout(400)
    s = est(pg)
    ok(len(s['rooms']) == 2, f"copiar: ficam 2 cômodos ({len(s['rooms'])})")
    orig = next(r for r in s['rooms'] if r['id'] == 'a'); cp = next(r for r in s['rooms'] if r['id'] != 'a')
    ok(orig['x'] == 0 and cp['x'] > 5, 'copiar: o original fica e a cópia nasce no novo lugar')
    ok(len(s['objs']) == 2 and any(abs(o['x'] - 1.5) < .01 for o in s['objs']) and any(abs(o['x'] - (cp['x'] + 1.5)) < .01 for o in s['objs']), 'copiar: móvel original fica e a cópia leva o dela')
    ok(len({w['id'] for w in s['walls']}) == len(s['walls']), 'copiar: ids de parede únicos')
    ok(sum(1 for w in s['walls'] if w['x1'] == 0 or w['x2'] == 0) >= 3, 'copiar: paredes do original continuam no lugar')
    # --- não destruir paredes que não foram sobrepostas agora ---
    def carrega2(rooms, walls):
        global PROJ
        PROJ = dict(v=1, rooms=rooms, walls=walls, ops=[], objs=[], cols=[]); carrega(pg); pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(200)
    def solta(a, c):
        (x0, y0), (x1, y1) = w2s(pg, *a), w2s(pg, *c)
        pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move((x0 + x1) / 2, (y0 + y1) / 2, steps=6); pg.mouse.move(x1, y1, steps=6); pg.mouse.up(); pg.wait_for_timeout(300)
        pg.click('#rotd [data-r=ok]'); pg.wait_for_timeout(300)
    q = dict(id='a', name='Sala', kind='social', x=0, y=0, w=4, h=4)
    carrega2([q], [W('n', 0, 0, 4, 0), W('s', 0, 4, 4, 4), W('l', 0, 0, 0, 4), W('e', 4, 0, 4, 4), W('div', 2, 0, 2, 3), W('far', 12, 9, 13, 9)])
    solta((1, 3.5), (1.5, 3.5))
    ok(any(w['id'] == 'div' and abs(w['y2'] - w['y1']) > 2.9 for w in est(pg)['walls']), 'divisória interna não é apagada ao mover pouco o cômodo')
    for kind in ('externo', 'toldo'):
        carrega2([dict(id='a', name='Terreno', kind=kind, x=0, y=0, w=5, h=5)], [W('k', 7, 2, 9, 2), W('far', 14, 9, 15, 9)])
        solta((2, 4), (7.5, 4))
        s = est(pg)
        ok(s['rooms'][0]['x'] > 4 and any(w['id'] == 'k' for w in s['walls']), f'área aberta ({s["rooms"][0]["kind"]}) movida sobre a casa não apaga paredes')
    # --- fechar o app com o quadro aberto não perde o movimento ---
    PROJ = dict(v=1, rooms=[q], walls=[W('n', 0, 0, 4, 0), W('far', 12, 9, 13, 9)], ops=[], objs=[], cols=[]); carrega(pg); pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(200)
    (x0, y0), (x1, y1) = w2s(pg, 1, 2), w2s(pg, 6, 4)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move(x1, y1, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    ok(pg.is_visible('#rotd'), 'quadro aberto antes de fechar'); pg.reload(); pg.wait_for_timeout(500)
    ok(est(pg)['rooms'][0]['x'] > 4, 'fechar com o quadro aberto guarda o movimento')
    pg.set_viewport_size({'width': 390, 'height': 780}); pg.wait_for_timeout(300); pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(200)
    r = est(pg)['rooms'][0]; (x0, y0), (x1, y1) = w2s(pg, r['x'] + 1, r['y'] + 2), w2s(pg, r['x'] + 2, r['y'] + 2)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move(x1, y1, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'mover_mobile.png'))
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
