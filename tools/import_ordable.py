"""Pull every product (with sizes/variants and choice options) from the current
Ordable store at fruitsandrootskw.com into data/ordable_snapshot.json.

Run:  .venv/bin/python tools/import_ordable.py
Then: .venv/bin/python tools/build_catalog.py   (turns the snapshot into data/products.json)
"""
import json
import os
import time

import requests

BASE = "https://www.fruitsandrootskw.com"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "ordable_snapshot.json")

# Ordable category ids, in the order the store shows them
CATEGORIES = [
    (122062, "fruit-baskets"), (123758, "packages-offers"), (124404, "fruit-sharing-platters"),
    (126636, "fresh-kuwaiti-vegetables"), (122060, "vegetables"), (122061, "fruits"),
    (122396, "leaves"), (127461, "dates"), (128546, "spices-and-grains"),
]

S = requests.Session()
S.headers.update({"Accept": "application/json", "Content-Type": "application/json;charset=utf-8",
                  "User-Agent": "Mozilla/5.0 (catalog import)"})


def category_products(cat_id, slug):
    out, page = [], 1
    while True:
        body = {"category_id": cat_id, "slug": slug, "country_code": None, "used_components": {}, "page": page,
                "availableCategories": [c for c, _ in CATEGORIES], "branch_id": None, "channel": "web"}
        r = S.post(f"{BASE}/category_product_list_fetch_branch/", json=body, timeout=40)
        r.raise_for_status()
        j = r.json()
        out += j.get("products", [])
        if page >= (j.get("pages") or 1):
            return out
        page += 1
        time.sleep(0.3)


def options(pid):
    r = S.post(f"{BASE}/load_product_details/", json={"branch_id": None, "product_id": pid, "country_code": None}, timeout=40)
    r.raise_for_status()
    j = r.json()
    return (j.get("product") or j).get("options") or []


def main():
    products, order = {}, []
    for cat_id, slug in CATEGORIES:
        items = category_products(cat_id, slug)
        print(f"{slug}: {len(items)}")
        for p in items:
            if p["id"] not in products:
                products[p["id"]] = p
                order.append(p["id"])
            products[p["id"]].setdefault("_listed_in", [])
            if slug not in products[p["id"]]["_listed_in"]:
                products[p["id"]]["_listed_in"].append(slug)
    for pid in order:
        if products[pid].get("has_required_options") or products[pid].get("price") == 0:
            products[pid]["_options"] = options(pid)
            time.sleep(0.2)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": time.strftime("%Y-%m-%d %H:%M"), "order": order, "products": products},
                  f, ensure_ascii=False, indent=1)
    print(f"saved {len(order)} products to {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
