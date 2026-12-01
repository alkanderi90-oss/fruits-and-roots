# Fruits & Roots store — project notes

New online store for the Kuwaiti produce shop «فروتس اند روتس» (current live site: fruitsandrootskw.com on Ordable).
Paused 2026-11-30 while the owners decide. The approved design is saved as git tag `design-v1`.

## Run
`.venv/bin/python app.py` → http://localhost:5000 (`/admin` uses ADMIN_PASSWORD from `.env`).

## Products
106 products imported from the original Ordable store (fruitsandrootskw.com). To refresh after the owner changes products there:
`.venv/bin/python tools/import_ordable.py && .venv/bin/python tools/build_catalog.py` — then add any names it reports as missing to `data/english.json` and rebuild.
- Product ids are Ordable ids. Cart keys: `<id>`, `<id>:<variant id>` (a size), `<id>|<choice>.<choice>` (choice lists).
- Owner rules on top of the import live in `data/overrides.json` (kept across re-imports).
- Choice lists: custom box 1843102 (12–20 picks, same item may repeat, customer pays ≥ 10 KD after discount, price = sum − 5%), custom basket 1881966 (5.5 + extras, exactly 7 picks, same item may repeat), watermelon tray 1881816 (pick 1 weight).
- Featured ids for home/offers in `catalog.FEATURED`.

## Decisions already made
- UI is Arabic, right-to-left, mobile-first. Talk to the owner in Kuwaiti Arabic.
- Delivery: fee 1.500 KWD, free from 20 KWD, minimum order 4.500 KWD. Delivery time slots in `catalog.py` are still placeholders.
- Payments: MyFatoorah (`payments.py`, modes mock/test/live). The owner adds API keys to `.env` themselves; never ask for keys in chat.
- Prices are recalculated on the server from `catalog.py`; never trust client prices.
- Product photos live in `static/img/` (downloaded from Ordable, resized). Category images are 3D-style SVGs from `tools/category_art.py` — owner wants realistic/3D looks, not flat drawings.

## Shareable preview
`.venv/bin/python tools/export_preview.py` builds `preview/index.html` (checkout disabled, forced RTL).
Published at https://claude.ai/artifact/LXFCJuxMHuaezJeqvkw9V2 — republish `preview/index.html` to update the same link.

## Mobile app (mobile/)
Expo SDK 58 (React Native), one codebase for iOS + Android, forced RTL. Node lives in `~/.local/node/bin` (add to PATH).
- Run web preview: `cd mobile && npx expo start --web --port 8081` (server on :5050; `PAYMENT_MODE=mock` for testing without a key).
- Talks to the Flask server through `/api/store`, `/api/checkout`, `/api/order/<id>`, `/api/order/<id>/pay`, `/api/push-token`. Server address: `EXPO_PUBLIC_API_URL` (default http://localhost:5050).
- Screens: home, shop, cart, checkout (area picker), order tracking (polls + push on admin status change), my orders, 20-item bundle builder.
- IDs: bundle `com.fruitsandroots.kw`. Expo project `@madawdols-team/fruits-and-roots` (team account; partner invited as member).
- Share test builds: `eas update --branch preview --environment preview --message "..."` (EXPO_PUBLIC_API_URL is an EAS env var). Testers open it in Expo Go signed in with an account in madawdols-team.
  Testers use the channel link (always latest): `exp://u.expo.dev/b5b6991c-3c7c-4821-b0b6-41bbf54e787a?channel-name=preview`.
  runtimeVersion uses policy "sdkVersion" (exposdk:58.0.0) so Expo Go accepts channel updates — switch to "appVersion" before the first store build.
- Languages: Arabic (default) and English. Website texts in `i18n.py` + English names in `catalog.py` (NAME_EN, AREA_EN, SLOTS_EN…); app texts in `mobile/src/i18n.js`. The app sets native RTL/LTR at runtime and reloads once when the language changes.
- Not yet done: EAS build, store listings/screenshots, Apple/Google developer accounts (owner).

## Hosting (test)
Live on Render free plan: https://fruits-and-roots-sltv.onrender.com (service `fruits-and-roots`, Frankfurt, from GitHub `alkanderi90-oss/fruits-and-roots`, branch main — pushing to main redeploys).
Free plan sleeps after 15 min and loses orders on restart; PAYMENT_MODE=mock. Admin password is the ADMIN_PASSWORD env var in Render.
`mobile/.env` points the app at this URL.

## Open items
- Real MyFatoorah test payment (waiting for the owner's test key in `.env`).
- Inventory / POS integration (Foodics, Odoo, Loyverse or built-in stock) — owner hasn't chosen.
- Hosting (e.g. Render with a persistent disk for `orders.db`) and pointing the domain.

## Owner dashboard (/admin)
- Code: admin.py (routes), storedb.py (database, stock, settings), templates/admin/, static/admin.css + admin.js. Login = ADMIN_PASSWORD (basic auth).
- Dashboard edits live in the database (product_edits, variant_edits, choice_edits, custom_products, settings, stock_moves), applied over data/products.json by catalog.apply_edits(); a `rev` counter in settings makes every gunicorn worker reload after a change.
- Stock: NULL = not counted. Paid order removes stock once (orders.stock_taken); cancelling a paid order puts it back.
- New products' photos go to MEDIA_DIR (next to the database). On Render free plan the disk is wiped on each deploy/restart — orders, edits and photos need a paid plan with a disk (set DB_PATH and MEDIA_DIR onto it).

## Restaurant supply (b2b.py, /admin/restaurants)
- Restaurants with their own prices (restaurant_prices), invoices (draft → issued → paid / cancelled), payments (invoice_payments).
- Issuing takes stock (records what was really taken per line as "taken"); cancelling puts exactly that back. Free-text lines don't touch stock. Quantities can be fractional (kg).
- Public share link /invoice/<token> (no login, unguessable token). Invoice header/IBAN/prefix live in Settings → فواتير المطاعم.
