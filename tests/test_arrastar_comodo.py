import sys, json
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import ROOT, OUT, route, w2s, PAGE
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
def W(id,x1,y1,x2,y2):return dict(id=id,x1=x1,y1=y1,x2=x2,y2=y2,t=.15,h=3,kind='parede')
def box(p,x,y,w,h):  # paredes por fora do cômodo
    t=.075;return [W(p+'t',x-.15,y-t,x+w+.15,y-t),W(p+'b',x-.15,y+h+t,x+w+.15,y+h+t),W(p+'l',x-t,y-.15,x-t,y+h+.15),W(p+'r',x+w+t,y-.15,x+w+t,y+h+.15)]
def proj(rooms,walls,ops=[],objs=[]):
    return json.dumps(dict(v=1,lot=dict(w=23.85,h=10.02),rooms=rooms,walls=walls,ops=ops,cols=[],objs=objs,kit=1))
R=lambda id,n,x,y,w,h:dict(id=id,name=n,kind='intimo',x=x,y=y,w=w,h=h)
D=lambda id,wall,off:dict(id=id,wall=wall,type='porta',off=off,w=.8,h=2.1,sill=0,side=1,flip=False,fix=0)
def load(pg,j):
    pg.evaluate("j=>{localStorage.clear();localStorage.setItem('planta-reforma-v1-ver','atual');localStorage.setItem('planta-reforma-v1',j)}",j)
    pg.reload();pg.wait_for_timeout(400)
def st(pg):
    pg.evaluate("document.querySelector('[data-a=undo]')")  # noop
    return pg.evaluate("()=>{const e=new Event('x');return null}")
def state(pg):
    # força salvar trocando de versão e voltando
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','p2');pg.wait_for_timeout(150);pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','atual');pg.wait_for_timeout(200)
    return json.loads(pg.evaluate("localStorage.getItem('planta-reforma-v1')"))
def drag(pg,a,b):
    x,y=w2s(pg,*a);pg.mouse.click(x,y);pg.wait_for_timeout(450)
    pg.mouse.move(x,y);pg.mouse.down();
    X,Y=w2s(pg,*b)
    for i in range(1,9):pg.mouse.move(x+(X-x)*i/8,y+(Y-y)*i/8);pg.wait_for_timeout(20)
    pg.mouse.up();pg.wait_for_timeout(250)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1400,'height':900});pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',route);pg.goto('file://'+PAGE);pg.wait_for_timeout(300)
    # 1) sem porta: B (com cama) encosta em A e solda
    load(pg,proj([R('A','Quarto A',2,2,3,3),R('B','Quarto B',8,2,3,3)],box('a',2,2,3,3)+box('b',8,2,3,3),objs=[dict(id='cm',type='cama_casal',x=9.5,y=3.5,w=1.4,h=1.9,d=1.9,a=0)]))
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(9.5,2.5),(9.5-2.9,2.62))   # solta a ~10 cm do encaixe e um pouco desalinhado
    ok(pg.is_visible('#rotd') and pg.is_hidden('#rotDirs'),'sem porta: quadro abre, mas não pergunta giro')
    pg.click('#rotd [data-r=ok]');pg.wait_for_timeout(200)
    S=state(pg);B=[r for r in S['rooms'] if r['id']=='B'][0]
    ok(abs(B['x']-5.15)<.001 and abs(B['y']-2)<.001,f'ímã encostou e alinhou: B em {B["x"]},{B["y"]}')
    ok(len(S['walls'])==5,f'paredes soldadas (a do meio e as de cima/baixo emendadas): {len(S["walls"])}')
    cama=[o for o in S['objs'] if o['id']=='cm'][0]
    ok(abs(cama['x']-(9.5-2.85))<.001,'cama foi junto')
    load(pg,proj([R('A','Quarto A',2,2,3,3),R('B','Quarto B',8,2,3,3)],box('a',2,2,3,3)+box('b',8,2,3,3)));pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(9.5,2.5),(9.5-2.9,2.62));pg.click('#rotd [data-r=ok]');pg.wait_for_timeout(200);pg.click('[data-a=undo]');pg.wait_for_timeout(150);S=state(pg)
    ok(len(S['walls'])==8 and [r for r in S['rooms'] if r['id']=='B'][0]['x']==8,'desfazer volta tudo')
    # 2) com porta no lado que solda: painel de giro, prévia e Soldar
    load(pg,proj([R('A','Quarto A',2,2,3,3),R('B','Quarto B',8,2,3,3)],box('a',2,2,3,3)+box('b',8,2,3,3),ops=[D('d1','bl',1.6)]))
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(9.5,3.5),(9.5-2.8,3.5))
    ok(pg.is_visible('#rotd'),'porta no lado soldado: abre painel de giro')
    ok('vizinho' in pg.inner_text('#rotd [data-r=left]'),'botão Esquerda marcado como encostado no vizinho')
    pg.click('#rotd [data-r=up]');pg.wait_for_timeout(200)
    ok('on' in pg.get_attribute('#rotd [data-r=up]','class'),'prévia marcada em Em cima')
    pg.click('#rotd [data-r=ok]');pg.wait_for_timeout(200)
    ok(pg.is_hidden('#rotd'),'painel fecha ao soldar')
    S=state(pg);B=[r for r in S['rooms'] if r['id']=='B'][0]
    ok(abs(B['x']-5.15)<.001,f'continua encostado depois de girar: x={B["x"]}')
    d=[o for o in S['ops'] if o['id']=='d1'][0];w=[w for w in S['walls'] if w['id']==d['wall']][0]
    ok(abs(w['y1']-w['y2'])<1e-6 and abs(w['y1']-(B['y']-.075))<.001,f'porta foi para a parede de cima: {w}')
    ok(len(S['walls'])==5,f'soldou depois de girar: {len(S["walls"])}')
    # 3) Soldar sem girar: porta vira porta entre os dois
    load(pg,proj([R('A','Quarto A',2,2,3,3),R('B','Quarto B',8,2,3,3)],box('a',2,2,3,3)+box('b',8,2,3,3),ops=[D('d1','bl',1.6)]))
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(9.5,3.5),(9.5-2.8,3.5));pg.click('#rotd [data-r=up]');pg.wait_for_timeout(150);pg.click('#rotd [data-r=keep]');pg.wait_for_timeout(200)
    S=state(pg);d=[o for o in S['ops'] if o['id']=='d1'][0];w=[w for w in S['walls'] if w['id']==d['wall']][0]
    ok(abs(w['x1']-5.075)<.001 and abs(w['x1']-w['x2'])<1e-6,'sem girar: porta na parede soldada entre A e B')
    # 4) parede comum fica uma em cada
    load(pg,proj([R('A','Quarto A',2,2,3,3),R('C','Banho C',5.15,2,2,3)],box('a',2,2,3,3)+[W('ct',5,1.925,7.3,1.925),W('cb',5,5.075,7.3,5.075),W('cr',7.225,1.85,7.225,5.15)]))
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(6.1,3.5),(6.1+3,3.5));pg.click('#rotd [data-r=ok]');pg.wait_for_timeout(200)
    S=state(pg);C=[r for r in S['rooms'] if r['id']=='C'][0]
    ok(any(w['id']=='ar' for w in S['walls']),'parede comum continua no Quarto A')
    ok(any(abs(w['x1']-(C['x']-.075))<.001 and w['x1']==w['x2'] and w['id']!='ar' for w in S['walls']),'Banho C levou uma cópia da parede')
    # 6) cômodo retangular girado continua encostado e cresce para longe do vizinho
    load(pg,proj([R('A','Quarto A',2,2,3,3),R('B','Banho B',8,2,2,3)],box('a',2,2,3,3)+box('b',8,2,2,3),ops=[D('d1','bl',1.6)]))
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(9,3.5),(9-2.8,3.5));pg.click('#rotd [data-r=down]');pg.wait_for_timeout(200)
    pg.set_viewport_size({'width':390,'height':800});pg.wait_for_timeout(200);pg.screenshot(path=OUT+'rot_mobile.png');pg.set_viewport_size({'width':1400,'height':900});pg.wait_for_timeout(200)
    pg.click('#rotd [data-r=ok]');pg.wait_for_timeout(200)
    S=state(pg);B=[r for r in S['rooms'] if r['id']=='B'][0]
    ok(abs(B['x']-5.15)<.001 and abs(B['w']-3)<.001 and abs(B['h']-2)<.001,f'retângulo girado encostado: {B}')
    # 5) opção desligada: arrasta só o piso
    load(pg,proj([R('A','Quarto A',2,2,3,3)],box('a',2,2,3,3)))
    pg.evaluate("localStorage.setItem('planta-reforma-v1-o',JSON.stringify({link:true,dims:false,carry:false}))");pg.reload();pg.wait_for_timeout(400)
    pg.click('.zoom [data-z=fit]');pg.wait_for_timeout(200)
    drag(pg,(3.5,3.5),(5.5,3.5))
    S=state(pg);ok([w for w in S['walls'] if w['id']=='al'][0]['x1']==1.925,'opção desligada: paredes ficam')
    pg.click('[data-a=menu]');pg.wait_for_timeout(100);ok(not pg.is_checked('#oCarry'),'opção aparece desmarcada no menu')
    b.close()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
