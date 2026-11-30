"""Builds a static, shareable preview of the storefront in preview/.

The preview shows the real design, products, search, cart and bundle picker,
but placing an order is disabled (there is no server behind it).
Run:  .venv/bin/python tools/export_preview.py
"""
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("PAYMENT_MODE", "mock")

import app  # noqa: E402

html = app.app.test_client().get("/").get_data(as_text=True)

# static paths -> relative, so they resolve next to the published page
html = html.replace('"/static/', '"static/').replace("'/static/", "'static/")
html = re.sub(r'https?://localhost[^"\']*/static/', "static/", html)
# CDN constant used by store.js for product images
html = html.replace('const CDN = "/static/img/"', 'const CDN = "static/img/"')

# the host page supplies <!doctype>, <html>, <head>, <body>: keep only their contents
head = re.search(r"<head>(.*?)</head>", html, re.S).group(1)
body = re.search(r"<body>(.*)</body>", html, re.S).group(1)
head = re.sub(r'<meta charset="utf-8">\s*', "", head)
head = re.sub(r'<meta name="viewport"[^>]*>\s*', "", head)
head = re.sub(r"<title>.*?</title>", "<title>متجر فروتس اند روتس</title>", head)
head = re.sub(r'<(meta property="og:[^"]+"|link rel="icon")[^>]*>\s*', "", head)

banner = """<script>document.documentElement.setAttribute('dir','rtl');document.documentElement.setAttribute('lang','ar');</script>
<style>html,body{direction:rtl}</style>
<div class="demo-strip" role="note">نسخة عرض للتصميم — تقدر تتصفح وتضيف للسلة، بس الطلب والدفع مو مفعّلين في هالنسخة</div>
<style>
.demo-strip{background:#fff6c9;color:#5c4a00;text-align:center;font-size:13px;padding:7px 16px;border-bottom:1px solid #ecd98a}
</style>"""

demo_js = """<script>
// Preview only: stop the checkout from calling a server that isn't here.
document.addEventListener('submit', function (e) {
  if (e.target && e.target.id === 'vForm') {
    e.preventDefault(); e.stopImmediatePropagation();
    var el = document.getElementById('formErr');
    el.textContent = 'هذي نسخة عرض للتصميم — الدفع يشتغل في الموقع الحقيقي بعد الإطلاق.';
    el.classList.add('on');
  }
}, true);
</script>"""

body = body.replace('<script src="static/store.js"></script>', demo_js + '\n<script src="static/store.js"></script>')
out = head.strip() + "\n" + banner + "\n" + body.strip() + "\n"

os.makedirs(os.path.join(ROOT, "preview"), exist_ok=True)
with open(os.path.join(ROOT, "preview", "index.html"), "w", encoding="utf-8") as f:
    f.write(out)

used = sorted(set(re.findall(r"static/[\w./-]+\.(?:jpg|svg|css|js)", out)))
print("written preview/index.html;", len(used), "static files referenced")
