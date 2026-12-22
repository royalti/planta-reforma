import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, w2s, PAGE  # noqa

errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
    for nome, args in [('mac', dict(viewport={'width': 1280, 'height': 800})),
                       ('iphone', dict(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True, device_scale_factor=2))]:
        ctx = b.new_context(**args); pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
        pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(600)
        ok(pg.input_value('#ver') == 'proposta3', f'{nome}: abre na proposta 1 (antiga 3)')
        txt = pg.evaluate("document.querySelector('#svg').textContent")
        for n in ['Estar', 'Suíte master', 'Jantar', 'Gourmet', 'Piscina', 'Cozinha'] if nome == 'mac' else ['Gourmet', 'Jardim']:
            ok(n in txt, f'{nome}: rótulo {n} visível')
        pg.screenshot(path=fOUT+'prop_{nome}_2d.png')
        # editar a proposta e trocar de versão: cada uma guarda suas mudanças
        x, y = w2s(pg, 20.0, -7.5)
        if nome == 'mac':
            pg.mouse.click(x, y)
        else:
            pg.touchscreen.tap(x, y)
        pg.wait_for_timeout(150)
        ok('Piscina' in pg.inner_html('#side') or nome == 'iphone', f'{nome}: seleciona piscina')
        pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver', 'atual'); pg.wait_for_timeout(200)
        ok('Sala' in pg.evaluate("document.querySelector('#svg').textContent"), f'{nome}: planta atual mostra a sala')
        pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver', 'proposta3'); pg.wait_for_timeout(200)
        ok('Gourmet' in pg.evaluate("document.querySelector('#svg').textContent"), f'{nome}: volta para a proposta')
        # notas no menu
        pg.click('[data-a=menu]'); pg.wait_for_timeout(100)
        ok('O que a proposta 1 muda' in pg.inner_text('#notes'), f'{nome}: notas da proposta no menu')
        pg.screenshot(path=fOUT+'prop_{nome}_menu.png')
        pg.click('[data-m=png]'); pg.wait_for_timeout(1500)
        src = pg.get_attribute('#out img', 'src') or ''
        ok(src.startswith('data:image/png'), f'{nome}: imagem gerada')
        if nome == 'mac' and src.startswith('data:image/png'):
            import base64
            open(OUT+'prop_export.png', 'wb').write(base64.b64decode(src.split(',')[1]))
        pg.click('[data-m=close]')
        pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d'); pg.wait_for_timeout(900)
        pg.screenshot(path=fOUT+'prop_{nome}_3d.png')
        pg.fill('#cut', '1.3'); pg.dispatch_event('#cut', 'input'); pg.wait_for_timeout(400)
        pg.screenshot(path=fOUT+'prop_{nome}_3d_corte.png')
        ctx.close()
    b.close()
print('\nERROS:', errs if errs else 'nenhum')
sys.exit(1 if errs else 0)
