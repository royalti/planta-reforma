import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import route, w2s, PAGE
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1400,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')")
    pg.route('**/*',route);pg.goto('file://'+PAGE);pg.wait_for_timeout(500)
    cnt=lambda: pg.evaluate("document.querySelector('#svg').innerHTML.split('#fff2a8').length-1")
    pg.click('[data-a=cmp]');pg.wait_for_timeout(100)
    ok(cnt()==0,'na própria planta atual nada é marcado')
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','proposta3');pg.wait_for_timeout(300);y0=cnt()
    # edita a planta atual: apaga a parede a2 (divisória do closet, que a proposta 3 também remove)
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','atual');pg.wait_for_timeout(300)
    x,y=w2s(pg,2.695,7.0);pg.mouse.click(x,y);pg.wait_for_timeout(450)
    pg.click('#side [data-a=del]');pg.wait_for_timeout(300)
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','proposta3');pg.wait_for_timeout(300);y1=cnt()
    ok(y1<y0,f'parede já removida na planta atual deixa de aparecer como demolição ({y0} -> {y1})')
    b.close()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
