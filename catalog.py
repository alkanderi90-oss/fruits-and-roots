"""Store settings and the product catalog.

Products live in data/products.json (built from the Ordable store by
tools/import_ordable.py + tools/build_catalog.py). Prices there are the source
of truth: the server recalculates every order, so a customer cannot change
prices from the browser.
"""
import json
import os
from decimal import ROUND_HALF_UP, Decimal

CDN = "/static/img/"  # product photos are stored in the project
ROOT_IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img")


def img_url(name):
    """Photo URL with a version tag, so browsers fetch it again after the file changes."""
    try:
        return f"{CDN}{name}?v={int(os.path.getmtime(os.path.join(ROOT_IMG, name)))}"
    except OSError:
        return CDN + name

# ---- Delivery rules (KWD) ----
DELIVERY_FEE = Decimal("1.500")
FREE_DELIVERY_OVER = Decimal("20.000")
MIN_ORDER = Decimal("4.500")
# TODO: replace with the store's real delivery windows
DELIVERY_SLOTS = ["٩ صباحاً – ١٢ ظهراً", "١٢ ظهراً – ٤ عصراً", "٤ عصراً – ٩ مساءً"]

STORE_PHONE = "+96567747079"
STORE_WHATSAPP = "96567747079"

CATEGORIES = [
    {"id": "pk", "name": "باقات التوفير", "name_en": "Value Boxes", "icon": "packages"},
    {"id": "fb", "name": "سلات فواكه", "name_en": "Fruit Baskets", "icon": "fruit-baskets"},
    {"id": "pl", "name": "أطباق الضيافة", "name_en": "Fruit Platters", "icon": "platters"},
    {"id": "kw", "name": "خضروات كويتية", "name_en": "Kuwaiti Vegetables", "icon": "kuwaiti-vegetables"},
    {"id": "vg", "name": "خضار", "name_en": "Vegetables", "icon": "vegetables"},
    {"id": "fr", "name": "فواكه", "name_en": "Fruits", "icon": "fruits"},
    {"id": "lv", "name": "ورقيات", "name_en": "Leafy Greens & Herbs", "icon": "leafy-greens"},
    {"id": "dt", "name": "التمور", "name_en": "Dates", "icon": "dates"},
    {"id": "sp", "name": "البهارات والحبوب", "name_en": "Spices & Grains", "icon": "spices"},
    {"id": "nt", "name": "المكسرات", "name_en": "Nuts", "icon": "nuts"},
    {"id": "jc", "name": "العصائر", "name_en": "Juices", "icon": "juices"},
    {"id": "pc", "name": "المخللات", "name_en": "Pickles", "icon": "pickles"},
    {"id": "gr", "name": "المواد الغذائية", "name_en": "Groceries", "icon": "groceries"},
    {"id": "hh", "name": "مستلزمات المنزل", "name_en": "Household Supplies", "icon": "household"},
]

# «عروض اليوم»: shown first, only while some item is close to going bad (see apply_deals)
DEAL_CAT = {"id": "deal", "name": "عروض اليوم", "name_en": "Today's Deals", "icon": "deal"}
DEALS = {}  # product id -> {"pct", "days_left", "qty"} for items on a near-expiry deal right now


def public_categories():
    """Categories the shop shows: an empty one stays hidden until its first product is added."""
    used = {c for p in PRODUCTS.values() if not p.get("hidden") for c in p.get("cats", [])}
    return ([DEAL_CAT] if DEALS else []) + [c for c in CATEGORIES if c["id"] in used]


# Featured on the home page / offers (Ordable product ids)
FEATURED = {"veg_box": "1835462", "celebration": "1833959", "custom_box": "1843102"}

_DATA = os.path.join(os.path.dirname(__file__), "data", "products.json")
_OVERRIDES = os.path.join(os.path.dirname(__file__), "data", "overrides.json")
_HOUSE = os.path.join(os.path.dirname(__file__), "data", "house_products.json")  # the shop's own boxes (tools/house_boxes.py)
MAX_CHOICES = 50  # cap on picks when a choice list has no maximum


def _load():
    raw = json.load(open(_DATA, encoding="utf-8"))["products"]
    overrides = json.load(open(_OVERRIDES, encoding="utf-8")) if os.path.exists(_OVERRIDES) else {}
    if os.path.exists(_HOUSE):
        raw = raw + json.load(open(_HOUSE, encoding="utf-8"))["products"]
    photo = {p["id"]: p["img"] for p in raw}
    out = {}
    for p in raw:
        p = dict(p)
        o = overrides.get(p["id"], {})
        if o.get("contents"):  # what is inside an imported box, read off its photo (photos taken from the store items)
            p["contents"] = [{"ar": c["ar"], "en": c["en"], "id": c.get("id"), "img": photo.get(c.get("id"), "")} for c in o["contents"]]
        if p.get("contents"):  # what is inside a box: name + photo of each item
            p["contents"] = [{**c, "img": img_url(c["img"]) if c["img"] else ""} for c in p["contents"]]
        o = overrides.get(p["id"], {})
        if o.get("options") and p.get("options"):
            p["options"] = {**p["options"], **o["options"]}
        if o.get("choice_prices") and p.get("options"):
            p["options"]["choices"] = [{**c, "price": o["choice_prices"].get(c["id"], c["price"])} for c in p["options"]["choices"]]
        if o.get("img"):  # owner's own photo instead of the imported one
            p["img"] = o["img"]
        for k in ("price", "old"):  # owner's price / crossed-out price instead of the imported one
            if o.get(k) is not None:
                p[k] = o[k]
        p["cat"] = p["cats"][0]
        p["price"] = Decimal(str(p["price"]))
        p["old"] = Decimal(str(p["old"]))
        p["img"] = img_url(p["img"])
        for v in p["variants"]:
            v["price"] = Decimal(str(v["price"]))
            v["img"] = img_url(v["img"]) if v["img"] and not v["img"].startswith("/") else v["img"]
        if p["options"]:
            for c in p["options"]["choices"]:
                c["price"] = Decimal(str(c["price"]))
            # repeat: the same item may be picked more than once · min_total: least the box may cost
            p["options"].setdefault("repeat", False)
            p["options"]["min_total"] = Decimal(str(p["options"].get("min_total") or 0))
            # percent off the box price (e.g. 5 = 5%); min_total is what the customer pays, after the discount
            p["options"]["discount_pct"] = Decimal(str(p["options"].get("discount_pct") or 0))
        out[p["id"]] = p
    return out


_BASE = _load()          # the imported catalog, before any dashboard edits
PRODUCTS = dict(_BASE)   # what the shop sells right now (rebuilt by apply_edits)
DEFAULTS = {"fee": DELIVERY_FEE, "free_over": FREE_DELIVERY_OVER, "min_order": MIN_ORDER}

AREAS = {
    "العاصمة": ["الكويت العاصمة", "الشرق", "القبلة", "الدسمة", "بنيد القار", "الدعية", "المنصورية", "عبدالله السالم", "النزهة", "الفيحاء", "الشامية", "الروضة", "العديلية", "الخالدية", "كيفان", "القادسية", "قرطبة", "السرة", "اليرموك", "الشويخ", "غرناطة", "الصليبيخات", "الدوحة", "النهضة", "جابر الأحمد", "القيروان", "شمال غرب الصليبيخات"],
    "حولي": ["حولي", "الشعب", "السالمية", "الرميثية", "الجابرية", "مشرف", "بيان", "البدع", "سلوى", "النقرة", "ميدان حولي", "مبارك العبدالله", "الزهراء", "الصديق", "حطين", "السلام", "الشهداء"],
    "الفروانية": ["الفروانية", "خيطان", "الأندلس", "إشبيلية", "الرابية", "العارضية", "الرحاب", "العمرية", "الفردوس", "الضجيج", "جليب الشيوخ", "عبدالله المبارك", "صباح الناصر", "الرقعي", "غرب عبدالله المبارك"],
    "مبارك الكبير": ["مبارك الكبير", "القرين", "القصور", "العدان", "صباح السالم", "المسيلة", "أبو فطيرة", "الفنيطيس", "المسايل", "أبو الحصانية", "الفنطاس"],
    "الأحمدي": ["الأحمدي", "الفحيحيل", "المنقف", "أبو حليفة", "الرقة", "هدية", "الصباحية", "الظهر", "العقيلة", "المهبولة", "جابر العلي", "فهد الأحمد", "الوفرة", "صباح الأحمد", "الخيران"],
    "الجهراء": ["الجهراء", "سعد العبدالله", "القصر", "العيون", "النعيم", "الواحة", "تيماء", "النسيم", "الصليبية", "أمغرة", "جابر الأحمد", "المطلاع"],
}
ALL_AREAS = {a for areas in AREAS.values() for a in areas}


GOV_EN = {"العاصمة": "Capital", "حولي": "Hawalli", "الفروانية": "Farwaniya", "مبارك الكبير": "Mubarak Al-Kabeer",
          "الأحمدي": "Ahmadi", "الجهراء": "Jahra"}
AREA_EN = {
    "الكويت العاصمة": "Kuwait City", "الشرق": "Sharq", "القبلة": "Qibla", "الدسمة": "Dasma", "بنيد القار": "Bneid Al-Qar",
    "الدعية": "Daiya", "المنصورية": "Mansouriya", "عبدالله السالم": "Abdullah Al-Salem", "النزهة": "Nuzha",
    "الفيحاء": "Faiha", "الشامية": "Shamiya", "الروضة": "Rawda", "العديلية": "Adailiya", "الخالدية": "Khaldiya",
    "كيفان": "Kaifan", "القادسية": "Qadsiya", "قرطبة": "Qurtuba", "السرة": "Surra", "اليرموك": "Yarmouk",
    "الشويخ": "Shuwaikh", "غرناطة": "Granada", "الصليبيخات": "Sulaibikhat", "الدوحة": "Doha", "النهضة": "Nahda",
    "جابر الأحمد": "Jaber Al-Ahmad", "القيروان": "Qairawan", "شمال غرب الصليبيخات": "North West Sulaibikhat",
    "حولي": "Hawalli", "الشعب": "Shaab", "السالمية": "Salmiya", "الرميثية": "Rumaithiya", "الجابرية": "Jabriya",
    "مشرف": "Mishref", "بيان": "Bayan", "البدع": "Bidaa", "سلوى": "Salwa", "النقرة": "Nugra",
    "ميدان حولي": "Maidan Hawalli", "مبارك العبدالله": "Mubarak Al-Abdullah", "الزهراء": "Zahra",
    "الصديق": "Siddiq", "حطين": "Hittin", "السلام": "Salam", "الشهداء": "Shuhada",
    "الفروانية": "Farwaniya", "خيطان": "Khaitan", "الأندلس": "Andalus", "إشبيلية": "Ishbiliya", "الرابية": "Rabiya",
    "العارضية": "Ardiya", "الرحاب": "Rehab", "العمرية": "Omariya", "الفردوس": "Firdous", "الضجيج": "Dhajeej",
    "جليب الشيوخ": "Jleeb Al-Shuyoukh", "عبدالله المبارك": "Abdullah Al-Mubarak", "صباح الناصر": "Sabah Al-Nasser",
    "الرقعي": "Riggae", "غرب عبدالله المبارك": "West Abdullah Al-Mubarak",
    "مبارك الكبير": "Mubarak Al-Kabeer", "القرين": "Qurain", "القصور": "Qusour", "العدان": "Adan",
    "صباح السالم": "Sabah Al-Salem", "المسيلة": "Messila", "أبو فطيرة": "Abu Fatira", "الفنيطيس": "Fnaitees",
    "المسايل": "Masayel", "أبو الحصانية": "Abu Al-Hasaniya", "الفنطاس": "Fintas",
    "الأحمدي": "Ahmadi", "الفحيحيل": "Fahaheel", "المنقف": "Mangaf", "أبو حليفة": "Abu Halifa", "الرقة": "Riqqa",
    "هدية": "Hadiya", "الصباحية": "Sabahiya", "الظهر": "Dhaher", "العقيلة": "Egaila", "المهبولة": "Mahboula",
    "جابر العلي": "Jaber Al-Ali", "فهد الأحمد": "Fahad Al-Ahmad", "الوفرة": "Wafra", "صباح الأحمد": "Sabah Al-Ahmad City",
    "الخيران": "Khiran",
    "الجهراء": "Jahra", "سعد العبدالله": "Saad Al-Abdullah", "القصر": "Qasr", "العيون": "Oyoun", "النعيم": "Naeem",
    "الواحة": "Waha", "تيماء": "Taima", "النسيم": "Naseem", "الصليبية": "Sulaibiya", "أمغرة": "Amghara",
    "المطلاع": "Mutlaa",
}
# Same order as DELIVERY_SLOTS — keep them in step when the times change
SLOTS_EN = ["9 AM – 12 PM", "12 PM – 4 PM", "4 PM – 9 PM"]


_missing = [a for a in ALL_AREAS if a not in AREA_EN]
assert not _missing, f"missing English area names: {_missing}"
assert len(SLOTS_EN) == len(DELIVERY_SLOTS)


def _json_safe(p):
    q = {**p, "price": float(p["price"]), "old": float(p["old"])}
    q["variants"] = [{**v, "price": float(v["price"]), **({"old": float(v["old"])} if v.get("old") else {})} for v in p["variants"]]
    if p["options"]:
        q["options"] = {**p["options"], "min_total": float(p["options"]["min_total"]),
                        "discount_pct": float(p["options"]["discount_pct"]),
                        "choices": [{**c, "price": float(c["price"])} for c in p["options"]["choices"]]}
    return q


def _cat_rank(p):
    order = [c["id"] for c in [DEAL_CAT] + CATEGORIES]
    return min((order.index(c) for c in p.get("cats", []) if c in order), default=len(order))


def public_products():
    """Visible products, grouped in the category order (so «الكل» starts with the first category)."""
    return [_json_safe(p) for p in sorted(PRODUCTS.values(), key=_cat_rank) if not p.get("hidden")]


def localized_products(lang):
    """Products for the storefront in one language (names swapped for English)."""
    out = []
    for p in public_products():
        p["name_ar"] = p["name"]
        if lang == "en":
            p.update(name=p["name_en"], origin=p["origin_en"], note=p["note_en"])
            if p.get("contents"):
                p["contents"] = [{**c, "ar": c["en"]} for c in p["contents"]]
            p["variants"] = [{**v, "name": v["name_en"], "label": v.get("label_en", v["name_en"])} for v in p["variants"]]
            if p["options"]:
                p["options"] = {**p["options"], "title": p["options"]["title_en"],
                                "choices": [{**c, "name": c["name_en"]} for c in p["options"]["choices"]]}
        out.append(p)
    return out


# Per-area delivery rules the owner set in the dashboard: {area: {"fee": Decimal, "free_over": Decimal}}.
# An area that isn't listed uses the general fee / free-over. free_over 0 means delivery there is never free.
AREA_FEES = {}


def area_rule(area=None):
    r = AREA_FEES.get(area or "", {})
    return r.get("fee", DELIVERY_FEE), r.get("free_over", FREE_DELIVERY_OVER)


def delivery_fee(subtotal: Decimal, area=None) -> Decimal:
    fee, free_over = area_rule(area)
    never_free = area in AREA_FEES and free_over == 0
    return Decimal("0") if not never_free and subtotal >= free_over else fee


def area_fees_public():
    """Resolved fee / free-over for every area that differs from the general rule (for the site and app)."""
    out = {}
    for a in AREA_FEES:
        fee, free_over = area_rule(a)
        out[a] = {"fee": float(fee), "freeOver": float(free_over)}
    return out


def line_price_before_discount(p, choices=()):
    return p["price"] + sum((c["price"] for c in choices), Decimal("0"))


def line_price(p, variant=None, choices=()):
    """Unit price of a cart line: the size's price, or base + chosen options, less any box discount."""
    if variant is not None:
        return variant["price"]
    price = line_price_before_discount(p, choices)
    pct = (p["options"] or {}).get("discount_pct") or Decimal("0")
    if pct:
        price = (price * (Decimal("100") - pct) / Decimal("100")).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return price


# ---------------- dashboard edits ----------------
def _dec(v, fallback):
    return fallback if v is None or v == "" else Decimal(str(v))


def build_product(base, e, ves, ces):
    """One product with its dashboard edits applied (price, availability, stock, names, sizes, box items)."""
    p = {**base, "variants": [dict(v) for v in base["variants"]]}
    if base["options"]:
        p["options"] = {**base["options"], "choices": [dict(c) for c in base["options"]["choices"]]}
    if e:
        p["price"] = _dec(e.get("price"), p["price"])
        p["old"] = _dec(e.get("old"), p["old"])
        for k in ("name", "name_en", "origin", "origin_en", "note", "note_en"):
            if e.get(k):
                p[k] = e[k]
        if e.get("available") is not None:
            p["in_stock"] = bool(e["available"])
        p["stock"] = e.get("stock")
        p["hidden"] = bool(e.get("hidden"))
        if e.get("cat"):
            p["cats"] = [e["cat"]] + [c for c in p["cats"] if c != e["cat"]]
            p["cat"] = e["cat"]
    p.setdefault("stock", None)
    p.setdefault("hidden", False)
    if p["stock"] is not None and p["stock"] <= 0 and not p["variants"]:
        p["in_stock"] = False
    for v in p["variants"]:
        ve = ves.get(v["id"]) or {}
        v["price"] = _dec(ve.get("price"), v["price"])
        if ve.get("available") is not None:
            v["in_stock"] = bool(ve["available"])
        v["stock"] = ve.get("stock")
        if v["stock"] is not None and v["stock"] <= 0:
            v["in_stock"] = False
    if p["variants"] and not any(v["in_stock"] for v in p["variants"]):
        p["in_stock"] = False
    if p["options"] and e and e.get("rules"):
        r = json.loads(e["rules"])
        o = p["options"]
        o.update(min=int(r["min"]), max=int(r["max"]), repeat=bool(r["repeat"]),
                 min_total=Decimal(str(r["min_total"])), discount_pct=Decimal(str(r["discount_pct"])))
    if p["options"] and ces:
        kept = []
        for c in p["options"]["choices"]:
            ce = ces.get(c["id"]) or {}
            if ce.get("available") == 0:
                continue
            c["price"] = _dec(ce.get("price"), c["price"])
            kept.append(c)
        p["options"]["choices"] = kept
    return p


def apply_edits(products, variants, choices, custom, settings):
    """Rebuild PRODUCTS and the delivery settings from what the owner saved in the dashboard."""
    global PRODUCTS, DELIVERY_FEE, FREE_DELIVERY_OVER, MIN_ORDER, DELIVERY_SLOTS, SLOTS_EN, AREA_FEES
    out = {}
    bases = list(_BASE.values()) + custom
    for b in bases:
        out[b["id"]] = build_product(b, products.get(b["id"]), variants.get(b["id"], {}), choices.get(b["id"], {}))
    PRODUCTS = out
    DELIVERY_FEE = _dec(settings.get("fee"), DEFAULTS["fee"])
    FREE_DELIVERY_OVER = _dec(settings.get("free_over"), DEFAULTS["free_over"])
    MIN_ORDER = _dec(settings.get("min_order"), DEFAULTS["min_order"])
    fees = {}
    for a, r in (settings.get("area_fees") or {}).items():
        if a not in ALL_AREAS or not isinstance(r, dict):
            continue
        rule = {}
        for k in ("fee", "free_over"):
            try:
                if r.get(k) not in (None, ""):
                    rule[k] = Decimal(str(r[k]))
            except Exception:
                pass
        if rule:
            fees[a] = rule
    AREA_FEES = fees
    slots = settings.get("slots")
    if slots:
        DELIVERY_SLOTS = [s["ar"] for s in slots]
        SLOTS_EN = [s.get("en") or s["ar"] for s in slots]


def _off(price, pct):
    """Price less pct%, rounded to the nearest 5 fils (0.563 → 0.565)."""
    step = Decimal("0.005")
    return ((price * (Decimal("100") - pct) / Decimal("100")) / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step


def apply_deals(batches, today, cfg):
    """Near-expiry deals: an item whose oldest delivery still on the shelf goes bad within `days` days is sold
    `pct`% off until that delivery is sold out (stock goes first-in-first-out, so the old one sells first).
    batches: live_batches() rows. cfg: setting `deals` {"on", "pct", "days"}."""
    global DEALS
    from datetime import date
    DEALS = {}
    if not cfg.get("on"):
        return
    pct, days = Decimal(str(cfg.get("pct") or 0)), int(cfg.get("days") or 0)
    if pct <= 0:
        return
    for b in batches:
        if not b.get("expires") or b["left"] <= 0:
            continue
        left = (date.fromisoformat(b["expires"]) - today).days
        p = PRODUCTS.get(b["product_id"])
        if not 0 <= left <= days or not p or p["options"] or p.get("hidden") or not p["in_stock"]:
            continue
        d = DEALS.setdefault(p["id"], {"pct": float(pct), "days_left": left, "qty": 0, "variants": set()})
        d["days_left"] = min(d["days_left"], left)
        d["qty"] += b["left"]
        d["variants"].add(b["variant_id"])
    for pid, d in DEALS.items():
        p = PRODUCTS[pid] = {**PRODUCTS[pid], "variants": [dict(v) for v in PRODUCTS[pid]["variants"]]}
        if p["variants"]:
            for v in p["variants"]:
                if v["id"] in d["variants"]:
                    v["old"], v["price"] = v["price"], _off(v["price"], pct)
            p["price"] = min((v["price"] for v in p["variants"] if v["in_stock"]), default=p["price"])
        else:
            p["old"] = max(p["old"], p["price"])
            p["price"] = _off(p["price"], pct)
        p["cats"] = p["cats"] + ["deal"]
        p["deal"] = {"pct": d["pct"], "days_left": d["days_left"]}
        d["variants"] = sorted(x or "" for x in d["variants"])


def custom_product(row):
    """A product the owner added in the dashboard, shaped like an imported one."""
    return {
        "id": row["id"], "cats": [row["cat"]], "cat": row["cat"], "name": row["name"], "name_en": row["name_en"] or row["name"],
        "price": Decimal(row["price"]), "old": Decimal("0"), "origin": row["origin"] or "", "origin_en": row["origin_en"] or "",
        "note": "", "note_en": "", "img": row["img"], "in_stock": True, "variants": [], "options": None, "custom": True,
    }
