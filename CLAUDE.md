# Fruits & Roots store — project notes

New online store for the Kuwaiti produce shop «فروتس اند روتس» (current live site: fruitsandrootskw.com on Ordable).
Paused 2026-11-30 while the owners decide. The approved design is saved as git tag `design-v1`.

## Run
`.venv/bin/python app.py` → http://localhost:5000 (`/admin` uses ADMIN_PASSWORD from `.env`).

## Products
106 products imported from the original Ordable store (fruitsandrootskw.com). To refresh after the owner changes products there:
`.venv/bin/python tools/import_ordable.py && .venv/bin/python tools/build_catalog.py` — then add any names it reports as missing to `data/english.json` and rebuild.
- Product ids are Ordable ids. Cart keys: `<id>`, `<id>:<variant id>` (a size), `<id>|<choice>.<choice>` (choice lists).
- Owner rules on top of the import live in `data/overrides.json` (kept across re-imports; `img` there replaces a product photo, `price`/`old` replace the imported price and crossed-out price — used for the imported boxes, `old` = their items bought one by one, checked 2026-12-07; «مجموعة شخص الواحد» 1842413 = one-person basics, 4.9 KD, photo re-rendered by tools/box_photos/make_old.py).
- The shop's own value boxes (ids 91000xx) live in `data/house_products.json`, made by `tools/house_boxes.py` (contents = real store items; `old` = items bought one by one). Each has `contents`, shown as «شنو فيها؟» on the website and app cards. Box photos `static/img/box-*.jpg` were rendered from the items' photos. Products are listed in category order.
- Choice lists: custom box 1843102 (12–20 picks, same item may repeat, customer pays ≥ 10 KD after discount, price = sum − 5%), custom basket 1881966 (5.5 + extras, exactly 7 picks, same item may repeat), watermelon tray 1881816 (pick 1 weight).
- Featured ids for home/offers in `catalog.FEATURED`.
- Categories: `catalog.CATEGORIES` (icons from tools/category_art.py). Nuts, juices, pickles, groceries, household (added 2026-12-08) start empty: `public_categories` hides any category with no visible product, so they appear on the site/app once the owner puts a product in them from the dashboard.

## Decisions already made
- UI is Arabic, right-to-left, mobile-first. Talk to the owner in Kuwaiti Arabic.
- Delivery: general fee 1.500 KWD, free from 20 KWD, minimum order 4.500 KWD. Per-area fee and free-over are set by the owner in dashboard Settings (setting `area_fees`, `catalog.AREA_FEES`; blank = general, free-over 0 = never free there). Delivery time slots in `catalog.py` are still placeholders.
- Payments: MyFatoorah (`payments.py`, modes mock/test/live). The owner pastes the API keys (test + live) and picks the mode in Dashboard → الدفع (setting `payment`; overrides the PAYMENT_MODE / MYFATOORAH_API_KEY env vars, which stay as fallback). Switching to live needs a confirm tick. Never ask for keys in chat.
- Prices are recalculated on the server from `catalog.py`; never trust client prices.
- Product photos live in `static/img/` (downloaded from Ordable, resized). Category images are 3D-style SVGs from `tools/category_art.py` — owner wants realistic/3D looks, not flat drawings.

## Design (v2, «طازج ونظيف», chosen 2026-12-02)
Sage background #f6f8f4, white borderless cards with soft shadows, deep green #0f3d24 + lime #c6f36b accent, font Readex Pro (site, dashboard, app).
Site/dashboard: a "Design v2" override layer at the end of `static/style.css` and `static/admin.css`; app: palette in `mobile/src/theme.js`. Icons are SVG/Ionicons, not emoji. Old look: git tag `design-v2-before`.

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

## Hosting
Live on Render Starter ($7) + 1GB disk at /var/data: https://fruits-and-roots-sltv.onrender.com (service `fruits-and-roots`, Frankfurt, Blueprint-managed via render.yaml, from GitHub `alkanderi90-oss/fruits-and-roots`, branch main — pushing to main redeploys). DB_PATH=/var/data/orders.db, MEDIA_DIR=/var/data/media, so orders and dashboard edits survive restarts.
PAYMENT_MODE=mock still. Admin password is the ADMIN_PASSWORD env var in Render (owner sets it; never ask for it in chat).
`mobile/.env` points the app at this URL.

## Open items (status as of 2026-12-02) — where to pick up
- Domain: Ordable controls fruitsandrootskw.com (owner meeting them 2026-12-08, message drafted asking for transfer/DNS access). Plan: connect new.fruitsandrootskw.com to Render first, then the root + www, then cancel Ordable.
- App stores: Google Play developer account opened 2026-12-08. Apple Developer ($99/yr) waits for the D-U-N-S number (D&B questionnaire sent 2026-12-08). Once approved: owner adds us + the Expo account (team madawdols-team); switch mobile runtimeVersion policy from sdkVersion to appVersion; EAS build; store listings in Arabic + English; submit.
- Real payments: owner rotates the MyFatoorah key (it was pasted in chat once) and sets MYFATOORAH_API_KEY on Render themselves; then PAYMENT_MODE=live only with the owner's explicit OK.
- Owner fills in the dashboard Settings: real delivery slots, and invoice header fields (IBAN, commercial registration).
- Custom box 1843102 choice prices = store prices for the same amount (2026-12-08, data/overrides.json choice_prices). Pomegranate 0.9 = Yemeni (owner's pick). No store match, left as is: cucumbers 1 kg 0.35, tomato tray 1.75, romaine 350 g 0.35, dill 0.18.

## Owner dashboard (/admin)
- Code: admin.py (routes), storedb.py (database, stock, settings), templates/admin/, static/admin.css + admin.js. Login = ADMIN_PASSWORD (basic auth).
- Dashboard edits live in the database (product_edits, variant_edits, choice_edits, custom_products, settings, stock_moves), applied over data/products.json by catalog.apply_edits(); a `rev` counter in settings makes every gunicorn worker reload after a change.
- Stock: NULL = not counted. Paid order removes stock once (orders.stock_taken); cancelling a paid order puts it back.
- Shelf life: adding stock opens a «وصلت بضاعة» dialog (qty, arrival date, days it stays good → product_edits.shelf_days). Each delivery is a row in stock_batches; what is left of each is worked out first-in-first-out from the current stock (storedb.live_batches). Stock page lists them with days since arrival / days left; «تالف» writes off what is left of one delivery. Alert days = setting expiry_alert (default 2).
- Night/day mode: button in the sidebar, saved in localStorage `adminTheme` (default = device setting). Dark colors are the `html[data-theme=dark]` block at the end of admin.css; invoices stay white paper.
- New products' photos go to MEDIA_DIR (next to the database). On Render free plan the disk is wiped on each deploy/restart — orders, edits and photos need a paid plan with a disk (set DB_PATH and MEDIA_DIR onto it).

## Delivery (couriers.py, /admin/delivery)
- Four ways, each switched on in Dashboard → التوصيل (setting `couriers`; keys stay on the server, never shown back):
  Armada (API v0, `Authorization: Key`, staging/live), Mashkor (Order Integration API; token + secret + branch_id + API host from Mashkor — host not public),
  outside courier company and shop driver (WhatsApp message + public link /courier/<token> where they press «استلمت» / «تم التوصيل»).
- Orders page: per paid order «أرسل التوصيل مع…» buttons; shows courier status, driver, tracking link, refresh/cancel. Optional auto-send of every paid order to Armada or Mashkor (failure → staff note).
- Status webhooks: /hooks/armada (Authorization = our order-webhook-key), /hooks/mashkor (webhook_token); courier status moves our order to out/delivered and pushes to the app.
- Orders keep address pieces in `orders.addr` (JSON); older orders are parsed from the address text.
- Not yet tried against the real Armada/Mashkor accounts (tests mock their APIs).

## Near-expiry deals («عروض اليوم»)
- catalog.apply_deals (run from storedb.refresh_catalog, which also reloads when the date changes): an item whose oldest delivery still on the shelf (storedb.live_batches) goes bad within `days` days sells `pct`% off (rounded to 5 fils) until that delivery is sold out. Adds category "deal" (catalog.DEAL_CAT, icon static/cats/deal.svg) first, only while deals exist; p["deal"], variant "old".
- Setting `deals` {on, pct, days} in Dashboard → Settings → المخزون (default on, 25%, 1 day). Stock page lists what is on deal. Needs «تصلح كم يوم» when stock arrives.

## Weekly subscriptions (subs.py, /admin/subs, /sub/<token>)
- Checkout tick «كرر هالطلب كل أسبوع» + weekday (site + app): `repeat: "weekly", weekday` (Python weekday, Mon=0). Every line gets `subs` pct off (setting `subs` {on, pct}, default on 5%), except lines already below their normal price (boxes, sales, deals, build-your-own discount: subs.already_off; same rule in static/store.js and mobile/src/store.js alreadyOff). Saves a subscription (status pending → active when that first order is paid, storedb.mark_paid); orders.sub_id links them.
- First payment = this order + next week's order in advance (owner's rule 2026-12-07, so nobody takes the discount once and cancels): a «custom» line «دفعة الأسبوع الجاي مقدماً» (subs.prepay_line) on the first order; the week is kept in subscriptions.prepaid, paid_ahead=1 once paid. subs.make_order makes that week already paid (total 0, stock taken) even if the customer paused or cancelled. After that week by week as below. Checkout shows the row «طلب الأسبوع الجاي مقدماً» (static/store.js, mobile totalsFor `prepay`).
- The day before each delivery day subs.run_due (called from before_request at most every 10 min per worker; claims a week by moving next_date first) makes a pending order priced from the catalog (app.price_cart lenient: out-of-stock items left out), notes say the delivery day, push to the app. Customer pays from /order/<id>. Staff: /admin/subs (WhatsApp pay link, make this week's order now, pause/resume/cancel). Customer: /sub/<token> (skip a week, pause, change day, cancel).

## Shop till / POS (pos.py, /pos)
- iPad web app at /pos (add to home screen from Safari). Unlock with the cashier PIN the owner sets in Dashboard → Settings → «الكاشير» (stored hashed as `pos_pin`; changing it or «اقفل كل أجهزة الكاشير» bumps `pos_rev` and locks every iPad). Session cookie lasts 30 days; Flask secret is made once and kept in settings (`secret`).
- Sale = an order with channel 'pos', paid, delivered, `pos_pay` cash/knet, `discount`, `cash_given`; prices recalculated on the server; stock taken (quantities may be decimal, e.g. 1.5 kg). Free items use id "custom" (no stock). Build-your-own boxes are not sold at the till.
- 80mm receipt at /pos/receipt/<id> (AirPrint), WhatsApp receipt if a phone is entered, «مبيعات اليوم» with cash/KNET totals, reprint and same-day cancel (stock goes back).
- Dashboard orders: filter «بيع بالمحل», purple pill; till sales count in the overview sales.

## Restaurant supply (b2b.py, /admin/restaurants)
- Restaurants with their own prices (restaurant_prices), invoices (draft → issued → paid / cancelled), payments (invoice_payments).
- Issuing takes stock (records what was really taken per line as "taken"); cancelling puts exactly that back. Free-text lines don't touch stock. Quantities can be fractional (kg).
- Public share link /invoice/<token> (no login, unguessable token). Invoice header/IBAN/prefix live in Settings → فواتير المطاعم.
