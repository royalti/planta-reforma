import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import route, w2s, PAGE
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
EV="""([t,x,y,id,prim])=>{const s=document.querySelector('#svg');(t==='pointerdown'?s:window).dispatchEvent(new PointerEvent(t,{pointerId:id,isPrimary:prim,pointerType:'touch',clientX:x,clientY:y,bubbles:true}))}"""
with sync_playwright() as p:
    b=p.chromium.launch();c=b.new_context(viewport={'width':390,'height':760},has_touch=True,is_mobile=True);pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("if(!localStorage.getItem('planta-reforma-v1-ver'))localStorage.setItem('planta-reforma-v1-ver','atual')")
    pg.route('**/*',route);pg.goto('file://'+PAGE);pg.wait_for_timeout(500)
    side=lambda: pg.evaluate("document.querySelector('#side').className")
    x,y=w2s(pg,9.0,3.0); ev=lambda t,X,Y,i,pr: pg.evaluate(EV,[t,X,Y,i,pr])
    # pinça começando em cima da sala: nada selecionado
    ev('pointerdown',x,y,1,True); pg.wait_for_timeout(80); ev('pointerdown',x+40,y,2,False)
    for i in range(1,6): ev('pointermove',x-i*10,y,1,True); ev('pointermove',x+40+i*10,y,2,False)
    ev('pointerup',x-50,y,1,True); ev('pointerup',x+90,y,2,False); pg.wait_for_timeout(500)
    ok(side().endswith('empty'),'pinça não seleciona')
    s=pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1')||'null')")
    ok(s is None or len(s['cols'])==0,'pinça não cria coluna nem cômodo')
    # arrastar a tela começando num cômodo: nada selecionado
    x,y=w2s(pg,9.0,3.0);ev('pointerdown',x,y,3,True)
    for i in range(1,6): ev('pointermove',x+i*15,y,3,True)
    ev('pointerup',x+75,y,3,True); pg.wait_for_timeout(500)
    ok(side().endswith('empty'),'arrastar a tela não seleciona')
    # toque simples seleciona
    x,y=w2s(pg,9.0,3.0);pg.touchscreen.tap(x,y);pg.wait_for_timeout(200)
    ok('Sala' in pg.inner_html('#side'),'toque simples seleciona')
    b.close()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
