import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import route, w2s, PAGE  # noqa

errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)

def sel(pg):
    return pg.evaluate("""(()=>{const s=document.querySelector('#side b');return s?s.textContent:''})()""")

def tap_case(pg, tap, x, y, esperado, msg):
    pg.evaluate("document.querySelector('[data-a=close]')&&document.querySelector('[data-a=close]').click()")
    sx, sy = w2s(pg, x, y)
    tap(sx, sy); pg.wait_for_timeout(120)
    pg.wait_for_timeout(450)
    s = sel(pg)
    ok(s == esperado, f"{msg}: selecionou '{s}' (esperado '{esperado}')")

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, ctxargs in [('iPhone', dict(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True)),
                          ('Mac', dict(viewport={'width': 1280, 'height': 800}))]:
        ctx = b.new_context(**ctxargs); pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
        pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')"); pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(500)
        if nome == 'iPhone':
            tap = lambda x, y: pg.touchscreen.tap(x, y)
        else:
            def tap(x, y):
                pg.mouse.click(x, y)
        print('--', nome)
        tap_case(pg, tap, 5, 6.2, 'Parede', 'borda de cima da suíte -> parede')
        tap_case(pg, tap, 5, 8.45, 'Parede', 'borda de baixo da suíte -> parede')
        tap_case(pg, tap, 5.74, 8.45, 'Janela', 'borda da suíte na janela -> janela')
        tap_case(pg, tap, 5, 7.3, 'Cômodo', 'centro da suíte -> cômodo')
        tap_case(pg, tap, 7.75, 3.8, 'Porta de correr', 'borda da sala na porta de correr -> porta')
        tap_case(pg, tap, 12, 5.68, 'Parede', 'borda de baixo da circulação -> parede')
        tap_case(pg, tap, 12.6, 4.9, 'Cômodo', 'centro da circulação -> cômodo')
        # fluxo completo no iPhone: toca na borda, toca de novo e arrasta
        if nome == 'iPhone':
            # toque "perdido" (sem pointerup) não pode virar zoom no toque seguinte
            sx, sy = w2s(pg, 5, 7.3)
            pg.evaluate("""([x,y])=>{document.querySelector('#svg').dispatchEvent(new PointerEvent('pointerdown',{pointerId:77,isPrimary:true,pointerType:'touch',clientX:x,clientY:y,bubbles:true}))}""", [sx, sy])
            antes = pg.evaluate("document.querySelector('#svg>g').getAttribute('transform')")
            tap_case(pg, tap, 5, 6.2, 'Parede', 'depois de toque perdido, toque na borda -> parede')
            depois = pg.evaluate("document.querySelector('#svg>g').getAttribute('transform')")
            ok(antes == depois, 'toque perdido não causou zoom')
            # fluxo: toca na borda, toca de novo e arrasta 0,5 m -> parede move
            sx, sy = w2s(pg, 5, 6.2); ex, ey = w2s(pg, 5, 6.7)
            pg.evaluate("""([x,y,ex,ey])=>{const s=document.querySelector('#svg');const ev=(t,X,Y)=>(t==='pointerdown'?s:window).dispatchEvent(new PointerEvent(t,{pointerId:9,isPrimary:true,pointerType:'touch',clientX:X,clientY:Y,bubbles:true}));
              ev('pointerdown',x,y);for(let i=1;i<=6;i++)ev('pointermove',x+(ex-x)*i/6,y+(ey-y)*i/6);ev('pointerup',ex,ey)}""", [sx, sy, ex, ey])
            y1 = pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1')).walls.find(w=>w.id==='a3').y1")
            ok(abs(y1 - 6.425) < 1e-6, f'parede da borda arrastada por toque (y={y1})')
        ctx.close()
    b.close()
print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
