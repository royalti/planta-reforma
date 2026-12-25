# Salvamento visível (aviso "Salvo" / falha) e Lixeira de plantas (excluir com desfazer).
import sys, os, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_planta_helpers import PAGE, route, w2s
errs = []
def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: errs.append(m)
K = 'planta-reforma-v1-'
def desenha(pg, a, b):
    (x0, y0), (x1, y1) = w2s(pg, *a), w2s(pg, *b)
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move((x0 + x1) / 2, y0, steps=4); pg.mouse.move(x1, y0, steps=4); pg.mouse.up(); pg.wait_for_timeout(300)
opts = lambda pg: pg.evaluate("[...document.querySelectorAll('#ver option')].map(o=>o.textContent)")

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1200, 'height': 800}); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', route); pg.goto('file://' + PAGE); pg.wait_for_timeout(700)
    pg.evaluate("document.querySelector('#hint').classList.remove('on')")
    # ---- salvamento visível ----
    pg.click('[data-tool=parede]'); pg.click('.zoom [data-z=fit]'); pg.wait_for_timeout(200)
    desenha(pg, (3.0, 3.0), (5.0, 3.0))
    t = pg.inner_text('#sv')
    ok(pg.evaluate("document.querySelector('#sv').classList.contains('on')") and t.startswith('Salvo'), f'após editar aparece "Salvo ..." ({t!r})')
    pg.wait_for_timeout(3000)
    ok(not pg.evaluate("document.querySelector('#sv').classList.contains('on')"), 'o aviso "Salvo" some sozinho')
    pg.evaluate("(()=>{Storage.prototype.setItem=function(){throw new Error('quota')}})()")
    desenha(pg, (3.0, 4.0), (5.0, 4.0))
    ok(pg.evaluate("document.querySelector('#sv').classList.contains('bad')") and 'Não salvou' in pg.inner_text('#sv'), 'falha ao gravar mostra aviso vermelho')
    pg.reload(); pg.wait_for_timeout(700)
    # ---- lixeira ----
    pg.evaluate("document.querySelector('#hint').classList.remove('on')")
    pg.click('[data-a=menu]'); pg.wait_for_timeout(150)
    ok(pg.is_disabled('#delv'), 'planta fixa (Proposta 1) não pode ser excluída')
    pg.click('[data-m=close]')
    pg.click('[data-a=dupv]'); pg.fill('#dupname', 'Minha cópia'); pg.click('[data-d=ok]'); pg.wait_for_timeout(400)
    ver = pg.evaluate(f"localStorage.getItem('{K}ver')")
    ok('Minha cópia' in opts(pg), 'cópia criada aparece na lista')
    pg.click('[data-a=menu]'); pg.wait_for_timeout(150)
    ok(not pg.is_disabled('#delv'), 'cópia pode ser excluída')
    pg.click('#delv'); pg.wait_for_timeout(400)
    ok('Minha cópia' not in opts(pg), 'excluída some da lista')
    ok(pg.evaluate(f"localStorage.getItem('{K}{ver}')") is not None, 'dados da cópia continuam guardados (lixeira)')
    ok(pg.is_visible('#tst') and 'Lixeira' in pg.inner_text('#tst'), 'aviso com "Desfazer" aparece')
    ok(pg.evaluate("document.querySelector('#ver').value") == 'proposta3', 'volta para a Proposta 1 ao excluir a aberta')
    pg.click('#tst [data-t=undo]'); pg.wait_for_timeout(400)
    ok('Minha cópia' in opts(pg) and pg.evaluate("document.querySelector('#ver').value") == ver, 'Desfazer restaura e reabre a cópia')
    # excluir de novo e restaurar pela Lixeira, depois de recarregar
    pg.click('[data-a=menu]'); pg.click('#delv'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(700)
    ok('Minha cópia' not in opts(pg), 'continua excluída depois de recarregar')
    pg.click('[data-a=menu]'); pg.wait_for_timeout(200)
    ok('Minha cópia' in pg.inner_text('#trash'), 'aparece na Lixeira')
    pg.click('#trash [data-tr=rest]'); pg.wait_for_timeout(300)
    ok('Minha cópia' in opts(pg) and 'Minha cópia' not in pg.inner_text('#trash'), 'Restaurar pela Lixeira devolve à lista')
    # excluir de vez exige dois toques
    pg.click('[data-m=close]'); pg.select_option('#ver', ver); pg.wait_for_timeout(300)
    pg.click('[data-a=menu]'); pg.click('#delv'); pg.wait_for_timeout(300)
    pg.click('[data-a=menu]'); pg.wait_for_timeout(200)
    pg.click('#trash [data-tr=purge]'); pg.wait_for_timeout(150)
    ok(pg.evaluate(f"localStorage.getItem('{K}{ver}')") is not None, 'um toque em "Excluir de vez" só pede confirmação')
    pg.click('#trash [data-tr=purge]'); pg.wait_for_timeout(250)
    ok(pg.evaluate(f"localStorage.getItem('{K}{ver}')") is None, 'segundo toque apaga de vez')
    # esvazia sozinha após 30 dias
    pg.click('[data-m=close]')
    pg.click('[data-a=dupv]'); pg.fill('#dupname', 'Velha'); pg.click('[data-d=ok]'); pg.wait_for_timeout(300)
    v2 = pg.evaluate(f"localStorage.getItem('{K}ver')")
    pg.click('[data-a=menu]'); pg.click('#delv'); pg.wait_for_timeout(300)
    pg.evaluate(f"(()=>{{const l=JSON.parse(localStorage.getItem('{K}lixeira'));l.forEach(u=>u.t=Date.now()-31*864e5);localStorage.setItem('{K}lixeira',JSON.stringify(l))}})()")
    pg.reload(); pg.wait_for_timeout(700)
    ok(pg.evaluate(f"localStorage.getItem('{K}{v2}')") is None, 'item com mais de 30 dias na Lixeira é apagado sozinho')
    b.close()
print('\nERROS:', errs if errs else 'nenhum'); sys.exit(1 if errs else 0)
