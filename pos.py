"""Point of sale for the shop's iPad at /pos. The cashier unlocks it with a PIN the owner sets in the dashboard
(Settings → الكاشير); the iPad stays unlocked for 30 days. A sale is saved as an order (channel 'pos', paid,
delivered) so it shows in the dashboard sales and takes the items out of stock. Prices come from catalog.py.
"""
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

from flask import Blueprint, abort, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

import catalog
import storedb
from storedb import KW, db

bp = Blueprint("pos", __name__, url_prefix="/pos")
PAY = {"cash": "كاش", "knet": "كي نت", "link": "رابط دفع"}
_fails = {}  # ip -> (count, first time): slow down PIN guessing


def money(x):
    return Decimal(x).quantize(Decimal("0.001"))


def unlocked():
    return session.get("pos") == storedb.get_settings().get("pos_rev", 0)


@bp.before_request
def guard():
    if request.method == "POST":  # same-site only (the session cookie is SameSite=Lax too)
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        if urlparse(origin).netloc != request.host:
            abort(403)
    if request.endpoint not in ("pos.home", "pos.login", "pos.manifest") and not unlocked():
        if request.path.startswith("/pos/api/"):
            return jsonify(ok=False, error="locked"), 401
        return redirect(url_for("pos.home"))


@bp.get("/")
def home():
    s = storedb.get_settings()
    if not unlocked():
        return render_template("pos_login.html", has_pin=bool(s.get("pos_pin")))
    products = []
    for p in catalog.public_products():
        if p["options"]:  # build-your-own boxes need the full picker: sell them online
            continue
        products.append({"id": p["id"], "name": p["name"], "price": p["price"], "img": p["img"], "cats": p["cats"],
                         "stock": p.get("stock"), "in": p["in_stock"],
                         "variants": [{"id": v["id"], "label": v["label"], "price": v["price"], "stock": v.get("stock")} for v in p["variants"]]})
    cats = [c for c in catalog.CATEGORIES if any(c["id"] in p["cats"] for p in products)]
    return render_template("pos.html", products=products, cats=cats, shop=s.get("inv_name") or "فروتس اند روتس")


@bp.post("/login")
def login():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0]
    n, t0 = _fails.get(ip, (0, time.time()))
    if time.time() - t0 > 600:
        n, t0 = 0, time.time()
    if n >= 8:
        return jsonify(ok=False, error="محاولات كثيرة، انطر ١٠ دقايق"), 429
    s = storedb.get_settings()
    pin = str((request.get_json(silent=True) or {}).get("pin") or "")
    if s.get("pos_pin") and pin and check_password_hash(s["pos_pin"], pin):
        _fails.pop(ip, None)
        session.permanent = True
        session["pos"] = s.get("pos_rev", 0)
        return jsonify(ok=True)
    _fails[ip] = (n + 1, t0)
    time.sleep(0.6)
    return jsonify(ok=False, error="الرمز غلط"), 401


@bp.post("/logout")
def logout():
    session.pop("pos", None)
    return jsonify(ok=True)


@bp.get("/manifest.webmanifest")
def manifest():
    return jsonify(name="فروتس اند روتس · الكاشير", short_name="الكاشير", start_url="/pos/", display="standalone",
                   orientation="any", background_color="#0f3d24", theme_color="#0f3d24", dir="rtl", lang="ar",
                   icons=[{"src": url_for("static", filename="img/logo.jpg"), "sizes": "512x512", "type": "image/jpeg"}])


# ---------------- selling ----------------
def _qty(v):
    try:
        q = Decimal(str(v)).quantize(Decimal("0.001"))
    except (InvalidOperation, ValueError):
        return None
    return q if Decimal("0") < q <= Decimal("1000") else None


@bp.post("/api/sale")
def sale():
    data = request.get_json(silent=True) or {}
    items, subtotal = [], Decimal("0")
    for ln in data.get("lines") or []:
        q = _qty(ln.get("qty"))
        if q is None:
            return jsonify(ok=False, error="كمية غير صحيحة"), 400
        if ln.get("custom"):  # a free item typed by the cashier
            name = str(ln.get("name") or "صنف").strip()[:60] or "صنف"
            try:
                unit = money(str(ln.get("price")))
            except (InvalidOperation, ValueError):
                return jsonify(ok=False, error="سعر غير صحيح"), 400
            if not Decimal("0") < unit <= Decimal("1000"):
                return jsonify(ok=False, error="سعر غير صحيح"), 400
            items.append({"id": "custom", "name": name, "price": str(unit), "qty": float(q)})
        else:
            p = catalog.PRODUCTS.get(str(ln.get("id")))
            if not p or p["options"]:
                return jsonify(ok=False, error="منتج غير موجود"), 400
            v = next((x for x in p["variants"] if x["id"] == ln.get("variant")), None)
            if p["variants"] and not v:
                return jsonify(ok=False, error="اختر الحجم"), 400
            unit = money(v["price"] if v else p["price"])
            line = {"id": p["id"], "name": f'{p["name"]} – {v["label"]}' if v else p["name"], "price": str(unit), "qty": float(q)}
            if v:
                line["variant_id"] = v["id"]
            items.append(line)
        subtotal += unit * q
    if not items:
        return jsonify(ok=False, error="السلة فاضية"), 400
    subtotal = money(subtotal)
    d = data.get("discount") or {}
    try:
        dv = Decimal(str(d.get("value") or 0))
    except (InvalidOperation, ValueError):
        dv = Decimal("0")
    discount = money(subtotal * dv / 100 if d.get("type") == "pct" else dv)
    if discount < 0 or discount > subtotal:
        return jsonify(ok=False, error="الخصم أكبر من المجموع"), 400
    total = subtotal - discount
    pay = data.get("pay") if data.get("pay") in PAY else None
    if not pay:
        return jsonify(ok=False, error="اختر طريقة الدفع"), 400
    given = None
    if pay == "cash" and str(data.get("given") or "").strip():
        try:
            given = money(str(data["given"]))
        except (InvalidOperation, ValueError):
            given = None
        if given is not None and given < total:
            return jsonify(ok=False, error="المبلغ المستلم أقل من المطلوب"), 400
    name = str(data.get("name") or "").strip()[:80] or "زبون المحل"
    phone = "".join(ch for ch in str(data.get("phone") or "") if ch.isdigit())[-8:]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    order = {"public_id": secrets.token_urlsafe(10), "created_at": now, "name": name, "phone": phone,
             "area": "المحل", "address": "بيع بالمحل", "slot": "—", "notes": str(data.get("note") or "").strip()[:200],
             "items": json.dumps(items, ensure_ascii=False), "subtotal": str(subtotal), "delivery": "0", "total": str(total),
             "payment_status": "paid", "paid_at": now, "fulfilment": "delivered", "lang": "ar", "channel": "pos",
             "pos_pay": pay, "discount": str(discount), "cash_given": None if given is None else str(given)}
    c = db()
    cur = c.execute(f"INSERT INTO orders ({','.join(order)}) VALUES ({','.join('?' * len(order))})", list(order.values()))
    oid = cur.lastrowid
    c.execute("UPDATE orders SET invoice_id=? WHERE id=?", (f"POS-{oid}", oid))
    storedb.take_stock(c, c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone())
    c.commit()
    return jsonify(ok=True, id=oid, total=str(total), change=str(given - total) if given is not None else None,
                   receipt=url_for("pos.receipt", oid=oid), publicId=order["public_id"])


@bp.get("/receipt/<int:oid>")
def receipt(oid):
    r = db().execute("SELECT * FROM orders WHERE id=? AND channel='pos'", (oid,)).fetchone()
    if not r:
        abort(404)
    import b2b  # shop name/phone/address/footer live with the invoice settings
    return render_template("pos_receipt.html", o=r, items=json.loads(r["items"]), PAY=PAY, s=b2b.inv_settings(),
                           kw=datetime.fromisoformat(r["created_at"]).astimezone(KW))


def _day_rows(day):
    start = datetime.combine(day, datetime.min.time(), KW)
    a, b = (x.astimezone(timezone.utc).isoformat(timespec="seconds") for x in (start, start + timedelta(days=1)))
    return db().execute("SELECT * FROM orders WHERE channel='pos' AND created_at>=? AND created_at<? ORDER BY id DESC", (a, b)).fetchall()


@bp.get("/api/today")
def today():
    rows = _day_rows(datetime.now(KW).date())
    live = [r for r in rows if r["fulfilment"] != "cancelled"]
    by = {k: str(money(sum((Decimal(r["total"]) for r in live if r["pos_pay"] == k), Decimal("0")))) for k in PAY}
    return jsonify(ok=True, count=len(live), total=str(money(sum((Decimal(r["total"]) for r in live), Decimal("0")))), by=by,
                   discount=str(money(sum((Decimal(r["discount"] or 0) for r in live), Decimal("0")))),
                   sales=[{"id": r["id"], "time": datetime.fromisoformat(r["created_at"]).astimezone(KW).strftime("%H:%M"),
                           "total": r["total"], "pay": PAY.get(r["pos_pay"], ""), "name": r["name"], "void": r["fulfilment"] == "cancelled",
                           "n": len(json.loads(r["items"]))} for r in rows[:60]])


@bp.post("/api/sale/<int:oid>/void")
def void(oid):
    """Cancel a sale made today (mistake or return): items go back to stock."""
    c = db()
    r = c.execute("SELECT * FROM orders WHERE id=? AND channel='pos'", (oid,)).fetchone()
    if not r:
        abort(404)
    if datetime.fromisoformat(r["created_at"]).astimezone(KW).date() != datetime.now(KW).date():
        return jsonify(ok=False, error="تقدر تلغي بس مبيعات اليوم، الباقي من الداشبورد"), 400
    if r["fulfilment"] != "cancelled":
        c.execute("UPDATE orders SET fulfilment='cancelled' WHERE id=?", (oid,))
        storedb.return_stock(c, r)
        c.commit()
    return jsonify(ok=True)


def check_pin_format(pin):
    return pin.isdigit() and 4 <= len(pin) <= 8
