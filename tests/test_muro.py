# Ferramenta Parede: seletor Parede | Muro define o tipo da parede desenhada.
import sys, os, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, route, w2s
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
import re
def novas(pg, antes):
    # paredes desenhadas na sessão têm id 'w'+tempo; as originais usam ids curtos (m1, w3...)
    st = json.loads(pg.evaluate("localStorage.getItem('planta-reforma-v1-proposta3')") or '{}')
    return [w for w in st.get('walls', []) if re.fullmatch(r'w[a-z0-9]{8,}', w['id']) and w['id'] not in antes]
def ids(pg):
    st = json.loads(pg.evaluate("localStorage.getItem('planta-reforma-v1-proposta3')") or '{"walls":[]}')
    return {w['id'] for w in st['walls']}
def desenha(pg, a, b):
    (x0, y0), (x1, y1) = w2s(pg, *a), w2s(pg, *b)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move((x0 + x1) / 2, y0, steps=4); pg.mouse.move(x1, y0, steps=4); pg.mouse.up(); pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1200, 'height': 800}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#hint').classList.remove('on')")
    ok(not pg.is_visible('#wk'), 'seletor Parede/Muro escondido fora da ferramenta Parede')
    pg.click('[data-tool=parede]'); pg.wait_for_timeout(200)
    ok(pg.is_visible('#wk'), 'seletor aparece com a ferramenta Parede')
    ok(pg.evaluate("document.querySelector('#wk .on').dataset.wk") == 'parede', 'Parede vem marcado por padrão')
    pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(200)
    a0 = ids(pg)
    desenha(pg, (3.0, 3.0), (5.0, 3.0))
    n = novas(pg, a0)
    ok(len(n) == 1 and n[0]['kind'] == 'parede', f'desenha parede comum: {[(w["kind"]) for w in n]}')
    pg.click('#wk [data-wk=muro]'); pg.wait_for_timeout(100)
    ok(pg.evaluate("document.querySelector('#wk .on').dataset.wk") == 'muro', 'Muro fica marcado')
    a1 = ids(pg)
    desenha(pg, (3.0, 4.0), (6.0, 4.0))
    n = novas(pg, a1)
    ok(len(n) == 1 and n[0]['kind'] == 'muro' and n[0]['h'] <= 2.5, f'desenha muro: {[(w["kind"], w["h"]) for w in n]}')
    ok(pg.inner_text('#side').strip().startswith('Muro'), 'painel mostra "Muro" para o muro recém-criado')
    # a escolha é lembrada depois de recarregar
    pg.reload(); pg.wait_for_timeout(700); pg.click('[data-tool=parede]'); pg.wait_for_timeout(150)
    ok(pg.evaluate("document.querySelector('#wk .on').dataset.wk") == 'muro', 'escolha Muro lembrada após recarregar')
    pg.click('[data-tool=sel]'); pg.wait_for_timeout(150)
    ok(not pg.is_visible('#wk'), 'seletor some ao voltar para Selecionar')
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
