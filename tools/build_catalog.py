"""Build data/products.json (the store's product list) from data/ordable_snapshot.json
and data/english.json, and download any product photos we don't have yet.

Run after tools/import_ordable.py:  .venv/bin/python tools/build_catalog.py
"""
import json
import os
import re
import subprocess

import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SNAP = os.path.join(ROOT, "data", "ordable_snapshot.json")
EN = os.path.join(ROOT, "data", "english.json")
OUT = os.path.join(ROOT, "data", "products.json")
IMG_DIR = os.path.join(ROOT, "static", "img")
CDN = "https://tapcom-live.ams3.cdn.digitaloceanspaces.com/media/cache/"

CAT = {"fruit-baskets": "fb", "packages-offers": "pk", "fruit-sharing-platters": "pl",
       "fresh-kuwaiti-vegetables": "kw", "vegetables": "vg", "fruits": "fr", "leaves": "lv",
       "dates": "dt", "spices-and-grains": "sp"}


def clean(s):
    return re.sub(r"\s+", " ", (s or "").replace("​", "")).strip()


def img_of(url):
    """Local file name for an Ordable photo URL (downloads it if needed)."""
    if not url or "/media/cache/" not in url:
        return ""
    rel = url.split("/media/cache/")[1]
    name = rel.split("/")[-1]
    path = os.path.join(IMG_DIR, name)
    if not os.path.exists(path):
        r = requests.get(CDN + rel, timeout=40)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
        subprocess.run(["sips", "-Z", "800", "-s", "formatOptions", "80", path], capture_output=True)
        print("  downloaded", name)
    return name


def main():
    snap = json.load(open(SNAP, encoding="utf-8"))
    en = json.load(open(EN, encoding="utf-8"))
    missing = []

    def tr(table, ar, fallback=""):
        key = ar if ar in en[table] else clean(ar)
        if key in en[table]:
            return en[table][key]
        # keys in english.json may use the raw (uncleaned) text
        for k, v in en[table].items():
            if clean(k) == clean(ar):
                return v
        missing.append(f"{table}: {ar}")
        return fallback or clean(ar)

    products = []
    for pid in snap["order"]:
        p = snap["products"][str(pid)]
        name = clean(p["ar_name"])
        short_ar, short_en = clean(p.get("ar_short_description")), clean(p.get("short_description"))
        origin_ar = short_ar if short_ar in en["origins"] else ""
        note_ar, note_en = ("", "") if origin_ar or not short_ar else (short_ar, short_en)
        item = {
            "id": str(pid),
            "cats": [CAT[s] for s in p["_listed_in"]],
            "name": name,
            "name_en": en["products"].get(str(pid)) or missing.append(f"product {pid} {name}") or clean(p["name"]),
            "price": float(p["price"] or 0),
            "old": float(p["striked_price"] or 0) if (p["striked_price"] or 0) > (p["price"] or 0) else 0.0,
            "origin": origin_ar,
            "origin_en": en["origins"].get(origin_ar, "") if origin_ar else "",
            "note": note_ar, "note_en": note_en,
            "img": img_of(p.get("photo_medium")),
            "in_stock": bool(p.get("available")) and not p.get("not_available"),
            "variants": [], "options": None,
        }
        values = (p.get("variant_summary") or {}).get("values") or []
        variants = [{
            "id": str(v["child_ids"][0]),
            "name": clean(v["value_ar"]),
            "name_en": tr("variants", v["value_ar"], v["value"]),
            "label": en.get("variant_labels_ar", {}).get(clean(v["value_ar"]), clean(v["value_ar"])),
            "label_en": tr("variants", v["value_ar"], v["value"]),
            "price": float(v["price"] or 0),
            "in_stock": bool(v["available"]),
            "img": img_of((v.get("product") or {}).get("photo_medium")) or item["img"],
        } for v in values]
        if len(variants) == 1:
            # one size only: sell it as a plain product under the size's name
            v = variants[0]
            item.update(name=v["name"], name_en=v["name_en"], price=v["price"], img=v["img"] or item["img"],
                        in_stock=item["in_stock"] and v["in_stock"])
        elif variants:
            item["variants"] = variants
            item["price"] = min(v["price"] for v in variants)
            item["in_stock"] = item["in_stock"] and any(v["in_stock"] for v in variants)
        opts = p.get("_options") or []
        if opts:
            o = opts[0]
            item["options"] = {
                "title": clean(o["ar_name"]), "title_en": tr("options", o["ar_name"], o["name"]),
                "min": int(o["minimum"] or 0), "max": int(o["maximum"] or 0),
                "choices": [{"id": str(i), "name": clean(c["ar_value"]), "name_en": tr("choices", c["ar_value"], c["value"]),
                             "price": float(c["price"] or 0)} for i, c in enumerate(o["choices"])],
            }
        products.append(item)

    json.dump({"source": "fruitsandrootskw.com (Ordable)", "fetched_at": snap["fetched_at"], "products": products},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"wrote {len(products)} products to {OUT}")
    if missing:
        print("\nMISSING ENGLISH (add to data/english.json):\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    main()
