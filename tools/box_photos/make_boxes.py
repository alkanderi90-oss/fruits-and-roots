import json, sys, subprocess, html, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bagmap import tiles as bag_tiles, grid_html
SP, ROOT = sys.argv[1], sys.argv[2]
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
data = json.load(open(f"{ROOT}/data/house_products.json"))["products"]
CSS = open(f"{SP}/boxes/_style.css").read()
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
for p in data:
    n = len(p["contents"])
    items = bag_tiles(p["contents"])
    layout, grid = grid_html(p['id'] if 'id' in p else pid, items, n)
    first, rest = p["name"].split(" ", 1)
    sub = p["note"].split(" · ")[0].replace(" 🇰🇼","")
    cnt = f"{str(n).translate(AR)} {'أصناف' if 3 <= n <= 10 else 'صنف'}"
    doc = f'''<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Readex+Pro:wght@400;600;700&display=block" rel="stylesheet"><style>{CSS}
</style></head><body class="{layout}">
<div class="glow"></div><div class="glow2"></div>
{grid}
<div class="foot"><h1>{first} <em>{html.escape(rest)}</em></h1><p class="sub">{html.escape(sub)} <span class="cnt">{cnt}</span></p></div>
</body></html>'''
    name = p["img"].rsplit(".", 1)[0]
    open(f"{SP}/boxes/{name}.html", "w").write(doc)
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,1200",
                    "--virtual-time-budget=6000", f"--screenshot={SP}/boxes/{name}.png", f"file://{SP}/boxes/{name}.html"],
                   stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    print(name)
