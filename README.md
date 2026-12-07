# Parvati Brewing Co. — Website

Bilingual (**Hebrew RTL + English LTR**) website for **Parvati Brewing Co.**, a small-batch home brewery in Bat Shlomo, Israel.

[![Deploy to Netlify](https://www.netlify.com/img/deploy/button.svg)](https://app.netlify.com/start/deploy?repository=https://github.com/avivklas/parvati-website)

## Connecting to Netlify (Continuous Deployment)

This repository includes a pre-configured `netlify.toml` (publishes the repo root with zero build step and optimized asset caching headers).

1. Go to [app.netlify.com](https://app.netlify.com) → **Add new site** → **Import an existing project** → **GitHub**.
2. Select **`avivklas/parvati-website`**.
3. Leave **Build command** blank and **Publish directory** as `.` (auto-detected from `netlify.toml`).
4. Click **Deploy site** — every future push to `main` automatically deploys to Netlify.

## Structure

- `index.html` — Semantic bilingual landing page (defaults to Hebrew `dir="rtl"`, with instant `עב / EN` switch)
- `styles.css` — Tactile Editorial Taproom stylesheet using CSS logical properties for RTL/LTR mirroring
- `data.js` — Beer catalog (styles, ABVs, exact Hebrew label descriptions, English translations) and UI copy
- `app.js` — Interactive hero 330ml showcase, style filters, and Can Inspector modal (`3D Can` ↔ `Full Label Art`)
- `assets/cans/` — Blender Cycles studio renders of standard **330ml cans (`66mm × 115.2mm`)** wrapping the original `205mm × 85mm` labels 1:1, plus `*_wrap.png` flat wrap labels
- `scripts/render_can.py` — Reusable Blender 4.0 Cycles script to render future beer cans with identical studio lighting and exact 330ml proportions
- `netlify.toml` — Netlify publish directory, security headers, and asset caching rules

## Local Preview

```bash
python3 -m http.server 8080
```

## Rendering a New 330ml Can

```bash
blender --background --python scripts/render_can.py -- '{"jobs":[{"label":"path/to/new_label.png","output":"assets/cans/new_beer.png","center_u":0.5,"width":840,"height":1160,"samples":44}]}'
```
