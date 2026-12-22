# Planta da reforma

Editor de planta baixa (2D/3D) publicado como webapp para a tela de início do iPhone.

- `app/index.html`: editor completo (HTML+CSS+JS, three.js r128 local em `vendor/`).
- `tools/build_webapp.py`: gera `dist/webapp/` (manifest, ícones, service worker, `_headers`). Requer Pillow.
- `dist/webapp/`: pasta publicada no Cloudflare Pages (projeto `planta-reforma`).
- `tests/`: testes Playwright e verificação geométrica.

## Publicar

```
python3 tools/build_webapp.py
npx wrangler pages deploy dist/webapp --project-name planta-reforma --branch main
```

Sem senha: quem tiver o link abre. Há apenas `X-Robots-Tag: noindex`.
