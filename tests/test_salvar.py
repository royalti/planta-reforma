import sys, json
from playwright.sync_api import sync_playwright
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from test_planta_helpers import route, w2s, PAGE
errs=[]
def ok(c,m):
    print(('PASS ' if c else 'FAIL ')+m)
    if not c: errs.append(m)
MOCK="""(()=>{const K='__mockdb';const load=()=>JSON.parse(localStorage.getItem(K)||'{}'),put=o=>localStorage.setItem(K,JSON.stringify(o));
const snap=(id,d)=>({id,exists:!!d,data:()=>d,metadata:{fromCache:false,hasPendingWrites:false}});
const db={doc:p=>({id:p.split('/').pop(),path:p,get:async()=>snap(p.split('/').pop(),load()[p]),set:async d=>{const o=load();o[p]=JSON.parse(JSON.stringify(d));put(o)},update:async d=>{const o=load();o[p]=Object.assign(o[p]||{},d);put(o)},delete:async()=>{const o=load();delete o[p];put(o)}}),
 collection:c=>({get:async()=>{const o=load(),docs=Object.keys(o).filter(k=>k.startsWith(c+'/')).map(k=>snap(k.split('/').pop(),o[k]));return{docs,size:docs.length,empty:!docs.length}}})};
window.claude={use:async n=>n==='db'?db:null}})()"""
with sync_playwright() as p:
    b=p.chromium.launch()
    # aparelho A
    ctx=b.new_context(viewport={'width':1400,'height':900});pg=ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script(MOCK);pg.route('**/*',route);pg.goto('file://'+PAGE);pg.wait_for_timeout(400)
    # duplicar a proposta 1 com nome
    pg.click('[data-a=dupv]');pg.fill('#dupname','Teste cozinha');pg.click('[data-d=ok]');pg.wait_for_timeout(300)
    opts=pg.evaluate("[...document.querySelectorAll('#ver option')].map(o=>o.textContent)")
    ok('Teste cozinha' in opts and pg.evaluate("document.querySelector('#ver').selectedOptions[0].textContent")=='Teste cozinha',f'duplicar cria e abre a versão {opts}')
    # edita e salva
    x,y=w2s(pg,4.0,7.3);pg.mouse.click(x,y);pg.wait_for_timeout(450)
    pg.fill('#side input[data-k=name]','Sala da cópia');pg.press('#side input[data-k=name]','Enter');pg.wait_for_timeout(150)
    pg.click('[data-a=save]');pg.wait_for_timeout(300)
    store=pg.evaluate("JSON.parse(localStorage.getItem('__mockdb'))")
    k=[k for k in store if k.startswith('projetos/u')]
    ok(len(k)==1 and store[k[0]]['nome']=='Teste cozinha' and any(r['name']=='Sala da cópia' for r in store[k[0]]['dados']['rooms']),'salvar grava a versão com nome e conteúdo')
    # a versão original continua sem a edição
    pg.evaluate("document.body.classList.add('hdr')");pg.select_option('#ver','proposta3');pg.wait_for_timeout(200)
    ok('Sala da cópia' not in pg.evaluate("document.querySelector('#svg').textContent"),'original não muda')
    # aparelho B: só tem a nuvem
    mock=json.dumps(store)
    ctx2=b.new_context(viewport={'width':390,'height':760},has_touch=True,is_mobile=True);pb=ctx2.new_page();pb.on('pageerror',lambda e:errs.append(str(e)))
    pb.add_init_script("localStorage.setItem('__mockdb',"+json.dumps(mock)+")");pb.add_init_script(MOCK);pb.route('**/*',route);pb.goto('file://'+PAGE);pb.wait_for_timeout(400)
    pb.click('[data-a=menu]');pb.wait_for_timeout(300)
    ok('Teste cozinha' in pb.inner_text('#cloud'),'outro aparelho lista a versão salva')
    pb.click('#cloud button');pb.wait_for_timeout(300)
    ok(pb.evaluate("document.querySelector('#ver').selectedOptions[0].textContent")=='Teste cozinha' and 'Sala da cópia' in pb.evaluate("document.querySelector('#svg').textContent"),'abrir traz a versão para o outro aparelho')
    # sem db: mensagem amigável
    ctx3=b.new_context();pc=ctx3.new_page();pc.on('pageerror',lambda e:errs.append(str(e)));pc.route('**/*',route);pc.goto('file://'+PAGE);pc.wait_for_timeout(700)
    pc.click('[data-a=save]');pc.wait_for_timeout(200);ok('Não deu para salvar' in pc.inner_text('#hint'),'sem conexão: aviso claro')
    b.close()
print('\nERROS:',errs if errs else 'nenhum');sys.exit(1 if errs else 0)
