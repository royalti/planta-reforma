# Foto realista: senha, espera, resultado, erros e cancelamento (serviço simulado; o real é testado em test_worker.mjs).
import sys, os, io, json, threading, functools, http.server
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'tests', 'out') + '/'
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m, flush=True)
    if not c: errs.append(m)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT + '/dist/webapp')); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/'
buf = io.BytesIO(); Image.new('RGB', (768, 1360), (180, 120, 60)).save(buf, 'JPEG'); FOTO = buf.getvalue()
K = 'planta-reforma-v1-senha-foto'; ped = []; modo = ['ok']
def api(r):
    q = r.request; ped.append(q)
    if modo[0] == 'espera': return
    if q.headers.get('x-senha') != 'minha%20senha%20%C3%A7': r.fulfill(status=401, json={'erro': 'Senha incorreta.'})
    elif modo[0] == 'cota': r.fulfill(status=429, json={'erro': 'A cota grátis de hoje acabou. Ela volta às 21h.'})
    elif modo[0] == 'rede': r.abort()
    else: r.fulfill(body=FOTO, content_type='image/jpeg')
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    cx = b.new_context(viewport={'width': 390, 'height': 780}, has_touch=True, is_mobile=True, service_workers='block', accept_downloads=True); pg = cx.new_page(); pg.set_default_timeout(25000)
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.route('**/fonts.*/**', lambda r: r.fulfill(body='')); pg.route('**/api/foto*', api)
    pg.goto(URL); pg.wait_for_timeout(500); planta = pg.evaluate("localStorage.getItem('planta-reforma-v1-proposta3')")
    pg.evaluate("setMode('3d')"); pg.click('#tourb'); pg.wait_for_function('tourInfo()', polling=200)
    B = [pg.locator(s).bounding_box() for s in ('#trPlay', '#trVel', '#trFree', '#trFoto')]
    ok(all(z['x'] >= 0 and z['x'] + z['width'] <= 390 for z in B) and len({round(z['y']) for z in B}) == 1, 'botão Foto cabe na barra do iPhone')
    parte = sys.argv[1] if len(sys.argv) > 1 else 'tudo'
    if parte in ('tudo', 'senha'):
        pg.click('#trFoto'); ok(pg.is_visible('#ftSenha') and not ped and not pg.evaluate('tourInfo().play'), 'primeira vez: pausa o voo e pede a senha antes de enviar')
        ok('Cloudflare' in pg.inner_text('#fotod'), 'avisa para onde a imagem vai')
        pg.click('#ftOk'); ok(not ped, 'senha vazia não envia nada')
        pg.fill('#ftSenha', 'errada'); pg.click('#ftOk'); pg.wait_for_selector('#ftSenha'); pg.wait_for_timeout(200)
        ok('Senha incorreta' in pg.inner_text('#fotod') and pg.evaluate(f"localStorage.getItem('{K}')") is None, 'senha errada: avisa, pede de novo e não guarda')
        pg.fill('#ftSenha', ''); pg.type('#ftSenha', 'minha senha ç'); ok(pg.input_value('#ftSenha') == 'minha senha ç' and not pg.evaluate('tourInfo().play'), 'digitar espaço na senha não mexe no voo')
        pg.press('#ftSenha', 'Enter'); pg.wait_for_selector('#ftImg'); q = ped[-1]; im = Image.open(io.BytesIO(q.post_data_buffer))
        ok(im.format == 'JPEG' and max(im.size) < 512 and abs(im.width / im.height - .5) < .02, f'envia o ângulo da tela, pequeno e na mesma proporção {im.size}')
        px = im.convert('L').getextrema(); ok(px[1] - px[0] > 60, 'a imagem enviada é a cena 3D, não um quadro vazio')
        from urllib.parse import urlparse, parse_qs
        a = {k: v[0] for k, v in parse_qs(urlparse(q.url).query).items()}; ok(a['amb'] in ('interno', 'externo') and int(a['w']) % 16 == 0 and int(a['w']) * int(a['h']) <= 1048576 and 'senha' not in q.url, 'pede em alta resolução e não põe a senha no endereço')
        ok(pg.evaluate("document.querySelector('#ftImg').naturalWidth") == 768 and pg.evaluate(f"localStorage.getItem('{K}')") == 'minha senha ç', 'mostra a foto e guarda a senha no aparelho')
        pg.evaluate("Object.defineProperty(navigator,'canShare',{value:()=>false,configurable:true})")
        with pg.expect_download() as d: pg.click('#ftSave')
        ok(d.value.suggested_filename.endswith('.jpg'), 'Salvar baixa um .jpg'); pg.click('#ftX'); ok(pg.is_hidden('#fotod') and pg.evaluate('!!tourInfo()'), 'Fechar volta ao passeio')
    if parte in ('tudo', 'erros'):
        pg.evaluate(f"localStorage.setItem('{K}','minha senha ç')"); modo[0] = 'ok'
        n = len(ped); pg.click('#trFoto'); pg.wait_for_selector('#ftImg'); ok(len(ped) == n + 1, 'da segunda vez não pede a senha'); pg.click('#ftX')
        modo[0] = 'cota'; pg.click('#trFoto'); pg.wait_for_selector('#ftOk'); ok('21h' in pg.inner_text('#fotod') and pg.locator('#ftSenha').count() == 0, 'cota esgotada: explica e mantém a senha'); pg.click('#ftX')
        modo[0] = 'rede'; pg.click('#trFoto'); pg.wait_for_selector('#ftOk'); ok('internet' in pg.inner_text('#fotod'), 'sem internet: avisa')
        modo[0] = 'ok'; pg.click('#ftOk'); pg.wait_for_selector('#ftImg'); ok(True, 'Tentar de novo funciona'); pg.click('#ftX')
        modo[0] = 'espera'; pg.click('#trFoto'); pg.wait_for_timeout(300); ok(pg.locator('#fotod .gira').count() == 1, 'mostra que está gerando'); pg.click('#ftX'); pg.wait_for_timeout(200)
        ok(pg.is_hidden('#fotod'), 'dá para cancelar a espera')
        pg.click('#trFree'); pg.wait_for_timeout(200); modo[0] = 'ok'; pg.click('#trFoto'); pg.wait_for_selector('#ftImg'); ok(True, 'também funciona no voo livre'); pg.click('#ftX'); pg.click('#trX')
    ok(pg.evaluate("localStorage.getItem('planta-reforma-v1-proposta3')") == planta, 'a foto não altera a planta')
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
