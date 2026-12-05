"""Getting orders to the customer: Armada and Mashkor (through their APIs), an outside courier company and
the shop's own driver (both through WhatsApp plus a link where the courier marks the order picked up /
delivered). The owner sets everything in the dashboard (setting `couriers`); keys never leave the server.

Armada: API v0 (https://docs.armadadelivery.com/v0/) — header `Authorization: Key <key>`; status webhooks carry
our `order-webhook-key` back in their Authorization header.
Mashkor: Order Integration API (https://mashkororder.docs.apiary.io/) — headers `Authorization: Bearer <token>`
and `x-api-key: <secret>`; the API host comes with the keys from Mashkor. Webhooks carry `webhook_token`.
"""
import hmac
import json
import re
import secrets
from datetime import datetime, timezone

import requests
from flask import Blueprint, abort, jsonify, render_template, request

import catalog
import storedb
from storedb import db

KINDS = {"armada": "أرمادا", "mashkor": "مشكور", "agency": "شركة المناديب", "driver": "سايق المحل"}
API_KINDS = ("armada", "mashkor")

ARMADA_HOST = {"live": "https://api.armadadelivery.com/v0", "test": "https://staging.api.armadadelivery.com/v0"}
ARMADA_STATUS = {"pending": "بانتظار مندوب", "dispatched": "المندوب رايح للمحل", "waiting_pack": "المندوب بالمحل",
                 "en_route": "بالطريق للزبون", "completed": "توصّل", "canceled": "ملغي", "failed": "ما لقوا مندوب"}
MASHKOR_STATUS = {0: "جديد", 1: "مؤكد", 2: "تعيّن مندوب", 3: "المندوب رايح للمحل", 4: "المندوب استلم", 5: "بالطريق للزبون",
                  6: "وصل عند الزبون", 10: "توصّل", 11: "ملغي"}
MANUAL_STATUS = {"sent": "انرسل للمندوب", "picked": "المندوب استلم", "delivered": "توصّل"}

hooks = Blueprint("couriers", __name__)


class CourierError(Exception):
    """Shown to the owner as is (Arabic)."""


# ---------------- settings ----------------
def config():
    cfg = storedb.get_settings().get("couriers") or {}
    for k in KINDS:
        cfg.setdefault(k, {})
    cfg.setdefault("auto", "")
    return cfg


def ready(cfg, kind):
    """Is this way of delivering switched on and filled in?"""
    x = cfg.get(kind) or {}
    if not x.get("on"):
        return False
    need = {"armada": ("key",), "mashkor": ("token", "secret", "branch_id", "host"), "agency": ("phone",), "driver": ("phone",)}[kind]
    return all(x.get(f) for f in need)


def options():
    """Ways the owner can send an order with right now: [(kind, label)]."""
    cfg = config()
    return [(k, (cfg[k].get("name") or v) if k in ("agency", "driver") else v) for k, v in KINDS.items() if ready(cfg, k)]


# ---------------- order details ----------------
def address_parts(row):
    """Block/street/avenue/house of an order (stored as JSON since Dec 2026; older orders are read from the text)."""
    try:
        a = json.loads(row["addr"] or "")
        if isinstance(a, dict):
            return a
    except (TypeError, ValueError, IndexError, KeyError):
        pass
    text = row["address"] or ""
    grab = lambda *words: next((m.group(1).strip() for w in words if (m := re.search(w + r"\s*([^،,]+)", text))), "")
    return {"block": grab("قطعة", "Block"), "street": grab("شارع", "Street"), "avenue": grab("جادة", "Avenue"), "house": grab("منزل", "House")}


def phone965(p):
    p = re.sub(r"\D", "", p or "")
    return p if p.startswith("965") and len(p) > 8 else "965" + p[-8:]


def share_text(row, link):
    """WhatsApp message for the outside courier company or the shop's driver."""
    a = address_parts(row)
    items = json.loads(row["items"])
    lines = [f"طلب رقم #{row['id']} — فروتس اند روتس",
             f"الزبون: {row['name']}",
             f"الهاتف: {row['phone']}",
             f"المنطقة: {row['area']}",
             f"العنوان: {row['address']}",
             f"وقت التوصيل: {row['slot']}"]
    if row["notes"]:
        lines.append(f"ملاحظة: {row['notes']}")
    lines.append(f"عدد الأصناف: {sum(int(i['qty']) for i in items)}")
    lines.append("الدفع: مدفوع أونلاين ✅ (لا تستلم كاش)")
    maps = "https://www.google.com/maps/search/?api=1&query=" + requests.utils.quote(f"{catalog.AREA_EN.get(row['area'], row['area'])} block {a.get('block', '')} street {a.get('street', '')} Kuwait")
    lines += ["", "الموقع على الخريطة:", maps, "", "لما تستلم ولما توصّل اضغط هني:", link]
    return "\n".join(lines)


# ---------------- sending ----------------
def _post(url, headers, body):
    try:
        r = requests.post(url, headers=headers, json=body, timeout=20)
    except requests.RequestException:
        raise CourierError("ما قدرنا نوصل لشركة التوصيل، جرّب بعد شوي")
    try:
        j = r.json()
    except ValueError:
        j = {}
    return r.status_code, j


def _get(url, headers):
    try:
        r = requests.get(url, headers=headers, timeout=20)
        return r.status_code, r.json()
    except (requests.RequestException, ValueError):
        raise CourierError("ما قدرنا نوصل لشركة التوصيل، جرّب بعد شوي")


def _armada_headers(x):
    return {"Authorization": f"Key {x['key']}", "Content-Type": "application/json", "order-webhook-key": x.get("hook", "")}


def _mashkor_headers(x):
    return {"Authorization": f"Bearer {x['token']}", "x-api-key": x["secret"], "Content-Type": "application/json"}


def _mashkor_url(x, path):
    return x["host"].rstrip("/") + path


def _error_text(j, code):
    if code in (401, 403) and not (isinstance(j, dict) and str(j.get("message", "")).isupper()):
        return "المفتاح غلط أو ما عنده صلاحية — تأكد منه من إعدادات التوصيل"
    msg = j.get("message") if isinstance(j, dict) else None
    known = {"WE_ARE_NOT_OPERATIONAL_AT_THE_MOMENT": "مشكور مو شغالين الحين", "NO_MIN_VENDOR_WALLET_BALANCE": "رصيد محفظتك عند مشكور ما يكفي",
             "BUSY_MODE_ACTIVATED": "مشكور عليهم ضغط الحين", "ZONE_BUSY_MODE_ACTIVATED": "المنطقة عليها ضغط عند مشكور",
             "AREA_BASED_RESTRICTION_ACTIVATED": "مشكور ما يوصلون لهالمنطقة الحين"}
    return known.get(msg) or f"شركة التوصيل رفضت الطلب ({code}){': ' + str(msg or j)[:160] if (msg or j) else ''}"


def send(c, row, kind, base_url):
    """Hand an order to a courier. Returns a short Arabic note for the owner."""
    cfg = config()
    if not ready(cfg, kind):
        raise CourierError("طريقة التوصيل هذي مو مفعّلة أو ناقصها بيانات (الإعدادات ← التوصيل)")
    if row["payment_status"] != "paid":
        raise CourierError("الطلب مو مدفوع")
    prev = json.loads(row["courier_state"]) if row["courier_state"] else None
    if row["courier"] in API_KINDS and prev not in ("canceled", "failed", 11):
        raise CourierError(f"الطلب مرسول من قبل لـ {KINDS[row['courier']]} — ألغه من هناك أول")
    x, a = cfg[kind], address_parts(row)
    ref = link = fee = None
    state = "sent"
    if kind == "armada":
        body = {"platformName": "fruitsandroots", "platformData": {
            "orderId": str(row["id"]), "name": row["name"], "phone": "+" + phone965(row["phone"]),
            "area": catalog.AREA_EN.get(row["area"], row["area"]), "block": a.get("block") or "-", "street": a.get("street") or "-",
            "buildingNumber": a.get("house") or "-", "instructions": " · ".join(filter(None, [a.get("avenue") and f"Avenue {a['avenue']}", row["notes"]])),
            "paymentType": "paid", "amount": float(row["total"])}}
        code, j = _post(ARMADA_HOST[x.get("env") or "live"] + "/deliveries", _armada_headers(x), body)
        if code >= 300 or not j.get("code"):
            raise CourierError(_error_text(j, code))
        ref, state, link, fee = j["code"], j.get("orderStatus") or "pending", j.get("trackingLink"), j.get("deliveryFee")
    elif kind == "mashkor":
        body = {"branch_id": x["branch_id"], "customer_name": row["name"], "mobile_number": row["phone"][-8:], "payment_type": 2,
                "amount_to_collect": 0, "vendor_order_id": f"FR-{row['id']}",
                "drop_off": {"area": catalog.AREA_EN.get(row["area"], row["area"]), "block": a.get("block") or "", "street": a.get("street") or "",
                             "building": a.get("house") or "", "landmark": " · ".join(filter(None, [a.get("avenue") and f"Avenue {a['avenue']}", row["notes"]])),
                             "address": f"{row['address']}, {row['area']}, Kuwait"}}
        code, j = _post(_mashkor_url(x, "/v1/b/ig/order/create"), _mashkor_headers(x), body)
        if code == 409 and isinstance(j, dict) and j.get("order_number"):  # already there (sent twice)
            ref = j["order_number"]
        elif code >= 300 or not (j.get("data") or {}).get("order_number"):
            raise CourierError(_error_text(j if isinstance(j, dict) else {"message": j}, code))
        else:
            ref, fee = j["data"]["order_number"], j["data"].get("delivery_fee")
        state = 0
    token = row["courier_token"] or secrets.token_urlsafe(12)
    c.execute("""UPDATE orders SET courier=?, courier_ref=?, courier_state=?, courier_link=?, courier_fee=?, courier_token=?,
                 courier_driver=NULL, courier_at=? WHERE id=?""",
              (kind, ref, json.dumps(state), link, None if fee is None else str(fee), token, storedb.now_iso(), row["id"]))
    if row["fulfilment"] == "new":
        c.execute("UPDATE orders SET fulfilment='preparing' WHERE id=?", (row["id"],))
    c.commit()
    out = {"note": f"انرسل لـ {dict(options()).get(kind, KINDS[kind])}"}
    if kind in ("agency", "driver"):
        url = f"{base_url}/courier/{token}"
        out["wa"] = f"https://wa.me/{phone965(x['phone'])}?text=" + requests.utils.quote(share_text(row, url))
    return out


def refresh(c, row):
    """Ask Armada/Mashkor where the order is now."""
    cfg, kind = config(), row["courier"]
    x = cfg.get(kind) or {}
    if kind == "armada":
        code, j = _get(ARMADA_HOST[x.get("env") or "live"] + f"/deliveries/{row['courier_ref']}", _armada_headers(x))
        if code >= 300:
            raise CourierError(_error_text(j, code))
        apply_status(c, row, j.get("orderStatus"), j.get("trackingLink"), (j.get("driver") or {}).get("name"))
    elif kind == "mashkor":
        code, j = _get(_mashkor_url(x, f"/v1/b/ig/order/{row['courier_ref']}?branch_id={x['branch_id']}"), _mashkor_headers(x))
        if code >= 300:
            raise CourierError(_error_text(j, code))
        d = j.get("data") or {}
        f = d.get("fulfill") or {}
        apply_status(c, row, d.get("status"), f.get("tracking_link"), f.get("driver_name"))


def cancel(c, row):
    cfg, kind = config(), row["courier"]
    x = cfg.get(kind) or {}
    if kind == "armada":
        code, j = _post(ARMADA_HOST[x.get("env") or "live"] + f"/deliveries/{row['courier_ref']}/cancel", _armada_headers(x), None)
        if code >= 300:
            raise CourierError("ما انلغى عند أرمادا" + (f": {j.get('message')}" if j.get("message") else ""))
        state = "canceled"
    elif kind == "mashkor":
        code, j = _post(_mashkor_url(x, "/v1/b/ig/branch/order/cancel"), _mashkor_headers(x),
                        {"order_number": row["courier_ref"], "branch_id": x["branch_id"]})
        if code >= 300:
            raise CourierError("ما انلغى عند مشكور: " + ("المندوب استلمه" if j.get("message") == "DRIVER_IS_ASSIGNED" else str(j.get("message") or code)))
        state = 11
    else:  # outside company / shop driver: just take it back
        c.execute("UPDATE orders SET courier=NULL, courier_state=NULL, courier_ref=NULL WHERE id=?", (row["id"],))
        c.commit()
        return
    c.execute("UPDATE orders SET courier_state=? WHERE id=?", (json.dumps(state), row["id"]))
    c.commit()


# ---------------- status ----------------
_notify = {}


def init(notify):
    _notify["fn"] = notify


def label(row):
    """Courier status as Arabic text for the dashboard."""
    st = json.loads(row["courier_state"]) if row["courier_state"] else None
    kind = row["courier"]
    if kind == "armada":
        return ARMADA_STATUS.get(st, st or "")
    if kind == "mashkor":
        return MASHKOR_STATUS.get(st, str(st) if st is not None else "")
    return MANUAL_STATUS.get(st, "")


def apply_status(c, row, state, link=None, driver=None):
    """Store the courier's status and move our own order status forward (never back), notifying the customer."""
    if state is None:
        return
    c.execute("UPDATE orders SET courier_state=?, courier_link=COALESCE(?, courier_link), courier_driver=COALESCE(?, courier_driver) WHERE id=?",
              (json.dumps(state), link or None, driver or None, row["id"]))
    ours = None
    if state in ("en_route", 4, 5, 6, "picked"):
        ours = "out"
    elif state in ("completed", 10, "delivered"):
        ours = "delivered"
    elif state in ("dispatched", "waiting_pack", 2, 3):
        ours = "preparing"
    order = ["new", "preparing", "out", "delivered"]
    if ours and row["fulfilment"] in order and order.index(ours) > order.index(row["fulfilment"]):
        c.execute("UPDATE orders SET fulfilment=? WHERE id=?", (ours, row["id"]))
        c.commit()
        if _notify.get("fn"):
            _notify["fn"](c.execute("SELECT * FROM orders WHERE id=?", (row["id"],)).fetchone(), ours)
    c.commit()


def auto_send(c, order_id, base_url):
    """Paid order → hand it straight to the company the owner picked for automatic sending (if any)."""
    cfg = config()
    kind = cfg.get("auto")
    if kind not in API_KINDS or not ready(cfg, kind):
        return
    row = c.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if row and not row["courier"]:
        try:
            send(c, row, kind, base_url)
        except CourierError as e:
            c.execute("UPDATE orders SET staff_note=TRIM(COALESCE(staff_note,'') || ' ' || ?) WHERE id=?",
                      (f"⚠ ما انرسل تلقائياً لـ {KINDS[kind]}: {e}", order_id))
            c.commit()


# ---------------- webhooks (status updates pushed by Armada / Mashkor) ----------------
def _same(a, b):
    return bool(a) and bool(b) and hmac.compare_digest(str(a), str(b))


@hooks.post("/hooks/armada")
def armada_hook():
    x = config()["armada"]
    if not _same(request.headers.get("Authorization"), x.get("hook")):
        abort(403)
    j = request.get_json(silent=True) or {}
    c = db()
    row = c.execute("SELECT * FROM orders WHERE courier='armada' AND courier_ref=?", (str(j.get("code") or ""),)).fetchone()
    if row:
        apply_status(c, row, j.get("orderStatus"), j.get("trackingLink"), (j.get("driver") or {}).get("name"))
    return jsonify(ok=True)


@hooks.post("/hooks/mashkor")
def mashkor_hook():
    x = config()["mashkor"]
    j = request.get_json(silent=True) or {}
    if not _same(j.get("webhook_token"), x.get("hook")):
        abort(403)
    c = db()
    row = c.execute("SELECT * FROM orders WHERE courier='mashkor' AND courier_ref=?", (str(j.get("order_number") or ""),)).fetchone()
    if row and "order_status" in j:
        apply_status(c, row, j.get("order_status"), j.get("tracking_link"), j.get("driver_name"))
    return jsonify(ok=True)


# ---------------- courier page (outside company / shop driver) ----------------
def _by_token(token):
    if not token or len(token) < 10:
        abort(404)
    row = db().execute("SELECT * FROM orders WHERE courier_token=? AND courier IN ('agency','driver')", (token,)).fetchone()
    if not row:
        abort(404)
    return row


@hooks.route("/courier/<token>", methods=["GET", "POST"])
def courier_page(token):
    row = _by_token(token)
    c = db()
    if request.method == "POST":
        step = request.form.get("step")
        if step in ("picked", "delivered"):
            apply_status(c, row, step)
        row = c.execute("SELECT * FROM orders WHERE id=?", (row["id"],)).fetchone()
    a = address_parts(row)
    maps = "https://www.google.com/maps/search/?api=1&query=" + requests.utils.quote(
        f"{catalog.AREA_EN.get(row['area'], row['area'])} block {a.get('block', '')} street {a.get('street', '')} Kuwait")
    st = json.loads(row["courier_state"]) if row["courier_state"] else "sent"
    return render_template("courier.html", o=row, state=st, maps=maps, items=json.loads(row["items"]))


def test(kind):
    """Check the keys work: ask for an order that does not exist (404 = keys fine, 401/403 = keys wrong)."""
    x = config()[kind]
    if kind == "armada":
        code, _ = _get_any(ARMADA_HOST[x.get("env") or "live"] + "/deliveries/CHECK000000", _armada_headers(x))
    else:
        code, _ = _get_any(_mashkor_url(x, f"/v1/b/ig/order/CHECK0?branch_id={x['branch_id']}"), _mashkor_headers(x))
    if code in (401, 403):
        raise CourierError("المفتاح غلط أو ما عنده صلاحية")
    if code >= 500:
        raise CourierError(f"شركة التوصيل ردّت بخطأ ({code})، جرّب بعد شوي")
    return "الاتصال شغال ✓"


def _get_any(url, headers):
    try:
        r = requests.get(url, headers=headers, timeout=20)
    except requests.RequestException:
        raise CourierError("ما قدرنا نوصل للرابط — تأكد من رابط الـ API")
    return r.status_code, None
