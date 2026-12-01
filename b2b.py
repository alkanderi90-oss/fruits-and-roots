"""Restaurant supply (B2B): restaurants, their own prices, invoices that take stock, payments.

Dashboard pages hang off the admin blueprint (same login). The invoice share
link /invoice/<token> is public but unguessable, so a restaurant can open its
invoice from WhatsApp without logging in.
"""
import csv
import io
import json
import secrets
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from flask import Blueprint, Response, abort, jsonify, redirect, render_template, request, url_for

import catalog
import storedb
from admin import bp, kw_time
from storedb import KW, db

public = Blueprint("b2b_public", __name__)
STATUS = {"draft": "مسودة", "issued": "صادرة", "paid": "مدفوعة", "cancelled": "ملغاة"}
UNITS = ["كيلو", "حبة", "كرتون", "صندوق", "ربطة", "كيس", "طبق", "سلة"]
Q3 = Decimal("0.001")


# ---------------- helpers ----------------
def money(v):
    return Decimal(str(v or 0)).quantize(Q3, rounding=ROUND_HALF_UP)


def today_kw():
    return datetime.now(KW).date()


def inv_settings():
    s = storedb.get_settings()
    return {
        "name": s.get("inv_name") or "فروتس اند روتس", "name_en": s.get("inv_name_en") or "Fruits & Roots",
        "phone": s.get("inv_phone") or catalog.STORE_PHONE, "address": s.get("inv_address") or "الكويت",
        "cr": s.get("inv_cr") or "", "iban": s.get("inv_iban") or "", "footer": s.get("inv_footer") or "شكراً لتعاملكم معنا",
        "prefix": s.get("inv_prefix") or "INV-", "due_days": int(s.get("inv_due_days") or 0),
    }


def inv_no(inv, prefix=None):
    if not inv["number"]:
        return "مسودة"
    return f"{prefix if prefix is not None else inv_settings()['prefix']}{inv['number']:04d}"


def balance(inv):
    return money(inv["total"]) - money(inv["paid"])


def decorate(inv, prefix):
    """Invoice row → dict with number, balance, overdue flag, parsed lines."""
    d = dict(inv)
    d["no"] = inv_no(inv, prefix)
    d["lines_list"] = json.loads(inv["lines"])
    d["balance"] = balance(inv) if inv["status"] in ("issued", "paid") else Decimal("0")
    d["overdue"] = inv["status"] == "issued" and bool(inv["due_date"]) and inv["due_date"] < today_kw().isoformat()
    d["status_label"] = "متأخرة" if d["overdue"] else ("مدفوعة جزئياً" if inv["status"] == "issued" and money(inv["paid"]) > 0 else STATUS[inv["status"]])
    return d


def restaurant_or_404(rid):
    r = db().execute("SELECT * FROM restaurants WHERE id=?", (rid,)).fetchone()
    if not r:
        abort(404)
    return r


def reallocate(c, rid):
    """Spread the restaurant's account payments over its invoices, oldest first.

    Payments recorded on one invoice stay on that invoice. Re-run after any payment or invoice change,
    so a later invoice also uses up any credit the restaurant has. Returns the unused credit.
    """
    rp_ids = [r["id"] for r in c.execute("SELECT id FROM restaurant_payments WHERE restaurant_id=?", (rid,))]
    if rp_ids:
        c.execute(f"DELETE FROM invoice_payments WHERE restaurant_payment_id IN ({','.join('?' * len(rp_ids))})", rp_ids)
    pool = [{**dict(r), "left": money(r["amount"])} for r in
            c.execute("SELECT * FROM restaurant_payments WHERE restaurant_id=? ORDER BY pay_date, id", (rid,))]
    for inv in c.execute("""SELECT * FROM invoices WHERE restaurant_id=? AND status IN ('issued','paid')
                            ORDER BY issue_date, number""", (rid,)).fetchall():
        paid = money(c.execute("SELECT SUM(CAST(amount AS REAL)) s FROM invoice_payments WHERE invoice_id=?", (inv["id"],)).fetchone()["s"])
        need = money(inv["total"]) - paid
        for p in pool:
            if need <= 0:
                break
            take = min(need, p["left"])
            if take <= 0:
                continue
            c.execute("""INSERT INTO invoice_payments (invoice_id, created_at, pay_date, amount, method, note, restaurant_payment_id)
                         VALUES (?,?,?,?,?,?,?)""", (inv["id"], storedb.now_iso(), p["pay_date"], str(take), p["method"],
                                                     "دفعة على الحساب", p["id"]))
            p["left"] -= take
            paid += take
            need -= take
        c.execute("UPDATE invoices SET paid=?, status=? WHERE id=?",
                  (str(paid), "paid" if paid >= money(inv["total"]) else "issued", inv["id"]))
    return sum((p["left"] for p in pool), Decimal("0"))


def restaurant_stats():
    """Per restaurant: invoice count, total invoiced, total paid, balance (positive = they owe, negative = credit)."""
    out = {}
    for r in db().execute("""SELECT restaurant_id, COUNT(*) n, MAX(issue_date) last, SUM(CAST(total AS REAL)) total
                             FROM invoices WHERE status IN ('issued','paid') GROUP BY restaurant_id"""):
        out[r["restaurant_id"]] = {"n": r["n"], "last": r["last"], "total": money(r["total"])}
    paid = {}
    for r in db().execute("""SELECT i.restaurant_id rid, SUM(CAST(p.amount AS REAL)) s FROM invoice_payments p
                             JOIN invoices i ON i.id=p.invoice_id WHERE p.restaurant_payment_id IS NULL GROUP BY i.restaurant_id"""):
        paid[r["rid"]] = money(r["s"])
    for r in db().execute("SELECT restaurant_id rid, SUM(CAST(amount AS REAL)) s FROM restaurant_payments GROUP BY restaurant_id"):
        paid[r["rid"]] = paid.get(r["rid"], Decimal("0")) + money(r["s"])
    for rid in set(out) | set(paid):
        st = out.setdefault(rid, {"n": 0, "last": None, "total": Decimal("0")})
        st["paid"] = paid.get(rid, Decimal("0"))
        st["owed"] = st["total"] - st["paid"]
    return out


EMPTY_STATS = {"n": 0, "last": None, "total": Decimal("0"), "paid": Decimal("0"), "owed": Decimal("0")}


def products_for_editor(rid):
    """Product list for the invoice editor, with this restaurant's saved prices first."""
    saved = {(r["product_id"], r["variant_id"]): r for r in
             db().execute("SELECT * FROM restaurant_prices WHERE restaurant_id=?", (rid,))} if rid else {}
    out = []
    for p in catalog.PRODUCTS.values():
        if p.get("options"):
            continue  # pick-your-own boxes are retail only
        base = {"id": p["id"], "name": p["name"], "stock": p.get("stock"), "img": p["img"]}
        if p["variants"]:
            for v in p["variants"]:
                sp = saved.get((p["id"], v["id"]))
                out.append({**base, "vid": v["id"], "label": f'{p["name"]} – {v["label"]}', "stock": v.get("stock"),
                            "price": str(sp["price"]) if sp else str(v["price"]), "saved": bool(sp),
                            "unit": (sp["unit"] if sp and sp["unit"] else v["label"])})
        else:
            sp = saved.get((p["id"], ""))
            out.append({**base, "vid": "", "label": p["name"], "price": str(sp["price"]) if sp else str(p["price"]),
                        "saved": bool(sp), "unit": (sp["unit"] if sp and sp["unit"] else "حبة")})
    out.sort(key=lambda x: (not x["saved"], x["label"]))
    return out


# ---------------- restaurants ----------------
@bp.get("/restaurants")
def restaurants():
    rows = db().execute("SELECT * FROM restaurants ORDER BY active DESC, name").fetchall()
    stats = restaurant_stats()
    owed = sum((max(s["owed"], Decimal("0")) for s in stats.values()), Decimal("0"))
    month_start = today_kw().replace(day=1).isoformat()
    month = db().execute("SELECT SUM(CAST(total AS REAL)) t FROM invoices WHERE status IN ('issued','paid') AND issue_date >= ?",
                         (month_start,)).fetchone()["t"]
    return render_template("admin/restaurants.html", tab="b2b", rows=rows, stats=stats, owed=owed, month=money(month))


def _restaurant_form():
    f = request.form
    name = (f.get("name") or "").strip()[:120]
    return name, {k: (f.get(k) or "").strip()[:300] for k in ("contact", "phone", "area", "address", "notes")}


@bp.post("/restaurants/new")
def restaurant_new():
    name, d = _restaurant_form()
    if not name:
        return redirect(url_for("admin.restaurants"))
    c = db()
    cur = c.execute("INSERT INTO restaurants (name, contact, phone, area, address, notes, created_at) VALUES (?,?,?,?,?,?,?)",
                    (name, d["contact"], d["phone"], d["area"], d["address"], d["notes"], storedb.now_iso()))
    c.commit()
    return redirect(url_for("admin.restaurant_page", rid=cur.lastrowid))


@bp.get("/restaurant/<int:rid>")
def restaurant_page(rid):
    r = restaurant_or_404(rid)
    prefix = inv_settings()["prefix"]
    invs = [decorate(i, prefix) for i in db().execute("SELECT * FROM invoices WHERE restaurant_id=? ORDER BY id DESC", (rid,))]
    prices = []
    for sp in db().execute("SELECT * FROM restaurant_prices WHERE restaurant_id=?", (rid,)):
        p = catalog.PRODUCTS.get(sp["product_id"])
        if not p:
            continue
        v = next((x for x in p["variants"] if x["id"] == sp["variant_id"]), None)
        retail = v["price"] if v else p["price"]
        prices.append({**dict(sp), "label": p["name"] + (f' – {v["label"]}' if v else ""), "retail": retail, "img": p["img"]})
    prices.sort(key=lambda x: x["label"])
    st = restaurant_stats().get(rid, EMPTY_STATS)
    pays = db().execute("SELECT * FROM restaurant_payments WHERE restaurant_id=? ORDER BY pay_date DESC, id DESC", (rid,)).fetchall()
    direct = db().execute("""SELECT p.*, i.number FROM invoice_payments p JOIN invoices i ON i.id=p.invoice_id
                             WHERE i.restaurant_id=? AND p.restaurant_payment_id IS NULL ORDER BY p.pay_date DESC""", (rid,)).fetchall()
    t = today_kw()
    return render_template("admin/restaurant.html", tab="b2b", r=r, invs=invs, prices=prices, st=st, pays=pays, direct=direct,
                           prefix=prefix, products=products_for_editor(None), units=UNITS, today=t.isoformat(),
                           month_start=t.replace(day=1).isoformat())


@bp.post("/restaurant/<int:rid>/pay")
def restaurant_pay(rid):
    """A payment on the restaurant's account: lowers what it owes and settles its oldest invoices first."""
    restaurant_or_404(rid)
    try:
        amount = money(request.form.get("amount"))
        pay_date = date.fromisoformat(request.form.get("date") or today_kw().isoformat()).isoformat()
    except (InvalidOperation, ValueError):
        return redirect(url_for("admin.restaurant_page", rid=rid))
    if amount > 0:
        c = db()
        c.execute("INSERT INTO restaurant_payments (restaurant_id, created_at, pay_date, amount, method, note) VALUES (?,?,?,?,?,?)",
                  (rid, storedb.now_iso(), pay_date, str(amount), (request.form.get("method") or "")[:30],
                   (request.form.get("note") or "").strip()[:200]))
        reallocate(c, rid)
        c.commit()
    return redirect(url_for("admin.restaurant_page", rid=rid) + "#payments")


@bp.post("/restaurant/<int:rid>/payment/<int:pid>/delete")
def restaurant_pay_delete(rid, pid):
    c = db()
    if not c.execute("SELECT 1 FROM restaurant_payments WHERE id=? AND restaurant_id=?", (pid, rid)).fetchone():
        abort(404)
    c.execute("DELETE FROM invoice_payments WHERE restaurant_payment_id=?", (pid,))
    c.execute("DELETE FROM restaurant_payments WHERE id=?", (pid,))
    reallocate(c, rid)
    c.commit()
    return redirect(url_for("admin.restaurant_page", rid=rid) + "#payments")


@bp.post("/restaurant/<int:rid>")
def restaurant_save(rid):
    restaurant_or_404(rid)
    name, d = _restaurant_form()
    c = db()
    if request.form.get("toggle_active"):
        c.execute("UPDATE restaurants SET active = 1 - active WHERE id=?", (rid,))
    elif name:
        c.execute("UPDATE restaurants SET name=?, contact=?, phone=?, area=?, address=?, notes=? WHERE id=?",
                  (name, d["contact"], d["phone"], d["area"], d["address"], d["notes"], rid))
    c.commit()
    return redirect(url_for("admin.restaurant_page", rid=rid))


@bp.post("/api/restaurant/<int:rid>/price")
def restaurant_price(rid):
    """Save (or with price "" remove) this restaurant's price for a product/size."""
    restaurant_or_404(rid)
    data = request.get_json(silent=True) or {}
    pid, vid = str(data.get("product_id") or ""), str(data.get("variant_id") or "")
    p = catalog.PRODUCTS.get(pid)
    if not p or (vid and not any(v["id"] == vid for v in p["variants"])) or (p["variants"] and not vid):
        return jsonify(ok=False, error="اختار المنتج والحجم"), 400
    c = db()
    if str(data.get("price", "")).strip() == "":
        c.execute("DELETE FROM restaurant_prices WHERE restaurant_id=? AND product_id=? AND variant_id=?", (rid, pid, vid))
    else:
        try:
            price = money(data["price"])
        except (InvalidOperation, ValueError):
            return jsonify(ok=False, error="سعر غير صحيح"), 400
        if price < 0:
            return jsonify(ok=False, error="سعر غير صحيح"), 400
        c.execute("""INSERT INTO restaurant_prices (restaurant_id, product_id, variant_id, price, unit) VALUES (?,?,?,?,?)
                     ON CONFLICT(restaurant_id, product_id, variant_id) DO UPDATE SET price=excluded.price, unit=excluded.unit""",
                  (rid, pid, vid, str(price), (str(data.get("unit") or "")).strip()[:20] or None))
    c.commit()
    return jsonify(ok=True)


# ---------------- invoices ----------------
@bp.get("/invoices")
def invoices():
    a = request.args
    q, args = "SELECT i.*, r.name rname FROM invoices i JOIN restaurants r ON r.id=i.restaurant_id WHERE 1=1", []
    if a.get("status") in STATUS:
        q += " AND i.status=?"
        args.append(a["status"])
    elif a.get("status") == "unpaid":
        q += " AND i.status='issued'"
    if a.get("r"):
        q += " AND i.restaurant_id=?"
        args.append(a.get("r"))
    prefix = inv_settings()["prefix"]
    rows = []
    for i in db().execute(q + " ORDER BY i.id DESC LIMIT 500", args):
        d = decorate(i, prefix)
        d["rname"] = i["rname"]
        rows.append(d)
    if a.get("status") == "overdue":
        rows = [r for r in rows if r["overdue"]]
    rests = db().execute("SELECT id, name FROM restaurants ORDER BY name").fetchall()
    return render_template("admin/invoices.html", tab="b2b", rows=rows, a=a, rests=rests, STATUS=STATUS,
                           owed=sum((r["balance"] for r in rows), Decimal("0")))


@bp.get("/invoices.csv")
def invoices_csv():
    prefix = inv_settings()["prefix"]
    out = io.StringIO()
    out.write("﻿")
    w = csv.writer(out)
    w.writerow(["رقم الفاتورة", "المطعم", "التاريخ", "الاستحقاق", "الحالة", "المجموع", "الخصم", "التوصيل", "الإجمالي", "المدفوع", "المتبقي"])
    for i in db().execute("SELECT i.*, r.name rname FROM invoices i JOIN restaurants r ON r.id=i.restaurant_id WHERE status!='draft' ORDER BY i.number"):
        d = decorate(i, prefix)
        w.writerow([d["no"], i["rname"], i["issue_date"], i["due_date"] or "", d["status_label"], i["subtotal"], i["discount"],
                    i["delivery"], i["total"], i["paid"], d["balance"]])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=restaurant-invoices-{today_kw():%Y%m%d}.csv"})


@bp.get("/invoice/new")
@bp.get("/invoice/<int:iid>/edit")
def invoice_edit(iid=None):
    if iid:
        inv = db().execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
        if not inv:
            abort(404)
        if inv["status"] != "draft":
            return redirect(url_for("admin.invoice_view", iid=iid))
        rid = inv["restaurant_id"]
        inv = {**dict(inv), "lines": json.loads(inv["lines"])}
    else:
        rid = request.args.get("r", type=int)
        s = inv_settings()
        t = today_kw()
        inv = {"id": None, "issue_date": t.isoformat(), "due_date": (t + timedelta(days=s["due_days"])).isoformat() if s["due_days"] else "",
               "lines": [], "discount": "0", "delivery": "0", "notes": ""}
    rests = db().execute("SELECT * FROM restaurants WHERE active=1 OR id=? ORDER BY name", (rid or 0,)).fetchall()
    return render_template("admin/invoice_edit.html", tab="b2b", inv=inv, rid=rid, rests=rests, units=UNITS,
                           products={r["id"]: products_for_editor(r["id"]) for r in rests})


def _parse_lines(raw):
    lines, errors = [], []
    for n, l in enumerate(raw if isinstance(raw, list) else [], 1):
        pid, vid = str(l.get("product_id") or ""), str(l.get("variant_id") or "")
        name = str(l.get("name") or "").strip()[:150]
        if pid:
            p = catalog.PRODUCTS.get(pid)
            v = next((x for x in p["variants"] if x["id"] == vid), None) if p else None
            if not p or (vid and not v):
                errors.append(f"سطر {n}: المنتج غير موجود")
                continue
            name = name or (p["name"] + (f' – {v["label"]}' if v else ""))
        if not name:
            errors.append(f"سطر {n}: اكتب اسم الصنف")
            continue
        try:
            qty = Decimal(str(l.get("qty"))).quantize(Q3)
            price = money(l.get("price"))
        except (InvalidOperation, ValueError):
            errors.append(f"سطر {n}: الكمية أو السعر غير صحيح")
            continue
        if qty <= 0 or qty > 100000 or price < 0 or price > 100000:
            errors.append(f"سطر {n}: الكمية أو السعر غير صحيح")
            continue
        lines.append({"product_id": pid, "variant_id": vid, "name": name, "unit": str(l.get("unit") or "").strip()[:20],
                      "qty": str(qty.normalize() if qty == qty.to_integral() else qty), "price": str(price),
                      "total": str((qty * price).quantize(Q3, rounding=ROUND_HALF_UP))})
    return lines, errors


def _shortages(lines):
    need = {}
    for l in lines:
        if l["product_id"]:
            k = (l["product_id"], l["variant_id"] or None)
            need[k] = need.get(k, 0) + float(l["qty"])
    out = []
    for (pid, vid), q in need.items():
        p = catalog.PRODUCTS.get(pid)
        target = next((v for v in p["variants"] if v["id"] == vid), None) if vid else p
        if target and target.get("stock") is not None and target["stock"] < q:
            out.append(f'{p["name"]}{" – " + target["label"] if vid else ""}: المطلوب {storedb.qround(q)} والموجود {target["stock"]}')
    return out


def _take_stock(c, inv_id, lines, sign, reason):
    """sign -1: take each line from stock and note how much was really taken (stock can't go below 0).
    sign +1: put back exactly what was taken."""
    for l in lines:
        if not l["product_id"]:
            continue
        vid = l["variant_id"] or None
        if sign < 0:
            cur = storedb._stock_target(c, l["product_id"], vid)
            if cur is None:
                continue
            took = min(float(cur), float(l["qty"]))
            l["taken"] = storedb.qround(took)
            storedb.change_stock(c, l["product_id"], vid, -took, reason, invoice_id=inv_id)
        elif l.get("taken"):
            storedb.change_stock(c, l["product_id"], vid, float(l["taken"]), reason, invoice_id=inv_id)
    c.execute("UPDATE invoices SET lines=? WHERE id=?", (json.dumps(lines, ensure_ascii=False), inv_id))


@bp.post("/api/invoice/save")
def invoice_save():
    data = request.get_json(silent=True) or {}
    rid = data.get("restaurant_id")
    try:
        rid = int(rid)
    except (TypeError, ValueError):
        return jsonify(ok=False, error="اختار المطعم"), 400
    restaurant_or_404(rid)
    lines, errors = _parse_lines(data.get("lines"))
    if not lines and not errors:
        errors.append("أضف صنف واحد على الأقل")
    try:
        discount, delivery = money(data.get("discount")), money(data.get("delivery"))
        issue_date = date.fromisoformat(data.get("issue_date") or today_kw().isoformat()).isoformat()
        due_date = date.fromisoformat(data["due_date"]).isoformat() if data.get("due_date") else None
    except (InvalidOperation, ValueError):
        return jsonify(ok=False, error="تأكد من الخصم والتوصيل والتواريخ"), 400
    if discount < 0 or delivery < 0:
        errors.append("الخصم والتوصيل لازم أرقام موجبة")
    subtotal = sum((Decimal(l["total"]) for l in lines), Decimal("0"))
    total = subtotal - discount + delivery
    if total < 0:
        errors.append("الخصم أكبر من المجموع")
    if errors:
        return jsonify(ok=False, error="، ".join(errors)), 400

    issue = bool(data.get("issue"))
    if issue and not data.get("force"):
        short = _shortages(lines)
        if short:
            return jsonify(ok=False, shortages=short), 409

    c = db()
    iid = data.get("id")
    row = {"restaurant_id": rid, "issue_date": issue_date, "due_date": due_date, "lines": json.dumps(lines, ensure_ascii=False),
           "subtotal": str(subtotal), "discount": str(discount), "delivery": str(delivery), "total": str(total),
           "notes": str(data.get("notes") or "").strip()[:1000]}
    if iid:
        old = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
        if not old or old["status"] != "draft":
            return jsonify(ok=False, error="الفاتورة صادرة وما تنعدل، ألغها وسوّ وحدة جديدة"), 400
        c.execute(f"UPDATE invoices SET {', '.join(k + '=?' for k in row)} WHERE id=?", [*row.values(), iid])
    else:
        row.update(token=secrets.token_urlsafe(16), created_at=storedb.now_iso())
        iid = c.execute(f"INSERT INTO invoices ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values())).lastrowid

    if data.get("save_prices"):  # remember these prices for this restaurant
        for l in lines:
            if l["product_id"]:
                c.execute("""INSERT INTO restaurant_prices (restaurant_id, product_id, variant_id, price, unit) VALUES (?,?,?,?,?)
                             ON CONFLICT(restaurant_id, product_id, variant_id) DO UPDATE SET price=excluded.price, unit=excluded.unit""",
                          (rid, l["product_id"], l["variant_id"], l["price"], l["unit"] or None))
    if issue:
        num = (c.execute("SELECT MAX(number) m FROM invoices").fetchone()["m"] or 0) + 1
        c.execute("UPDATE invoices SET status='issued', number=?, stock_taken=1 WHERE id=?", (num, iid))
        _take_stock(c, iid, lines, -1, "restaurant")
        if total == 0:
            c.execute("UPDATE invoices SET status='paid' WHERE id=?", (iid,))
        reallocate(c, rid)  # use any credit the restaurant already has
        storedb.bump(c)
    c.commit()
    return jsonify(ok=True, id=iid, url=url_for("admin.invoice_view", iid=iid) if issue else url_for("admin.invoice_edit", iid=iid))


@bp.get("/invoice/<int:iid>")
def invoice_view(iid):
    inv = db().execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    if not inv:
        abort(404)
    if inv["status"] == "draft":
        return redirect(url_for("admin.invoice_edit", iid=iid))
    s = inv_settings()
    r = restaurant_or_404(inv["restaurant_id"])
    pays = db().execute("SELECT * FROM invoice_payments WHERE invoice_id=? ORDER BY id", (iid,)).fetchall()
    d = decorate(inv, s["prefix"])
    share = url_for("b2b_public.invoice_public", token=inv["token"], _external=True)
    digits = "".join(ch for ch in (r["phone"] or "") if ch.isdigit())
    wa = ("965" + digits) if len(digits) == 8 else digits  # Kuwaiti numbers are 8 digits
    return render_template("admin/invoice_view.html", tab="b2b", inv=d, r=r, s=s, pays=pays, share=share, wa=wa,
                           today=today_kw().isoformat())


@bp.post("/invoice/<int:iid>/pay")
def invoice_pay(iid):
    c = db()
    inv = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    if not inv or inv["status"] not in ("issued", "paid"):
        abort(404)
    try:
        amount = money(request.form.get("amount"))
        pay_date = date.fromisoformat(request.form.get("date") or today_kw().isoformat()).isoformat()
    except (InvalidOperation, ValueError):
        return redirect(url_for("admin.invoice_view", iid=iid))
    if amount <= 0:
        return redirect(url_for("admin.invoice_view", iid=iid))
    c.execute("INSERT INTO invoice_payments (invoice_id, created_at, pay_date, amount, method, note) VALUES (?,?,?,?,?,?)",
              (iid, storedb.now_iso(), pay_date, str(amount), (request.form.get("method") or "")[:30], (request.form.get("note") or "")[:200]))
    reallocate(c, inv["restaurant_id"])
    c.commit()
    return redirect(url_for("admin.invoice_view", iid=iid))


@bp.post("/invoice/<int:iid>/payment/<int:pid>/delete")
def invoice_pay_delete(iid, pid):
    c = db()
    inv = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    p = c.execute("SELECT * FROM invoice_payments WHERE id=? AND invoice_id=?", (pid, iid)).fetchone()
    if not inv or not p:
        abort(404)
    if p["restaurant_payment_id"]:  # account payments are removed from the restaurant page
        return redirect(url_for("admin.restaurant_page", rid=inv["restaurant_id"]) + "#payments")
    c.execute("DELETE FROM invoice_payments WHERE id=?", (pid,))
    reallocate(c, inv["restaurant_id"])
    c.commit()
    return redirect(url_for("admin.invoice_view", iid=iid))


@bp.post("/invoice/<int:iid>/cancel")
def invoice_cancel(iid):
    c = db()
    inv = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    if not inv or inv["status"] == "cancelled":
        abort(404)
    if inv["status"] == "draft":
        c.execute("DELETE FROM invoices WHERE id=?", (iid,))
        c.commit()
        return redirect(url_for("admin.restaurant_page", rid=inv["restaurant_id"]))
    if inv["stock_taken"]:
        _take_stock(c, iid, json.loads(inv["lines"]), +1, "restaurant_cancel")
    c.execute("UPDATE invoices SET status='cancelled', stock_taken=0 WHERE id=?", (iid,))
    c.execute("DELETE FROM invoice_payments WHERE invoice_id=? AND restaurant_payment_id IS NOT NULL", (iid,))
    c.execute("UPDATE invoices SET paid=(SELECT COALESCE(SUM(CAST(amount AS REAL)),0) FROM invoice_payments WHERE invoice_id=?) WHERE id=?", (iid, iid))
    reallocate(c, inv["restaurant_id"])  # account money that sat on it moves to other invoices
    storedb.bump(c)
    c.commit()
    return redirect(url_for("admin.invoice_view", iid=iid))


@bp.post("/invoice/<int:iid>/duplicate")
def invoice_duplicate(iid):
    """Same items as a past invoice, as a new draft (handy for weekly standing orders)."""
    c = db()
    inv = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    if not inv:
        abort(404)
    t = today_kw()
    days = inv_settings()["due_days"]
    new = c.execute("""INSERT INTO invoices (token, restaurant_id, created_at, issue_date, due_date, lines, subtotal, discount, delivery, total, notes)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (secrets.token_urlsafe(16), inv["restaurant_id"], storedb.now_iso(), t.isoformat(),
                     (t + timedelta(days=days)).isoformat() if days else None, inv["lines"], inv["subtotal"], inv["discount"],
                     inv["delivery"], inv["total"], inv["notes"])).lastrowid
    c.commit()
    return redirect(url_for("admin.invoice_edit", iid=new))


# ---------------- account statement ----------------
def statement(rid, d_from=None, d_to=None):
    """Invoices (debit) and payments (credit) in date order with a running balance."""
    prefix = inv_settings()["prefix"]
    entries = []
    for i in db().execute("SELECT * FROM invoices WHERE restaurant_id=? AND status IN ('issued','paid')", (rid,)):
        entries.append({"date": i["issue_date"], "kind": 0, "desc": f"فاتورة {inv_no(i, prefix)}", "debit": money(i["total"]),
                        "credit": Decimal("0"), "iid": i["id"], "due": i["due_date"]})
    for p in db().execute("""SELECT p.*, i.number, i.status FROM invoice_payments p JOIN invoices i ON i.id=p.invoice_id
                             WHERE i.restaurant_id=? AND p.restaurant_payment_id IS NULL""", (rid,)):
        no = f"{prefix}{p['number']:04d}" if p["number"] else ""
        entries.append({"date": p["pay_date"], "kind": 1, "desc": f"دفعة على فاتورة {no}" + (f" · {p['method']}" if p["method"] else ""),
                        "debit": Decimal("0"), "credit": money(p["amount"]), "note": p["note"]})
    for p in db().execute("SELECT * FROM restaurant_payments WHERE restaurant_id=?", (rid,)):
        entries.append({"date": p["pay_date"], "kind": 1, "desc": "دفعة على الحساب" + (f" · {p['method']}" if p["method"] else ""),
                        "debit": Decimal("0"), "credit": money(p["amount"]), "note": p["note"]})
    entries.sort(key=lambda e: (e["date"] or "", e["kind"]))
    opening = sum((e["debit"] - e["credit"] for e in entries if d_from and e["date"] < d_from), Decimal("0"))
    rows, bal = [], opening
    for e in entries:
        if (d_from and e["date"] < d_from) or (d_to and e["date"] > d_to):
            continue
        bal += e["debit"] - e["credit"]
        rows.append({**e, "balance": bal})
    unpaid = [decorate(i, prefix) for i in db().execute(
        "SELECT * FROM invoices WHERE restaurant_id=? AND status='issued' ORDER BY issue_date, number", (rid,))]
    return {"opening": opening, "rows": rows, "closing": bal,
            "debits": sum((r["debit"] for r in rows), Decimal("0")), "credits": sum((r["credit"] for r in rows), Decimal("0")),
            "unpaid": unpaid, "from": d_from, "to": d_to}


def _dates():
    def d(k):
        try:
            return date.fromisoformat(request.args.get(k, "")).isoformat()
        except ValueError:
            return None
    return d("from"), d("to")


def restaurant_token(c, r):
    if r["token"]:
        return r["token"]
    tok = secrets.token_urlsafe(16)
    c.execute("UPDATE restaurants SET token=? WHERE id=?", (tok, r["id"]))
    c.commit()
    return tok


@bp.get("/restaurant/<int:rid>/statement")
def restaurant_statement(rid):
    r = restaurant_or_404(rid)
    d_from, d_to = _dates()
    st = statement(rid, d_from, d_to)
    share = url_for("b2b_public.statement_public", token=restaurant_token(db(), r), _external=True,
                    **{k: v for k, v in (("from", d_from), ("to", d_to)) if v})
    digits = "".join(ch for ch in (r["phone"] or "") if ch.isdigit())
    wa = ("965" + digits) if len(digits) == 8 else digits
    return render_template("admin/statement.html", tab="b2b", r=r, st=st, s=inv_settings(), share=share, wa=wa,
                           today=today_kw().isoformat(), month_start=today_kw().replace(day=1).isoformat())


@public.get("/statement/<token>")
def statement_public(token):
    r = db().execute("SELECT * FROM restaurants WHERE token=?", (token,)).fetchone()
    if not r:
        abort(404)
    d_from, d_to = _dates()
    return render_template("admin/statement_public.html", r=r, st=statement(r["id"], d_from, d_to), s=inv_settings(),
                           today=today_kw().isoformat())


def b2b_summary(since_date):
    """For the overview page: restaurant sales since a date and what is still owed."""
    r = db().execute("""SELECT COUNT(*) n, SUM(CAST(total AS REAL)) t FROM invoices
                        WHERE status IN ('issued','paid') AND issue_date >= ?""", (since_date.isoformat(),)).fetchone()
    owed = sum((max(s["owed"], Decimal("0")) for s in restaurant_stats().values()), Decimal("0"))
    return {"n": r["n"] or 0, "total": money(r["t"]), "owed": owed}


# ---------------- public share link ----------------
@public.get("/invoice/<token>")
def invoice_public(token):
    inv = db().execute("SELECT * FROM invoices WHERE token=?", (token,)).fetchone()
    if not inv or inv["status"] == "draft":
        abort(404)
    s = inv_settings()
    r = db().execute("SELECT * FROM restaurants WHERE id=?", (inv["restaurant_id"],)).fetchone()
    return render_template("admin/invoice_public.html", inv=decorate(inv, s["prefix"]), r=r, s=s)
