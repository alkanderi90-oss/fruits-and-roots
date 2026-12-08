import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import requests
from dotenv import load_dotenv
from flask import (Flask, abort, jsonify, redirect, render_template, request,
                   send_from_directory, url_for)

load_dotenv()

import catalog  # noqa: E402
import i18n  # noqa: E402
import storedb  # noqa: E402
from storedb import db  # noqa: E402
import payments  # noqa: E402
import couriers  # noqa: E402
import subs  # noqa: E402

app = Flask(__name__)


@app.context_processor
def _asset_version():
    """?v=<file time> on the site's CSS/JS, so phones pick up a new design right after a deploy."""
    def v(name):
        try:
            return int(os.path.getmtime(os.path.join(app.static_folder, name)))
        except OSError:
            return 0
    return {"asset_v": v}
# Behind a hosting proxy (Render): trust its X-Forwarded-* headers so links use https and the real host
from werkzeug.middleware.proxy_fix import ProxyFix  # noqa: E402
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.json.sort_keys = False  # keep governorates in their natural order for the app


@app.url_defaults
def static_version(endpoint, values):
    """Add ?v=<file time> to /static links so visitors get new CSS/JS right after a deploy."""
    if endpoint == "static" and "filename" in values and "v" not in values:
        try:
            values["v"] = int(os.path.getmtime(os.path.join(app.static_folder, values["filename"])))
        except OSError:
            pass


MAX_QTY = 50
FULFILMENT = {"new": "جديد", "preparing": "قيد التجهيز", "out": "مع المندوب", "delivered": "تم التوصيل", "cancelled": "ملغي"}
FULFILMENT_EN = {"new": "Received", "preparing": "Preparing", "out": "Out for delivery", "delivered": "Delivered", "cancelled": "Cancelled"}


# ---------------- database ----------------
app.teardown_appcontext(storedb.close_db)
storedb.init_db()
subs.init_db()
app.secret_key = storedb.app_secret()
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")), PERMANENT_SESSION_LIFETIME=timedelta(days=30))


@app.before_request
def load_edits():
    storedb.refresh_catalog()
    if not request.path.startswith("/static/"):
        subs.maybe_run(price_cart)  # make this week's subscription orders (every 10 minutes at most)


@app.get("/media/<path:name>")
def media(name):
    """Photos of products added from the dashboard (kept on the data disk)."""
    return send_from_directory(storedb.MEDIA_DIR, name, max_age=30 * 24 * 3600)


def base_url():
    return (os.environ.get("BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or request.host_url).rstrip("/")


def get_lang() -> str:
    """Language for this visit: ?lang=… wins, then the saved cookie, then Arabic."""
    q = request.args.get("lang")
    if q in i18n.LANGS:
        return q
    c = request.cookies.get("lang")
    return c if c in i18n.LANGS else "ar"


@app.after_request
def remember_lang(resp):
    q = request.args.get("lang")
    if q in i18n.LANGS:
        resp.set_cookie("lang", q, max_age=365 * 24 * 3600, samesite="Lax")
    return resp


def kd(v, lang=None) -> str:
    lang = lang or (get_lang() if request else "ar")
    return f"KD {Decimal(v):.3f}" if lang == "en" else f"{Decimal(v):.3f} د.ك"


def _variant(p, vid):
    return next((v for v in p["variants"] if v["id"] == vid), None) if p else None


def item_name(item, lang):
    """Order line name in the page language (orders store the Arabic name)."""
    p = catalog.PRODUCTS.get(item.get("id"))
    if lang != "en" or not p:
        return (lang == "en" and item.get("name_en")) or item["name"]
    v = _variant(p, item.get("variant_id"))
    return f'{p["name_en"]} – {v["label_en"]}' if v else p["name_en"]


def group_names(names):
    """["موز", "موز", "كيوي"] -> ["موز ×2", "كيوي"], keeping first-seen order."""
    counts = {}
    for n in names:
        counts[n] = counts.get(n, 0) + 1
    return [f"{n} ×{k}" if k > 1 else n for n, k in counts.items()]


def item_choices(item, lang):
    p = catalog.PRODUCTS.get(item.get("id"))
    if lang == "en" and p and p["options"] and item.get("choice_ids"):
        by = {c["id"]: c for c in p["options"]["choices"]}
        return group_names([by[c]["name_en"] for c in item["choice_ids"] if c in by])
    return item.get("choices") or []


app.jinja_env.filters["kd"] = kd
app.jinja_env.globals.update(item_name=item_name, item_choices=item_choices,
                             area_en=lambda a: catalog.AREA_EN.get(a, a))


@app.get("/healthz")
def healthz():
    return "ok"


# ---------------- mobile app API ----------------
@app.after_request
def api_cors(resp):
    # The app (and its web preview) call /api/* from another origin. No cookies are used.
    if request.path.startswith("/api/"):
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.get("/api/store")
def api_store():
    """Everything the app needs to show the shop, with absolute image URLs."""
    b = base_url()
    products = [{**p, "img": b + p["img"], "variants": [{**v, "img": b + v["img"] if v["img"] else ""} for v in p["variants"]],
                 **({"contents": [{**c, "img": b + c["img"] if c["img"] else ""} for c in p["contents"]]} if p.get("contents") else {})}
                for p in catalog.public_products()]
    cats = [{**c, "icon": f"{b}/static/cats/{c['icon']}.svg"} for c in catalog.public_categories()]
    return jsonify(
        products=products, categories=cats, areas=catalog.AREAS, slots=catalog.DELIVERY_SLOTS,
        areasEn=catalog.AREA_EN, govEn=catalog.GOV_EN, slotsEn=catalog.SLOTS_EN,
        settings={"fee": float(catalog.DELIVERY_FEE), "freeOver": float(catalog.FREE_DELIVERY_OVER),
                  "minOrder": float(catalog.MIN_ORDER), "areaFees": catalog.area_fees_public()},
        whatsapp=catalog.STORE_WHATSAPP, phone=catalog.STORE_PHONE, paymentMode=payments.mode(),
        featured=catalog.FEATURED, paymentMethods=payments.methods(), store=storedb.store_settings(),
        subs=subs.settings(), weekdays=[{"id": d, "ar": subs.DAY_AR[d], "en": subs.DAY_EN[d]} for d in subs.DAYS],
    )


def _order_json(row):
    return {
        "id": row["id"], "publicId": row["public_id"], "createdAt": row["created_at"],
        "name": row["name"], "area": row["area"], "address": row["address"], "slot": row["slot"],
        "notes": row["notes"], "items": json.loads(row["items"]),
        "subtotal": row["subtotal"], "delivery": row["delivery"], "total": row["total"],
        "paymentStatus": row["payment_status"], "fulfilment": row["fulfilment"],
        "fulfilmentLabel": FULFILMENT.get(row["fulfilment"], row["fulfilment"]),
        "fulfilmentLabelEn": FULFILMENT_EN.get(row["fulfilment"], row["fulfilment"]),
        "areaEn": catalog.AREA_EN.get(row["area"], row["area"]),
        "slotEn": dict(zip(catalog.DELIVERY_SLOTS, catalog.SLOTS_EN)).get(row["slot"], row["slot"]),
        "itemsEn": [{**i, "name": item_name(i, "en"), "choices": item_choices(i, "en")} for i in json.loads(row["items"])],
        "subUrl": sub_url(row),
    }


def sub_url(row):
    """Page where the customer manages the weekly subscription this order belongs to (or None)."""
    if not row["sub_id"]:
        return None
    s = db().execute("SELECT token FROM subscriptions WHERE id=?", (row["sub_id"],)).fetchone()
    return f"{base_url()}/sub/{s['token']}" if s else None


@app.get("/api/order/<public_id>")
def api_order(public_id):
    row = db().execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row:
        return jsonify(ok=False), 404
    return jsonify(ok=True, order=_order_json(row))


@app.post("/api/order/<public_id>/pay")
def api_order_pay(public_id):
    """New payment link for an unpaid order (used by the app's "try again")."""
    c = db()
    row = c.execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row or row["payment_status"] == "paid":
        return jsonify(ok=False), 404
    c.execute("UPDATE orders SET payment_status='pending' WHERE id=?", (row["id"],))
    c.commit()
    body = request.get_json(silent=True) or {}
    method = body.get("method") or row["pay_method"] or 1
    try:
        url = payments.create_invoice(dict(row), json.loads(row["items"]), base_url(), method)
    except payments.PaymentError:
        return jsonify(ok=False, errors={"payment": "بوابة الدفع ما ترد، حاول بعد شوي"}), 502
    return jsonify(ok=True, url=url)


EXPO_TOKEN_RE = re.compile(r"^(Exponent|Expo)PushToken\[[A-Za-z0-9_-]{10,}\]$")


@app.post("/api/push-token")
def api_push_token():
    data = request.get_json(silent=True) or {}
    token = str(data.get("token") or "")
    if not EXPO_TOKEN_RE.match(token):
        return jsonify(ok=False), 400
    c = db()
    c.execute("UPDATE orders SET push_token=? WHERE public_id=?", (token, str(data.get("publicId") or "")))
    c.execute("""UPDATE subscriptions SET push_token=? WHERE id=(SELECT sub_id FROM orders WHERE public_id=?)""",
              (token, str(data.get("publicId") or "")))
    c.commit()
    return jsonify(ok=True)


def notify_order(row, status):
    """Send a push notification to the app that placed this order (if any)."""
    token = row["push_token"]
    if not token or status not in ("preparing", "out", "delivered"):
        return
    en = row["lang"] == "en"
    body = ({"preparing": "Your order is being prepared 🧺", "out": "Your order is out for delivery 🚚", "delivered": "Your order was delivered, enjoy 🍏"}
            if en else {"preparing": "طلبك قيد التجهيز 🧺", "out": "طلبك طلع مع المندوب 🚚", "delivered": "تم توصيل طلبك، بالعافية 🍏"})[status]
    try:
        requests.post("https://exp.host/--/api/v2/push/send", timeout=10, json={
            "to": token, "title": f"Order #{row['id']}" if en else f"طلب رقم #{row['id']}", "body": body,
            "data": {"publicId": row["public_id"]}, "sound": "default",
        })
    except requests.RequestException as e:
        app.logger.warning("Push failed for order %s: %s", row["id"], e)


# ---------------- storefront ----------------
@app.get("/")
def index():
    lang = get_lang()
    en = lang == "en"
    return render_template(
        "index.html",
        lang=lang, t=i18n.S[lang], js_text=i18n.JS[lang],
        products=catalog.localized_products(lang),
        categories=[{**c, "name": c["name_en"]} if en else c for c in catalog.public_categories()],
        cdn=catalog.CDN,
        # (label, [(value, label)]) — values stay Arabic so orders read the same for staff
        areas=[(catalog.GOV_EN[g] if en else g, [(a, catalog.AREA_EN[a] if en else a) for a in lst])
               for g, lst in catalog.AREAS.items()],
        slots=list(zip(catalog.DELIVERY_SLOTS, catalog.SLOTS_EN if en else catalog.DELIVERY_SLOTS)),
        pay_methods=payments.methods(),
        settings={
            "fee": float(catalog.DELIVERY_FEE),
            "freeOver": float(catalog.FREE_DELIVERY_OVER),
            "minOrder": float(catalog.MIN_ORDER),
            "areaFees": catalog.area_fees_public(),
        },
        whatsapp=catalog.STORE_WHATSAPP,
        payment_mode=payments.mode(), subs=subs.settings(), sub_t=i18n.SUB[lang],
        weekdays=[(d, (subs.DAY_EN if en else subs.DAY_AR)[d]) for d in subs.DAYS],
        store=storedb.store_settings(),
    )


PHONE_RE = re.compile(r"^[4569]\d{7}$")


def _clean(s, n):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def _check_line(p, key_rest, sep, E, en):
    """Validate one cart line. Returns (variant, choices, error).

    Cart keys: "<id>" plain product · "<id>:<variant id>" a size · "<id>|<choice>.<choice>" chosen items
    """
    pname = p["name_en"] if en else p["name"]
    if p["variants"]:
        v = _variant(p, key_rest) if sep == ":" else None
        if not v:
            return None, [], E["choose_size"].format(n=pname)
        if not v["in_stock"]:
            return None, [], E["out"].format(n=f'{pname} – {v["label_en"] if en else v["label"]}')
        return v, [], None
    opt = p["options"]
    if opt:
        ids = [x for x in key_rest.split(".") if x] if sep == "|" else []
        by = {c["id"]: c for c in opt["choices"]}
        if any(i not in by for i in ids) or (not opt["repeat"] and len(set(ids)) != len(ids)):
            return None, [], E["bundle_bad"].format(n=pname)
        if not opt["min"] <= len(ids) <= (opt["max"] or catalog.MAX_CHOICES):
            if opt["max"] == 1:
                return None, [], E["choose_one"].format(t=opt["title_en"] if en else opt["title"], n=pname)
            k = opt["min"] if opt["min"] == opt["max"] else (f'{opt["min"]}–{opt["max"]}' if opt["max"] else E["at_least"].format(n=opt["min"]))
            return None, [], E["bundle_n"].format(n=pname, k=k)
        chosen = [by[i] for i in ids]
        if catalog.line_price(p, None, chosen) < opt["min_total"]:  # the customer pays at least this, after the discount
            return None, [], E["box_min"].format(n=pname, v=kd(opt["min_total"], "en" if en else "ar"))
        return None, chosen, None
    if sep:
        return None, [], E["bundle_bad"].format(n=pname)
    return None, [], None


def price_cart(cart, lang, lenient=False):
    """Cart lines priced from the server catalog (never from client prices). Returns (items, subtotal, last error).
    Lines that can't be sold are left out; lenient=True (weekly subscription orders) sells what is left in stock."""
    en = lang == "en"
    E = i18n.ERR[lang]
    items, subtotal, err = [], Decimal("0"), None
    wanted = {}  # (product, size) -> qty, to check stock across lines
    for key, qty in cart.items():
        m = re.match(r"^(\d+)(?:([:|])(.*))?$", str(key))
        if not m:
            continue
        pid, sep, rest = m.group(1), m.group(2) or "", m.group(3) or ""
        p = catalog.PRODUCTS.get(pid)
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            continue
        if not p or qty < 1 or p.get("hidden"):
            continue
        if not p["in_stock"]:
            err = E["out"].format(n=p["name_en"] if en else p["name"])
            continue
        variant, choices, line_err = _check_line(p, rest, sep, E, en)
        if line_err:
            err = line_err
            continue
        qty = min(qty, MAX_QTY)
        left = storedb.available_qty(p, variant)
        k = (pid, variant["id"] if variant else None)
        wanted[k] = wanted.get(k, 0) + qty
        if left is not None and wanted[k] > left and lenient:
            qty -= wanted[k] - int(left)
            wanted[k] = int(left)
            if qty < 1:
                continue
        elif left is not None and wanted[k] > left:
            pname = (p["name_en"] if en else p["name"]) + (f' – {variant["label_en"] if en else variant["label"]}' if variant else "")
            err = E["stock_left"].format(n=pname, k=left)
            continue
        unit = catalog.line_price(p, variant, choices)
        # names are stored in Arabic for the staff who pack the order
        line = {"id": pid, "name": p["name"] + (f' – {variant["label"]}' if variant else ""), "qty": qty, "price": str(unit)}
        if variant:
            line["variant_id"] = variant["id"]
        if choices:
            line["choices"] = group_names([c["name"] for c in choices])
            line["choice_ids"] = [c["id"] for c in choices]
        items.append(line)
        subtotal += unit * qty
    return items, subtotal, err


@app.post("/api/checkout")
def checkout():
    data = request.get_json(silent=True) or {}
    errors = {}
    lang = data.get("lang") if data.get("lang") in i18n.LANGS else "ar"
    en = lang == "en"
    E = i18n.ERR[lang]

    store = storedb.store_settings()
    if not store["open"]:
        msg = (store["closed_msg_en"] if en else store["closed_msg"]) or E["closed"]
        return jsonify(ok=False, errors={"cart": msg}), 400

    cart = data.get("cart") if isinstance(data.get("cart"), dict) else {}
    items, subtotal, cart_err = price_cart(cart, lang)
    if cart_err:
        errors["cart"] = cart_err
    if not items:
        errors["cart"] = errors.get("cart") or E["empty"]
    elif subtotal < catalog.MIN_ORDER:
        errors["cart"] = E["min"].format(v=kd(catalog.MIN_ORDER, lang))
    weekday = None
    if data.get("repeat") == "weekly" and subs.settings()["on"]:
        try:
            weekday = int(data.get("weekday"))
        except (TypeError, ValueError):
            weekday = -1
        if weekday not in subs.DAY_AR:
            errors["weekday"] = E["weekday"]

    name = _clean(data.get("name"), 80)
    phone = re.sub(r"\D", "", str(data.get("phone") or ""))[-8:]
    area = _clean(data.get("area"), 60)
    block = _clean(data.get("block"), 10)
    street = _clean(data.get("street"), 60)
    avenue = _clean(data.get("avenue"), 30)
    house = _clean(data.get("house"), 30)
    slot = _clean(data.get("slot"), 60)
    notes = _clean(data.get("notes"), 300)

    if len(name) < 2:
        errors["name"] = E["name"]
    if not PHONE_RE.match(phone):
        errors["phone"] = E["phone"]
    if area not in catalog.ALL_AREAS:
        errors["area"] = E["area"]
    if not block:
        errors["block"] = E["req"]
    if not street:
        errors["street"] = E["req"]
    if not house:
        errors["house"] = E["req"]
    if slot not in catalog.DELIVERY_SLOTS:
        errors["slot"] = E["slot"]
    try:
        method = int(data.get("method") or 0)
    except (TypeError, ValueError):
        method = 0
    if method not in {m["id"] for m in payments.methods()}:
        errors["method"] = E["method"]
    if errors:
        return jsonify(ok=False, errors=errors), 400

    week = None
    if weekday is not None:  # weekly subscription: a few percent off every line, and next week is paid now too
        subtotal = subs.discount_lines(items, subs.settings()["pct"])
        week = {"items": [dict(i) for i in items], "subtotal": subtotal, "delivery": catalog.delivery_fee(subtotal, area)}
    delivery = catalog.delivery_fee(subtotal, area)
    if week:
        items.append(subs.prepay_line(week, weekday))
        subtotal += week["subtotal"] + week["delivery"]
    total = subtotal + delivery
    if en:
        address = f"Block {block}, Street {street}" + (f", Avenue {avenue}" if avenue else "") + f", House {house}"
    else:
        address = f"قطعة {block}، شارع {street}" + (f"، جادة {avenue}" if avenue else "") + f"، منزل {house}"
    order = {
        "public_id": secrets.token_urlsafe(10),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "name": name, "phone": phone, "area": area, "address": address,
        "addr": json.dumps({"block": block, "street": street, "avenue": avenue, "house": house}, ensure_ascii=False),
        "slot": slot, "notes": notes, "items": json.dumps(items, ensure_ascii=False),
        "subtotal": str(subtotal), "delivery": str(delivery), "total": str(total), "lang": lang,
        "pay_method": method,
    }
    c = db()
    sub_token = None
    if weekday is not None:
        order["sub_id"], sub_token = subs.create(c, order, cart, weekday, week)
    c.execute(f"INSERT INTO orders ({','.join(order)}) VALUES ({','.join('?' * len(order))})", list(order.values()))
    c.commit()

    try:
        url = payments.create_invoice(order, items, base_url(), method)
    except payments.PaymentError as e:
        app.logger.error("Payment init failed for %s: %s", order["public_id"], e)
        c.execute("UPDATE orders SET payment_status='failed' WHERE public_id=?", (order["public_id"],))
        c.commit()
        return jsonify(ok=False, errors={"payment": E["payment"]}), 502
    return jsonify(ok=True, url=url, publicId=order["public_id"], total=order["total"], subToken=sub_token)


@app.get("/payment/callback")
def payment_callback():
    payment_id = request.args.get("paymentId", "")
    if not payment_id:
        abort(400)
    try:
        st = payments.get_status(payment_id)
    except payments.PaymentError as e:
        app.logger.error("Status check failed: %s", e)
        return render_template("message.html", title="ما قدرنا نتأكد من الدفع",
                               body="إذا انخصم المبلغ تواصل معنا بالواتساب وبنتأكد لك."), 502
    c = db()
    row = c.execute("SELECT * FROM orders WHERE public_id=?", (st["reference"],)).fetchone()
    if not row:
        abort(404)
    if row["payment_status"] != "paid":
        if st["paid"] and st["amount"] == Decimal(row["total"]):
            storedb.mark_paid(c, row, st["invoice_id"])
            couriers.auto_send(c, row["id"], base_url())
        elif not st["paid"]:
            c.execute("UPDATE orders SET payment_status='failed', invoice_id=? WHERE id=?", (st["invoice_id"], row["id"]))
        else:
            app.logger.error("Amount mismatch on order %s", row["public_id"])
        c.commit()
    return redirect(url_for("order_page", public_id=row["public_id"]))


# ---- mock gateway (development only) ----
@app.route("/mock-pay/<public_id>", methods=["GET", "POST"])
def mock_pay(public_id):
    if payments.mode() != "mock":
        abort(404)
    c = db()
    row = c.execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row:
        abort(404)
    if request.method == "POST":
        ok = request.form.get("result") == "paid"
        if row["payment_status"] == "pending":
            if ok:
                storedb.mark_paid(c, row, "MOCK-" + str(row["id"]))
                couriers.auto_send(c, row["id"], base_url())
            else:
                c.execute("UPDATE orders SET payment_status='failed', invoice_id=? WHERE id=?", ("MOCK-" + str(row["id"]), row["id"]))
                c.commit()
        return redirect(url_for("order_page", public_id=public_id))
    lang = get_lang()
    return render_template("mock_pay.html", o=row, lang=lang, t=i18n.ORDER[lang])


@app.get("/order/<public_id>")
def order_page(public_id):
    row = db().execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row:
        abort(404)
    lang = get_lang()
    return render_template("order.html", o=row, items=json.loads(row["items"]), whatsapp=catalog.STORE_WHATSAPP, sub_link=sub_url(row),
                           lang=lang, t=i18n.ORDER[lang],
                           slot=dict(zip(catalog.DELIVERY_SLOTS, catalog.SLOTS_EN)).get(row["slot"], row["slot"]) if lang == "en" else row["slot"])


@app.post("/api/retry/<public_id>")
def retry_payment(public_id):
    c = db()
    row = c.execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row or row["payment_status"] == "paid":
        abort(404)
    c.execute("UPDATE orders SET payment_status='pending' WHERE id=?", (row["id"],))
    c.commit()
    try:
        url = payments.create_invoice(dict(row), json.loads(row["items"]), base_url(), row["pay_method"] or 1)
    except payments.PaymentError:
        return render_template("message.html", title="بوابة الدفع ما ترد", body="حاول بعد شوي."), 502
    return redirect(url)


# ---------------- admin dashboard (admin.py) ----------------
import admin  # noqa: E402

import b2b  # noqa: E402  (restaurant supply pages, added to the admin blueprint)

admin.init(notify=notify_order, fulfilment=FULFILMENT)
app.register_blueprint(admin.bp)
app.register_blueprint(couriers.hooks)
import pos  # noqa: E402  (shop till for the iPad)
app.register_blueprint(pos.bp)
couriers.init(notify_order)
app.register_blueprint(b2b.public)
app.register_blueprint(subs.bp)
subs.PRICE_CART = price_cart


def qty_fmt(v):
    """2.0 -> 2, 2.5 -> 2.5 (stock and restaurant quantities can be by weight)."""
    try:
        return storedb.qround(v)
    except (TypeError, ValueError):
        return v


app.jinja_env.filters["qty"] = qty_fmt


@app.errorhandler(404)
def not_found(_):
    t = i18n.ORDER[get_lang()]
    return render_template("message.html", title=t["nf_title"], body=t["nf_body"], lang=get_lang()), 404


if __name__ == "__main__":
    # HOST=0.0.0.0 lets phones on the same Wi-Fi reach this computer (testing only)
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", 5000)))
