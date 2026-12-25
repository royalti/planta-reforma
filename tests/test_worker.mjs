// Serviço da foto realista (worker/index.js). Uso: node tests/test_worker.mjs
import worker from '../worker/index.js';
let ruins = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) ruins++; };
const JPG = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3]);
function cena(extra = {}) {
  const usos = [];
  const env = { FOTO_SENHA: 'casa çé 123', ASSETS: { fetch: async () => new Response('estático') },
    AI: { run: async (modelo, e) => { const f = await new Response(e.multipart.body, { headers: { 'content-type': e.multipart.contentType } }).formData(); usos.push({ modelo, f }); return { image: btoa('\xff\xd8foto') }; } }, ...extra };
  return { env, usos };
}
const pede = (env, { senha = 'casa çé 123', corpo = JPG, metodo = 'POST', q = '?w=768&h=1360&amb=interno', h = {} } = {}) =>
  worker.fetch(new Request('https://app.exemplo/api/foto' + q, { method: metodo, body: metodo === 'POST' ? corpo : undefined, headers: { 'content-type': 'image/jpeg', ...(senha === null ? {} : { 'x-senha': encodeURIComponent(senha) }), ...h } }), env);
const erro = async r => (await r.json()).erro;

let { env, usos } = cena(), r = await pede(env);
ok(r.status === 200 && r.headers.get('content-type') === 'image/jpeg' && new Uint8Array(await r.arrayBuffer())[0] === 0xff, 'senha certa devolve a foto');
ok(r.headers.get('cache-control') === 'no-store', 'a foto não fica em cache');
ok(usos[0].f.get('width') === '768' && usos[0].f.get('height') === '1360' && usos[0].f.get('input_image_0').size === JPG.length, 'envia a imagem e o tamanho para a IA');
await pede(env, { q: '?w=768&h=1360&amb=externo' });
ok(usos[0].f.get('prompt').includes('interior') && usos[1].f.get('prompt').includes('exterior') && usos[1].f.get('prompt').includes('Do not add pools'), 'texto do pedido muda entre interno e externo');

({ env, usos } = cena());
for (const [n, o] of [['errada', { senha: 'x' }], ['vazia', { senha: '' }], ['ausente', { senha: null }], ['malformada', { senha: null, h: { 'x-senha': '%E0%A4%A' } }]]) { r = await pede(env, o); ok(r.status === 401 && usos.length === 0, `senha ${n}: recusa sem gastar a cota`); }
r = await pede(cena({ FOTO_SENHA: undefined }).env, { senha: 'undefined' }); ok(r.status === 503, 'sem senha configurada o serviço fica fechado');
r = await pede(cena({ FOTO_SENHA: '' }).env, { senha: '' }); ok(r.status === 503, 'senha vazia no servidor também fecha o serviço');
let chaves = []; r = await pede({ ...env, LIMITE: { limit: async ({ key }) => { chaves.push(key); return { success: false }; } } }, { h: { 'cf-connecting-ip': '192.0.2.1' } });
ok(r.status === 429 && chaves[0] === '192.0.2.1' && usos.length === 0, 'muitas tentativas seguidas: bloqueia por um tempo');
r = await pede(env, { h: { origin: 'https://outro.exemplo' } }); ok(r.status === 403 && usos.length === 0, 'recusa pedido vindo de outro site');
r = await pede(env, { corpo: new TextEncoder().encode('<html>') }); ok(r.status === 400 && usos.length === 0, 'recusa arquivo que não é JPEG');
r = await pede(env, { corpo: new Uint8Array(700000).fill(255) }); ok(r.status === 413 && usos.length === 0, 'recusa imagem grande demais');
r = await pede(env, { metodo: 'GET' }); ok(r.status === 405, 'só aceita POST');
await pede(env, { q: '?w=99999&h=abc' }); const w = +usos[0].f.get('width'), h = +usos[0].f.get('height');
ok(w * h <= 1048576 && w % 16 === 0 && h % 16 === 0 && w >= 256 && h >= 256, `tamanho absurdo é limitado (${w}x${h})`);
const falha = m => ({ AI: { run: async () => { throw new Error(m); } } });
r = await pede(cena(falha('3036: you have used up your daily free allocation of 10,000 neurons')).env); ok(r.status === 429 && (await erro(r)).includes('21h'), 'cota do dia acabou: explica quando volta');
r = await pede(cena(falha('segredo interno xyz')).env); const t = await erro(r); ok(r.status === 502 && !t.includes('xyz'), 'falha da IA: mensagem clara, sem detalhe interno');
r = await worker.fetch(new Request('https://app.exemplo/outra'), env); ok(await r.text() === 'estático', 'o resto do site continua igual');
console.log('\nERROS:', ruins || 'nenhum'); process.exit(ruins ? 1 : 0);
