"""Gera dist/webapp (webapp para a tela de início do iPhone) a partir de app/index.html.
Uso: python3 tools/build_webapp.py   (precisa de Pillow para os ícones)"""
import os, shutil, hashlib, json
from PIL import Image, ImageDraw
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC=os.path.join(ROOT,'app','index.html'); OUT=os.path.join(ROOT,'dist','webapp'); VEN=os.path.join(ROOT,'vendor')
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT+'/vendor'); os.makedirs(OUT+'/icons')
h=open(SRC).read()
def rep(a,b):
    global h
    assert a in h,a; h=h.replace(a,b,1)
rep("const WEBAPP=false;","const WEBAPP=true;")
rep('<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>','<script src="vendor/three.min.js"></script>')
rep('<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>','<script src="vendor/OrbitControls.js"></script>')
rep('<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">',
'''<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Planta">
<meta name="theme-color" content="#eef0f3">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" href="icons/icon-192.png">''')
h=h.replace('</body>','<script>if(\'serviceWorker\' in navigator)addEventListener(\'load\',()=>navigator.serviceWorker.register(\'sw.js\').catch(()=>{}))</script>\n</body>',1)
open(OUT+'/index.html','w').write(h)
for f in ('three.min.js','OrbitControls.js','LICENSE-three.txt'): shutil.copy(os.path.join(VEN,f),OUT+'/vendor/'+f)
# ícone: gerado por tools/gen_icon.py
import subprocess,sys
subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'gen_icon.py'),OUT+'/icons'],check=True)
json.dump({"name":"Planta da reforma","short_name":"Planta","lang":"pt-BR","start_url":"./","scope":"./","display":"standalone","orientation":"any",
 "background_color":"#eef0f3","theme_color":"#eef0f3",
 "icons":[{"src":"icons/icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icons/icon-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]},
 open(OUT+'/manifest.webmanifest','w'),ensure_ascii=False,indent=1)
ver=hashlib.sha256(h.encode()).hexdigest()[:10]
open(OUT+'/sw.js','w').write(f"""// Cache para abrir sem internet. A versão muda a cada atualização do index.html.
const CACHE='planta-{ver}';
const SHELL=['./','index.html','manifest.webmanifest','vendor/three.min.js','vendor/OrbitControls.js','icons/apple-touch-icon.png','icons/icon-192.png','icons/icon-512.png'];
self.addEventListener('install',e=>{{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('planta-')&&n!==CACHE&&n!=='planta-fontes').map(n=>caches.delete(n)))).then(()=>self.clients.claim()))}});
self.addEventListener('fetch',e=>{{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 // página: tenta a internet primeiro (pega atualizações) e usa o cache se estiver sem conexão
 if(r.mode==='navigate'){{e.respondWith(fetch(r).then(res=>{{const c=res.clone();caches.open(CACHE).then(x=>x.put('index.html',c));return res}}).catch(()=>caches.match('index.html')));return}}
 // fontes do Google: guardadas na primeira vez
 if(/fonts\\.(googleapis|gstatic)\\.com$/.test(u.hostname)){{e.respondWith(caches.open('planta-fontes').then(c=>c.match(r).then(m=>m||fetch(r).then(res=>{{c.put(r,res.clone());return res}}))));return}}
 if(u.origin===location.origin)e.respondWith(caches.match(r).then(m=>m||fetch(r)));
}});
""")
open(OUT+'/.nojekyll','w').write('')
open(OUT+'/robots.txt','w').write('User-agent: *\nDisallow: /\n')
print('ok',ver)
# cabeçalhos do Cloudflare Pages: sem indexação e service worker sempre revalidado
open(OUT+'/_headers','w').write('/*\n  X-Robots-Tag: noindex\n  X-Content-Type-Options: nosniff\n/sw.js\n  Cache-Control: no-cache\n')
