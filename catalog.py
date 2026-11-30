"""Product catalog and store settings.

Prices here are the source of truth: the server recalculates every order
from this file, so a customer cannot change prices from the browser.
"""
from decimal import Decimal

CDN = "/static/img/"  # product photos are stored in the project

# ---- Delivery rules (KWD) ----
DELIVERY_FEE = Decimal("1.500")
FREE_DELIVERY_OVER = Decimal("20.000")
MIN_ORDER = Decimal("4.500")
# TODO: replace with the store's real delivery windows
DELIVERY_SLOTS = ["٩ صباحاً – ١٢ ظهراً", "١٢ ظهراً – ٤ عصراً", "٤ عصراً – ٩ مساءً"]

STORE_PHONE = "+96567747079"
STORE_WHATSAPP = "96567747079"

CATEGORIES = [
    {"id": "fb", "name": "سلات فواكه", "icon": "fruit-baskets"},
    {"id": "pk", "name": "باقات التوفير", "icon": "packages"},
    {"id": "pl", "name": "أطباق الضيافة", "icon": "platters"},
    {"id": "kw", "name": "خضروات كويتية", "icon": "kuwaiti-vegetables"},
    {"id": "vg", "name": "خضار", "icon": "vegetables"},
    {"id": "fr", "name": "فواكه", "icon": "fruits"},
    {"id": "lv", "name": "ورقيات", "icon": "leafy-greens"},
    {"id": "dt", "name": "التمور", "icon": "dates"},
]

# id, category, name, price, old price (0 = none), origin, image, in stock
_RAW = [
    ("fb1", "fb", "صحن الأفراح", "110.000", "150.000", "", "9fc77f9d56bd313ea84f3c637a5e6a7f.jpg", True),
    ("fb2", "fb", "سلة الديرة (3.5 كيلو)", "4.900", "0", "", "c6dbca036f64d357dbe32232a146bd38.jpg", True),
    ("fb3", "fb", "سلة سفينة الخير", "12.900", "0", "", "6139c66f6ed7c0e05904343445a7741f.jpg", True),
    ("fb4", "fb", "سلة الملك (5.5 كيلو)", "7.990", "0", "", "6612b95a1c4908c07a338fecf9bdc644.jpg", True),
    ("fb5", "fb", "صحن المباركية (19–20 كيلو)", "28.000", "35.000", "", "09a767aaacf27a400bf32b60006ae506.jpg", True),
    ("fb6", "fb", "سلة الضيافة الملكية", "15.990", "0", "متعدد الدول", "4da82c0cebe3b2fa0fb9182ba996b74b.jpg", True),
    ("pk1", "pk", "مجموعة مخصصة من اختيارك", "14.990", "0", "متعدد الدول", "d225bf3a9fb1df125054073c59cac3e1.jpg", True),
    ("pk2", "pk", "مجموعة الرياضيين", "8.900", "0", "متعدد الدول", "a2008ff2cf392f04beccef3dc9d1d45b.jpg", True),
    ("pk3", "pk", "مجموعة الشخص الواحد", "6.900", "0", "متعدد الدول", "1f308bbfe1fde1d139be85e211d7592c.jpg", True),
    ("pk4", "pk", "مجموعة الفواكه", "11.900", "0", "متعدد الدول", "66bfc3afe600d8514ad56d42aa5e3261.jpg", True),
    ("pk5", "pk", "مجموعة الفواكه والخضار والورقيات", "17.900", "0", "متعدد الدول", "569aa6e5949e1f7426233e4e6b4a11ef.jpg", True),
    ("pk6", "pk", "مجموعة الخضار", "11.900", "0", "متعدد الدول", "75201c003c940d98775dd5133419ea2c.jpg", True),
    ("pl1", "pl", "طبق رمان وبوميلو – 150 غرام", "1.100", "0", "", "edf85b7cb3fb4ef72ed019d1c7a4bc13.jpg", True),
    ("pl2", "pl", "طبق مانجو مقطّعة", "2.500", "0", "", "9712102771af04357a31365376abe02b.jpg", True),
    ("pl3", "pl", "طبق أناناس مقطّع", "3.500", "0", "", "52a59dc48807cbd2949ebcaa6d9f1ba1.jpg", True),
    ("pl4", "pl", "طبق تفاح أحمر مقطّع – 450 غرام", "1.990", "0", "", "4299e952e6fb818f0fc91254c232a7b3.jpg", True),
    ("pl5", "pl", "لانش بوكس فواكه للتوزيعات", "0.950", "0", "", "0fc95d72c1ce887ce59e483c9a7e3051.jpg", True),
    ("pl6", "pl", "طبق عنب أخضر – 450 غرام", "2.250", "0", "", "5df808f50006674e0cc41bc480be011f.jpg", True),
    ("pl7", "pl", "ميني ضيافة فاكهة صغيرة", "7.900", "0", "", "90c1cc33b63cbcf33c07a603e2502dfb.jpg", True),
    ("pl8", "pl", "طبق شمام – 450 غرام", "1.500", "0", "", "34d910493ec5b7d99315ae7850c4b8b1.jpg", True),
    ("pl9", "pl", "طبق رمان", "2.500", "0", "", "4e40392524f2ccb6f4b3e42932e75e17.jpg", True),
    ("pl10", "pl", "طبق فواكه مشكّلة فاخر مع القشطة", "9.900", "0", "", "ebd7a7744ff4b18e4be2cd4453b2c669.jpg", True),
    ("pl11", "pl", "يرو ماكس فروتس بلاتر", "20.900", "0", "", "3a4b8fec7bbdc5b2517f4efd715a9e4b.jpg", True),
    ("pl12", "pl", "طبق عنب أحمر – 450 غرام", "2.250", "0", "", "784b4de28a57e9a2090ec17f13f202ed.jpg", True),
    ("pl13", "pl", "رقي مقطّع – 500 غرام", "1.600", "0", "", "2a6e62bd20181a463a5fcde302e2fe32.jpg", True),
    ("pl14", "pl", "طبق فراولة مع صوص نوتيلا", "16.900", "0", "", "420b001715cbb57a2248c3fd588fb518.jpg", True),
    ("kw1", "kw", "طماطم شيري", "0.490", "0", "الكويت", "4b65822b09233b1e6309c7a03a4a1c25.jpg", True),
    ("kw2", "kw", "خيار كرتون 1.7 كيلو", "0.750", "0", "الكويت", "5d72397fbfe1ec812831bc80f7b5a30f.jpg", True),
    ("kw3", "kw", "خيار بيبي 250 جرام", "0.450", "0", "الكويت", "39f4e7b57ee04f260f91c86e4587026a.jpg", True),
    ("kw4", "kw", "باذنجان", "0.850", "0", "الكويت", "c946a4c1de259b2195100cb3090a4323.jpg", True),
    ("kw5", "kw", "قرع كويتي طازج (1 كيلو تقريباً)", "0.450", "0", "الكويت", "9762df392c00061dbaa9602bc3aba42a.jpg", True),
    ("kw6", "kw", "فلفل حار أخضر كويتي", "0.750", "0", "الكويت", "6be1811e155005427a17bdd61dfdd233.jpg", True),
    ("kw7", "kw", "فلفل حلو أخضر كويتي – 1 كيلو", "0.550", "0", "الكويت", "b8a52cebfee566225f1294892dc9273d.jpg", True),
    ("kw8", "kw", "بامية", "0.990", "0", "الكويت", "15b18062f1057446815ec47bdabfa710.jpg", True),
    ("kw9", "kw", "خس مدور كويتي", "0.900", "0", "الكويت", "ec27b858ebf6f92c0a24a41f18d94505.jpg", True),
    ("vg1", "vg", "ليمون أصفر – 1 كيلو", "0.650", "0", "تركيا", "10e99b92ea2c1dc44d893d715d5a040a.jpg", True),
    ("vg2", "vg", "بروكلي", "1.650", "0", "إسبانيا", "4b3e60cb35f0fef58b7b1a65b557c582.jpg", True),
    ("vg3", "vg", "فطر بني", "0.990", "0", "سلطنة عمان", "17c84c8492ccfe5a834e0a00c48caa19.jpg", True),
    ("vg4", "vg", "جزر", "0.650", "0", "الصين", "5d8e648ff45ad101cb93d26d111252c1.jpg", True),
    ("vg5", "vg", "جزر 2.5 كيلو", "0.990", "0", "السعودية", "83ea937592df71d26f255796e40a5205.jpg", True),
    ("vg6", "vg", "زهرة", "0.550", "0", "الأردن", "7ed8ecc49272022d07b777e06f927e1d.jpg", False),
    ("vg7", "vg", "ليمون أخضر طازج – 1 كيلو", "1.200", "0", "فيتنام", "ed4c7d977b1190fc4d4ffc8deff0af2c.jpg", True),
    ("vg8", "vg", "ملفوف أبيض", "0.650", "0", "الأردن", "38a91a540ad8df6b09677896c5550c85.jpg", True),
    ("fr1", "fr", "تفاح أحمر", "1.200", "0", "لبنان", "28f8d24f0d563f14d4612a931a799634.jpg", True),
    ("fr2", "fr", "أفوكادو", "2.100", "0", "كينيا", "0aa4c8f19b0e2415c6cb21cf9f9fb2bc.jpg", True),
    ("fr3", "fr", "أفوكادو", "2.990", "0", "لبنان", "367d6a280aedc9786bab644420d22e07.jpg", True),
    ("fr4", "fr", "موز", "0.750", "0", "الإكوادور", "5d54e6978e33290ec32c652a4a05c029.jpg", True),
    ("fr5", "fr", "موز", "1.150", "0", "الفلبين", "22857c93ede6aeceb70fabc4c4f32bfe.jpg", True),
    ("fr6", "fr", "توت أسود 125 جرام", "1.650", "0", "هولندا", "f766dfdaee8d58d33bee0e2b7d7d10ae.jpg", True),
    ("fr7", "fr", "توت أزرق 125 جرام", "1.400", "0", "جنوب أفريقيا", "86d2719afacd1f0c01b733947d08ff67.jpg", True),
    ("fr8", "fr", "جوز الهند", "0.390", "0", "الهند", "f8ae8fbb3576f29ee4275102e626f176.jpg", True),
    ("fr9", "fr", "قشطة", "1.750", "0", "لبنان", "092d768aa081630d2056766593eaf74a.jpg", True),
    ("fr10", "fr", "مانجو يمني (1 كيلو تقريباً)", "2.750", "0", "اليمن", "56977b4d5e5537f865e142d9af1c3c49.jpg", True),
    ("fr11", "fr", "تفاح سكري", "1.100", "0", "إيطاليا", "46543645fac4fd6dfd5049744f341956.jpg", True),
    ("fr12", "fr", "تفاح ذهبي", "0.990", "0", "لبنان", "8b128fbd27f79a9bc16efec33b88778f.jpg", True),
    ("fr13", "fr", "عنب مشكّل", "1.950", "0", "لبنان", "9caf3238518c64c1a1d6af5df2958ac0.jpg", True),
    ("fr14", "fr", "تفاح أخضر", "1.100", "0", "تركيا", "9370eb632eb4d5f612c6a5bd46d984ed.jpg", True),
    ("lv1", "lv", "ريحان هولندي – شدة 100 غرام", "0.250", "0", "هولندا", "833618e1baf575cf3f40928958e8da47.jpg", True),
    ("lv2", "lv", "بربير – شدة 100 غرام", "0.150", "0", "الكويت", "d3707ab137670cfc33da21478b1c8a67.jpg", True),
    ("lv3", "lv", "كزبرة – شدة 100 غرام", "0.150", "0", "الكويت", "80cd725afaa8a59cce0a27b578d76974.jpg", True),
    ("lv4", "lv", "كاري بته (ورق غار)", "0.450", "0", "الهند", "d370946caeb0cf3f856f71b5da68023d.jpg", False),
    ("lv5", "lv", "بصل أخضر – 150 غرام", "0.280", "0", "الكويت", "5f5ab185df1b9222e2eb40315ed64e8b.jpg", True),
    ("lv6", "lv", "نعناع – شدة 100 غرام", "0.150", "0", "الكويت", "7bc6626ac1413840deac79956111f4af.jpg", True),
    ("lv7", "lv", "بقدونس – شدة 100 غرام", "0.180", "0", "الكويت", "7b79dbf314d69374e63ae58ce4ba4916.jpg", True),
    ("lv8", "lv", "جرجير – شدة 100 غرام", "0.250", "0", "الكويت", "39caea1dc5f5556106745536389ea168.jpg", True),
    ("lv9", "lv", "إكليل الجبل 100 غرام", "0.750", "0", "الكويت", "57ddef2e32d0afb93276a0c293d284b1.jpg", True),
    ("lv10", "lv", "زعتر 100 غرام", "0.150", "0", "الكويت", "5bfc7d50c8f016b1c3f021a8c240c600.jpg", True),
    ("dt1", "dt", "تمر سكري رطب ملكي – 1 كيلو", "2.350", "0", "السعودية", "613dca3154308dde1ee6cbd18eaea868.jpg", True),
]

# Bundles the customer builds: pick exactly N different items from these categories
BUILDERS = {
    "pk1": {"pick": 20, "from": ["vg", "kw", "fr", "lv"]},
}

PRODUCTS = {
    r[0]: {
        "id": r[0], "cat": r[1], "name": r[2],
        "price": Decimal(r[3]), "old": Decimal(r[4]),
        "origin": r[5], "img": CDN + r[6], "in_stock": r[7],
        "builder": BUILDERS.get(r[0]),
    }
    for r in _RAW
}

AREAS = {
    "العاصمة": ["الكويت العاصمة", "الشرق", "القبلة", "الدسمة", "بنيد القار", "الدعية", "المنصورية", "عبدالله السالم", "النزهة", "الفيحاء", "الشامية", "الروضة", "العديلية", "الخالدية", "كيفان", "القادسية", "قرطبة", "السرة", "اليرموك", "الشويخ", "غرناطة", "الصليبيخات", "الدوحة", "النهضة", "جابر الأحمد", "القيروان", "شمال غرب الصليبيخات"],
    "حولي": ["حولي", "الشعب", "السالمية", "الرميثية", "الجابرية", "مشرف", "بيان", "البدع", "سلوى", "النقرة", "ميدان حولي", "مبارك العبدالله", "الزهراء", "الصديق", "حطين", "السلام", "الشهداء"],
    "الفروانية": ["الفروانية", "خيطان", "الأندلس", "إشبيلية", "الرابية", "العارضية", "الرحاب", "العمرية", "الفردوس", "الضجيج", "جليب الشيوخ", "عبدالله المبارك", "صباح الناصر", "الرقعي", "غرب عبدالله المبارك"],
    "مبارك الكبير": ["مبارك الكبير", "القرين", "القصور", "العدان", "صباح السالم", "المسيلة", "أبو فطيرة", "الفنيطيس", "المسايل", "أبو الحصانية", "الفنطاس"],
    "الأحمدي": ["الأحمدي", "الفحيحيل", "المنقف", "أبو حليفة", "الرقة", "هدية", "الصباحية", "الظهر", "العقيلة", "المهبولة", "جابر العلي", "فهد الأحمد", "الوفرة", "صباح الأحمد", "الخيران"],
    "الجهراء": ["الجهراء", "سعد العبدالله", "القصر", "العيون", "النعيم", "الواحة", "تيماء", "النسيم", "الصليبية", "أمغرة", "جابر الأحمد", "المطلاع"],
}
ALL_AREAS = {a for areas in AREAS.values() for a in areas}


def public_products():
    """Products as JSON-safe dicts for the storefront."""
    return [
        {**p, "price": float(p["price"]), "old": float(p["old"])}
        for p in PRODUCTS.values()
    ]


def delivery_fee(subtotal: Decimal) -> Decimal:
    return Decimal("0") if subtotal >= FREE_DELIVERY_OVER else DELIVERY_FEE


# ------------------------------------------------------------------ English
NAME_EN = {
    "fb1": "Celebration Fruit Platter", "fb2": "Al Deera Basket (3.5 kg)", "fb3": "Safinat Al Khair Basket",
    "fb4": "The King's Basket (5.5 kg)", "fb5": "Al Mubarakiya Platter (19–20 kg)", "fb6": "Royal Hospitality Basket",
    "pk1": "Build Your Own Box", "pk2": "Athlete's Box", "pk3": "Single Person Box", "pk4": "Fruit Box",
    "pk5": "Fruit, Vegetable & Greens Box", "pk6": "Vegetable Box",
    "pl1": "Pomegranate & Pomelo Cup – 150 g", "pl2": "Sliced Mango Cup", "pl3": "Cut Pineapple Cup",
    "pl4": "Sliced Red Apple – 450 g", "pl5": "Fruit Lunch Box for Giveaways", "pl6": "Green Grapes Cup – 450 g",
    "pl7": "Mini Fruit Hospitality Set", "pl8": "Cantaloupe Cup – 450 g", "pl9": "Pomegranate Cup",
    "pl10": "Deluxe Mixed Fruit Platter with Cream", "pl11": "Pro Max Fruit Platter", "pl12": "Red Grapes Cup – 450 g",
    "pl13": "Cut Watermelon – 500 g", "pl14": "Strawberries with Nutella Sauce",
    "kw1": "Cherry Tomatoes", "kw2": "Cucumber Box 1.7 kg", "kw3": "Baby Cucumbers 250 g", "kw4": "Eggplant",
    "kw5": "Fresh Kuwaiti Squash (approx. 1 kg)", "kw6": "Kuwaiti Green Chili", "kw7": "Kuwaiti Green Bell Pepper – 1 kg",
    "kw8": "Okra", "kw9": "Kuwaiti Iceberg Lettuce",
    "vg1": "Yellow Lemon – 1 kg", "vg2": "Broccoli", "vg3": "Brown Mushrooms", "vg4": "Carrots", "vg5": "Carrots 2.5 kg",
    "vg6": "Cauliflower", "vg7": "Fresh Green Lime – 1 kg", "vg8": "White Cabbage",
    "fr1": "Red Apples", "fr2": "Avocado", "fr3": "Avocado", "fr4": "Bananas", "fr5": "Bananas",
    "fr6": "Blackberries 125 g", "fr7": "Blueberries 125 g", "fr8": "Coconut", "fr9": "Custard Apple (Ishta)",
    "fr10": "Yemeni Mango (approx. 1 kg)", "fr11": "Sweet Apples", "fr12": "Golden Apples", "fr13": "Mixed Grapes",
    "fr14": "Green Apples",
    "lv1": "Dutch Basil – 100 g bunch", "lv2": "Purslane – 100 g bunch", "lv3": "Coriander – 100 g bunch",
    "lv4": "Curry Leaves", "lv5": "Spring Onions – 150 g", "lv6": "Mint – 100 g bunch", "lv7": "Parsley – 100 g bunch",
    "lv8": "Rocket (Arugula) – 100 g bunch", "lv9": "Rosemary 100 g", "lv10": "Thyme 100 g",
    "dt1": "Royal Sukkari Rutab Dates – 1 kg",
}
ORIGIN_EN = {
    "الكويت": "Kuwait", "متعدد الدول": "Various countries", "تركيا": "Turkey", "إسبانيا": "Spain", "سلطنة عمان": "Oman",
    "الصين": "China", "السعودية": "Saudi Arabia", "الأردن": "Jordan", "فيتنام": "Vietnam", "لبنان": "Lebanon",
    "كينيا": "Kenya", "الإكوادور": "Ecuador", "الفلبين": "Philippines", "هولندا": "Netherlands",
    "جنوب أفريقيا": "South Africa", "الهند": "India", "اليمن": "Yemen", "إيطاليا": "Italy",
}
CAT_EN = {"fb": "Fruit Baskets", "pk": "Value Boxes", "pl": "Fruit Platters", "kw": "Kuwaiti Vegetables",
          "vg": "Vegetables", "fr": "Fruits", "lv": "Leafy Greens & Herbs", "dt": "Dates"}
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

for _p in PRODUCTS.values():
    _p["name_en"] = NAME_EN.get(_p["id"], _p["name"])
    _p["origin_en"] = ORIGIN_EN.get(_p["origin"], _p["origin"])
for _c in CATEGORIES:
    _c["name_en"] = CAT_EN[_c["id"]]

_missing = [a for a in ALL_AREAS if a not in AREA_EN] + [p for p in PRODUCTS if p not in NAME_EN]
assert not _missing, f"missing English names: {_missing}"
assert len(SLOTS_EN) == len(DELIVERY_SLOTS)


def localized_products(lang):
    """Products for the storefront in one language (name/origin swapped for English)."""
    out = []
    for p in public_products():
        p = {**p, "name_ar": p["name"]}
        if lang == "en":
            p = {**p, "name": p["name_en"], "origin": p["origin_en"]}
        out.append(p)
    return out
