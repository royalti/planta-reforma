import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, w2s, PAGE  # noqa

errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)

JS_EV = """([t,x,y,id,pt])=>{const s=document.querySelector('#svg');(t==='pointerdown'?s:window).dispatchEvent(new PointerEvent(t,{pointerId:id,isPrimary:true,pointerType:pt,clientX:x,clientY:y,bubbles:true,button:0}))}"""

def st(pg): return pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1'))")
def ev(pg, t, x, y, id=1, pt='touch'): pg.evaluate(JS_EV, [t, x, y, id, pt])
def hold(pg, wx, wy, ms=1150, pt='touch'):
    x, y = w2s(pg, wx, wy); ev(pg, 'pointerdown', x, y, 11, pt); pg.wait_for_timeout(ms); ev(pg, 'pointerup', x, y, 11, pt); pg.wait_for_timeout(50)
def dtap(pg, wx, wy, pt='touch'):
    x, y = w2s(pg, wx, wy)
    for i in (21, 22):
        ev(pg, 'pointerdown', x, y, i, pt); ev(pg, 'pointerup', x, y, i, pt); pg.wait_for_timeout(120)
def selname(pg): return pg.evaluate("(()=>{const s=document.querySelector('#side b');return s?s.textContent:''})()")

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    for nome, args, pt in [('iPhone', dict(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True), 'touch'),
                           ('Mac', dict(viewport={'width': 1280, 'height': 800}), 'mouse')]:
        print('--', nome)
        ctx = b.new_context(**args); pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
        pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')"); pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(500)
        n0 = len(st(pg)['walls']) if st(pg) else 21

        # 1) trecho vazio entre a sala e a circ. da suíte (x 7,57–8,94, borda y=5,85)
        hold(pg, 8.2, 5.78, pt=pt)
        s = st(pg); w = s['walls'][-1]; sala = [r for r in s['rooms'] if r['id'] == 'r4'][0]
        ok(len(s['walls']) == n0 + 1, f'{nome}: toque longo criou parede ({len(s["walls"])})')
        ok(abs(w['y1'] - 5.85) < 1e-6 and abs(w['x1'] - 7.57) < 1e-6 and abs(w['x2'] - 8.94) < 1e-6, f"{nome}: parede centralizada na borda, só no trecho vazio ({w['x1']}→{w['x2']} y={w['y1']})")
        ok(abs(sala['h'] - 4.82) < 1e-6, f"{nome}: sala não encolheu (parede parcial) h={sala['h']}")
        ok(selname(pg) == 'Parede', f'{nome}: parede nova selecionada')

        # 2) borda inteira vazia: lado direito da Área livre (x=2,27)
        hold(pg, 2.2, 3.0, pt=pt)
        s = st(pg); w = s['walls'][-1]; al = [r for r in s['rooms'] if r['id'] == 'r1'][0]
        ok(abs(w['x1'] - 2.27) < 1e-6 and abs(w['y1'] - .15) < 1e-6 and abs(w['y2'] - 5.85) < 1e-6, f"{nome}: borda inteira centralizada ({w['x1']}, {w['y1']}→{w['y2']})")
        ok(abs(al['w'] - 2.12) < 1e-6, f"{nome}: área livre mantém o tamanho (w={al['w']})")

        # 3) borda que já tem parede: nada é criado
        n1 = len(st(pg)['walls'])
        hold(pg, 5, 6.1, pt=pt)
        ok(len(st(pg)['walls']) == n1 + 1, f'{nome}: segurar sobre parede existente divide em 2 trechos')
        n1 = len(st(pg)['walls'])
        # 4) toque longo + arrastar cancela
        x, y = w2s(pg, 2.0, 3.0); ev(pg, 'pointerdown', x, y, 12, pt); pg.wait_for_timeout(200)
        ev(pg, 'pointermove', x + 30, y, 12, pt); pg.wait_for_timeout(1100); ev(pg, 'pointerup', x + 30, y, 12, pt)
        ok(len(st(pg)['walls']) == n1, f'{nome}: arrastar cancela o toque longo')

        # 5) duplo toque em ponto livre -> coluna
        dtap(pg, 20.5, 5.0, pt)
        s = st(pg); c = s['cols'][-1] if s['cols'] else None
        ok(c and abs(c['x'] - 20.5) < 1e-6 and abs(c['y'] - 5) < 1e-6 and c['w'] == .17 and c['d'] == .2 and c['a'] == 0, f'{nome}: coluna no ponto {c}')
        ok(selname(pg) == 'Coluna', f'{nome}: coluna selecionada')
        # 6) girar pela haste (60 cm): ponto em (x+0,6, y) -> arrasta até ficar a 90°
        hx, hy = w2s(pg, 20.5 + .6, 5.0); tx, ty = w2s(pg, 20.5, 5.6)
        ev(pg, 'pointerdown', hx, hy, 31, pt)
        for i in range(1, 7): ev(pg, 'pointermove', hx + (tx - hx) * i / 6, hy + (ty - hy) * i / 6, 31, pt)
        ev(pg, 'pointerup', tx, ty, 31, pt)
        ok(st(pg)['cols'][-1]['a'] == 90, f"{nome}: girou pela haste (a={st(pg)['cols'][-1]['a']})")
        # 7) duplo toque sobre parede -> centralizada e alinhada (parede de cima da sala, y=0,955)
        nc = len(st(pg)['cols'])
        dtap(pg, 9.4, 1.0, pt)
        c = st(pg)['cols'][-1]
        ok(len(st(pg)['cols']) == nc + 1 and abs(c['y'] - .955) < 1e-6 and c['a'] == 90, f'{nome}: coluna centralizada na parede {c}')
        # 8) duplo toque em cima de coluna não duplica
        nc = len(st(pg)['cols'])
        dtap(pg, 20.5, 5.0, pt)
        ok(len(st(pg)['cols']) == nc, f'{nome}: duplo toque em coluna existente não duplica')
        # 9) desfazer remove a última coluna
        pg.click('[data-a=undo]')
        ok(len(st(pg)['cols']) == nc - 1, f'{nome}: desfazer remove coluna')
        # 10) 3D com colunas
        pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d'); pg.wait_for_timeout(700)
        pg.screenshot(path=fOUT+'{nome}_3d_col.png'); pg.evaluate("document.body.classList.add('hdr')");pg.click('#b2d')
        pg.screenshot(path=fOUT+'{nome}_2d_col.png')
        ctx.close()
    b.close()
print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
