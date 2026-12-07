"""The store's database: orders, dashboard edits (prices, availability, stock),
settings, and the stock log. SQLite file at DB_PATH (a persistent disk on Render).

Dashboard edits are kept apart from data/products.json, so re-importing the
catalog never wipes what the owner changed.
"""
import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import g

import catalog

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "orders.db"))
os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
# photos of products added in the dashboard live next to the database, so they survive deploys
MEDIA_DIR = os.environ.get("MEDIA_DIR", os.path.join(os.path.dirname(os.path.abspath(DB_PATH)), "media"))
os.makedirs(MEDIA_DIR, exist_ok=True)
KW = timezone(timedelta(hours=3))  # Kuwait time, no daylight saving


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_=None):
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
        for col, ddl in (("push_token", "TEXT"), ("lang", "TEXT NOT NULL DEFAULT 'ar'"), ("pay_method", "INTEGER"),
                         ("stock_taken", "INTEGER NOT NULL DEFAULT 0"), ("paid_at", "TEXT"), ("staff_note", "TEXT"),
                         # address pieces as JSON (block, street, avenue, house) for delivery companies
                         ("addr", "TEXT"),
                         # who delivers it: armada / mashkor / agency / driver, their reference, status (JSON), tracking link…
                         ("courier", "TEXT"), ("courier_ref", "TEXT"), ("courier_state", "TEXT"), ("courier_link", "TEXT"),
                         ("courier_fee", "TEXT"), ("courier_token", "TEXT"), ("courier_driver", "TEXT"), ("courier_at", "TEXT"),
                         # shop till (pos.py): channel 'pos', paid by cash/knet/link, discount, cash handed over
                         ("channel", "TEXT"), ("pos_pay", "TEXT"), ("discount", "TEXT"), ("cash_given", "TEXT")):
            if col not in cols:
                c.execute(f"ALTER TABLE orders ADD COLUMN {col} {ddl}")
        # edits on top of the imported catalog; NULL = keep the imported value
        c.execute("""CREATE TABLE IF NOT EXISTS product_edits (
            id TEXT PRIMARY KEY, price TEXT, old TEXT, available INTEGER, stock INTEGER, hidden INTEGER DEFAULT 0,
            name TEXT, name_en TEXT, cat TEXT, low_alert INTEGER, updated_at TEXT)""")
        if "rules" not in {r[1] for r in c.execute("PRAGMA table_info(product_edits)")}:
            c.execute("ALTER TABLE product_edits ADD COLUMN rules TEXT")  # box rules as JSON (min, max, min_total…)
        if "shelf_days" not in {r[1] for r in c.execute("PRAGMA table_info(product_edits)")}:
            c.execute("ALTER TABLE product_edits ADD COLUMN shelf_days INTEGER")  # how many days a delivery stays good
        # deliveries (what arrived when, and until when it is good); what is left of each is worked out first-in-first-out
        c.execute("""CREATE TABLE IF NOT EXISTS stock_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, product_id TEXT NOT NULL, variant_id TEXT,
            qty REAL NOT NULL, arrived TEXT NOT NULL, expires TEXT, closed INTEGER NOT NULL DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS variant_edits (
            product_id TEXT, variant_id TEXT, price TEXT, available INTEGER, stock INTEGER,
            PRIMARY KEY (product_id, variant_id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS choice_edits (
            product_id TEXT, choice_id TEXT, price TEXT, available INTEGER,
            PRIMARY KEY (product_id, choice_id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS custom_products (
            id TEXT PRIMARY KEY, cat TEXT NOT NULL, name TEXT NOT NULL, name_en TEXT,
            price TEXT NOT NULL, origin TEXT, origin_en TEXT, img TEXT NOT NULL, created_at TEXT)""")
        c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        c.execute("""CREATE TABLE IF NOT EXISTS stock_moves (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
            product_id TEXT NOT NULL, variant_id TEXT, delta INTEGER NOT NULL, after INTEGER,
            reason TEXT NOT NULL, order_id INTEGER)""")
        if "invoice_id" not in {r[1] for r in c.execute("PRAGMA table_info(stock_moves)")}:
            c.execute("ALTER TABLE stock_moves ADD COLUMN invoice_id INTEGER")
        # ---- restaurant supply (B2B) ----
        c.execute("""CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, contact TEXT, phone TEXT,
            area TEXT, address TEXT, notes TEXT, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS restaurant_prices (
            restaurant_id INTEGER NOT NULL, product_id TEXT NOT NULL, variant_id TEXT NOT NULL DEFAULT '',
            price TEXT NOT NULL, unit TEXT, PRIMARY KEY (restaurant_id, product_id, variant_id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT, number INTEGER UNIQUE, token TEXT UNIQUE NOT NULL,
            restaurant_id INTEGER NOT NULL, created_at TEXT NOT NULL, issue_date TEXT, due_date TEXT,
            status TEXT NOT NULL DEFAULT 'draft', lines TEXT NOT NULL DEFAULT '[]',
            subtotal TEXT NOT NULL DEFAULT '0', discount TEXT NOT NULL DEFAULT '0', delivery TEXT NOT NULL DEFAULT '0',
            total TEXT NOT NULL DEFAULT '0', paid TEXT NOT NULL DEFAULT '0', notes TEXT,
            stock_taken INTEGER NOT NULL DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS invoice_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_id INTEGER NOT NULL, created_at TEXT NOT NULL,
            pay_date TEXT, amount TEXT NOT NULL, method TEXT, note TEXT)""")
        # payments a restaurant makes on its account (not tied to one invoice); spread over its oldest unpaid invoices
        c.execute("""CREATE TABLE IF NOT EXISTS restaurant_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, restaurant_id INTEGER NOT NULL, created_at TEXT NOT NULL,
            pay_date TEXT NOT NULL, amount TEXT NOT NULL, method TEXT, note TEXT)""")
        if "restaurant_payment_id" not in {r[1] for r in c.execute("PRAGMA table_info(invoice_payments)")}:
            c.execute("ALTER TABLE invoice_payments ADD COLUMN restaurant_payment_id INTEGER")
        if "token" not in {r[1] for r in c.execute("PRAGMA table_info(restaurants)")}:
            c.execute("ALTER TABLE restaurants ADD COLUMN token TEXT")  # share link for the account statement
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('rev', '0')")


# ---------------- settings ----------------
SETTING_KEYS = ("fee", "free_over", "min_order", "area_fees", "slots", "store_open", "closed_msg", "closed_msg_en",
                "announce", "announce_en", "low_alert", "expiry_alert", "couriers")


def get_settings(c=None):
    c = c or db()
    out = {}
    for r in c.execute("SELECT key, value FROM settings"):
        try:
            out[r["key"]] = json.loads(r["value"])
        except (TypeError, ValueError):
            out[r["key"]] = r["value"]
    return out


def set_settings(values, c=None):
    c = c or db()
    for k, v in values.items():
        c.execute("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (k, json.dumps(v, ensure_ascii=False)))
    bump(c)


def app_secret():
    """Key that signs the till's login cookie; made once and kept in the database (survives deploys)."""
    import secrets
    with sqlite3.connect(DB_PATH) as c:
        r = c.execute("SELECT value FROM settings WHERE key='secret'").fetchone()
        if r:
            return json.loads(r[0])
        v = secrets.token_hex(32)
        c.execute("INSERT INTO settings (key, value) VALUES ('secret', ?)", (json.dumps(v),))
        return v


def bump(c):
    """Tell every server worker that the catalog/settings changed."""
    c.execute("UPDATE settings SET value = CAST(value AS INTEGER) + 1 WHERE key='rev'")
    c.commit()


_loaded_rev = None


def refresh_catalog(force=False):
    """Re-apply dashboard edits when another worker (or this one) saved changes. One tiny query per request."""
    global _loaded_rev
    c = db()
    rev = c.execute("SELECT value FROM settings WHERE key='rev'").fetchone()
    rev = (rev["value"] if rev else "0") + "|" + datetime.now(KW).date().isoformat()  # deals change with the date too
    if rev == _loaded_rev and not force:
        return
    products = {r["id"]: dict(r) for r in c.execute("SELECT * FROM product_edits")}
    variants, choices = {}, {}
    for r in c.execute("SELECT * FROM variant_edits"):
        variants.setdefault(r["product_id"], {})[r["variant_id"]] = dict(r)
    for r in c.execute("SELECT * FROM choice_edits"):
        choices.setdefault(r["product_id"], {})[r["choice_id"]] = dict(r)
    custom = [catalog.custom_product(r) for r in c.execute("SELECT * FROM custom_products ORDER BY created_at")]
    s = get_settings(c)
    catalog.apply_edits(products, variants, choices, custom, s)
    catalog.apply_deals(live_batches(c), datetime.now(KW).date(), deal_settings(s))
    _loaded_rev = rev


def deal_settings(s=None):
    """Near-expiry deals: on by default, 25% off on the last day."""
    d = (s if s is not None else get_settings()).get("deals") or {}
    return {"on": d.get("on", True), "pct": d.get("pct", 25), "days": d.get("days", 1)}


def store_settings():
    """Settings the shop pages need (open/closed, notices)."""
    s = get_settings()
    return {
        "open": s.get("store_open", True) is not False,
        "closed_msg": s.get("closed_msg") or "", "closed_msg_en": s.get("closed_msg_en") or "",
        "announce": s.get("announce") or "", "announce_en": s.get("announce_en") or "",
    }


# ---------------- stock ----------------
def _stock_target(c, pid, vid):
    """(table, where, args, current stock) for a product or one of its sizes; stock None = not tracked."""
    if vid:
        r = c.execute("SELECT stock FROM variant_edits WHERE product_id=? AND variant_id=?", (pid, vid)).fetchone()
    else:
        r = c.execute("SELECT stock FROM product_edits WHERE id=?", (pid,)).fetchone()
    return r["stock"] if r else None


def set_stock(c, pid, vid, new_value, reason, order_id=None, invoice_id=None):
    """Set stock to a number (or None to stop tracking) and log the change."""
    before = _stock_target(c, pid, vid)
    if vid:
        c.execute("""INSERT INTO variant_edits (product_id, variant_id, stock) VALUES (?, ?, ?)
                     ON CONFLICT(product_id, variant_id) DO UPDATE SET stock=excluded.stock""", (pid, vid, new_value))
    else:
        c.execute("""INSERT INTO product_edits (id, stock, updated_at) VALUES (?, ?, ?)
                     ON CONFLICT(id) DO UPDATE SET stock=excluded.stock, updated_at=excluded.updated_at""", (pid, new_value, now_iso()))
    if new_value is not None:
        c.execute("INSERT INTO stock_moves (created_at, product_id, variant_id, delta, after, reason, order_id, invoice_id) VALUES (?,?,?,?,?,?,?,?)",
                  (now_iso(), pid, vid, qround(new_value - (before or 0)), new_value, reason, order_id, invoice_id))


def qround(x):
    """Stock can be fractional for restaurant sales by weight (e.g. 2.5 kg); keep whole numbers as int."""
    x = round(float(x), 3)
    return int(x) if x == int(x) else x


def change_stock(c, pid, vid, delta, reason, order_id=None, invoice_id=None):
    """Add/remove stock for a tracked item. Untracked items are left alone. Returns the new value."""
    cur = _stock_target(c, pid, vid)
    if cur is None:
        return None
    new = qround(max(0, cur + delta))
    set_stock(c, pid, vid, new, reason, order_id, invoice_id)
    return new


def add_batch(c, pid, vid, qty, arrived, shelf_days):
    """Log a delivery: arrived is a date; shelf_days None = no expiry date known."""
    expires = (arrived + timedelta(days=shelf_days)).isoformat() if shelf_days else None
    c.execute("INSERT INTO stock_batches (created_at, product_id, variant_id, qty, arrived, expires) VALUES (?,?,?,?,?,?)",
              (now_iso(), pid, vid or None, qty, arrived.isoformat(), expires))


def live_batches(c, pid=None):
    """Deliveries still on the shelf with how much of each is left. First in, first out: the current stock
    belongs to the newest deliveries; older ones were sold (or thrown away) first."""
    q, args = "SELECT * FROM stock_batches WHERE closed=0", []
    if pid:
        q += " AND product_id=?"
        args.append(pid)
    groups = {}
    for b in c.execute(q + " ORDER BY arrived DESC, id DESC", args):
        groups.setdefault((b["product_id"], b["variant_id"]), []).append(dict(b))
    out = []
    for (p, v), bs in groups.items():
        left = _stock_target(c, p, v) or 0
        for b in bs:
            take = min(b["qty"], left)
            left -= take
            if take > 0:
                out.append({**b, "left": qround(take)})
    return out


def available_qty(p, variant):
    """How many of this line can still be sold (None = no limit)."""
    target = variant if variant is not None else p
    return target.get("stock")


def take_stock(c, row):
    """Paid order → remove what it bought from stock (once)."""
    if row["stock_taken"]:
        return
    for it in json.loads(row["items"]):
        if it["id"] != "custom":
            change_stock(c, it["id"], it.get("variant_id"), -qround(it["qty"]), "sale", row["id"])
    c.execute("UPDATE orders SET stock_taken=1 WHERE id=?", (row["id"],))
    bump(c)


def return_stock(c, row):
    """Cancelled paid order → put its items back (once)."""
    if not row["stock_taken"]:
        return
    for it in json.loads(row["items"]):
        if it["id"] != "custom":
            change_stock(c, it["id"], it.get("variant_id"), qround(it["qty"]), "cancel", row["id"])
    c.execute("UPDATE orders SET stock_taken=0 WHERE id=?", (row["id"],))
    bump(c)


def mark_paid(c, row, invoice_id):
    c.execute("UPDATE orders SET payment_status='paid', invoice_id=?, paid_at=? WHERE id=?", (invoice_id, now_iso(), row["id"]))
    row = c.execute("SELECT * FROM orders WHERE id=?", (row["id"],)).fetchone()
    take_stock(c, row)
    if "sub_id" in row.keys() and row["sub_id"]:  # first order of a weekly subscription paid → it starts, next week already paid
        c.execute("UPDATE subscriptions SET status='active', paid_ahead=(prepaid IS NOT NULL) WHERE id=? AND status='pending'",
                  (row["sub_id"],))
    c.commit()
