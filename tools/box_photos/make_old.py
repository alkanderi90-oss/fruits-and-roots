import sys, subprocess, html, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bagmap import tiles as bag_tiles
SP, ROOT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT); os.chdir(ROOT)
import catalog
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = open(f"{SP}/boxes/_style.css").read()
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
def count(n): return f"{str(n).translate(AR)} {'أصناف' if 3 <= n <= 10 else 'صنف'}"
SUB = {"1869081": "فواكه الطاقة للرياضيين", "1842413": "فواكه وخضار لشخص واحد", "1830411": "تشكيلة فواكه طازجة",
       "1865089": "فواكه وخضار وورقيات", "1835462": "خضار وورقيات طازجة"}
TITLE = {"1865089": "الفواكه والخضار والورقيات"}
for pid, sub in SUB.items():
    p = catalog._BASE[pid]
    if pid == "1865089":  # show fruit and vegetables side by side
        f, v = bag_tiles(p["contents"][:10]), bag_tiles(p["contents"][10:])
        items = [x for pair in zip(f, v) for x in pair] + f[len(v):] + v[len(f):]
    else:
        items = bag_tiles(p["contents"])
    if pid == "1869081":  # the athletes' photo has its own pineapple and bananas
        items = [{"fr_pineapple.png": "ath_pineapple.png", "one_banana.png": "ath_banana.png"}.get(x, x) for x in items]
    n = len(p["contents"])
    cols, cap = 3, 6  # a few items, then «+N»
    show = items[:cap] if n <= cap else items[:cap - 1]
    tiles = "".join(f'<div class="t"><img src="{c}"></div>' for c in show)
    if n > cap:
        left = n - len(show)
        tiles += f'<div class="t more"><b>+{str(left).translate(AR)}</b><span>{"أصناف" if 3 <= left <= 10 else "صنف"}</span></div>'
    rest = TITLE.get(pid) or p["name"].split(" ", 1)[1].strip()
    big = ' style="font-size:64px"' if len(rest) > 16 else ''
    doc = f'''<!doctype html><html dir="rtl" lang="ar"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Readex+Pro:wght@400;600;700&display=block" rel="stylesheet"><style>{CSS}</style></head><body class="c{cols}">
<div class="glow"></div><div class="glow2"></div><div class="grid">{tiles}</div>
<div class="foot"><h1{big}>مجموعة <em>{html.escape(rest)}</em></h1><p class="sub">{sub} <span class="cnt">{count(n)}</span></p></div></body></html>'''
    open(f"{SP}/boxes/old-{pid}.html", "w").write(doc)
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,1200", "--virtual-time-budget=6000",
                    f"--screenshot={SP}/boxes/old-{pid}.png", f"file://{SP}/boxes/old-{pid}.html"], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    print(pid, n)
