"""Give every product photo the same framing: trim the empty white space around
the product, then centre it at the same size on a square white background.

Run:  .venv/bin/python tools/normalize_images.py          (all product + size photos)
build_catalog.py also calls normalize() for newly downloaded photos.
Originals stay in git history if a photo ever needs to be restored.
"""
import json
import os
import sys

from PIL import Image, ImageChops, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMG_DIR = os.path.join(ROOT, "static", "img")
SIZE = 800        # output is SIZE × SIZE
FILL = 0.84       # the product's longest side takes 84% of the square
WHITE_TOL = 22    # how far from pure white still counts as background
DONE_MARK = "normalized"


def content_box(im):
    """Bounding box of everything that isn't near-white background."""
    rgb = im.convert("RGB")
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, (255, 255, 255))).convert("L")
    mask = diff.point(lambda v: 255 if v > WHITE_TOL else 0).filter(ImageFilter.MinFilter(3))  # drop specks
    return mask.getbbox()


def normalize(path):
    im = Image.open(path)
    if im.info.get("comment") == DONE_MARK.encode() or im.info.get("comment") == DONE_MARK:
        return False
    im = im.convert("RGB")
    box = content_box(im)
    if box:
        im = im.crop(box)
    w, h = im.size
    # very long or tall products get a little more room so they don't look small
    fill = FILL + (0.08 if max(w, h) / max(1, min(w, h)) > 1.6 else 0)
    scale = (SIZE * fill) / max(w, h)
    im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    canvas = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    canvas.paste(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2))
    canvas.save(path, "JPEG", quality=84, optimize=True, comment=DONE_MARK)
    return True


def product_images():
    data = json.load(open(os.path.join(ROOT, "data", "products.json"), encoding="utf-8"))["products"]
    names = set()
    for p in data:
        names.add(p["img"])
        names.update(v["img"] for v in p["variants"] if v["img"])
    return sorted(n for n in names if n)


if __name__ == "__main__":
    files = sys.argv[1:] or product_images()
    changed = sum(normalize(os.path.join(IMG_DIR, f)) for f in files)
    print(f"normalized {changed} of {len(files)} photos")
