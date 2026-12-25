// Cache para abrir sem internet. A versão muda a cada atualização do index.html.
const CACHE='planta-9823b34c95';
const SHELL=['./','index.html','manifest.webmanifest','vendor/three.min.js','vendor/OrbitControls.js','icons/apple-touch-icon.png','icons/icon-192.png','icons/icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('planta-')&&n!==CACHE&&n!=='planta-fontes').map(n=>caches.delete(n)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 // página: tenta a internet primeiro (pega atualizações) e usa o cache se estiver sem conexão
 if(r.mode==='navigate'){e.respondWith(fetch(r).then(res=>{const c=res.clone();caches.open(CACHE).then(x=>x.put('index.html',c));return res}).catch(()=>caches.match('index.html')));return}
 // fontes do Google: guardadas na primeira vez
 if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){e.respondWith(caches.open('planta-fontes').then(c=>c.match(r).then(m=>m||fetch(r).then(res=>{c.put(r,res.clone());return res}))));return}
 if(u.origin===location.origin)e.respondWith(caches.match(r).then(m=>m||fetch(r)));
});
