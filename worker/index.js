// Serviço da "Foto realista": recebe um quadro do 3D e devolve a versão com aparência de foto.
// Só responde em /api/foto e exige a senha guardada no segredo FOTO_SENHA; o resto do site é estático.
const MODELO = '@cf/black-forest-labs/flux-2-klein-9b';
const MAX_BYTES = 600000, MAX_PIXELS = 1024 * 1024;

const BASE = 'Keep exactly the same camera angle, layout, walls, openings, furniture positions, sizes and quantities. Do not add or remove furniture, doors or windows. Realistic global illumination, soft shadows, reflections, 24mm wide angle lens. No people, no text.';
const PEDIDO = {
  interno: `Turn this simple 3D render into a real professional architectural interior photograph. ${BASE} Replace the materials with photorealistic ones: warm natural wood plank ceiling, wood with visible grain, polished granite, natural stone, matte cabinets with thin joints and handles, real fabrics. Soft natural daylight.`,
  externo: `Turn this simple 3D render into a real professional architectural exterior photograph. ${BASE} Every ground area must keep its original kind and outline: grass stays grass, paving stays paving, water stays water. Do not add pools, decks, paths or new plants. Only make the existing surfaces photorealistic. Natural sunlight, blue sky.`,
};

const erro = (status, texto) => Response.json({ erro: texto }, { status, headers: { 'cache-control': 'no-store' } });
const resumo = async t => new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)));

// Compara os resumos por inteiro, para o tempo de resposta não dar pistas da senha
async function senhaCerta(cabecalho, certa) {
  let dada;
  try { dada = decodeURIComponent(cabecalho || ''); } catch { return false; }
  const [a, b] = await Promise.all([resumo(dada), resumo(certa)]);
  let dif = 0;
  for (let i = 0; i < a.length; i++) dif |= a[i] ^ b[i];
  return dada !== '' && dif === 0;
}

// Medidas múltiplas de 16 e no máximo 1 megapixel, que é a faixa coberta pela cota
function medidas(q) {
  const lado = v => Math.min(1440, Math.max(256, Math.floor(Number(v)) || 1024));
  let w = lado(q.get('w')), h = lado(q.get('h'));
  const k = Math.min(1, Math.sqrt(MAX_PIXELS / (w * h)));
  return [w, h].map(v => Math.max(256, Math.floor(v * k / 16) * 16));
}

async function foto(request, env) {
  const url = new URL(request.url), origem = request.headers.get('origin');
  if (request.method !== 'POST') return erro(405, 'Método não aceito.');
  if (origem && origem !== url.origin) return erro(403, 'Pedido vindo de outro site.');
  if (!env.FOTO_SENHA) return erro(503, 'A foto realista ainda não foi configurada.');
  if (env.LIMITE) {
    const { success } = await env.LIMITE.limit({ key: request.headers.get('cf-connecting-ip') || 'sem-ip' });
    if (!success) return erro(429, 'Muitas tentativas seguidas. Espere um minuto.');
  }
  if (!await senhaCerta(request.headers.get('x-senha'), env.FOTO_SENHA)) return erro(401, 'Senha incorreta.');

  if (Number(request.headers.get('content-length')) > MAX_BYTES) return erro(413, 'Imagem grande demais.');
  const img = new Uint8Array(await request.arrayBuffer());
  if (img.length > MAX_BYTES) return erro(413, 'Imagem grande demais.');
  if (img[0] !== 0xff || img[1] !== 0xd8) return erro(400, 'Envie uma imagem JPEG.');

  const [w, h] = medidas(url.searchParams), f = new FormData();
  f.append('prompt', PEDIDO[url.searchParams.get('amb') === 'externo' ? 'externo' : 'interno']);
  f.append('input_image_0', new Blob([img], { type: 'image/jpeg' }), 'cena.jpg');
  f.append('width', String(w));
  f.append('height', String(h));
  const corpo = new Response(f);
  try {
    const r = await env.AI.run(MODELO, { multipart: { body: corpo.body, contentType: corpo.headers.get('content-type') } });
    const bytes = Uint8Array.from(atob(r.image), c => c.charCodeAt(0));
    const tipo = bytes[0] === 0x89 ? 'image/png' : 'image/jpeg';
    return new Response(bytes, { headers: { 'content-type': tipo, 'cache-control': 'no-store' } });
  } catch (e) {
    const m = String(e && e.message);
    console.error('foto realista:', m.slice(0, 300));
    if (/3036|daily free allocation/i.test(m)) return erro(429, 'A cota grátis de hoje acabou. Ela volta às 21h (horário da Bahia).');
    return erro(502, 'A IA não respondeu agora. Tente de novo em instantes.');
  }
}

export default {
  fetch(request, env) {
    return new URL(request.url).pathname === '/api/foto' ? foto(request, env) : env.ASSETS.fetch(request);
  },
};
