# Planta da reforma

Editor de planta baixa (2D/3D) publicado como webapp para a tela de início do iPhone.

- `app/index.html`: editor completo (HTML+CSS+JS, three.js r128 local em `vendor/`).
- `tools/build_webapp.py`: gera `dist/webapp/` (manifest, ícones, service worker, `_headers`). Requer Pillow.
- `dist/webapp/`: pasta publicada na Cloudflare (Worker `planta-reforma`).
- `worker/index.js`: serviço da foto realista (`/api/foto`, Workers AI). O resto do site é estático.
- `tests/`: testes Playwright e verificação geométrica.

## Uso no celular

O menu superior (versão e 3D) fica escondido. **Segure 2 segundos** numa área vazia da planta (ou do 3D) para abri-lo; toque fora dele para esconder. No Mac, levar o mouse ao topo também abre.

## Foto realista

No passeio 3D, o botão **Foto** envia o ângulo da tela para a IA do Cloudflare e devolve uma imagem com aparência de foto.
Exige senha, guardada no segredo `FOTO_SENHA` (nunca no repositório) e, no celular, só no aparelho:

```
npx wrangler secret put FOTO_SENHA
```

Cota grátis: cerca de 6 fotos por dia, renovada às 21h (horário da Bahia). Sem o segredo, o serviço fica fechado.

## Endereço

https://planta-reforma.planta-reforma.workers.dev (Cloudflare Workers, arquivos estáticos).
Repositório: https://github.com/royalti/planta-reforma

## Publicar

```
python3 tools/build_webapp.py
npx wrangler deploy
```

`wrangler.jsonc` publica a pasta `dist/webapp`. Requer `npx wrangler login` na primeira vez.
O app abre sem senha para quem tiver o link; só a foto realista pede senha. Há apenas `X-Robots-Tag: noindex`.
