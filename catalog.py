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
    {"id": "fb", "name": "سلات فواكه", "name_en": "Fruit Baskets", "icon": "fruit-baskets"},
    {"id": "pk", "name": "باقات التوفير", "name_en": "Value Boxes", "icon": "packages"},
    {"id": "pl", "name": "أطباق الضيافة", "name_en": "Fruit Platters", "icon": "platters"},
    {"id": "kw", "name": "خضروات كويتية", "name_en": "Kuwaiti Vegetables", "icon": "kuwaiti-vegetables"},
    {"id": "vg", "name": "خضار", "name_en": "Vegetables", "icon": "vegetables"},
    {"id": "fr", "name": "فواكه", "name_en": "Fruits", "icon": "fruits"},
    {"id": "lv", "name": "ورقيات", "name_en": "Leafy Greens & Herbs", "icon": "leafy-greens"},
    {"id": "dt", "name": "التمور", "name_en": "Dates", "icon": "dates"},
    {"id": "sp", "name": "البهارات والحبوب", "name_en": "Spices & Grains", "icon": "spices"},
]

# Featured on the home page / offers (Ordable product ids)
FEATURED = {"veg_box": "1835462", "celebration": "1833959", "custom_box": "1843102"}

_DATA = os.path.join(os.path.dirname(__file__), "data", "products.json")
_OVERRIDES = os.path.join(os.path.dirname(__file__), "data", "overrides.json")
MAX_CHOICES = 50  # cap on picks when a choice list has no maximum


def _load():
    raw = json.load(open(_DATA, encoding="utf-8"))["products"]
    overrides = json.load(open(_OVERRIDES, encoding="utf-8")) if os.path.exists(_OVERRIDES) else {}
    out = {}
    for p in raw:
        p = dict(p)
        o = overrides.get(p["id"], {})
        if o.get("options") and p.get("options"):
            p["options"] = {**p["options"], **o["options"]}
        if o.get("choice_prices") and p.get("options"):
            p["options"]["choices"] = [{**c, "price": o["choice_prices"].get(c["id"], c["price"])} for c in p["options"]["choices"]]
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


PRODUCTS = _load()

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
    q["variants"] = [{**v, "price": float(v["price"])} for v in p["variants"]]
    if p["options"]:
        q["options"] = {**p["options"], "min_total": float(p["options"]["min_total"]),
                        "discount_pct": float(p["options"]["discount_pct"]),
                        "choices": [{**c, "price": float(c["price"])} for c in p["options"]["choices"]]}
    return q


def public_products():
    return [_json_safe(p) for p in PRODUCTS.values()]


def localized_products(lang):
    """Products for the storefront in one language (names swapped for English)."""
    out = []
    for p in public_products():
        p["name_ar"] = p["name"]
        if lang == "en":
            p.update(name=p["name_en"], origin=p["origin_en"], note=p["note_en"])
            p["variants"] = [{**v, "name": v["name_en"], "label": v.get("label_en", v["name_en"])} for v in p["variants"]]
            if p["options"]:
                p["options"] = {**p["options"], "title": p["options"]["title_en"],
                                "choices": [{**c, "name": c["name_en"]} for c in p["options"]["choices"]]}
        out.append(p)
    return out


def delivery_fee(subtotal: Decimal) -> Decimal:
    return Decimal("0") if subtotal >= FREE_DELIVERY_OVER else DELIVERY_FEE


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
