import sys, json
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, PAGE
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
P2=open(__import__('os').path.join(ROOT,'tests','fixtures','p2.json')).read()
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1500,'height':950});pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',route);pg.goto('file://'+PAGE);pg.wait_for_timeout(300)
    pg.evaluate("p=>{localStorage.clear();localStorage.setItem('planta-reforma-v1-ver','p2');localStorage.setItem('planta-reforma-v1-p2',p)}",P2)
    pg.reload();pg.wait_for_timeout(500)
    opts=pg.evaluate("[...document.querySelectorAll('#ver option')].map(o=>o.textContent)")
    ok(opts==['Proposta 1','Proposta 2','Proposta 3','Planta atual'],f'seletor: {opts}')
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','p3');pg.wait_for_timeout(400)
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','atual');pg.wait_for_timeout(300);pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','p3');pg.wait_for_timeout(300)
    names=pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1-p3b')).rooms.map(r=>r.name)")
    for n in ['Suíte Marina','Suíte master','Closet master','Banho master','Sala de estar','Hall','Cozinha','Jantar e eventos','Circulação íntima','Banho suíte']:
        ok(n in names,'tem '+n)
    ok('Lavabo' not in names and 'suíte 2' not in names and 'Estar 2' not in names,'lavabo, suíte 2 e estar 2 saíram')
    J=json.loads(pg.evaluate("localStorage.getItem('planta-reforma-v1-p3b')"))
    a14=[w for w in J['walls'] if w['id']=='a14'][0];o15=[o for o in J['ops'] if o['id']=='o15'][0]
    ok(a14['y1']==3.955 and a14['y2']==4.95,'parede da TV saiu (só o trecho junto à circulação ficou)')
    ok(o15['type']=='porta','porta da área íntima na lateral da sala')
    ok(not any(w['id']=='p3w1' for w in J['walls']),'circulação íntima contínua')
    k=pg.evaluate("Object.fromEntries(JSON.parse(localStorage.getItem('planta-reforma-v1-p3b')).objs.filter(o=>/^k[1-5]$/.test(o.id)).map(o=>[o.id,[o.x,o.y]]))")
    ok(len(k)==5 and all(v[0]>14.5 and v[1]<3.9 for v in k.values()),f'móveis planejados na nova cozinha: {k}')
    ok(pg.evaluate("(S=>S.walls.some(w=>w.id==='a2')&&S.ops.some(o=>o.id==='o3'&&o.type==='passagem'))(JSON.parse(localStorage.getItem('planta-reforma-v1-p3b')))"),'closet da Suíte Marina com parede e vão originais')
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200);pg.screenshot(path=OUT+'p3b_app.png')
    # Proposta 2 continua intacta
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','p2');pg.wait_for_timeout(300)
    ok(json.loads(pg.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('planta-reforma-v1-p2')).rooms.map(r=>r.name))"))==[r['name'] for r in json.loads(P2)['rooms']],'Proposta 2 não mudou')
    # edição na 3 persiste após recarregar
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','p3');pg.wait_for_timeout(300)
    from test_planta_helpers import w2s
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    x,y=w2s(pg,12.0,2.0);pg.mouse.click(x,y);pg.wait_for_timeout(450)
    pg.fill('#side input[data-k=name]','Sala editada');pg.press('#side input[data-k=name]','Enter');pg.wait_for_timeout(200)
    pg.reload();pg.wait_for_timeout(500)
    ok(pg.input_value('#ver')=='p3' and 'Sala editada' in pg.evaluate("localStorage.getItem('planta-reforma-v1-p3b')"),'Proposta 3 guarda edições')
    pg.click('[data-a=menu]');pg.wait_for_timeout(100)
    ok('O que a proposta 3 muda' in pg.inner_text('#notes'),'notas da proposta 3')
    pg.keyboard.press('Escape');pg.evaluate("document.querySelector('#menu').hidden=true")
    pg.click('[data-a=cmp]');pg.wait_for_timeout(300);pg.screenshot(path=OUT+'p3b_cmp.png')
    pg.click('[data-a=cmp]');pg.wait_for_timeout(100)
    pg.evaluate("document.body.classList.add('hdr')");pg.click('#b3d');pg.wait_for_timeout(1500);pg.screenshot(path=OUT+'p3b_3d.png')
    b.close()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
