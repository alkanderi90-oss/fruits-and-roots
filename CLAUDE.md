# Fruits & Roots store — project notes

New online store for the Kuwaiti produce shop «فروتس اند روتس» (current live site: fruitsandrootskw.com on Ordable).
Paused 2026-11-30 while the owners decide. The approved design is saved as git tag `design-v1`.

## Run
`.venv/bin/python app.py` → http://localhost:5000 (`/admin` uses ADMIN_PASSWORD from `.env`).

## Decisions already made
- UI is Arabic, right-to-left, mobile-first. Talk to the owner in Kuwaiti Arabic.
- Delivery: fee 1.500 KWD, free from 20 KWD, minimum order 4.500 KWD. Delivery time slots in `catalog.py` are still placeholders.
- Payments: MyFatoorah (`payments.py`, modes mock/test/live). The owner adds API keys to `.env` themselves; never ask for keys in chat.
- Prices are recalculated on the server from `catalog.py`; never trust client prices.
- Bundle `pk1` «مجموعة مخصصة من اختيارك»: customer picks exactly 20 different items from vegetables, Kuwaiti vegetables, fruits and leafy greens (`BUILDERS` in `catalog.py`, validated in `app.py`).
- Product photos live in `static/img/` (downloaded from Ordable, resized). Category images are 3D-style SVGs from `tools/category_art.py` — owner wants realistic/3D looks, not flat drawings.

## Shareable preview
`.venv/bin/python tools/export_preview.py` builds `preview/index.html` (checkout disabled, forced RTL).
Published at https://claude.ai/artifact/LXFCJuxMHuaezJeqvkw9V2 — republish `preview/index.html` to update the same link.

## Open items
- Real MyFatoorah test payment (waiting for the owner's test key in `.env`).
- Inventory / POS integration (Foodics, Odoo, Loyverse or built-in stock) — owner hasn't chosen.
- Hosting (e.g. Render with a persistent disk for `orders.db`) and pointing the domain.
