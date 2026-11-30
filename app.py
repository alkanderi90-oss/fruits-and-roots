import hmac
import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from functools import wraps
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv
from flask import (Flask, Response, abort, g, jsonify, redirect, render_template,
                   request, url_for)

load_dotenv()

import catalog  # noqa: E402
import payments  # noqa: E402

app = Flask(__name__)
# Behind a hosting proxy (Render): trust its X-Forwarded-* headers so links use https and the real host
from werkzeug.middleware.proxy_fix import ProxyFix  # noqa: E402
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.json.sort_keys = False  # keep governorates in their natural order for the app
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "orders.db"))
os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
MAX_QTY = 50
FULFILMENT = {"new": "جديد", "preparing": "قيد التجهيز", "out": "مع المندوب", "delivered": "تم التوصيل", "cancelled": "ملغي"}


# ---------------- database ----------------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    with sqlite3.connect(DB_PATH) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            public_id TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL,
            name TEXT NOT NULL, phone TEXT NOT NULL,
            area TEXT NOT NULL, address TEXT NOT NULL,
            slot TEXT NOT NULL, notes TEXT,
            items TEXT NOT NULL,
            subtotal TEXT NOT NULL, delivery TEXT NOT NULL, total TEXT NOT NULL,
            payment_status TEXT NOT NULL DEFAULT 'pending',
            invoice_id TEXT,
            fulfilment TEXT NOT NULL DEFAULT 'new')""")
        cols = {r[1] for r in c.execute("PRAGMA table_info(orders)")}
        if "push_token" not in cols:
            c.execute("ALTER TABLE orders ADD COLUMN push_token TEXT")


init_db()


def base_url():
    return (os.environ.get("BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or request.host_url).rstrip("/")


def kd(v) -> str:
    return f"{Decimal(v):.3f} د.ك"


app.jinja_env.filters["kd"] = kd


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
    products = [{**p, "img": b + p["img"]} for p in catalog.public_products()]
    cats = [{**c, "icon": f"{b}/static/cats/{c['icon']}.svg"} for c in catalog.CATEGORIES]
    return jsonify(
        products=products, categories=cats, areas=catalog.AREAS, slots=catalog.DELIVERY_SLOTS,
        settings={"fee": float(catalog.DELIVERY_FEE), "freeOver": float(catalog.FREE_DELIVERY_OVER),
                  "minOrder": float(catalog.MIN_ORDER)},
        whatsapp=catalog.STORE_WHATSAPP, phone=catalog.STORE_PHONE, paymentMode=payments.mode(),
    )


def _order_json(row):
    return {
        "id": row["id"], "publicId": row["public_id"], "createdAt": row["created_at"],
        "name": row["name"], "area": row["area"], "address": row["address"], "slot": row["slot"],
        "notes": row["notes"], "items": json.loads(row["items"]),
        "subtotal": row["subtotal"], "delivery": row["delivery"], "total": row["total"],
        "paymentStatus": row["payment_status"], "fulfilment": row["fulfilment"],
        "fulfilmentLabel": FULFILMENT.get(row["fulfilment"], row["fulfilment"]),
    }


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
    try:
        url = payments.create_invoice(dict(row), json.loads(row["items"]), base_url())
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
    c.commit()
    return jsonify(ok=True)


def notify_order(row, status):
    """Send a push notification to the app that placed this order (if any)."""
    token = row["push_token"]
    if not token or status not in ("preparing", "out", "delivered"):
        return
    body = {"preparing": "طلبك قيد التجهيز 🧺", "out": "طلبك طلع مع المندوب 🚚", "delivered": "تم توصيل طلبك، بالعافية 🍏"}[status]
    try:
        requests.post("https://exp.host/--/api/v2/push/send", timeout=10, json={
            "to": token, "title": f"طلب رقم #{row['id']}", "body": body,
            "data": {"publicId": row["public_id"]}, "sound": "default",
        })
    except requests.RequestException as e:
        app.logger.warning("Push failed for order %s: %s", row["id"], e)


# ---------------- storefront ----------------
@app.get("/")
def index():
    return render_template(
        "index.html",
        products=catalog.public_products(),
        categories=catalog.CATEGORIES,
        cdn=catalog.CDN,
        areas=catalog.AREAS,
        slots=catalog.DELIVERY_SLOTS,
        settings={
            "fee": float(catalog.DELIVERY_FEE),
            "freeOver": float(catalog.FREE_DELIVERY_OVER),
            "minOrder": float(catalog.MIN_ORDER),
        },
        whatsapp=catalog.STORE_WHATSAPP,
        payment_mode=payments.mode(),
    )


PHONE_RE = re.compile(r"^[4569]\d{7}$")


def _clean(s, n):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def _check_bundle(p, picked):
    """Validate a customer-built bundle. Returns (choice names, error message)."""
    rule = p["builder"]
    ids = [x for x in picked.split(".") if x]
    if len(ids) != rule["pick"] or len(set(ids)) != len(ids):
        return [], f"«{p['name']}» لازم تختار فيها {rule['pick']} صنف مختلف"
    names = []
    for cid in ids:
        c = catalog.PRODUCTS.get(cid)
        if not c or c["cat"] not in rule["from"]:
            return [], f"اختيار غير صحيح في «{p['name']}»"
        if not c["in_stock"]:
            return [], f"«{c['name']}» في {p['name']} غير متوفر حالياً، غيّره بصنف ثاني"
        names.append(c["name"] + (f" ({c['origin']})" if c["origin"] and c["origin"] != "متعدد الدول" else ""))
    return names, None


@app.post("/api/checkout")
def checkout():
    data = request.get_json(silent=True) or {}
    errors = {}

    # cart — recalculated from the server catalog, never from client prices
    items, subtotal = [], Decimal("0")
    cart = data.get("cart") if isinstance(data.get("cart"), dict) else {}
    for key, qty in cart.items():
        # normal item: "fr1"   |   built bundle: "pk1|fr1.vg2.kw3..."
        pid, _, picked = str(key).partition("|")
        p = catalog.PRODUCTS.get(pid)
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            continue
        if not p or qty < 1:
            continue
        if not p["in_stock"]:
            errors["cart"] = f"«{p['name']}» غير متوفر حالياً"
            continue
        choices = []
        if p["builder"]:
            choices, err = _check_bundle(p, picked)
            if err:
                errors["cart"] = err
                continue
        elif picked:
            continue
        qty = min(qty, MAX_QTY)
        line = {"id": pid, "name": p["name"], "qty": qty, "price": str(p["price"])}
        if choices:
            line["choices"] = choices
        items.append(line)
        subtotal += p["price"] * qty
    if not items:
        errors["cart"] = errors.get("cart") or "السلة فاضية"
    elif subtotal < catalog.MIN_ORDER:
        errors["cart"] = f"الحد الأدنى للطلب {kd(catalog.MIN_ORDER)}"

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
        errors["name"] = "اكتب الاسم"
    if not PHONE_RE.match(phone):
        errors["phone"] = "رقم الهاتف لازم يكون ٨ أرقام"
    if area not in catalog.ALL_AREAS:
        errors["area"] = "اختار المنطقة"
    if not block:
        errors["block"] = "مطلوب"
    if not street:
        errors["street"] = "مطلوب"
    if not house:
        errors["house"] = "مطلوب"
    if slot not in catalog.DELIVERY_SLOTS:
        errors["slot"] = "اختار وقت التوصيل"
    if errors:
        return jsonify(ok=False, errors=errors), 400

    delivery = catalog.delivery_fee(subtotal)
    total = subtotal + delivery
    address = f"قطعة {block}، شارع {street}" + (f"، جادة {avenue}" if avenue else "") + f"، منزل {house}"
    order = {
        "public_id": secrets.token_urlsafe(10),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "name": name, "phone": phone, "area": area, "address": address,
        "slot": slot, "notes": notes, "items": json.dumps(items, ensure_ascii=False),
        "subtotal": str(subtotal), "delivery": str(delivery), "total": str(total),
    }
    c = db()
    c.execute(f"INSERT INTO orders ({','.join(order)}) VALUES ({','.join('?' * len(order))})", list(order.values()))
    c.commit()

    try:
        url = payments.create_invoice(order, items, base_url())
    except payments.PaymentError as e:
        app.logger.error("Payment init failed for %s: %s", order["public_id"], e)
        c.execute("UPDATE orders SET payment_status='failed' WHERE public_id=?", (order["public_id"],))
        c.commit()
        return jsonify(ok=False, errors={"payment": "صار خطأ بالاتصال ببوابة الدفع، حاول مرة ثانية"}), 502
    return jsonify(ok=True, url=url, publicId=order["public_id"], total=order["total"])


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
            c.execute("UPDATE orders SET payment_status='paid', invoice_id=? WHERE id=?", (st["invoice_id"], row["id"]))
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
            c.execute("UPDATE orders SET payment_status=?, invoice_id=? WHERE id=?",
                      ("paid" if ok else "failed", "MOCK-" + str(row["id"]), row["id"]))
            c.commit()
        return redirect(url_for("order_page", public_id=public_id))
    return render_template("mock_pay.html", o=row)


@app.get("/order/<public_id>")
def order_page(public_id):
    row = db().execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row:
        abort(404)
    return render_template("order.html", o=row, items=json.loads(row["items"]), whatsapp=catalog.STORE_WHATSAPP)


@app.post("/api/retry/<public_id>")
def retry_payment(public_id):
    c = db()
    row = c.execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    if not row or row["payment_status"] == "paid":
        abort(404)
    c.execute("UPDATE orders SET payment_status='pending' WHERE id=?", (row["id"],))
    c.commit()
    try:
        url = payments.create_invoice(dict(row), json.loads(row["items"]), base_url())
    except payments.PaymentError:
        return render_template("message.html", title="بوابة الدفع ما ترد", body="حاول بعد شوي."), 502
    return redirect(url)


# ---------------- admin ----------------
def admin_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        pw = os.environ.get("ADMIN_PASSWORD", "")
        auth = request.authorization
        if not pw or not auth or not hmac.compare_digest(auth.password or "", pw):
            return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="admin"'})
        if request.method == "POST":
            origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
            if urlparse(origin).netloc != request.host:
                abort(403)
        return f(*a, **kw)
    return wrapper


@app.get("/admin")
@admin_required
def admin():
    show = request.args.get("show", "paid")
    q = "SELECT * FROM orders" + ("" if show == "all" else " WHERE payment_status='paid'") + " ORDER BY id DESC LIMIT 300"
    rows = db().execute(q).fetchall()
    orders = [{**dict(r), "items_list": json.loads(r["items"])} for r in rows]
    today = datetime.now(timezone.utc).date().isoformat()
    paid_today = [o for o in orders if o["payment_status"] == "paid" and o["created_at"].startswith(today)]
    return render_template("admin.html", orders=orders, show=show, fulfilment=FULFILMENT,
                           today_count=len(paid_today),
                           today_total=sum((Decimal(o["total"]) for o in paid_today), Decimal("0")))


@app.post("/admin/order/<int:oid>")
@admin_required
def admin_update(oid):
    status = request.form.get("fulfilment")
    if status not in FULFILMENT:
        abort(400)
    c = db()
    c.execute("UPDATE orders SET fulfilment=? WHERE id=?", (status, oid))
    c.commit()
    row = c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if row:
        notify_order(row, status)
    return redirect(url_for("admin", show=request.args.get("show", "paid")))


@app.errorhandler(404)
def not_found(_):
    return render_template("message.html", title="الصفحة مو موجودة", body="ارجع للمتجر وكمّل تسوقك."), 404


if __name__ == "__main__":
    # HOST=0.0.0.0 lets phones on the same Wi-Fi reach this computer (testing only)
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", 5000)))
