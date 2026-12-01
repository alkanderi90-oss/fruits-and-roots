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


def restaurant_stats():
    """Per restaurant: invoice count, total invoiced, still owed, last invoice date."""
    out = {}
    for r in db().execute("""SELECT restaurant_id, COUNT(*) n, MAX(issue_date) last,
                                    SUM(CAST(total AS REAL)) total, SUM(CAST(total AS REAL) - CAST(paid AS REAL)) owed
                             FROM invoices WHERE status IN ('issued','paid') GROUP BY restaurant_id"""):
        out[r["restaurant_id"]] = {"n": r["n"], "last": r["last"], "total": money(r["total"]), "owed": money(r["owed"])}
    return out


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
    owed = sum((s["owed"] for s in stats.values()), Decimal("0"))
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
    st = restaurant_stats().get(rid, {"n": 0, "total": Decimal("0"), "owed": Decimal("0"), "last": None})
    return render_template("admin/restaurant.html", tab="b2b", r=r, invs=invs, prices=prices, st=st,
                           products=products_for_editor(None), units=UNITS)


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
    paid = money(inv["paid"]) + amount
    c.execute("UPDATE invoices SET paid=?, status=? WHERE id=?", (str(paid), "paid" if paid >= money(inv["total"]) else "issued", iid))
    c.commit()
    return redirect(url_for("admin.invoice_view", iid=iid))


@bp.post("/invoice/<int:iid>/payment/<int:pid>/delete")
def invoice_pay_delete(iid, pid):
    c = db()
    inv = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    p = c.execute("SELECT * FROM invoice_payments WHERE id=? AND invoice_id=?", (pid, iid)).fetchone()
    if not inv or not p:
        abort(404)
    c.execute("DELETE FROM invoice_payments WHERE id=?", (pid,))
    paid = money(inv["paid"]) - money(p["amount"])
    if inv["status"] != "cancelled":
        c.execute("UPDATE invoices SET paid=?, status=? WHERE id=?", (str(paid), "paid" if paid >= money(inv["total"]) else "issued", iid))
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


def b2b_summary(since_date):
    """For the overview page: restaurant sales since a date and what is still owed."""
    r = db().execute("""SELECT COUNT(*) n, SUM(CAST(total AS REAL)) t FROM invoices
                        WHERE status IN ('issued','paid') AND issue_date >= ?""", (since_date.isoformat(),)).fetchone()
    owed = db().execute("SELECT SUM(CAST(total AS REAL) - CAST(paid AS REAL)) o FROM invoices WHERE status='issued'").fetchone()["o"]
    return {"n": r["n"] or 0, "total": money(r["t"]), "owed": money(owed)}


# ---------------- public share link ----------------
@public.get("/invoice/<token>")
def invoice_public(token):
    inv = db().execute("SELECT * FROM invoices WHERE token=?", (token,)).fetchone()
    if not inv or inv["status"] == "draft":
        abort(404)
    s = inv_settings()
    r = db().execute("SELECT * FROM restaurants WHERE id=?", (inv["restaurant_id"],)).fetchone()
    return render_template("admin/invoice_public.html", inv=decorate(inv, s["prefix"]), r=r, s=s)
