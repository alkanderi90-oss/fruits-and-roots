"""Owner dashboard at /admin: sales overview, orders, products & stock, customers, settings.

Login: HTTP basic auth with ADMIN_PASSWORD (any user name).
"""
import csv
import hmac
import io
import json
import os
import re
import secrets
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import wraps
from urllib.parse import urlparse

from flask import Blueprint, Response, abort, jsonify, redirect, render_template, request, url_for

import catalog
import couriers
import storedb
from storedb import KW, db

bp = Blueprint("admin", __name__, url_prefix="/admin")
_deps = {}
PAY = {"paid": "مدفوع", "pending": "بانتظار الدفع", "failed": "فشل الدفع"}
CHANNEL_NAMES = {"sale": "بيع", "cancel": "إلغاء طلب", "add": "إضافة مخزون", "set": "جرد / تعديل", "waste": "تالف",
                 "restaurant": "فاتورة مطعم", "restaurant_cancel": "إلغاء فاتورة مطعم"}


def init(notify, fulfilment):
    _deps.update(notify=notify, fulfilment=fulfilment)


# ---------------- auth ----------------
@bp.before_request
def guard():
    pw = os.environ.get("ADMIN_PASSWORD", "")
    auth = request.authorization
    if not pw or not auth or not hmac.compare_digest(auth.password or "", pw):
        return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="admin"'})
    if request.method == "POST":
        origin = request.headers.get("Origin") or request.headers.get("Referer") or ""
        if urlparse(origin).netloc != request.host:
            abort(403)


@bp.context_processor
def common():
    return {"FUL": _deps["fulfilment"], "PAY": PAY, "CATS": catalog.CATEGORIES, "now_kw": kw_time(storedb.now_iso())}


# ---------------- helpers ----------------
def kw_time(iso):
    return datetime.fromisoformat(iso).astimezone(KW)


def dec(v, field, errors, allow_empty=False):
    if v in (None, "") and allow_empty:
        return None
    try:
        d = Decimal(str(v)).quantize(Decimal("0.001"))
    except (InvalidOperation, ValueError):
        errors.append(f"{field}: رقم غير صحيح")
        return None
    if d < 0 or d > 10000:
        errors.append(f"{field}: رقم غير صحيح")
        return None
    return d


def to_int(v, lo=0, hi=1_000_000):
    try:
        n = int(str(v).strip())
    except (TypeError, ValueError):
        return None
    return n if lo <= n <= hi else None


def to_qty(v, lo=0, hi=1_000_000):
    """Stock amount: whole or by weight (2.5 kg)."""
    try:
        x = float(str(v).strip())
    except (TypeError, ValueError):
        return None
    return storedb.qround(x) if lo <= x <= hi and x == x else None


def kw_today():
    return datetime.now(KW).date()


def to_date(v):
    try:
        return date.fromisoformat(str(v).strip())
    except (TypeError, ValueError):
        return None


def expiry_rows(pid=None):
    """Deliveries still on the shelf with their age and days left, soonest to go bad first."""
    today, alert = kw_today(), storedb.get_settings().get("expiry_alert", 2)
    out = []
    for b in storedb.live_batches(db(), pid):
        arrived = date.fromisoformat(b["arrived"])
        exp = date.fromisoformat(b["expires"]) if b["expires"] else None
        age = (today - arrived).days
        left = (exp - today).days if exp else None
        life = (exp - arrived).days if exp else None
        state = "none" if exp is None else "gone" if left < 0 else "today" if left == 0 else "soon" if left <= alert else "fresh"
        out.append({**b, "label": product_label(b["product_id"], b["variant_id"]), "img": (catalog.PRODUCTS.get(b["product_id"]) or {}).get("img"),
                    "arrived_d": arrived, "expires_d": exp, "age": age, "days_left": left, "state": state,
                    "used": 100 if exp is None or life <= 0 else max(0, min(100, round(age / life * 100)))})
    order = {"gone": 0, "today": 1, "soon": 2, "fresh": 3, "none": 4}
    return sorted(out, key=lambda r: (order[r["state"]], r["days_left"] if r["days_left"] is not None else 0, r["label"]))


def sold_orders(since=None, until=None):
    """Paid, not-cancelled orders (these count as sales)."""
    q = "SELECT * FROM orders WHERE payment_status='paid' AND fulfilment!='cancelled'"
    args = []
    if since:
        q += " AND created_at >= ?"
        args.append(since.astimezone(timezone.utc).isoformat(timespec="seconds"))
    if until:
        q += " AND created_at < ?"
        args.append(until.astimezone(timezone.utc).isoformat(timespec="seconds"))
    return db().execute(q + " ORDER BY id", args).fetchall()


def day_start(d):
    return datetime(d.year, d.month, d.day, tzinfo=KW)


def product_label(pid, vid=None):
    p = catalog.PRODUCTS.get(pid)
    if not p:
        return f"منتج {pid}"
    v = next((x for x in p["variants"] if x["id"] == vid), None) if vid else None
    return p["name"] + (f" – {v['label']}" if v else "")


def low_stock(threshold):
    out = []
    for p in catalog.PRODUCTS.values():
        if p.get("hidden"):
            continue
        if p["stock"] is not None and not p["variants"] and p["stock"] <= threshold:
            out.append({"id": p["id"], "name": p["name"], "stock": p["stock"], "img": p["img"]})
        for v in p["variants"]:
            if v.get("stock") is not None and v["stock"] <= threshold:
                out.append({"id": p["id"], "name": f"{p['name']} – {v['label']}", "stock": v["stock"], "img": p["img"]})
    return sorted(out, key=lambda x: x["stock"])


# ---------------- overview ----------------
@bp.get("/")
def home():
    days = to_int(request.args.get("days"), 1, 365) or 7
    today = datetime.now(KW).date()
    start = day_start(today - timedelta(days=days - 1))
    prev_start = start - timedelta(days=days)
    rows = sold_orders(start)
    prev = sold_orders(prev_start, start)

    def total(rs):
        return sum((Decimal(r["total"]) for r in rs), Decimal("0"))

    sales, prev_sales = total(rows), total(prev)
    by_day = defaultdict(Decimal)
    qty, revenue, areas, slots, customers = Counter(), defaultdict(Decimal), Counter(), Counter(), set()
    items_sold = 0
    for r in rows:
        by_day[kw_time(r["created_at"]).date()] += Decimal(r["total"])
        areas[r["area"]] += 1
        slots[r["slot"]] += 1
        customers.add(r["phone"])
        for it in json.loads(r["items"]):
            key = it["name"]
            q = Decimal(str(it["qty"]))
            qty[key] += q
            revenue[key] += Decimal(it["price"]) * q
            items_sold += q
    chart_days = max(days, 7)
    chart = [(today - timedelta(days=i), by_day.get(today - timedelta(days=i), Decimal("0"))) for i in range(chart_days - 1, -1, -1)]
    top = sorted(revenue.items(), key=lambda x: -x[1])[:8]
    todo = db().execute("""SELECT * FROM orders WHERE payment_status='paid' AND fulfilment IN ('new','preparing','out')
                           ORDER BY id""").fetchall()
    threshold = storedb.get_settings().get("low_alert", 5)
    change = None if not prev_sales else round(float((sales - prev_sales) / prev_sales * 100))
    import b2b
    rest = b2b.b2b_summary(start.date())
    return render_template(
        "admin/home.html", tab="home", days=days, sales=sales, prev_sales=prev_sales, change=change,
        count=len(rows), avg=(sales / len(rows)).quantize(Decimal("0.001")) if rows else Decimal("0"),
        items_sold=items_sold, customers=len(customers),
        delivery=sum((Decimal(r["delivery"]) for r in rows), Decimal("0")),
        chart=chart, chart_max=max([v for _, v in chart] + [Decimal("1")]),
        top=top, top_qty=qty, areas=areas.most_common(8), slots=slots.most_common(),
        todo=todo, low=low_stock(threshold)[:12], threshold=threshold,
        expiring=[b for b in expiry_rows() if b["state"] in ("gone", "today", "soon")],
        pending_pay=db().execute("SELECT COUNT(*) FROM orders WHERE payment_status='pending'").fetchone()[0],
        rest=rest,
    )


@bp.get("/api/ping")
def ping():
    """Polled by the dashboard: newest paid order, so a new one can ring."""
    r = db().execute("SELECT id, name, total FROM orders WHERE payment_status='paid' ORDER BY id DESC LIMIT 1").fetchone()
    open_count = db().execute("SELECT COUNT(*) FROM orders WHERE payment_status='paid' AND fulfilment='new'").fetchone()[0]
    return jsonify(last=r["id"] if r else 0, name=r["name"] if r else "", total=r["total"] if r else "", newCount=open_count)


# ---------------- orders ----------------
def order_query():
    a = request.args
    q, args = "SELECT * FROM orders WHERE 1=1", []
    pay = a.get("pay", "paid")
    if pay in PAY:
        q += " AND payment_status=?"
        args.append(pay)
    if a.get("ch") == "pos":
        q += " AND channel='pos'"
    elif a.get("ch") == "online":
        q += " AND COALESCE(channel,'')!='pos'"
    st = a.get("status", "")
    if st == "open":
        q += " AND fulfilment IN ('new','preparing','out')"
    elif st in _deps["fulfilment"]:
        q += " AND fulfilment=?"
        args.append(st)
    for key, op in (("from", ">="), ("to", "<")):
        try:
            d = datetime.strptime(a.get(key, ""), "%Y-%m-%d").date()
        except ValueError:
            continue
        if key == "to":
            d += timedelta(days=1)
        q += f" AND created_at {op} ?"
        args.append(day_start(d).astimezone(timezone.utc).isoformat(timespec="seconds"))
    s = (a.get("q") or "").strip()
    if s:
        num = re.sub(r"\D", "", s.lstrip("#"))
        q += " AND (name LIKE ? OR phone LIKE ? OR area LIKE ?" + (" OR id=?" if num else "") + ")"
        args += [f"%{s}%", f"%{num or s}%", f"%{s}%"] + ([int(num)] if num else [])
    return q, args


@bp.get("/orders")
def orders():
    q, args = order_query()
    rows = db().execute(q + " ORDER BY id DESC LIMIT 300", args).fetchall()
    orders = [{**dict(r), "items_list": json.loads(r["items"]), "kw": kw_time(r["created_at"]),
               "courier_label": couriers.label(r) if r["courier"] else ""} for r in rows]
    total = sum((Decimal(o["total"]) for o in orders if o["payment_status"] == "paid" and o["fulfilment"] != "cancelled"), Decimal("0"))
    return render_template("admin/orders.html", tab="orders", orders=orders, total=total, a=request.args,
                           ways=couriers.options(), KINDS=couriers.KINDS, cfg=couriers.config())


@bp.post("/order/<int:oid>/status")
def order_status(oid):
    status = request.form.get("fulfilment")
    if status not in _deps["fulfilment"]:
        abort(400)
    c = db()
    row = c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not row:
        abort(404)
    c.execute("UPDATE orders SET fulfilment=? WHERE id=?", (status, oid))
    if status == "cancelled":
        storedb.return_stock(c, row)          # items go back on the shelf
    elif row["fulfilment"] == "cancelled" and row["payment_status"] == "paid":
        storedb.take_stock(c, c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone())
    c.commit()
    _deps["notify"](c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone(), status)
    if request.headers.get("X-Requested-With") == "fetch":
        return jsonify(ok=True)
    return redirect(request.referrer or url_for("admin.orders"))


# ---------------- delivery (Armada, Mashkor, outside couriers, shop driver) ----------------
def _base_url():
    return (os.environ.get("BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or request.host_url).rstrip("/")


@bp.post("/order/<int:oid>/courier/<action>")
def order_courier(oid, action):
    c = db()
    row = c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not row:
        abort(404)
    data = request.get_json(silent=True) or {}
    try:
        if action == "send":
            kind = data.get("kind")
            if kind not in couriers.KINDS:
                abort(400)
            out = couriers.send(c, row, kind, _base_url())
        elif action == "refresh" and row["courier"] in couriers.API_KINDS:
            couriers.refresh(c, row)
            out = {"note": "تحدّثت الحالة"}
        elif action == "cancel" and row["courier"]:
            couriers.cancel(c, row)
            out = {"note": "انلغى الإرسال"}
        else:
            abort(400)
    except couriers.CourierError as e:
        return jsonify(ok=False, error=str(e)), 400
    return jsonify(ok=True, **out)


SECRET_FIELDS = {"armada": ("key",), "mashkor": ("token", "secret")}


@bp.route("/delivery", methods=["GET", "POST"])
def delivery_settings():
    cfg = couriers.config()
    msg = err = None
    if request.method == "POST":
        f = request.form
        if f.get("test") in couriers.API_KINDS:
            try:
                msg = couriers.test(f["test"])
            except couriers.CourierError as e:
                err = str(e)
        else:
            new = {"auto": f.get("auto") if f.get("auto") in couriers.API_KINDS else ""}
            fields = {"armada": ("env",), "mashkor": ("branch_id", "host"), "agency": ("name", "phone"), "driver": ("name", "phone")}
            for kind in couriers.KINDS:
                old, x = cfg.get(kind) or {}, {"on": f.get(f"{kind}_on") == "1"}
                for k in fields[kind]:
                    x[k] = (f.get(f"{kind}_{k}") or "").strip()[:200]
                for k in SECRET_FIELDS.get(kind, ()):  # empty box = keep the saved key
                    v = (f.get(f"{kind}_{k}") or "").strip()
                    x[k] = v[:500] if v else old.get(k, "")
                    if f.get(f"{kind}_{k}_clear") == "1":
                        x[k] = ""
                if kind in ("agency", "driver"):
                    x["phone"] = re.sub(r"\D", "", x["phone"])[-8:]
                if kind == "mashkor" and x["host"] and not x["host"].startswith("https://"):
                    err = "رابط مشكور لازم يبدأ بـ https://"
                if kind in couriers.API_KINDS:
                    x["hook"] = old.get("hook") or secrets.token_urlsafe(18)  # proves status updates really come from them
                new[kind] = x
            if new["auto"] and not couriers.ready(new, new["auto"]):
                err = "الإرسال التلقائي يحتاج الشركة تكون مفعّلة وكل بياناتها معبّاة"
            if not err:
                storedb.set_settings({"couriers": new})
                cfg, msg = couriers.config(), "انحفظت إعدادات التوصيل ✓"
    view = {k: {**v, **{s: bool(v.get(s)) for s in SECRET_FIELDS.get(k, ())}} for k, v in cfg.items() if isinstance(v, dict)}
    return render_template("admin/delivery.html", tab="delivery", c=view, auto=cfg.get("auto", ""), msg=msg, err=err,
                           base=_base_url(), ready={k: couriers.ready(cfg, k) for k in couriers.KINDS}, KINDS=couriers.KINDS)


# ---------------- payment gateway (MyFatoorah) ----------------
@bp.route("/payment", methods=["GET", "POST"])
def payment_settings():
    import payments
    cur = storedb.get_settings().get("payment") or {}
    msg = err = None
    if request.method == "POST":
        f = request.form
        if f.get("test") in ("test", "live"):
            try:
                n = payments.check(f["test"])
                msg = f"المفتاح شغال ✓ ({n} طرق دفع مفعّلة بحسابك)"
            except payments.PaymentError as e:
                err = "المفتاح ما اشتغل: " + ("ما في مفتاح محفوظ" if "not set" in str(e) else str(e)[:200])
        else:
            new = {"mode": f.get("mode") if f.get("mode") in ("mock", "test", "live") else cur.get("mode", "")}
            for m in ("test", "live"):
                v = (f.get(f"key_{m}") or "").strip()
                new[f"key_{m}"] = "" if f.get(f"key_{m}_clear") == "1" else (v[:2000] if v else cur.get(f"key_{m}", ""))
            if new["mode"] == "live" and cur.get("mode") != "live" and f.get("confirm_live") != "1":
                err = "عشان تشغّل الدفع الحقيقي، أكّد بالمربع تحت"
            elif new["mode"] in ("test", "live") and not (new[f"key_{new['mode']}"] or os.environ.get("MYFATOORAH_API_KEY")):
                err = "حط المفتاح أول قبل لا تختار هالوضع"
            else:
                storedb.set_settings({"payment": new})
                payments.forget_methods()
                cur, msg = new, "انحفظ ✓"
    return render_template("admin/payment.html", tab="payment", mode=payments.mode(), saved_mode=cur.get("mode", ""),
                           has={m: bool(cur.get(f"key_{m}")) for m in ("test", "live")}, env_key=bool(os.environ.get("MYFATOORAH_API_KEY")),
                           env_mode=os.environ.get("PAYMENT_MODE", "mock"), msg=msg, err=err, base=_base_url())


@bp.post("/order/<int:oid>/note")
def order_note(oid):
    c = db()
    c.execute("UPDATE orders SET staff_note=? WHERE id=?", ((request.form.get("note") or "")[:500], oid))
    c.commit()
    return redirect(request.referrer or url_for("admin.orders"))


@bp.get("/order/<int:oid>/print")
def order_print(oid):
    r = db().execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not r:
        abort(404)
    return render_template("admin/print.html", o=r, items=json.loads(r["items"]), kw=kw_time(r["created_at"]))


@bp.get("/orders.csv")
def orders_csv():
    q, args = order_query()
    rows = db().execute(q + " ORDER BY id DESC", args).fetchall()
    out = io.StringIO()
    out.write("﻿")  # so Excel opens Arabic correctly
    w = csv.writer(out)
    w.writerow(["رقم الطلب", "التاريخ", "العميل", "الهاتف", "المنطقة", "العنوان", "وقت التوصيل", "المنتجات",
                "المجموع", "التوصيل", "الإجمالي", "الدفع", "الحالة", "رقم الفاتورة"])
    for r in rows:
        items = "؛ ".join(f'{i["qty"]}× {i["name"]}' for i in json.loads(r["items"]))
        w.writerow([r["id"], kw_time(r["created_at"]).strftime("%Y-%m-%d %H:%M"), r["name"], r["phone"], r["area"], r["address"],
                    r["slot"], items, r["subtotal"], r["delivery"], r["total"], PAY.get(r["payment_status"]),
                    _deps["fulfilment"].get(r["fulfilment"]), r["invoice_id"] or ""])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=orders-{datetime.now(KW):%Y%m%d}.csv"})


# ---------------- products & stock ----------------
@bp.get("/products")
def products():
    edits = {r["id"]: dict(r) for r in db().execute("SELECT * FROM product_edits")}
    sold = Counter()
    since = datetime.now(KW) - timedelta(days=30)
    for r in sold_orders(since):
        for it in json.loads(r["items"]):
            sold[it["id"]] += float(it["qty"])
    items = []
    for p in catalog.PRODUCTS.values():
        e = edits.get(p["id"], {})
        base = catalog._BASE.get(p["id"]) or {"in_stock": True}
        avail = base["in_stock"] if e.get("available") is None else bool(e["available"])  # the owner's on/off switch
        items.append({**p, "edit": e, "sold30": sold[p["id"]], "avail": avail})
    threshold = storedb.get_settings().get("low_alert", 5)
    return render_template("admin/products.html", tab="products", items=items, threshold=threshold)


@bp.post("/api/product/<pid>")
def save_product(pid):
    p = catalog.PRODUCTS.get(pid)
    if not p:
        abort(404)
    data = request.get_json(silent=True) or {}
    errors = []
    price = dec(data.get("price"), "السعر", errors) if "price" in data else None
    old = dec(data.get("old"), "السعر قبل الخصم", errors, allow_empty=True) if "old" in data else None
    if errors:
        return jsonify(ok=False, error="، ".join(errors)), 400
    c = db()
    c.execute("INSERT OR IGNORE INTO product_edits (id) VALUES (?)", (pid,))
    sets = {"updated_at": storedb.now_iso()}
    if price is not None:
        sets["price"] = str(price)
    if "old" in data:
        sets["old"] = str(old) if old else "0"
    if "available" in data:
        sets["available"] = 1 if data["available"] else 0
    if "hidden" in data:
        sets["hidden"] = 1 if data["hidden"] else 0
    for k in ("name", "name_en"):
        if k in data and str(data[k]).strip():
            sets[k] = str(data[k]).strip()[:120]
    if "rules" in data and p["options"]:  # box rules: how many items, repeats, least total, discount
        r = data["rules"]
        mn, mx = to_int(r.get("min"), 1, 50), to_int(r.get("max"), 0, 50)
        mt = dec(r.get("min_total") or 0, "الحد الأدنى للمجموعة", errors)
        dp = dec(r.get("discount_pct") or 0, "الخصم", errors)
        if mn is None or mx is None or (mx and mx < mn) or errors or dp > 90:
            return jsonify(ok=False, error="تأكد من الأرقام: الحد الأعلى لازم أكبر من أو يساوي الأدنى، والخصم أقل من ٩٠٪"), 400
        sets["rules"] = json.dumps({"min": mn, "max": mx, "repeat": bool(r.get("repeat")), "min_total": str(mt), "discount_pct": str(dp)})
    if data.get("cat") in {x["id"] for x in catalog.CATEGORIES}:
        sets["cat"] = data["cat"]
    c.execute(f"UPDATE product_edits SET {', '.join(k + '=?' for k in sets)} WHERE id=?", [*sets.values(), pid])
    if "track" in data:  # turn stock counting on (with a number) or off
        if data["track"]:
            n = to_qty(data.get("stock"))
            if n is None:
                return jsonify(ok=False, error="اكتب كمية المخزون"), 400
            storedb.set_stock(c, pid, None, n, "set")
        else:
            storedb.set_stock(c, pid, None, None, "set")
    storedb.bump(c)
    return jsonify(ok=True)


@bp.post("/api/product/<pid>/stock")
def product_stock(pid):
    """Add or remove stock: {"delta": 10, "reason": "add"|"waste"|"set", "variant": "<id>"} or {"set": 25}."""
    if pid not in catalog.PRODUCTS:
        abort(404)
    data = request.get_json(silent=True) or {}
    vid = data.get("variant") or None
    c = db()
    if "set" in data:
        n = to_qty(data["set"])
        if n is None:
            return jsonify(ok=False, error="رقم غير صحيح"), 400
        storedb.set_stock(c, pid, vid, n, "set")
        new = n
    else:
        d = to_qty(data.get("delta"), -100000, 100000)
        if not d:
            return jsonify(ok=False, error="رقم غير صحيح"), 400
        reason = data.get("reason") if data.get("reason") in ("add", "waste", "set") else "add"
        if reason == "add" and d > 0:  # a delivery: remember when it came and how long it stays good
            arrived = to_date(data.get("arrived")) or kw_today()
            if arrived > kw_today():
                return jsonify(ok=False, error="تاريخ الوصول ما يصير بالمستقبل"), 400
            shelf = to_int(data.get("shelf_days"), 1, 365) if str(data.get("shelf_days") or "").strip() else None
            if shelf:
                c.execute("INSERT OR IGNORE INTO product_edits (id) VALUES (?)", (pid,))
                c.execute("UPDATE product_edits SET shelf_days=? WHERE id=?", (shelf, pid))
            storedb.add_batch(c, pid, vid, d, arrived, shelf)
        new = storedb.change_stock(c, pid, vid, d, reason)
        if new is None:  # not tracked yet: start counting from this number
            new = max(0, d)
            storedb.set_stock(c, pid, vid, new, reason)
    storedb.bump(c)
    return jsonify(ok=True, stock=new)


@bp.post("/api/batch/<int:bid>/waste")
def batch_waste(bid):
    """Throw away what is left of one delivery (it went bad) and stop following it."""
    c = db()
    b = c.execute("SELECT * FROM stock_batches WHERE id=?", (bid,)).fetchone()
    if not b:
        abort(404)
    left = next((x["left"] for x in storedb.live_batches(c, b["product_id"]) if x["id"] == bid), 0)
    if left:
        storedb.change_stock(c, b["product_id"], b["variant_id"], -left, "waste")
    c.execute("UPDATE stock_batches SET closed=1 WHERE id=?", (bid,))
    storedb.bump(c)
    return jsonify(ok=True, removed=left)


@bp.post("/api/variant/<pid>/<vid>")
def save_variant(pid, vid):
    p = catalog.PRODUCTS.get(pid)
    if not p or not any(v["id"] == vid for v in p["variants"]):
        abort(404)
    data = request.get_json(silent=True) or {}
    errors = []
    c = db()
    c.execute("INSERT OR IGNORE INTO variant_edits (product_id, variant_id) VALUES (?, ?)", (pid, vid))
    if "price" in data:
        price = dec(data["price"], "السعر", errors)
        if errors:
            return jsonify(ok=False, error=errors[0]), 400
        c.execute("UPDATE variant_edits SET price=? WHERE product_id=? AND variant_id=?", (str(price), pid, vid))
    if "available" in data:
        c.execute("UPDATE variant_edits SET available=? WHERE product_id=? AND variant_id=?", (1 if data["available"] else 0, pid, vid))
    if "track" in data:
        n = to_qty(data.get("stock")) if data["track"] else None
        if data["track"] and n is None:
            return jsonify(ok=False, error="اكتب كمية المخزون"), 400
        storedb.set_stock(c, pid, vid, n, "set")
    storedb.bump(c)
    return jsonify(ok=True)


@bp.post("/api/choice/<pid>/<cid>")
def save_choice(pid, cid):
    """Box items (e.g. «مجموعة مخصصة من اختيارك»): price per item and whether it can be picked."""
    base = catalog._BASE.get(pid)
    if not base or not base["options"] or not any(ch["id"] == cid for ch in base["options"]["choices"]):
        abort(404)
    data = request.get_json(silent=True) or {}
    c = db()
    c.execute("INSERT OR IGNORE INTO choice_edits (product_id, choice_id) VALUES (?, ?)", (pid, cid))
    if "price" in data:
        errors = []
        price = dec(data["price"], "السعر", errors)
        if errors:
            return jsonify(ok=False, error=errors[0]), 400
        c.execute("UPDATE choice_edits SET price=? WHERE product_id=? AND choice_id=?", (str(price), pid, cid))
    if "available" in data:
        c.execute("UPDATE choice_edits SET available=? WHERE product_id=? AND choice_id=?", (1 if data["available"] else 0, pid, cid))
    storedb.bump(c)
    return jsonify(ok=True)


@bp.get("/product/<pid>")
def product_page(pid):
    p = catalog.PRODUCTS.get(pid)
    if not p:
        abort(404)
    base = catalog._BASE.get(pid)
    choice_edits = {r["choice_id"]: dict(r) for r in db().execute("SELECT * FROM choice_edits WHERE product_id=?", (pid,))}
    choices = []
    if base and base["options"]:
        live = {ch["id"]: ch for ch in p["options"]["choices"]}
        for ch in base["options"]["choices"]:
            e = choice_edits.get(ch["id"], {})
            choices.append({**ch, "price": live[ch["id"]]["price"] if ch["id"] in live else Decimal(e.get("price") or ch["price"]),
                            "available": e.get("available") != 0})
    moves = db().execute("SELECT * FROM stock_moves WHERE product_id=? ORDER BY id DESC LIMIT 50", (pid,)).fetchall()
    edit = dict(db().execute("SELECT * FROM product_edits WHERE id=?", (pid,)).fetchone() or {})
    avail = (base or {"in_stock": True})["in_stock"] if edit.get("available") is None else bool(edit["available"])
    vedits = {r["variant_id"]: dict(r) for r in db().execute("SELECT * FROM variant_edits WHERE product_id=?", (pid,))}
    bvars = {v["id"]: v for v in (base or {"variants": []})["variants"]}
    variants = [{**v, "avail": bvars.get(v["id"], {"in_stock": True})["in_stock"] if vedits.get(v["id"], {}).get("available") is None
                 else bool(vedits[v["id"]]["available"])} for v in p["variants"]]
    return render_template("admin/product.html", tab="products", p=p, base=base, choices=choices, edit=edit, avail=avail, variants=variants,
                           moves=[{**dict(m), "kw": kw_time(m["created_at"]), "label": product_label(pid, m["variant_id"])} for m in moves],
                           reasons=CHANNEL_NAMES, batches=expiry_rows(pid))


@bp.post("/products/new")
def new_product():
    from PIL import Image  # only needed here
    from tools.normalize_images import normalize

    f = request.files.get("photo")
    name = (request.form.get("name") or "").strip()[:120]
    cat = request.form.get("cat")
    errors = []
    price = dec(request.form.get("price"), "السعر", errors)
    if not name or cat not in {x["id"] for x in catalog.CATEGORIES} or not f or errors:
        return render_template("admin/message.html", tab="products", title="ما انحفظ المنتج",
                               body="لازم الاسم، القسم، السعر، والصورة."), 400
    pid = "n" + secrets.token_hex(5)
    fname = pid + ".jpg"
    path = os.path.join(storedb.MEDIA_DIR, fname)
    try:
        im = Image.open(f.stream)
        im.thumbnail((1600, 1600))
        im.convert("RGB").save(path, "JPEG", quality=90)
        normalize(path)
    except Exception:  # not an image
        return render_template("admin/message.html", tab="products", title="الصورة ما انقرت",
                               body="جرب صورة JPG أو PNG."), 400
    c = db()
    c.execute("INSERT INTO custom_products (id, cat, name, name_en, price, origin, origin_en, img, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
              (pid, cat, name, (request.form.get("name_en") or "").strip()[:120], str(price),
               (request.form.get("origin") or "").strip()[:60], (request.form.get("origin_en") or "").strip()[:60],
               f"/media/{fname}?v={secrets.token_hex(3)}", storedb.now_iso()))
    n = to_qty(request.form.get("stock"))
    shelf = to_int(request.form.get("shelf_days"), 1, 365)
    if shelf:
        c.execute("INSERT INTO product_edits (id, shelf_days, updated_at) VALUES (?, ?, ?)", (pid, shelf, storedb.now_iso()))
    if n is not None and request.form.get("stock", "").strip():
        storedb.set_stock(c, pid, None, n, "add")
        if n > 0:
            storedb.add_batch(c, pid, None, n, kw_today(), shelf)
    storedb.bump(c)
    return redirect(url_for("admin.product_page", pid=pid))


@bp.post("/product/<pid>/delete")
def delete_product(pid):
    """Only products added in the dashboard can be deleted; imported ones can be hidden."""
    c = db()
    r = c.execute("SELECT img FROM custom_products WHERE id=?", (pid,)).fetchone()
    if not r:
        abort(404)
    c.execute("DELETE FROM custom_products WHERE id=?", (pid,))
    c.execute("DELETE FROM product_edits WHERE id=?", (pid,))
    storedb.bump(c)
    try:
        os.remove(os.path.join(storedb.MEDIA_DIR, r["img"].split("/")[-1].split("?")[0]))
    except OSError:
        pass
    return redirect(url_for("admin.products"))


@bp.get("/stock")
def stock_log():
    moves = db().execute("SELECT * FROM stock_moves ORDER BY id DESC LIMIT 300").fetchall()
    return render_template("admin/stock.html", tab="stock", reasons=CHANNEL_NAMES,
                           moves=[{**dict(m), "kw": kw_time(m["created_at"]), "label": product_label(m["product_id"], m["variant_id"])}
                                  for m in moves],
                           low=low_stock(storedb.get_settings().get("low_alert", 5)), batches=expiry_rows(),
                           alert=storedb.get_settings().get("expiry_alert", 2), deal_cfg=storedb.deal_settings(),
                           deals=[{**d, "id": pid, "name": catalog.PRODUCTS[pid]["name"], "img": catalog.PRODUCTS[pid]["img"],
                                   "price": catalog.PRODUCTS[pid]["price"], "old": catalog.PRODUCTS[pid]["old"]}
                                  for pid, d in catalog.DEALS.items() if pid in catalog.PRODUCTS])


# ---------------- customers ----------------
@bp.get("/customers")
def customers():
    people = {}
    for r in db().execute("SELECT * FROM orders WHERE payment_status='paid' AND fulfilment!='cancelled' ORDER BY id"):
        c = people.setdefault(r["phone"], {"phone": r["phone"], "orders": 0, "spent": Decimal("0"), "first": r["created_at"]})
        c.update(name=r["name"], area=r["area"], last=r["created_at"], last_id=r["id"])
        c["orders"] += 1
        c["spent"] += Decimal(r["total"])
    s = (request.args.get("q") or "").strip()
    rows = [c for c in people.values() if not s or s in c["name"] or s in c["phone"]]
    sort = request.args.get("sort", "spent")
    rows.sort(key=lambda c: c["last"] if sort == "recent" else c["orders"] if sort == "orders" else c["spent"], reverse=True)
    for c in rows:
        c["last_kw"] = kw_time(c["last"])
    return render_template("admin/customers.html", tab="customers", rows=rows, q=s, sort=sort,
                           repeat=sum(1 for c in people.values() if c["orders"] > 1), total=len(people))


# ---------------- settings ----------------
@bp.route("/settings", methods=["GET", "POST"])
def settings():
    s = storedb.get_settings()
    saved, errors = False, []
    if request.method == "POST":
        f = request.form
        fee = dec(f.get("fee"), "رسوم التوصيل", errors)
        free_over = dec(f.get("free_over"), "التوصيل مجاني فوق", errors)
        min_order = dec(f.get("min_order"), "الحد الأدنى", errors)
        ar = [x.strip() for x in f.getlist("slot_ar")]
        en = [x.strip() for x in f.getlist("slot_en")]
        slots = [{"ar": a[:60], "en": (e or a)[:60]} for a, e in zip(ar, en) if a]
        if not slots:
            errors.append("لازم وقت توصيل واحد على الأقل")
        area_fees = {}
        for a in catalog.ALL_AREAS:
            r = {}
            for k, label in (("fee", "رسوم التوصيل"), ("free_over", "مجاني فوق")):
                v = dec(f.get(f"af_{k}_{a}", "").strip(), f"{a} – {label}", errors, allow_empty=True)
                if v is not None:
                    r[k] = str(v)
            if r:
                area_fees[a] = r
        low = to_int(f.get("low_alert"), 0, 10000)
        pin = (f.get("pos_pin") or "").strip()
        till = {}
        if pin:
            import pos
            if not pos.check_pin_format(pin):
                errors.append("رمز الكاشير لازم يكون من ٤ إلى ٨ أرقام")
            else:
                from werkzeug.security import generate_password_hash
                till = {"pos_pin": generate_password_hash(pin, method="pbkdf2:sha256"), "pos_rev": (s.get("pos_rev") or 0) + 1}
        if f.get("pos_lock") == "1":
            till["pos_rev"] = (s.get("pos_rev") or 0) + 1
        exp_alert = to_int(f.get("expiry_alert"), 0, 60)
        sub_pct = to_int(f.get("sub_pct"), 0, 50)
        deal_pct, deal_days = to_int(f.get("deal_pct"), 1, 90), to_int(f.get("deal_days"), 0, 30)
        if f.get("deals_on") == "1" and deal_pct is None:
            errors.append("نسبة خصم «عروض اليوم» لازم تكون بين ١ و٩٠")
        if not errors:
            storedb.set_settings({
                "fee": str(fee), "free_over": str(free_over), "min_order": str(min_order), "slots": slots,
                "area_fees": area_fees,
                "store_open": f.get("store_open") == "1",
                "closed_msg": f.get("closed_msg", "").strip()[:200], "closed_msg_en": f.get("closed_msg_en", "").strip()[:200],
                "announce": f.get("announce", "").strip()[:200], "announce_en": f.get("announce_en", "").strip()[:200],
                "low_alert": 5 if low is None else low,
                "expiry_alert": 2 if exp_alert is None else exp_alert,
                "subs": {"on": f.get("subs_on") == "1", "pct": 5 if sub_pct is None else sub_pct},
                "deals": {"on": f.get("deals_on") == "1", "pct": deal_pct or 25, "days": 1 if deal_days is None else deal_days},
                **till,
                **{k: f.get(k, "").strip()[:300] for k in ("inv_name", "inv_name_en", "inv_phone", "inv_address", "inv_cr",
                                                           "inv_iban", "inv_footer", "inv_prefix")},
                "inv_due_days": to_int(f.get("inv_due_days"), 0, 365) or 0,
            })
            saved = True
            s = storedb.get_settings()
    slots = s.get("slots") or [{"ar": a, "en": e} for a, e in zip(catalog.DELIVERY_SLOTS, catalog.SLOTS_EN)]
    import subs
    return render_template("admin/settings.html", tab="settings", s=s, deal=storedb.deal_settings(s), subcfg=subs.settings(s), slots=slots, saved=saved, errors=errors,
                           fee=s.get("fee", str(catalog.DEFAULTS["fee"])), free_over=s.get("free_over", str(catalog.DEFAULTS["free_over"])),
                           min_order=s.get("min_order", str(catalog.DEFAULTS["min_order"])),
                           areas=catalog.AREAS, area_fees=s.get("area_fees") or {})


# ---------------- weekly subscriptions (subs.py) ----------------
@bp.get("/subs")
def subscriptions():
    import subs
    st = request.args.get("st", "live")
    q = "SELECT * FROM subscriptions"
    if st == "live":
        q += " WHERE status IN ('active','paused','pending')"
    elif st in subs.STATUS_AR:
        q += " WHERE status=?"
    rows = db().execute(q + " ORDER BY status='active' DESC, next_date, id DESC", (st,) if st in subs.STATUS_AR else ()).fetchall()
    out = []
    for r in rows:
        last = db().execute("SELECT id, public_id, total, payment_status FROM orders WHERE id=?", (r["last_order"],)).fetchone() if r["last_order"] else None
        paid = db().execute("SELECT COUNT(*) n, COALESCE(SUM(CAST(total AS REAL)),0) t FROM orders WHERE sub_id=? AND payment_status='paid'", (r["id"],)).fetchone()
        link = f"{request.host_url}sub/{r['token']}"
        pay_link = f"{request.host_url}order/{last['public_id']}" if last and last["payment_status"] != "paid" else None
        msg = (f"هلا {r['name']} 👋 طلبك الأسبوعي من فروتس اند روتس جاهز. تقدر تدفع من هالرابط: {pay_link}" if pay_link
               else f"هلا {r['name']} 👋 هذا رابط اشتراكك الأسبوعي بفروتس اند روتس (توقفه، تتخطى أسبوع، أو تغيّر اليوم): {link}")
        out.append({**dict(r), "lines": subs.summary(r, "ar"), "day": subs.DAY_AR[r["weekday"]], "status_ar": subs.STATUS_AR[r["status"]],
                    "next_d": date.fromisoformat(r["next_date"]), "last": last, "paid_n": paid["n"], "paid_t": paid["t"],
                    "link": link, "wa": "https://wa.me/965" + r["phone"] + "?text=" + __import__("urllib.parse").parse.quote(msg)})
    counts = {k: n for k, n in db().execute("SELECT status, COUNT(*) FROM subscriptions GROUP BY status")}
    return render_template("admin/subs.html", tab="subs", rows=out, st=st, counts=counts, cfg=subs.settings())


@bp.post("/sub/<int:sid>/<action>")
def sub_action(sid, action):
    import subs
    c = db()
    r = c.execute("SELECT * FROM subscriptions WHERE id=?", (sid,)).fetchone()
    if not r:
        abort(404)
    if action == "pause" and r["status"] == "active":
        c.execute("UPDATE subscriptions SET status='paused' WHERE id=?", (sid,))
    elif action == "resume" and r["status"] in ("paused", "pending"):
        c.execute("UPDATE subscriptions SET status='active', next_date=? WHERE id=?",
                  (max(r["next_date"], subs.next_from(r["weekday"]).isoformat()), sid))
    elif action == "cancel":
        c.execute("UPDATE subscriptions SET status='cancelled' WHERE id=?", (sid,))
    elif action == "order" and r["status"] == "active":  # make this week's order now instead of waiting for the day before
        nd = date.fromisoformat(r["next_date"])
        nd = nd if nd >= kw_today() else subs.next_from(r["weekday"])
        c.execute("UPDATE subscriptions SET next_date=? WHERE id=?", ((nd + timedelta(days=7)).isoformat(), sid))
        c.commit()
        subs.make_order(c, r, nd, subs.PRICE_CART)
    c.commit()
    return redirect(request.referrer or url_for("admin.subscriptions"))
