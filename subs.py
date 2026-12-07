"""Weekly subscriptions: the customer ticks «كرر هالطلب كل أسبوع» at checkout, picks a weekday, and gets
a few percent off. The first payment covers this order AND the next week's one (so nobody takes the discount once
and cancels): the next week is a «custom» line on the first order, kept in subscriptions.prepaid; once paid the
subscription turns active with paid_ahead=1 and its first weekly order is made already paid (total 0), even if the
customer pauses or cancels in between. The day
before each delivery day the server makes that week's order (prices worked out again from the catalog,
items that ran out are left out) and sends the customer a link to pay it (app push + WhatsApp button
for the staff). The customer manages it at /sub/<token> (pause, skip a week, change day, cancel).
"""
import json
import secrets
import time
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

import requests
from flask import Blueprint, abort, redirect, render_template, request, url_for

import catalog
import i18n
import storedb
from storedb import KW, db

bp = Blueprint("subs", __name__)

# Python weekday numbers (Mon=0); listed from Sunday, the first day of the week in Kuwait
DAYS = [6, 0, 1, 2, 3, 4, 5]
DAY_AR = {6: "الأحد", 0: "الاثنين", 1: "الثلاثاء", 2: "الأربعاء", 3: "الخميس", 4: "الجمعة", 5: "السبت"}
DAY_EN = {6: "Sunday", 0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday", 4: "Friday", 5: "Saturday"}
STATUS_AR = {"pending": "بانتظار أول دفع", "active": "شغّال", "paused": "موقّف مؤقتاً", "cancelled": "ملغي"}
STATUS_EN = {"pending": "Waiting for first payment", "active": "Active", "paused": "Paused", "cancelled": "Cancelled"}
LEAD_DAYS = 1  # the week's order is made this many days before the delivery day
PRICE_CART = None  # app.price_cart, set by app.py (prices a cart from the catalog)


def init_db():
    with storedb.sqlite3.connect(storedb.DB_PATH) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', name TEXT NOT NULL, phone TEXT NOT NULL,
            area TEXT NOT NULL, address TEXT NOT NULL, addr TEXT, slot TEXT NOT NULL, notes TEXT,
            cart TEXT NOT NULL, weekday INTEGER NOT NULL, next_date TEXT NOT NULL, lang TEXT NOT NULL DEFAULT 'ar',
            pay_method INTEGER, push_token TEXT, first_order INTEGER, last_order INTEGER, last_note TEXT)""")
        if "sub_id" not in {r[1] for r in c.execute("PRAGMA table_info(orders)")}:
            c.execute("ALTER TABLE orders ADD COLUMN sub_id INTEGER")
        have = {r[1] for r in c.execute("PRAGMA table_info(subscriptions)")}
        if "prepaid" not in have:
            c.execute("ALTER TABLE subscriptions ADD COLUMN prepaid TEXT")  # next week's priced items, paid with the first order
        if "paid_ahead" not in have:
            c.execute("ALTER TABLE subscriptions ADD COLUMN paid_ahead INTEGER NOT NULL DEFAULT 0")


def settings(s=None):
    """Owner's choice in Dashboard → Settings: on/off and the percent off. On, 5% by default."""
    d = (s if s is not None else storedb.get_settings()).get("subs") or {}
    return {"on": d.get("on", True), "pct": d.get("pct", 5)}


def off(unit, pct):
    return (Decimal(unit) * (Decimal("100") - Decimal(str(pct))) / Decimal("100")).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def already_off(it):
    """Line that already sells below its normal price (box, sale, «عروض اليوم», build-your-own box discount):
    the subscription percent does not come on top of it."""
    p = catalog.PRODUCTS.get(it["id"])
    if not p:
        return False
    if it.get("variant_id"):
        v = next((v for v in p["variants"] if v["id"] == it["variant_id"]), None)
        return bool(v and v.get("old") and v["old"] > v["price"])
    return p["old"] > p["price"] or bool((p.get("options") or {}).get("discount_pct"))


def discount_lines(items, pct):
    """Take the subscription percent off every line that has no other discount; returns the new subtotal."""
    total = Decimal("0")
    for it in items:
        if not already_off(it):
            it["price"] = str(off(it["price"], pct))
        total += Decimal(it["price"]) * it["qty"]
    return total


def today():
    return datetime.now(KW).date()


def first_date(weekday, start=None):
    """First delivery of the subscription: that weekday, at least 3 days after the first order."""
    d = (start or today()) + timedelta(days=3)
    return d + timedelta(days=(weekday - d.weekday()) % 7)


def next_from(weekday, start=None):
    """Next delivery day that is still far enough ahead to make the order the day before."""
    d = (start or today()) + timedelta(days=LEAD_DAYS)
    return d + timedelta(days=(weekday - d.weekday()) % 7)


def prepay_line(week, weekday):
    """Line on the first order that pays next week's delivery in advance (no stock: id «custom»)."""
    d = first_date(weekday)
    return {"id": "custom", "prepay": True, "qty": 1, "price": str(week["subtotal"] + week["delivery"]),
            "name": f"دفعة الأسبوع الجاي مقدماً — توصيلة يوم {DAY_AR[weekday]} {d.strftime('%d/%m')}",
            "name_en": f"Next week paid in advance — delivery on {DAY_EN[weekday]} {d.strftime('%d/%m')}"}


def create(c, order, cart, weekday, week):
    """Save a subscription for an order made at checkout (turns active when that order is paid).
    week = {"items", "subtotal", "delivery"}: next week's order, paid with this one."""
    token = secrets.token_urlsafe(12)
    prepaid = json.dumps({"items": week["items"], "subtotal": str(week["subtotal"]), "delivery": str(week["delivery"])},
                         ensure_ascii=False)
    c.execute("""INSERT INTO subscriptions (token, created_at, name, phone, area, address, addr, slot, notes, cart, weekday,
                 next_date, lang, pay_method, prepaid) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (token, storedb.now_iso(), order["name"], order["phone"], order["area"], order["address"], order.get("addr"),
               order["slot"], order.get("notes") or "", json.dumps(cart, ensure_ascii=False), weekday,
               first_date(weekday).isoformat(), order["lang"], order.get("pay_method"), prepaid))
    return c.execute("SELECT id FROM subscriptions WHERE token=?", (token,)).fetchone()["id"], token


def make_order(c, sub, deliver_on, price_cart):
    """Make one week's order. Returns (order id or None, note).
    The week paid in advance with the first order is made already paid (total 0, the money is on the first order)."""
    lang = sub["lang"]
    day = DAY_AR[deliver_on.weekday()]
    note = f"🔁 اشتراك أسبوعي — التوصيل يوم {day} {deliver_on.strftime('%d/%m')}"
    prepaid = json.loads(sub["prepaid"]) if sub["paid_ahead"] and sub["prepaid"] else None
    if prepaid:
        items, subtotal, delivery = prepaid["items"], Decimal(prepaid["subtotal"]), Decimal(prepaid["delivery"])
        total, note = Decimal("0"), note + " · ✅ مدفوع مقدماً مع أول طلب"
    else:
        items, subtotal, _err = price_cart(json.loads(sub["cart"]), lang, lenient=True)
        if not items:
            return None, "ما انطلب هالأسبوع: كل الأصناف خالصة"
        subtotal = discount_lines(items, settings()["pct"])
        delivery = catalog.delivery_fee(subtotal, sub["area"])
        total = subtotal + delivery
    if sub["notes"]:
        note += " · " + sub["notes"]
    public_id = secrets.token_urlsafe(10)
    c.execute("""INSERT INTO orders (public_id, created_at, name, phone, area, address, addr, slot, notes, items, subtotal,
                 delivery, total, lang, pay_method, push_token, sub_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (public_id, storedb.now_iso(), sub["name"], sub["phone"], sub["area"], sub["address"], sub["addr"], sub["slot"],
               note, json.dumps(items, ensure_ascii=False), str(subtotal), str(delivery), str(total), lang,
               sub["pay_method"], sub["push_token"], sub["id"]))
    row = c.execute("SELECT * FROM orders WHERE public_id=?", (public_id,)).fetchone()
    oid = row["id"]
    if prepaid:
        c.execute("UPDATE subscriptions SET paid_ahead=0, prepaid=NULL WHERE id=?", (sub["id"],))
        storedb.mark_paid(c, row, "prepaid")  # takes the stock now, a day before delivery
        msg = f"انطلب #{oid} ليوم {day} (مدفوع مقدماً)"
    else:
        left_out = len(json.loads(sub["cart"])) - len(items)
        msg = f"انطلب #{oid} ليوم {day}" + (f" (انشال {left_out} صنف خالص)" if left_out > 0 else "")
    c.execute("UPDATE subscriptions SET last_order=?, last_note=? WHERE id=?", (oid, msg, sub["id"]))
    c.commit()
    _push(sub, public_id, oid, paid=bool(prepaid))
    return oid, msg


def _push(sub, public_id, oid, paid=False):
    if not sub["push_token"]:
        return
    en = sub["lang"] == "en"
    body = (("Already paid — we'll deliver it on time" if en else "مدفوع مقدماً، ونوصله لك بموعده") if paid
            else ("Tap to pay and we'll deliver it on time" if en else "اضغط وادفع، ونوصله لك بموعده"))
    try:
        requests.post("https://exp.host/--/api/v2/push/send", timeout=10, json={
            "to": sub["push_token"], "sound": "default", "data": {"publicId": public_id},
            "title": "Your weekly box 🧺" if en else "طلبك الأسبوعي جاهز 🧺",
            "body": body,
        })
    except requests.RequestException:
        pass


def run_due(c, price_cart):
    """Make the orders whose delivery day is close. Safe to call from many workers at once:
    a week is claimed by moving next_date forward first, only one worker wins."""
    made = []
    limit = (today() + timedelta(days=LEAD_DAYS)).isoformat()
    # a week paid in advance is delivered even if the customer paused or cancelled after paying
    for sub in c.execute("""SELECT * FROM subscriptions WHERE (status='active' OR paid_ahead=1) AND status != 'pending'
                            AND next_date <= ?""", (limit,)).fetchall():
        deliver_on = date.fromisoformat(sub["next_date"])
        if deliver_on < today():  # was missed (server asleep / paused): pick the next possible day
            deliver_on = next_from(sub["weekday"])
            if deliver_on.isoformat() > limit:
                c.execute("UPDATE subscriptions SET next_date=? WHERE id=?", (deliver_on.isoformat(), sub["id"]))
                c.commit()
                continue
        cur = c.execute("UPDATE subscriptions SET next_date=? WHERE id=? AND next_date=?",
                        ((deliver_on + timedelta(days=7)).isoformat(), sub["id"], sub["next_date"]))
        c.commit()
        if cur.rowcount != 1:
            continue
        made.append(make_order(c, sub, deliver_on, price_cart))
    return made


_last_run = 0.0


def maybe_run(price_cart):
    """Called on requests; does the work at most every 10 minutes per server worker."""
    global _last_run
    if time.time() - _last_run < 600:
        return
    _last_run = time.time()
    run_due(db(), price_cart)


# ---------------- customer page ----------------
def summary(sub, lang):
    """Lines of the subscription's cart as names (for the pages)."""
    out = []
    for key, qty in json.loads(sub["cart"]).items():
        pid = key.split(":")[0].split("|")[0]
        p = catalog.PRODUCTS.get(pid)
        if not p:
            continue
        name = p["name_en"] if lang == "en" else p["name"]
        if ":" in key:
            v = next((v for v in p["variants"] if v["id"] == key.split(":", 1)[1]), None)
            if v:
                name += " – " + (v["label_en"] if lang == "en" else v["label"])
        out.append({"name": name, "qty": qty, "img": p["img"]})
    return out


@bp.route("/sub/<token>", methods=["GET", "POST"])
def manage(token):
    c = db()
    sub = c.execute("SELECT * FROM subscriptions WHERE token=?", (token,)).fetchone()
    if not sub:
        abort(404)
    if request.method == "POST" and sub["status"] != "cancelled":
        a = request.form.get("action")
        if a == "pause" and sub["status"] == "active":
            c.execute("UPDATE subscriptions SET status='paused' WHERE id=?", (sub["id"],))
        elif a == "resume" and sub["status"] == "paused":
            c.execute("UPDATE subscriptions SET status='active', next_date=? WHERE id=?",
                      (max(sub["next_date"], next_from(sub["weekday"]).isoformat()), sub["id"]))
        elif a == "skip" and sub["status"] == "active":
            c.execute("UPDATE subscriptions SET next_date=? WHERE id=?",
                      ((date.fromisoformat(sub["next_date"]) + timedelta(days=7)).isoformat(), sub["id"]))
        elif a == "day":
            try:
                wd = int(request.form.get("weekday"))
            except (TypeError, ValueError):
                wd = -1
            if wd in DAY_AR:
                c.execute("UPDATE subscriptions SET weekday=?, next_date=? WHERE id=?", (wd, next_from(wd).isoformat(), sub["id"]))
        elif a == "cancel":
            c.execute("UPDATE subscriptions SET status='cancelled' WHERE id=?", (sub["id"],))
        c.commit()
        return redirect(url_for("subs.manage", token=token))
    lang = request.args.get("lang") or request.cookies.get("lang") or sub["lang"]
    lang = lang if lang in i18n.LANGS else "ar"
    last = c.execute("SELECT * FROM orders WHERE id=?", (sub["last_order"],)).fetchone() if sub["last_order"] else None
    return render_template("sub.html", s=sub, lang=lang, t=i18n.SUB[lang], items=summary(sub, lang), last=last,
                           days=[(d, (DAY_EN if lang == "en" else DAY_AR)[d]) for d in DAYS],
                           day=(DAY_EN if lang == "en" else DAY_AR)[sub["weekday"]],
                           status=(STATUS_EN if lang == "en" else STATUS_AR)[sub["status"]],
                           next_d=date.fromisoformat(sub["next_date"]), pct=settings()["pct"],
                           slot=dict(zip(catalog.DELIVERY_SLOTS, catalog.SLOTS_EN)).get(sub["slot"], sub["slot"]) if lang == "en" else sub["slot"])
