"""The shop's own value boxes (not from Ordable). Writes data/house_products.json.

Each box lists real store items; "old" = what the items cost bought one by one (today's prices),
"price" = the box price. Run again after prices change:  .venv/bin/python tools/house_boxes.py
"""
import json
import os
import sys
from decimal import Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("DB_PATH", os.path.join(ROOT, "orders.db"))
import catalog  # noqa: E402

# (product id, size label or None, how many, Arabic text, English text)
BOXES = [
    {
        "id": "9100001", "price": "7.9", "img": "box-camping.jpg",
        "name": "باقة الكشتة والشوي", "name_en": "Camping & BBQ Box",
        "note": "كل خضار الشوي والسلطة للمخيم", "note_en": "Everything for the grill and salad at camp",
        "items": [
            ("1805043", "3 كيلو", 1, "طماطم كويتية ٣ كيلو", "Kuwaiti tomatoes 3 kg"),
            ("1805050", "3 كيلو", 1, "بصل أحمر ٣ كيلو", "Red onions 3 kg"),
            ("1805048", "3 كيلو", 1, "بطاطا ٣ كيلو", "Potatoes 3 kg"),
            ("1805062", "1 كيلو", 1, "فلفل حلو أخضر ١ كيلو", "Green bell peppers 1 kg"),
            ("1805063", None, 1, "فلفل أحمر حلو", "Red bell peppers"),
            ("1805065", None, 1, "فلفل حار أخضر", "Green chillies"),
            ("1805044", None, 1, "خيار كرتون ١٫٧ كيلو", "Cucumbers box 1.7 kg"),
            ("1805082", None, 1, "ليمون أصفر ١ كيلو", "Lemons 1 kg"),
            ("1816357", None, 2, "بقدونس ٢ شدة", "Parsley ×2"),
            ("1809680", None, 2, "جرجير ٢ شدة", "Rocket ×2"),
        ],
    },
    {
        "id": "9100002", "price": "5.25", "img": "box-soup.jpg",
        "name": "باقة الشوربة الشتوية", "name_en": "Winter Soup Box",
        "note": "خضار الشوربة والعدس للشتا", "note_en": "Vegetables for winter soups",
        "items": [
            ("1809685", None, 1, "قرع كويتي ١ كيلو", "Kuwaiti squash 1 kg"),
            ("1805059", None, 1, "جزر", "Carrots"),
            ("1805048", "1 كيلو", 1, "بطاطا ١ كيلو", "Potatoes 1 kg"),
            ("1805077", "1 كيلو", 1, "بطاطا حلوة ١ كيلو", "Sweet potatoes 1 kg"),
            ("1805056", None, 1, "بصل أبيض ١ كيلو", "White onions 1 kg"),
            ("1805057", "250 غرام", 1, "ثوم ٢٥٠ غرام", "Garlic 250 g"),
            ("1805060", None, 1, "كوسا", "Zucchini"),
            ("1805069", None, 1, "بروكلي", "Broccoli"),
            ("1805082", None, 1, "ليمون أصفر ١ كيلو", "Lemons 1 kg"),
            ("1812957", None, 1, "كزبرة شدة", "Coriander"),
        ],
    },
    {
        "id": "9100003", "price": "4.5", "img": "box-salad.jpg",
        "name": "باقة السلطة والفتوش", "name_en": "Salad & Fattoush Box",
        "note": "خضار وورقيات السلطة طازجة", "note_en": "Fresh salad vegetables and herbs",
        "items": [
            ("1805070", None, 1, "خس روماني", "Romaine lettuce"),
            ("1805043", "1 كيلو", 1, "طماطم كويتية ١ كيلو", "Kuwaiti tomatoes 1 kg"),
            ("1809682", None, 1, "طماطم شيري", "Cherry tomatoes"),
            ("1862403", None, 2, "خيار بيبي ٢ × ٢٥٠ غرام", "Baby cucumbers 2 × 250 g"),
            ("1805067", None, 1, "ملفوف أحمر", "Red cabbage"),
            ("1805082", None, 1, "ليمون أصفر ١ كيلو", "Lemons 1 kg"),
            ("1816357", None, 1, "بقدونس شدة", "Parsley"),
            ("1813401", None, 1, "نعناع شدة", "Mint"),
            ("1809901", None, 1, "بصل أخضر شدة", "Spring onions"),
            ("1809680", None, 1, "جرجير شدة", "Rocket"),
        ],
    },
    {
        "id": "9100004", "price": "7.9", "img": "box-kuwaiti-cooking.jpg",
        "name": "باقة الطبخة الكويتية", "name_en": "Kuwaiti Cooking Box",
        "note": "أساس المجبوس والمرق", "note_en": "The base for machboos and stews",
        "items": [
            ("1805050", "3 كيلو", 1, "بصل أحمر ٣ كيلو", "Red onions 3 kg"),
            ("1805043", "3 كيلو", 1, "طماطم كويتية ٣ كيلو", "Kuwaiti tomatoes 3 kg"),
            ("1805048", "3 كيلو", 1, "بطاطا ٣ كيلو", "Potatoes 3 kg"),
            ("1805057", "250 غرام", 2, "ثوم ٢ × ٢٥٠ غرام", "Garlic 2 × 250 g"),
            ("1805065", None, 1, "فلفل حار أخضر", "Green chillies"),
            ("1805062", "1 كيلو", 1, "فلفل حلو أخضر ١ كيلو", "Green bell peppers 1 kg"),
            ("1805081", None, 1, "ليمون أخضر ١ كيلو", "Limes 1 kg"),
            ("1805059", None, 1, "جزر", "Carrots"),
            ("1805060", None, 1, "كوسا", "Zucchini"),
            ("1812957", None, 2, "كزبرة ٢ شدة", "Coriander ×2"),
            ("1816357", None, 1, "بقدونس شدة", "Parsley"),
        ],
    },
    {
        "id": "9100005", "price": "7.9", "img": "box-juice.jpg",
        "name": "باقة العصير", "name_en": "Juicing Box",
        "note": "فواكه وخضار للعصير الطازج", "note_en": "Fruit and veg for fresh juice",
        "items": [
            ("1806283", None, 3, "برتقال عصير × ٣", "Juice oranges ×3"),
            ("1805047", None, 2, "تفاح أخضر × ٢", "Green apples ×2"),
            ("1862427", None, 1, "جزر ٢٫٥ كيلو", "Carrots 2.5 kg"),
            ("1862437", "كيس 1 كيلو", 1, "شمندر ١ كيلو", "Beetroot 1 kg"),
            ("1806293", None, 1, "رمان", "Pomegranates"),
            ("1805078", None, 1, "زنجبيل", "Ginger"),
            ("1805082", None, 1, "ليمون أصفر ١ كيلو", "Lemons 1 kg"),
        ],
    },
    {
        "id": "9100006", "price": "20.5", "img": "box-family.jpg",
        "name": "باقة العايلة الأسبوعية", "name_en": "Weekly Family Box",
        "note": "فواكه وخضار وورقيات الأسبوع كله · توصيل مجاني", "note_en": "A full week of fruit, veg and herbs · free delivery",
        "items": [
            ("1806282", None, 2, "موز × ٢", "Bananas ×2"),
            ("1805045", None, 2, "تفاح أحمر × ٢", "Red apples ×2"),
            ("1806283", None, 2, "برتقال عصير × ٢", "Juice oranges ×2"),
            ("1862563", None, 2, "أفندي × ٢", "Mandarins ×2"),
            ("1862570", None, 1, "عنب مشكل", "Mixed grapes"),
            ("1806292", None, 1, "كيوي", "Kiwi"),
            ("1862556", None, 1, "عرموط", "Pears"),
            ("1862567", None, 1, "شمام سكري", "Sweet melon"),
            ("1805043", "3 كيلو", 1, "طماطم كويتية ٣ كيلو", "Kuwaiti tomatoes 3 kg"),
            ("1805044", None, 1, "خيار كرتون ١٫٧ كيلو", "Cucumbers box 1.7 kg"),
            ("1805048", "3 كيلو", 1, "بطاطا ٣ كيلو", "Potatoes 3 kg"),
            ("1805050", "3 كيلو", 1, "بصل أحمر ٣ كيلو", "Red onions 3 kg"),
            ("1805059", None, 1, "جزر", "Carrots"),
            ("1805060", None, 1, "كوسا", "Zucchini"),
            ("1805061", None, 1, "باذنجان", "Aubergine"),
            ("1805062", "1 كيلو", 1, "فلفل حلو أخضر ١ كيلو", "Green bell peppers 1 kg"),
            ("1805070", None, 1, "خس روماني", "Romaine lettuce"),
            ("1805082", None, 1, "ليمون أصفر ١ كيلو", "Lemons 1 kg"),
            ("1816357", None, 1, "بقدونس شدة", "Parsley"),
            ("1813401", None, 1, "نعناع شدة", "Mint"),
            ("1812957", None, 1, "كزبرة شدة", "Coriander"),
            ("1809680", None, 1, "جرجير شدة", "Rocket"),
        ],
    },
    {
        "id": "9100007", "price": "6.9", "img": "box-kids.jpg",
        "name": "باقة الأطفال واللنش بوكس", "name_en": "Kids' Lunchbox Box",
        "note": "حبات صغيرة تنحط بصندوق المدرسة", "note_en": "Small bites for the school lunchbox",
        "items": [
            ("1806282", None, 1, "موز", "Bananas"),
            ("1874945", None, 1, "تفاح ذهبي", "Golden apples"),
            ("1862560", None, 1, "عنب أخضر", "Green grapes"),
            ("1806292", None, 1, "كيوي", "Kiwi"),
            ("1806301", None, 1, "توت أزرق ١٢٥ غرام", "Blueberries 125 g"),
            ("1862403", None, 2, "خيار بيبي ٢ × ٢٥٠ غرام", "Baby cucumbers 2 × 250 g"),
            ("1809682", None, 2, "طماطم شيري × ٢", "Cherry tomatoes ×2"),
            ("1805059", None, 1, "جزر", "Carrots"),
        ],
    },
    {
        "id": "9100008", "price": "6.9", "img": "box-kuwaiti-farms.jpg",
        "name": "باقة المزارع الكويتية", "name_en": "Kuwaiti Farms Box",
        "note": "خضار محلي من مزارع الكويت 🇰🇼", "note_en": "Local vegetables from Kuwaiti farms 🇰🇼",
        "items": [
            ("1805043", "3 كيلو", 1, "طماطم كويتية ٣ كيلو", "Kuwaiti tomatoes 3 kg"),
            ("1805044", None, 1, "خيار كرتون ١٫٧ كيلو", "Cucumbers box 1.7 kg"),
            ("1862403", None, 1, "خيار بيبي ٢٥٠ غرام", "Baby cucumbers 250 g"),
            ("1809682", None, 1, "طماطم شيري", "Cherry tomatoes"),
            ("1805061", None, 1, "باذنجان", "Aubergine"),
            ("1809685", None, 1, "قرع كويتي ١ كيلو", "Kuwaiti squash 1 kg"),
            ("1805065", None, 1, "فلفل حار أخضر", "Green chillies"),
            ("1805062", "1 كيلو", 1, "فلفل حلو أخضر ١ كيلو", "Green bell peppers 1 kg"),
            ("1809688", None, 1, "خس مدور", "Iceberg lettuce"),
            ("1805075", None, 1, "بامية", "Okra"),
        ],
    },
    {
        "id": "9100009", "price": "9.9", "img": "box-ramadan.jpg",
        "name": "باقة رمضان", "name_en": "Ramadan Box",
        "note": "تمر وخضار الفتوش والشوربة للفطور", "note_en": "Dates plus fattoush and soup veg for iftar",
        "items": [
            ("1872259", None, 1, "تمر سكري رطب ١ كيلو", "Sukkari dates 1 kg"),
            ("1805043", "3 كيلو", 1, "طماطم كويتية ٣ كيلو", "Kuwaiti tomatoes 3 kg"),
            ("1805044", None, 1, "خيار كرتون ١٫٧ كيلو", "Cucumbers box 1.7 kg"),
            ("1805070", None, 2, "خس روماني × ٢", "Romaine lettuce ×2"),
            ("1805050", "3 كيلو", 1, "بصل أحمر ٣ كيلو", "Red onions 3 kg"),
            ("1805048", "3 كيلو", 1, "بطاطا ٣ كيلو", "Potatoes 3 kg"),
            ("1805059", None, 1, "جزر", "Carrots"),
            ("1805057", "250 غرام", 1, "ثوم ٢٥٠ غرام", "Garlic 250 g"),
            ("1805082", None, 1, "ليمون أصفر ١ كيلو", "Lemons 1 kg"),
            ("1816357", None, 3, "بقدونس ٣ شدات", "Parsley ×3"),
            ("1813401", None, 2, "نعناع ٢ شدة", "Mint ×2"),
            ("1809901", None, 1, "بصل أخضر شدة", "Spring onions"),
        ],
    },
]


PHOTO_FROM_PRODUCT = {"1805050"}


def unit_price(pid, size):
    p = catalog._BASE[pid]
    if size is None:
        if p["variants"]:
            raise SystemExit(f"{pid} {p['name']} needs a size: {[v['label'] for v in p['variants']]}")
        return p["price"], p["img"]
    v = next((v for v in p["variants"] if v["label"] == size), None)
    if not v:
        raise SystemExit(f"{pid} {p['name']}: no size {size!r} in {[v['label'] for v in p['variants']]}")
    # the 3 kg onion photo is a thin mesh bag: show the onions themselves
    return v["price"], p["img"] if pid in PHOTO_FROM_PRODUCT else (v["img"] or p["img"])


def main():
    out = []
    for b in BOXES:
        total, contents = Decimal("0"), []
        for pid, size, n, ar, en in b["items"]:
            price, img = unit_price(pid, size)
            total += price * n
            contents.append({"id": pid, "ar": ar, "en": en, "img": img.split("/")[-1].split("?")[0]})
        price = Decimal(b["price"])
        assert price < total, f"{b['name']}: box {price} not below items {total}"
        out.append({
            "id": b["id"], "cats": ["pk"], "name": b["name"], "name_en": b["name_en"],
            "price": float(price), "old": float(total), "origin": "", "origin_en": "",
            "note": b["note"], "note_en": b["note_en"], "img": b["img"], "in_stock": True,
            "variants": [], "options": None, "contents": contents,
        })
        print(f"{b['name']:<28} items {total:>7} → box {price:>6}  (−{round((1 - price / total) * 100)}%)  {len(contents)} items")
    with open(os.path.join(ROOT, "data", "house_products.json"), "w", encoding="utf-8") as f:
        json.dump({"_about": "The shop's own boxes, made by tools/house_boxes.py. Kept across Ordable re-imports.",
                   "products": out}, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
