# Planta da reforma

Editor de planta baixa (2D/3D) publicado como webapp para a tela de início do iPhone.

- `app/index.html`: editor completo (HTML+CSS+JS, three.js r128 local em `vendor/`).
- `tools/build_webapp.py`: gera `dist/webapp/` (manifest, ícones, service worker, `_headers`). Requer Pillow.
- `dist/webapp/`: pasta publicada na Cloudflare (Worker `planta-reforma`).
- `tests/`: testes Playwright e verificação geométrica.

## Uso no celular

O menu superior (versão e 3D) fica escondido. **Segure 2 segundos** numa área vazia da planta (ou do 3D) para abri-lo; toque fora dele para esconder. No Mac, levar o mouse ao topo também abre.

## Endereço

https://planta-reforma.planta-reforma.workers.dev (Cloudflare Workers, arquivos estáticos).
Repositório: https://github.com/royalti/planta-reforma

## Publicar

```
python3 tools/build_webapp.py
npx wrangler deploy
```

`wrangler.jsonc` publica a pasta `dist/webapp`. Requer `npx wrangler login` na primeira vez.
Sem senha: quem tiver o link abre. Há apenas `X-Robots-Tag: noindex`.
