import sys, json
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import route, w2s, PAGE
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1400,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',route);pg.goto('file://'+PAGE);pg.wait_for_timeout(400)
    # simula aparelho antigo: proposta 3 editada (sala renomeada) e versão ativa = antiga proposta 1
    pg.evaluate("""()=>{localStorage.clear();localStorage.setItem('planta-reforma-v1-ver','proposta');}""")
    pg.reload();pg.wait_for_timeout(400)
    pg.evaluate("""()=>{const t=document.querySelector('#svg');}""")
    # edita a proposta 1 (antiga 3): renomeia o Estar
    x,y=w2s(pg,4.0,7.3);pg.mouse.click(x,y);pg.wait_for_timeout(450)
    pg.fill('#side input[data-k=name]','Estar editado');pg.press('#side input[data-k=name]','Enter');pg.wait_for_timeout(200)
    pg.evaluate("localStorage.removeItem('planta-reforma-v1-p2')")  # como se a cópia ainda não existisse
    pg.reload();pg.wait_for_timeout(500)
    opts=pg.evaluate("[...document.querySelectorAll('#ver option')].map(o=>o.textContent)")
    ok(opts==['Proposta 1','Proposta 2','Proposta 3','Planta atual'],f'seletor: {opts}')
    ok(pg.input_value('#ver')=='proposta3','abre na Proposta 1 (antiga 3)')
    ok('Estar editado' in pg.evaluate("document.querySelector('#svg').textContent"),'Proposta 1 mantém as edições da antiga 3')
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','p2');pg.wait_for_timeout(300)
    ok('Estar editado' in pg.evaluate("document.querySelector('#svg').textContent"),'Proposta 2 é cópia da 3 com as edições')
    # editar a 2 não muda a 1
    x,y=w2s(pg,4.0,7.3);pg.mouse.click(x,y);pg.wait_for_timeout(450)
    pg.fill('#side input[data-k=name]','Estar da 2');pg.press('#side input[data-k=name]','Enter');pg.wait_for_timeout(200)
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','proposta3');pg.wait_for_timeout(300)
    t=pg.evaluate("document.querySelector('#svg').textContent")
    ok('Estar editado' in t and 'Estar da 2' not in t,'propostas 1 e 2 independentes')
    pg.click('[data-a=menu]');pg.wait_for_timeout(100)
    ok('O que a proposta 1 muda' in pg.inner_text('#notes'),'notas com o nome novo')
    b.close()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
