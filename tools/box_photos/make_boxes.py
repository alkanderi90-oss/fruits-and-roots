import json, sys, subprocess, html
SP, ROOT = sys.argv[1], sys.argv[2]
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
data = json.load(open(f"{ROOT}/data/house_products.json"))["products"]
CSS = open(f"{SP}/boxes/_style.css").read()
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
for p in data:
    items = p["contents"]
    cols = 3 if len(items) <= 9 else 4
    cap = cols * 3
    show = items if len(items) <= cap else items[:cap - 1]
    tiles = "".join(f'<div class="t"><img src="{c["img"]}"></div>' for c in show)
    if len(items) > cap:
        tiles += f'<div class="t more"><b>+{str(len(items) - len(show)).translate(AR)}</b><span>أصناف</span></div>'
    first, rest = p["name"].split(" ", 1)
    n = len(items)
    sub = p["note"].split(" · ")[0].replace(" 🇰🇼","")
    cnt = f"{str(n).translate(AR)} {'أصناف' if 3 <= n <= 10 else 'صنف'}"
    doc = f'''<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Readex+Pro:wght@400;600;700&display=block" rel="stylesheet"><style>{CSS}
</style></head><body class="c{cols}">
<div class="glow"></div><div class="glow2"></div>
<div class="grid">{tiles}</div>
<div class="foot"><h1>{first} <em>{html.escape(rest)}</em></h1><p class="sub">{html.escape(sub)} <span class="cnt">{cnt}</span></p></div>
</body></html>'''
    name = p["img"].rsplit(".", 1)[0]
    open(f"{SP}/boxes/{name}.html", "w").write(doc)
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,1200",
                    "--virtual-time-budget=6000", f"--screenshot={SP}/boxes/{name}.png", f"file://{SP}/boxes/{name}.html"],
                   stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    print(name)
