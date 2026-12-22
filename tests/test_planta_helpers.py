
from playwright.sync_api import sync_playwright

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'app', 'index.html')
VENDOR = os.path.join(ROOT, 'vendor')
OUT = os.path.join(ROOT, 'tests', 'out') + '/'
os.makedirs(OUT, exist_ok=True)
errs = []

def route(r):
    u = r.request.url
    if 'three.min.js' in u:
        r.fulfill(path=VENDOR + '/three.min.js', content_type='text/javascript')
    elif 'OrbitControls.js' in u:
        r.fulfill(path=VENDOR + '/OrbitControls.js', content_type='text/javascript')
    elif u.startswith('file://'):
        r.continue_()
    else:
        r.fulfill(body='', status=200)

def ok(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: errs.append(msg)

def state(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('planta-reforma-v1')||'null')")

def w2s(pg, x, y):
    # coordenada do mundo -> tela, a partir do transform do grupo
    return pg.evaluate("""([x,y])=>{const g=document.querySelector('#svg>g');const m=g.getAttribute('transform').match(/translate\\(([-\\d.]+) ([-\\d.]+)\\) scale\\(([-\\d.]+)\\)/);
      const r=document.querySelector('#svg').getBoundingClientRect();return [r.left+(+m[1])+x*(+m[3]), r.top+(+m[2])+y*(+m[3])]}""", [x, y])

