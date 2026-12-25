# Tour 3D ao vivo: rota (sem atravessar parede, altura sob as portas), passeio completo, voo livre com colisão e saída.
import sys, os, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, OUT, route
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m, flush=True)
    if not c: errs.append(m)
ANDA = "async([n,q])=>{const f=new Function('t','return '+q);for(let i=0;i<n;i++){if(tourInfo().wait)await new Promise(r=>setTimeout(r,60));tourStep(.1);const t=tourInfo();if(!t.ok&&t.h<3.1&&!t.free)return 'bloqueado em '+t.x+','+t.y;if(f(t))return t}return null}"
info = lambda pg: pg.evaluate("tourInfo()")
def W(i, a, b, c, d): return dict(id=i, x1=a, y1=b, x2=c, y2=d, t=.15, h=3, kind='parede')
R = lambda i, x, y, w, h: dict(id=i, name=i, kind='intimo', x=x, y=y, w=w, h=h)
# A e B ligados por porta; C fechado
CASA = dict(v=1, kit=1, rooms=[R('A', 2, 2, 4, 4), R('B', 6, 2, 4, 4), R('C', 10, 2, 4, 4)], cols=[], objs=[],
  walls=[W('t', 2, 2, 14, 2), W('b', 2, 6, 14, 6), W('l', 2, 2, 2, 6), W('m', 6, 2, 6, 6), W('n', 10, 2, 10, 6), W('r', 14, 2, 14, 6)],
  ops=[dict(id='p1', wall='m', type='porta', off=2, w=.8, h=2.1, sill=0, side=1, flip=False, fix=0), dict(id='p0', wall='l', type='porta', off=2, w=.9, h=2.1, sill=0, side=1, flip=False, fix=0)])
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    # https como no app real: em file:// o Chromium de teste às vezes não entrega as gravações do localStorage
    URL = 'https://planta.test/'
    def rt(r):
        if r.request.url == URL: r.fulfill(body=open(PAGE).read(), content_type='text/html')
        else: route(r)
    def nova(w, h, ver=None, dados=None, **k):
        cx = b.new_context(viewport={'width': w, 'height': h}, **k); pg = cx.new_page(); pg.set_default_timeout(25000); pg.on('pageerror', lambda e: errs.append(str(e))); pg.route('**/*', rt)
        pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver')){localStorage.setItem('planta-reforma-v1-ver',%s);%s}" % (json.dumps(ver or 'proposta3'), "localStorage.setItem('planta-reforma-v1',%s)" % json.dumps(json.dumps(dados)) if dados else ''))
        pg.goto(URL); pg.wait_for_timeout(300); return pg
    def abre(pg):
        pg.evaluate("setMode('3d')"); pg.click('#tourb'); pg.wait_for_function('tourInfo()', polling=200)
    qual = sys.argv[1] if len(sys.argv) > 1 else 'tudo'
    if qual in ('tudo', 'rota'):
        for v in ('proposta3', 'p2', 'p3', 'atual'):
            pg = nova(300, 200, v)
            r = pg.evaluate("()=>{const P=tourPlan();return P.legs.map(l=>({n:l.stops.length,pts:l.pts.map(p=>[p.x,p.y,p.h,p.c,P.N.ok[P.N.at(p.x,p.y)]])}))}")
            pts = [q for l in r for q in l['pts']]
            ok(sum(l['n'] for l in r) >= 10 and all(q[4] for q in pts), f"{v}: {sum(l['n'] for l in r)} paradas e nenhum ponto dentro de parede")
            ok(all(q[2] <= q[3] + 1e-6 and q[2] >= 1.1 for q in pts), f'{v}: altura sempre abaixo do vão das portas e tetos')
            salto = max([((a[0]-c[0])**2 + (a[1]-c[1])**2) ** .5 for l in r for a, c in zip(l['pts'], l['pts'][1:])] or [0])
            ok(salto < .3, f'{v}: movimento contínuo, sem saltos ({salto:.2f} m)'); pg.context.close()
    if qual in ('tudo', 'voo'):
        pg = nova(320, 480, 'atual', CASA, has_touch=True); antes = pg.evaluate("localStorage.getItem('planta-reforma-v1')")
        abre(pg); i = info(pg); L = [l['stops'] for l in i['legs']]
        ok(pg.is_visible('#trPlay') and pg.is_hidden('.c3') and pg.is_hidden('#joy'), 'tour abre em tela cheia com os controles')
        ok(L[0] == ['A', 'B'] and L[1] == ['C'], f'visita A e B pela porta; C, sem porta, entra num trecho separado ({L})')
        r = pg.evaluate(ANDA, [3000, "t.room==='B'"]); ok(isinstance(r, dict), f'chega ao B sem encostar em nada ({r if not isinstance(r, dict) else "ok"})')
        pg.click('#trPlay'); a = info(pg); pg.evaluate("for(let i=0;i<20;i++)tourStep(.1)"); c = info(pg); ok(a['x'] == c['x'] and a['y'] == c['y'] and pg.inner_text('#trPlay').endswith('Continuar'), 'Pausar congela o drone')
        pg.click('#trPlay'); r = pg.evaluate(ANDA, [6000, 't.fim']); ok(isinstance(r, dict) and r['room'] == 'C', 'o passeio termina no último cômodo'); ok('Rever' in pg.inner_text('#trPlay'), 'no fim oferece Rever')
        pg.click('#trFree'); ok(pg.is_visible('#joy') and pg.is_visible('#trUp') and pg.is_hidden('#trPlay'), 'Voo livre mostra joystick e subir/descer')
        pg.keyboard.down('w'); pg.wait_for_function("tourInfo().free"); pg.evaluate("for(let i=0;i<150;i++)tourStep(.1)"); pg.keyboard.up('w'); c = info(pg)
        ok(10 < c['x'] < 14 and 2 < c['y'] < 6 and c['ok'], f"não atravessa parede em voo livre ({c['x']:.2f}, {c['y']:.2f})")
        x0 = c['yaw']; q = pg.locator('#three').bounding_box(); pg.mouse.move(150, 150); pg.mouse.down(); pg.mouse.move(210, 150, steps=3); pg.mouse.up(); ok(abs(info(pg)['yaw'] - x0) > .1, 'arrastar a tela gira o olhar')
        pg.keyboard.down('e'); pg.evaluate("for(let i=0;i<30;i++)tourStep(.1)"); pg.keyboard.up('e'); ok(info(pg)['h'] > 3.5, 'sobe acima das paredes')
        pg.keyboard.down('w'); pg.evaluate("for(let i=0;i<15;i++)tourStep(.1)"); pg.keyboard.up('w'); c = info(pg); ok(((c['x']-12)**2 + (c['y']-4)**2) ** .5 > 2, 'acima das paredes voa livre')
        pg.click('#trX'); pg.wait_for_timeout(200); ok(info(pg) is None and pg.is_hidden('#tour') and pg.is_visible('.c3'), 'sair volta para o 3D normal')
        ok(pg.evaluate("localStorage.getItem('planta-reforma-v1')") == antes, 'o tour não altera a planta'); pg.context.close()
    if qual in ('tudo', 'ui'):
        vazio = dict(CASA, rooms=[], walls=[], ops=[]); pg = nova(320, 300, 'atual', vazio); pg.evaluate("setMode('3d')"); pg.click('#tourb'); pg.wait_for_timeout(900)
        ok(info(pg) is None and 'Crie um cômodo' in pg.inner_text('#hint'), 'planta vazia: explica em vez de quebrar'); pg.context.close()
        pg = nova(390, 780, 'atual', CASA, has_touch=True, is_mobile=True); pg.evaluate("setMode('3d')"); pg.click('#real', force=True); pg.wait_for_timeout(200); ok(not pg.is_checked('#real'), 'dá para desligar o realista')
        pg.click('#tourb'); pg.wait_for_function('tourInfo()', polling=200); pg.click('#trFree'); pg.wait_for_timeout(300); J = pg.locator('#joy').bounding_box(); B = [pg.locator(s).bounding_box() for s in ('#trUp', '#trDn', '#trVel', '#trFree')]
        ok(J['x'] >= 0 and all(z['x'] + z['width'] <= 390 and z['y'] + z['height'] <= 780 for z in B) and J['y'] + J['height'] <= B[2]['y'], 'controles cabem no iPhone sem se sobrepor')
        pg.screenshot(path=OUT + 'tour_livre.png'); pg.context.close()
    if qual in ('tudo', 'camera'):
        import math
        for nome, w, h, minh in (('iPhone em pé', 390, 844, 58), ('iPhone deitado', 844, 390, 95)):
            pg = nova(w, h, 'atual', CASA); abre(pg); i = info(pg); hz = math.degrees(2 * math.atan(math.tan(math.radians(i['fov']) / 2) * w / h))
            ok(hz >= minh and i['fov'] <= 106, f'{nome}: ângulo aberto ({hz:.0f}° de largura)')
            r = pg.evaluate("async()=>{const a=[];for(let i=0;i<900&&!tourInfo().fim;i++){if(tourInfo().wait)await new Promise(r=>setTimeout(r,60));tourStep(.1);a.push(tourInfo().pitch*180/Math.PI)}return [Math.min(...a),Math.max(...a)]}")
            ok(-30 <= r[0] and r[1] <= -10, f'{nome}: câmera sempre inclinada de 10 a 30 graus para baixo ({-r[1]:.0f} a {-r[0]:.0f})')
            t = pg.evaluate("tourInfo().fov/2+tourInfo().pitch*180/Math.PI"); ok(t > 20, f'{nome}: ainda mostra um pouco do teto ({t:.0f}° acima do horizonte)'); pg.context.close()
    if qual in ('tudo', 'caminho'):
        from test_planta_helpers import w2s
        pg = nova(900, 700, 'atual', CASA); base = lambda: pg.evaluate("localStorage.getItem('planta-reforma-v1')"); antes = base()
        def risca(pts):
            q = [w2s(pg, *a) for a in pts]; pg.mouse.move(*q[0]); pg.mouse.down()
            for a in q[1:]: pg.mouse.move(*a, steps=8)
            pg.mouse.up(); pg.wait_for_timeout(120)
        def voa():
            pg.click('#rtGo'); pg.wait_for_function('tourInfo()', polling=200); return info(pg)
        perto = lambda i, a: min(((q[0]-a[0])**2 + (q[1]-a[1])**2) ** .5 for l in i['legs'] for q in l['pts'])
        pg.wait_for_timeout(300)  # a dica de abertura aparece aos 400 ms
        pg.click('[data-tool=rota]'); ok('Deslize o dedo' in pg.inner_text('#hint') and pg.is_disabled('#rtGo'), 'ferramenta Drone explica o gesto e só voa depois do desenho')
        risca([(3, 2.8), (3, 5.2), (5.2, 5.2)]); ok(pg.locator('#svg .rota').count() == 1 and pg.is_enabled('#rtGo'), 'o caminho aparece desenhado na planta')
        i = voa(); ok(len(i['legs']) == 1 and all(perto(i, a) < .35 for a in ((3, 2.9), (3, 4), (4, 5.2), (5.1, 5.2))), 'o drone segue o traço do dedo'); a = i['legs'][0]['pts']
        ok(abs(a[0][1] - 2.8) < .3 and abs(a[-1][0] - 5.2) < .3, 'voa do começo para o fim do traço')
        r = pg.evaluate(ANDA, [3000, 't.fim']); ok(isinstance(r, dict) and abs(r['x'] - 5.2) < .3, f'termina onde o dedo parou ({r if not isinstance(r, dict) else "ok"})')
        pg.click('#trX'); pg.wait_for_timeout(200); ok(pg.is_visible('#v2d') and pg.locator('#svg .rota').count() == 1, 'fechar volta para a planta com o caminho')
        risca([(3, 5.2), (3, 3), (8, 3)]); i = voa(); q = [z for z in i['legs'][0]['pts'] if abs(z[0] - 6) < .15]
        ok(len(i['legs']) == 1 and all(z[4] for l in i['legs'] for z in l['pts']) and all(abs(z[1] - 4) < .4 for z in q), 'traço que cruza a parede é desviado pela porta'); pg.click('#trX'); pg.wait_for_timeout(200)
        risca([(8, 3), (8, 5)]); i = voa(); ok(perto(i, (3, 5)) < .4 and perto(i, (8, 5)) < .35, 'começar na ponta continua o mesmo caminho'); pg.click('#trX'); pg.wait_for_timeout(200)
        risca([(4, 4), (8, 4), (12, 4)]); ok('sem porta' in pg.inner_text('#hint').lower(), 'avisa quando não há porta no trecho'); i = voa(); ok(len(i['legs']) == 2 and perto(i, (3, 5)) > .8, 'sem porta: corta a cena; traço novo substitui o antigo'); pg.click('#trX'); pg.wait_for_timeout(200)
        ok(base() == antes, 'desenhar o caminho não altera a planta')
        pg.reload(); pg.wait_for_timeout(300); pg.click('[data-tool=rota]'); ok(pg.locator('#svg .rota').count() == 1, 'o caminho continua salvo ao reabrir')
        pg.evaluate("setMode('3d')"); ok(pg.is_visible('#tourm'), 'no 3D também dá para voar o meu caminho'); pg.evaluate("setMode('2d')")
        pg.click('#rtX'); ok(pg.locator('#svg .rota').count() == 0 and pg.is_disabled('#rtGo'), 'Limpar apaga o caminho'); pg.context.close()
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
