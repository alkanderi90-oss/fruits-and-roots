"""Generates the 3D-style category images in static/cats/.

Every image uses the same light (top-left), the same soft contact shadow and
the same glossy shading, so the set looks like one product-render series.
Run:  python3 tools/category_art.py
"""
import math
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "static", "cats")


class Art:
    def __init__(self):
        self.defs, self.body, self.n = [], [], 0

    def _id(self, p):
        self.n += 1
        return f"{p}{self.n}"

    def rg(self, stops, cx=.35, cy=.3, r=.8, fx=None, fy=None):
        i = self._id("r")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        self.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}" fx="{fx if fx is not None else cx}" fy="{fy if fy is not None else cy}">{st}</radialGradient>')
        return f"url(#{i})"

    def lg(self, stops, x1=0, y1=0, x2=0, y2=1):
        i = self._id("l")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        self.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
        return f"url(#{i})"

    def add(self, s):
        self.body.append(s)

    def svg(self):
        filt = ('<filter id="b1" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1"/></filter>'
                '<filter id="b2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2"/></filter>'
                '<filter id="b5" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>'
                '<pattern id="peel" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".5" fill="#7a3a00" opacity=".12"/><circle cx="3" cy="3" r=".45" fill="#fff" opacity=".12"/></pattern>')
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><defs>' + filt + "".join(self.defs)
                + "</defs>" + "".join(self.body) + "</svg>")

    # ---------- shared lighting ----------
    def ground(self, cx=100, cy=172, rx=70, ry=10):
        self.add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#000" opacity=".18" filter="url(#b5)"/>')
        self.add(f'<ellipse cx="{cx}" cy="{cy-1}" rx="{rx*.7}" ry="{ry*.45}" fill="#000" opacity=".18" filter="url(#b2)"/>')

    def hi(self, x, y, rx, ry, rot=-30, op=.75):
        self.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({rot} {x} {y})" fill="#fff" opacity="{op}" filter="url(#b1)"/>')

    def contact(self, x, y, rx):
        self.add(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{rx*.22}" fill="#000" opacity=".22" filter="url(#b2)"/>')

    # ---------- produce ----------
    def sphere(self, x, y, r, cols, squash=1.0, gloss=.75):
        self.add(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*squash}" fill="{self.rg([(0, cols[0]), (.5, cols[1]), (1, cols[2])])}"/>')
        # bounce light at the bottom edge
        self.add(f'<ellipse cx="{x+r*.15}" cy="{y+r*squash*.72}" rx="{r*.55}" ry="{r*.14}" fill="#fff" opacity=".12" filter="url(#b2)"/>')
        self.hi(x - r * .38, y - r * squash * .42, r * .26, r * .15, -35, gloss)

    def tomato(self, x, y, r):
        self.sphere(x, y, r, ("#ff8f7a", "#e5372a", "#7a120b"), .88)
        g = self.lg([(0, "#8fd16a"), (1, "#2f7a24")])
        pts = []
        for k in range(10):
            a = math.radians(k * 36 - 90)
            rr = r * (.42 if k % 2 == 0 else .14)
            pts.append(f"{x + rr*math.cos(a):.1f},{y - r*.78 + rr*math.sin(a)*.45:.1f}")
        self.add(f'<polygon points="{" ".join(pts)}" fill="{g}"/>')
        self.add(f'<path d="M{x} {y-r*.8} q1 -6 5 -8" stroke="#3d7a2a" stroke-width="3" fill="none" stroke-linecap="round"/>')

    def orange(self, x, y, r):
        self.sphere(x, y, r, ("#ffd27a", "#f7931e", "#a24c06"), .97, .6)
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#peel)"/>')
        self.add(f'<circle cx="{x+r*.1}" cy="{y-r*.82}" r="2.2" fill="#6b8f2a"/>')

    def apple(self, x, y, r, cols=("#ff8a73", "#d8262b", "#5e0a0d")):
        d = (f"M{x} {y-r*.72} C{x+r*.55} {y-r*1.12} {x+r*1.15} {y-r*.62} {x+r*1.02} {y+r*.1} "
             f"C{x+r*.92} {y+r*.82} {x+r*.42} {y+r*1.05} {x} {y+r*.9} C{x-r*.42} {y+r*1.05} {x-r*.92} {y+r*.82} {x-r*1.02} {y+r*.1} "
             f"C{x-r*1.15} {y-r*.62} {x-r*.55} {y-r*1.12} {x} {y-r*.72}Z")
        self.add(f'<path d="{d}" fill="{self.rg([(0, cols[0]), (.55, cols[1]), (1, cols[2])], .38, .32)}"/>')
        self.add(f'<path d="{d}" fill="{self.rg([(0, "#ffd34d"), (1, "#ffd34d00")], .75, .8, .45)}" opacity=".45"/>')
        self.hi(x - r * .42, y - r * .3, r * .22, r * .13, -40, .7)
        self.add(f'<path d="M{x} {y-r*.66} q1 -10 6 -15" stroke="#5a3a1e" stroke-width="3.2" fill="none" stroke-linecap="round"/>')
        lg = self.lg([(0, "#a6e07a"), (1, "#2f7f2a")], 0, 0, 1, 1)
        self.add(f'<path d="M{x+4} {y-r*.86} q10 -14 24 -8 q-10 12 -24 8z" fill="{lg}"/>')

    def grapes(self, x, y, s=1.0, cols=("#c6a0ea", "#6d3aa0", "#260b40")):
        pts = [(-14, -16), (0, -18), (14, -16), (-20, -4), (-7, -5), (7, -5), (20, -4), (-13, 7), (0, 7), (13, 7), (-6, 18), (7, 18), (0, 28)]
        for dx, dy in pts:
            self.sphere(x + dx * s, y + dy * s, 7.6 * s, cols, 1, .8)
        self.add(f'<path d="M{x} {y-24*s} q2 -10 10 -13" stroke="#6a4a2a" stroke-width="3" fill="none" stroke-linecap="round"/>')

    def banana(self, x, y, rot=0, s=1.0):
        a = self.lg([(0, "#fff3a3"), (.45, "#f9d23a"), (1, "#c88a0e")], 0, 0, 0, 1)
        self.add(f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
                 f'<path d="M-44 -8 Q-4 40 44 -12 Q48 -16 44 -20 Q2 16 -40 -14 Z" fill="{a}"/>'
                 '<path d="M-40 -14 Q2 16 44 -20" stroke="#b07a0a" stroke-width="1.5" fill="none" opacity=".5"/>'
                 '<path d="M-34 -2 Q0 22 34 -6" stroke="#fff" stroke-width="3" fill="none" opacity=".45" filter="url(#b1)"/>'
                 '<path d="M42 -22 l8 -8 l4 4 l-7 8z" fill="#7a5a2a"/><circle cx="-43" cy="-11" r="3" fill="#4a3210"/></g>')

    def cucumber(self, x, y, rot=0, ln=86, w=22):
        g = self.lg([(0, "#1d4d1a"), (.25, "#4f9e40"), (.45, "#7cc664"), (.7, "#2f7a2a"), (1, "#163d14")])
        self.add(f'<g transform="translate({x} {y}) rotate({rot})">'
                 f'<rect x="{-ln/2}" y="{-w/2}" width="{ln}" height="{w}" rx="{w/2}" fill="{g}"/>'
                 + "".join(f'<circle cx="{-ln/2+10+i*9}" cy="{(-1)**i*3}" r="1.4" fill="#c9eeb0" opacity=".7"/>' for i in range(int((ln-20)/9)))
                 + f'<ellipse cx="{ln/2-4}" cy="0" rx="3" ry="{w*.3}" fill="#9acb6a" opacity=".6"/></g>')

    def carrot(self, x, y, rot=0, s=1.0):
        g = self.lg([(0, "#a8460a"), (.3, "#ff9d42"), (.6, "#f07a1a"), (1, "#9e3f08")], 0, 0, 1, 0)
        lf = self.lg([(0, "#a6e07a"), (1, "#2f7f2a")])
        self.add(f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
                 f'<path d="M-2 -36 q-16 -20 -12 -34 q10 12 12 28 q0 -22 12 -30 q4 18 -8 34z" fill="{lf}"/>'
                 f'<path d="M-15 -34 Q0 -42 15 -34 L4 42 Q0 48 -4 42 Z" fill="{g}"/>'
                 '<path d="M-11 -18 h9 M2 -6 h8 M-8 8 h7 M1 20 h5" stroke="#a8460a" stroke-width="1.6" stroke-linecap="round" opacity=".6"/>'
                 '<path d="M-6 -30 L-2 30" stroke="#fff" stroke-width="3" opacity=".35" filter="url(#b1)"/></g>')

    def broccoli(self, x, y, s=1.0):
        st = self.lg([(0, "#6f9e44"), (.4, "#d6eeb0"), (1, "#7aa94e")], 0, 0, 1, 0)
        self.add(f'<path d="M{x-8*s} {y} L{x-11*s} {y+38*s} Q{x} {y+43*s} {x+11*s} {y+38*s} L{x+8*s} {y} Z" fill="{st}"/>')
        for dx, dy, r in [(-20, -2, 16), (20, -2, 16), (-10, -16, 17), (12, -18, 17), (0, -4, 15)]:
            self.sphere(x + dx * s, y + dy * s, r * s, ("#a6e07a", "#3f9a35", "#174d14"), .92, .35)
            for k in range(6):
                a = k * 1.05
                self.add(f'<circle cx="{x+dx*s+math.cos(a)*r*.5*s:.1f}" cy="{y+dy*s+math.sin(a)*r*.45*s:.1f}" r="{2.3*s}" fill="#1f5a1a" opacity=".35"/>')

    def pepper(self, x, y, s=1.0, cols=("#a8ec86", "#3fa535", "#14520f")):
        d = "M-24 -16 Q-32 24 -12 32 Q0 26 0 26 Q2 34 14 32 Q32 22 24 -16 Q12 -26 0 -21 Q-12 -26 -24 -16Z"
        self.add(f'<g transform="translate({x} {y}) scale({s})"><path d="{d}" fill="{self.rg([(0, cols[0]), (.55, cols[1]), (1, cols[2])], .35, .3)}"/>'
                 f'<path d="M0 -20 Q3 2 0 26" stroke="{cols[2]}" stroke-width="4" fill="none" opacity=".45" filter="url(#b1)"/>'
                 '<ellipse cx="-13" cy="-4" rx="4" ry="12" fill="#fff" opacity=".55" filter="url(#b1)"/>'
                 f'<path d="M0 -21 q0 -12 9 -16" stroke="{self.lg([(0, "#6fbf4a"), (1, "#2f6f22")])}" stroke-width="6" fill="none" stroke-linecap="round"/></g>')

    def eggplant(self, x, y, rot=0, s=1.0):
        self.add(f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
                 f'<path d="M-10 -30 Q-30 0 -22 26 Q-10 44 8 40 Q28 32 20 4 Q14 -20 10 -30Z" fill="{self.rg([(0, "#9a6ac8"), (.5, "#3e1860"), (1, "#14051f")], .35, .35)}"/>'
                 '<ellipse cx="-10" cy="4" rx="4" ry="14" fill="#fff" opacity=".5" filter="url(#b1)"/>'
                 '<path d="M-14 -28 q14 -12 28 0 q-6 6 -14 4 q-8 2 -14 -4z" fill="#3f7a2a"/>'
                 '<path d="M0 -36 v-8" stroke="#3f7a2a" stroke-width="5" stroke-linecap="round"/></g>')

    def leaf(self, x, y, rot, ln, w, light="#d6f0a8", dark="#2f7f2a"):
        g = self.lg([(0, light), (1, dark)], 0, 1, 0, 0)
        self.add(f'<g transform="translate({x} {y}) rotate({rot})">'
                 f'<path d="M0 0 C{-w} {-ln*.3} {-w*.9} {-ln*.8} 0 {-ln} C{w*.9} {-ln*.8} {w} {-ln*.3} 0 0Z" fill="{g}"/>'
                 f'<path d="M0 -2 V{-ln*.9}" stroke="#eaffd0" stroke-width="2" opacity=".75"/>'
                 f'<path d="M0 {-ln*.3} l{-w*.45} {-ln*.12} M0 {-ln*.5} l{w*.45} {-ln*.12} M0 {-ln*.65} l{-w*.4} {-ln*.1}" stroke="#eaffd0" stroke-width="1.2" opacity=".5"/></g>')

    def date(self, x, y, rot=0, s=1.0):
        self.add(f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
                 f'<ellipse rx="24" ry="13" fill="{self.rg([(0, "#c27236"), (.5, "#6e2c0f"), (1, "#260c03")], .35, .3)}"/>'
                 '<path d="M-16 -2 q8 -5 14 0 q6 4 14 -2 M-12 6 q10 3 22 -1" stroke="#2a0d03" stroke-width="1.6" fill="none" opacity=".5"/>'
                 '<ellipse cx="-8" cy="-6" rx="9" ry="3" fill="#fff" opacity=".55" filter="url(#b1)"/>'
                 '<circle cx="23" cy="0" r="2.6" fill="#d9b27a"/></g>')

    def kw_flag(self, x, y, w=56, pole=82):
        """Kuwait flag on a wooden stick, cloth slightly waving with shading."""
        h = w / 2
        self.add(f'<rect x="{x-2}" y="{y}" width="4" height="{pole}" rx="2" fill="{self.lg([(0, "#d9b27a"), (1, "#8a6236")], 0, 0, 1, 0)}"/>')
        self.add(f'<circle cx="{x}" cy="{y-1}" r="3.5" fill="{self.rg([(0, "#fff3c4"), (1, "#c79a3a")])}"/>')
        wave = lambda yy: f"M{x+2} {yy} C{x+2+w*.33} {yy-5} {x+2+w*.66} {yy+5} {x+2+w} {yy}"
        band = h / 3
        clip = self._id("c")
        outline = (f"M{x+2} {y+2} C{x+2+w*.33} {y-3} {x+2+w*.66} {y+7} {x+2+w} {y+2} "
                   f"L{x+2+w} {y+2+h} C{x+2+w*.66} {y+7+h} {x+2+w*.33} {y-3+h} {x+2} {y+2+h}Z")
        self.defs.append(f'<clipPath id="{clip}"><path d="{outline}"/></clipPath>')
        self.add(f'<g clip-path="url(#{clip})">'
                 f'<rect x="{x}" y="{y-6}" width="{w+6}" height="{band+6}" fill="#007A3D"/>'
                 f'<path d="{wave(y+2+band)} V{y+2+band*2+8} H{x+2} Z" fill="#ffffff"/>'
                 f'<path d="{wave(y+2+band*2)} V{y+h+12} H{x+2} Z" fill="#CE1126"/>'
                 f'<path d="M{x+2} {y-4} L{x+2+w*.26} {y+2+band} L{x+2+w*.26} {y+2+band*2} L{x+2} {y+h+8}Z" fill="#111"/>'
                 f'<rect x="{x}" y="{y-6}" width="{w+6}" height="{h+16}" fill="{self.lg([(0, "#000"), (.3, "#fff"), (.55, "#000"), (.8, "#fff"), (1, "#000")], 0, 0, 1, 0)}" opacity=".14"/>'
                 '</g>')


def save(name, art):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".svg"), "w") as f:
        f.write(art.svg())


# ------------------------------------------------------------- scenes
def vegetables():
    a = Art(); a.ground()
    a.broccoli(112, 92, 1.05)
    a.carrot(62, 112, -32, 1.05)
    a.pepper(142, 122, .95, ("#ff9c86", "#e0261e", "#6a0806"))
    a.tomato(96, 140, 24)
    a.cucumber(120, 158, 6, 84, 22)
    save("vegetables", a)


def kuwaiti_vegetables():
    a = Art(); a.ground()
    a.kw_flag(128, 30, 54, 92)
    a.eggplant(64, 112, -18, 1.0)
    a.pepper(104, 108, .95)
    a.tomato(140, 132, 25)
    a.cucumber(92, 156, -6, 92, 22)
    a.tomato(68, 146, 18)
    save("kuwaiti-vegetables", a)


def fruits():
    a = Art(); a.ground()
    a.banana(112, 96, -16, 1.05)
    a.grapes(58, 106, .95)
    a.orange(142, 122, 27)
    a.apple(98, 132, 28)
    save("fruits", a)


def leafy_greens():
    a = Art(); a.ground(rx=46)
    for x, rot, ln, w in [(96, -38, 96, 20), (104, 38, 96, 20), (98, -20, 112, 22), (102, 20, 112, 22), (100, -6, 124, 22), (100, 8, 118, 21)]:
        a.leaf(x, 140, rot, ln, w)
    stem = a.lg([(0, "#cfe8a8"), (1, "#7fb24e")], 0, 0, 1, 0)
    a.add(f'<path d="M92 136 L90 170 M100 136 V172 M108 136 L110 170" stroke="{stem}" stroke-width="6" stroke-linecap="round"/>')
    a.add(f'<rect x="84" y="146" width="32" height="11" rx="4" fill="{a.lg([(0, "#e6b97a"), (1, "#8a5a28")])}"/>')
    save("leafy-greens", a)


def dates():
    a = Art(); a.ground(rx=66)
    back = a.lg([(0, "#a8824f"), (1, "#d9b98a")])
    a.add(f'<ellipse cx="100" cy="118" rx="70" ry="16" fill="{back}"/>')
    for x, y, r in [(80, 104, -20), (122, 104, 18), (100, 96, -4), (66, 116, 10), (134, 116, -12), (100, 112, 6)]:
        a.date(x, y, r)
    body = a.lg([(0, "#f4e6cd"), (.6, "#dcbc8c"), (1, "#a37b48")])
    a.add(f'<path d="M30 118 Q36 176 100 176 Q164 176 170 118 Q100 140 30 118Z" fill="{body}"/>')
    a.add('<path d="M30 118 Q100 140 170 118" stroke="#fff6e6" stroke-width="3" fill="none" opacity=".8"/>')
    a.hi(64, 146, 16, 5, 20, .5)
    save("dates", a)


def fruit_baskets():
    a = Art(); a.ground(rx=74)
    a.banana(110, 66, -14, 1.0)
    a.grapes(140, 82, .85)
    a.orange(70, 90, 25)
    a.apple(110, 96, 25)
    a.grapes(84, 98, .6, ("#eaf7a0", "#9cc13a", "#4f6a14"))
    wick = a.lg([(0, "#e3b27a"), (.5, "#b47a3e"), (1, "#6e441a")])
    a.add(f'<path d="M34 114 H166 L152 166 Q149 174 140 174 H60 Q51 174 48 166 Z" fill="{wick}"/>')
    for i, yy in enumerate(range(122, 172, 9)):
        a.add(f'<path d="M{40+i*2} {yy} H{160-i*2}" stroke="#7a4a1c" stroke-width="2" opacity=".55"/>')
        a.add(f'<path d="M{40+i*2} {yy-3} H{160-i*2}" stroke="#f3cf9a" stroke-width="1.2" opacity=".5"/>')
    for xx in range(56, 150, 14):
        a.add(f'<path d="M{xx} 116 L{xx+ (xx-100)*-.08} 172" stroke="#6e441a" stroke-width="2.2" opacity=".5"/>')
    rim = a.lg([(0, "#f0c88e"), (.5, "#b07434"), (1, "#7a4a1c")])
    a.add(f'<rect x="28" y="106" width="144" height="16" rx="8" fill="{rim}"/>')
    a.add('<path d="M36 110 H164" stroke="#fff3da" stroke-width="2" opacity=".6"/>')
    save("fruit-baskets", a)


def platters():
    a = Art(); a.ground(rx=82, ry=9)
    a.add(f'<ellipse cx="100" cy="122" rx="92" ry="50" fill="{a.lg([(0, "#4a4a4a"), (1, "#0e0e0e")])}"/>')
    a.add(f'<ellipse cx="100" cy="116" rx="86" ry="43" fill="{a.rg([(0, "#3a3a3a"), (1, "#151515")], .5, .4, .7)}"/>')
    a.add('<g transform="translate(100 118) scale(1.45) translate(-100 -118)">')
    # watermelon wedges (back)
    for x, y, r in [(70, 98, -12), (100, 94, 0), (130, 98, 12)]:
        a.add(f'<g transform="translate({x} {y}) rotate({r})"><path d="M-14 6 L0 -16 L14 6 Z" fill="{a.lg([(0, "#ff7c7c"), (1, "#d3263a")])}"/>'
              '<path d="M-15 6 H15 V10 H-15Z" fill="#2f7a24"/><path d="M-15 6 H15" stroke="#e8f7c8" stroke-width="2"/>'
              '<circle cx="-4" cy="-2" r="1.3" fill="#2a0a0a"/><circle cx="4" cy="0" r="1.3" fill="#2a0a0a"/></g>')
    # pineapple cubes
    for x, y in [(46, 118), (58, 128), (44, 132)]:
        a.add(f'<rect x="{x-8}" y="{y-8}" width="16" height="15" rx="3" fill="{a.lg([(0, "#fff1a0"), (1, "#e9b21a")])}"/>')
        a.hi(x - 3, y - 4, 4, 2, 0, .6)
    # kiwi slices
    for x, y in [(150, 118), (142, 132)]:
        a.add(f'<ellipse cx="{x}" cy="{y}" rx="12" ry="8" fill="#5b3f1d"/><ellipse cx="{x}" cy="{y}" rx="10.5" ry="6.8" fill="{a.rg([(0, "#f0f7c0"), (.4, "#9ccf3a"), (1, "#4f8a14")], .5, .5, .6)}"/>'
              + "".join(f'<circle cx="{x+math.cos(k)*5:.1f}" cy="{y+math.sin(k)*3.2:.1f}" r=".9" fill="#111"/>' for k in [i * .9 for i in range(7)]))
    # strawberries
    for x, y in [(86, 128), (114, 130), (100, 140)]:
        a.add(f'<path d="M{x-10} {y-6} Q{x} {y-12} {x+10} {y-6} Q{x+8} {y+10} {x} {y+12} Q{x-8} {y+10} {x-10} {y-6}Z" fill="{a.rg([(0, "#ff7a7a"), (.6, "#d8182a"), (1, "#7a0610")], .35, .3)}"/>'
              + "".join(f'<circle cx="{x+dx}" cy="{y+dy}" r=".8" fill="#ffe680"/>' for dx, dy in [(-4, -2), (3, -3), (0, 3), (-3, 6), (4, 5)])
              + f'<path d="M{x-8} {y-7} l4 -4 l4 3 l4 -3 l4 4" fill="#3f8f2a"/>')
    # grapes + mango
    for x, y in [(64, 140), (72, 146), (58, 148)]:
        a.sphere(x, y, 5.5, ("#c6a0ea", "#6d3aa0", "#260b40"), 1, .7)
    for x, y in [(132, 146), (144, 146), (138, 138)]:
        a.add(f'<rect x="{x-6}" y="{y-6}" width="12" height="11" rx="3" fill="{a.lg([(0, "#ffd27a"), (1, "#f08a12")])}"/>')
    a.add('</g>')
    # rim highlight
    a.add('<path d="M28 106 Q100 64 172 106" stroke="#fff" stroke-width="2" fill="none" opacity=".25" filter="url(#b1)"/>')
    save("platters", a)


def packages():
    a = Art(); a.ground(rx=74)
    # produce sticking out of the crate
    a.leaf(84, 104, -18, 46, 16)
    a.leaf(92, 104, 10, 52, 16)
    a.carrot(126, 90, 18, .8)
    a.sphere(64, 100, 20, ("#e9f8c8", "#9cd06a", "#3f7a24"), .92, .5)   # cabbage
    a.tomato(108, 102, 18)
    a.apple(142, 104, 16)
    front = a.lg([(0, "#e7b77c"), (.5, "#c98d4c"), (1, "#8a5a28")])
    side = a.lg([(0, "#b07a3e"), (1, "#6e441a")])
    a.add(f'<path d="M150 112 L172 102 L172 156 L150 168 Z" fill="{side}"/>')
    a.add(f'<path d="M30 112 H150 V168 H30 Z" fill="{front}"/>')
    for yy in (130, 150):
        a.add(f'<path d="M30 {yy} H150" stroke="#6e441a" stroke-width="2.5" opacity=".6"/><path d="M30 {yy+2} H150" stroke="#f6d3a0" stroke-width="1" opacity=".6"/>')
    a.add('<path d="M30 112 H150" stroke="#f6d3a0" stroke-width="2" opacity=".7"/>')
    # paper price tag with %
    a.add('<path d="M150 118 Q160 126 156 136" stroke="#8a6a48" stroke-width="1.5" fill="none"/>')
    tag = a.lg([(0, "#ff6b5e"), (1, "#c3241a")])
    a.add(f'<g transform="rotate(-12 150 152)"><path d="M136 138 H170 V166 H136 L128 152Z" fill="{tag}"/>'
          '<circle cx="134" cy="152" r="2.5" fill="#fff"/>'
          '<text x="153" y="160" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="20" fill="#fff" text-anchor="middle">%</text></g>')
    save("packages", a)


def spices():
    a = Art(); a.ground(rx=70)
    # cinnamon sticks behind the bowl
    for x, rot in [(62, -24), (78, -32)]:
        g = a.lg([(0, "#8a4a22"), (.5, "#c77b44"), (1, "#6a3416")], 0, 0, 1, 0)
        a.add(f'<g transform="translate({x} 92) rotate({rot})"><rect x="-7" y="-46" width="14" height="92" rx="6" fill="{g}"/>'
              '<path d="M-3 -44 V44" stroke="#f1b07a" stroke-width="1.5" opacity=".6"/><ellipse cy="-46" rx="7" ry="3" fill="#a75a2c"/></g>')
    a.add(f'<ellipse cx="104" cy="118" rx="64" ry="14" fill="{a.lg([(0, "#5c3a1c"), (1, "#8a5a2c")])}"/>')
    # green cardamom pods
    pods = [(70, 112, -20), (88, 104, 15), (106, 110, -5), (124, 104, 25), (142, 112, -15), (80, 120, 35), (98, 96, -30),
            (116, 98, 5), (134, 120, 10), (110, 122, -25), (92, 114, 0), (126, 114, 40)]
    for x, y, r in pods:
        a.add(f'<g transform="translate({x} {y}) rotate({r})"><ellipse rx="11" ry="6.5" fill="{a.rg([(0, "#d4e89a"), (.55, "#8fae3c"), (1, "#4d6a16")], .35, .3)}"/>'
              '<path d="M-9 0 Q0 -2 9 0" stroke="#4d6a16" stroke-width="1" fill="none" opacity=".6"/>'
              '<ellipse cx="-4" cy="-2.5" rx="3.5" ry="1.4" fill="#fff" opacity=".5" filter="url(#b1)"/></g>')
    wood = a.lg([(0, "#d79a5c"), (.6, "#a8682f"), (1, "#6e3f16")])
    a.add(f'<path d="M38 118 Q42 172 104 172 Q166 172 170 118 Q104 138 38 118Z" fill="{wood}"/>')
    a.add('<path d="M38 118 Q104 138 170 118" stroke="#f0c48e" stroke-width="2.5" fill="none" opacity=".8"/>')
    for yy in (138, 152):
        a.add(f'<path d="M{50 + (yy-138)//2} {yy} Q104 {yy+12} {158 - (yy-138)//2} {yy}" stroke="#7a4518" stroke-width="1.5" fill="none" opacity=".45"/>')
    a.hi(70, 146, 14, 4, 15, .45)
    # star anise in front
    pts = " ".join(f"{150 + (16 if k % 2 == 0 else 6) * __import__('math').cos(__import__('math').radians(k * 22.5)):.1f},{150 + (16 if k % 2 == 0 else 6) * __import__('math').sin(__import__('math').radians(k * 22.5)):.1f}" for k in range(16))
    a.add(f'<polygon points="{pts}" fill="{a.rg([(0, "#b0683a"), (1, "#5a2a12")], .45, .4)}"/><circle cx="150" cy="150" r="3" fill="#3a1a08"/>')
    save("spices", a)


def nuts():
    a = Art(); a.ground(rx=70)
    a.add(f'<ellipse cx="100" cy="116" rx="66" ry="15" fill="{a.lg([(0, "#5c3a1c"), (1, "#8a5a2c")])}"/>')
    # a heap: almonds, cashews, pistachios, walnut halves
    for x, y, r in [(64, 108, -30), (92, 98, 20), (132, 106, -10), (110, 112, 40), (78, 116, 10), (146, 114, 25), (100, 90, -15)]:
        a.add(f'<g transform="translate({x} {y}) rotate({r})"><path d="M-12 0 Q-4 -8 12 0 Q-4 8 -12 0Z" fill="{a.rg([(0, "#e8a86a"), (.55, "#b06a32"), (1, "#5e3010")], .35, .3)}"/>'
              '<path d="M-8 -1 Q0 -3 8 0" stroke="#6a3814" stroke-width=".8" fill="none" opacity=".6"/>'
              '<ellipse cx="-3" cy="-2.5" rx="3.5" ry="1.2" fill="#fff" opacity=".45" filter="url(#b1)"/></g>')
    for x, y, r in [(80, 100, 30), (120, 96, -40), (138, 120, 60), (96, 120, -20)]:
        a.add(f'<g transform="translate({x} {y}) rotate({r})"><path d="M-10 -4 Q-12 8 0 10 Q12 10 10 0 Q6 4 2 2 Q-2 -2 -2 -8 Q-8 -8 -10 -4Z" fill="{a.rg([(0, "#fff6df"), (.6, "#ecd2a2"), (1, "#b48a52")], .4, .35)}"/>'
              '<ellipse cx="-5" cy="2" rx="2.5" ry="1.3" fill="#fff" opacity=".6" filter="url(#b1)"/></g>')
    for x, y, r in [(70, 122, -10), (116, 104, 15), (154, 104, -30), (104, 126, 5)]:
        a.add(f'<g transform="translate({x} {y}) rotate({r})"><ellipse rx="9" ry="7" fill="{a.rg([(0, "#fbf2dc"), (1, "#c9b088")], .4, .35)}"/>'
              f'<path d="M-6 -1 Q0 -9 6 -1 Q0 3 -6 -1Z" fill="{a.rg([(0, "#c8ee7a"), (1, "#5f8a1c")], .4, .4)}"/>'
              '<ellipse cx="-3" cy="-3" rx="2.4" ry="1" fill="#fff" opacity=".6" filter="url(#b1)"/></g>')
    for x, y, r in [(88, 108, 0), (124, 116, 20)]:
        a.add(f'<g transform="translate({x} {y}) rotate({r})"><path d="M-11 0 Q-11 -10 0 -10 Q11 -10 11 0 Q11 9 0 9 Q-11 9 -11 0Z" fill="{a.rg([(0, "#d8a160"), (.6, "#99602a"), (1, "#4e2a0c")], .35, .3)}"/>'
              '<path d="M0 -9 V8 M-7 -4 Q-3 0 -7 4 M7 -4 Q3 0 7 4" stroke="#4e2a0c" stroke-width="1.2" fill="none" opacity=".7"/></g>')
    wood = a.lg([(0, "#d79a5c"), (.6, "#a8682f"), (1, "#6e3f16")])
    a.add(f'<path d="M34 116 Q38 172 100 172 Q162 172 166 116 Q100 136 34 116Z" fill="{wood}"/>')
    a.add('<path d="M34 116 Q100 136 166 116" stroke="#f0c48e" stroke-width="2.5" fill="none" opacity=".8"/>')
    for yy in (136, 150):
        a.add(f'<path d="M{46 + (yy-136)//2} {yy} Q100 {yy+12} {154 - (yy-136)//2} {yy}" stroke="#7a4518" stroke-width="1.5" fill="none" opacity=".45"/>')
    a.hi(66, 144, 14, 4, 15, .45)
    save("nuts", a)


def juices():
    a = Art(); a.ground(rx=72)
    # bottle of orange juice (back)
    glass = a.lg([(0, "#fff"), (.15, "#ffe2a8"), (.5, "#ffb52e"), (.85, "#f08a0c"), (1, "#c86a04")], 0, 0, 1, 0)
    a.add(f'<path d="M58 60 H82 V74 Q96 84 96 102 V164 Q96 172 88 172 H52 Q44 172 44 164 V102 Q44 84 58 74Z" fill="{glass}"/>')
    a.add(f'<rect x="56" y="46" width="28" height="16" rx="4" fill="{a.lg([(0, "#3fa535"), (1, "#14520f")])}"/>')
    a.add(f'<rect x="46" y="116" width="48" height="30" rx="4" fill="#fff" opacity=".92"/>')
    a.orange(70, 131, 9)
    a.hi(52, 112, 4, 26, 0, .7)
    # glass with straw (front right)
    a.add('<path d="M134 62 L122 106" stroke="#d6453d" stroke-width="5" stroke-linecap="round"/>')
    a.add('<path d="M134 62 L122 106" stroke="#fff" stroke-width="5" stroke-dasharray="5 6" stroke-linecap="round" opacity=".9"/>')
    a.add(f'<path d="M100 96 H156 L150 166 Q149 172 142 172 H114 Q107 172 106 166Z" fill="{a.lg([(0, "#ffd06a"), (1, "#f08a0c")], 0, 0, 1, 0)}"/>')
    a.add('<path d="M100 96 H156 L150 166 Q149 172 142 172 H114 Q107 172 106 166Z" fill="none" stroke="#fff" stroke-width="2.5" opacity=".7"/>')
    a.add('<ellipse cx="128" cy="104" rx="25" ry="4" fill="#fff3c8" opacity=".8"/>')
    a.hi(110, 130, 3.5, 22, 4, .75)
    # half orange at the front
    a.add(f'<ellipse cx="160" cy="160" rx="18" ry="13" fill="{a.rg([(0, "#ffb14a"), (1, "#d86a04")])}"/>')
    a.add(f'<ellipse cx="160" cy="154" rx="16" ry="8" fill="{a.rg([(0, "#fff0b0"), (.7, "#ffb52e"), (1, "#f08a0c")], .5, .5, .6)}"/>')
    for k in range(8):
        ang = math.radians(k * 45)
        a.add(f'<path d="M160 154 L{160+math.cos(ang)*13:.1f} {154+math.sin(ang)*6.5:.1f}" stroke="#fff6d6" stroke-width="1.2" opacity=".8"/>')
    save("juices", a)


def pickles():
    a = Art(); a.ground(rx=62)
    # brine
    a.add(f'<rect x="48" y="66" width="104" height="104" rx="22" fill="{a.lg([(0, "#e9efa0"), (1, "#b9c24a")], 0, 0, 1, 0)}"/>')
    # cucumbers, carrot, chilli inside
    a.cucumber(78, 116, 82, 80, 20)
    a.cucumber(122, 116, 96, 82, 20)
    a.carrot(100, 120, 4, .85)
    a.add(f'<path d="M66 150 Q80 140 92 152" stroke="{a.lg([(0, "#ff7a6a"), (1, "#c3241a")])}" stroke-width="7" stroke-linecap="round" fill="none"/>')
    a.add(f'<path d="M110 150 Q124 140 136 152" stroke="{a.lg([(0, "#ffe56a"), (1, "#d8a012")])}" stroke-width="7" stroke-linecap="round" fill="none"/>')
    # jar glass on top
    a.add(f'<rect x="48" y="66" width="104" height="104" rx="22" fill="{a.lg([(0, "#ffffff"), (.2, "#ffffff00"), (.85, "#ffffff00"), (1, "#ffffff")], 0, 0, 1, 0)}" opacity=".55"/>')
    a.add('<rect x="48" y="66" width="104" height="104" rx="22" fill="none" stroke="#fff" stroke-width="2.5" opacity=".75"/>')
    a.hi(60, 110, 4, 28, 0, .75)
    # lid
    a.add(f'<rect x="52" y="44" width="96" height="24" rx="7" fill="{a.lg([(0, "#ffd96a"), (.5, "#e0a020"), (1, "#9a6408")])}"/>')
    for xx in range(58, 146, 6):
        a.add(f'<path d="M{xx} 47 V65" stroke="#8a5a08" stroke-width="1" opacity=".35"/>')
    a.add('<path d="M56 48 H144" stroke="#fff5c8" stroke-width="2" opacity=".8"/>')
    save("pickles", a)


def groceries():
    a = Art(); a.ground(rx=76)
    # olive oil bottle (back left)
    a.add(f'<path d="M58 44 H70 V64 Q84 74 84 92 V166 Q84 172 78 172 H50 Q44 172 44 166 V92 Q44 74 58 64Z" fill="{a.lg([(0, "#f3f7a0"), (.5, "#b8c22a"), (1, "#6a7208")], 0, 0, 1, 0)}"/>')
    a.add(f'<rect x="56" y="36" width="16" height="10" rx="3" fill="{a.lg([(0, "#3fa535"), (1, "#14520f")])}"/>')
    a.add('<rect x="46" y="112" width="36" height="28" rx="3" fill="#fff" opacity=".92"/>')
    a.add('<ellipse cx="64" cy="126" rx="6" ry="9" fill="#4f6a14"/>')
    a.hi(50, 100, 3.5, 22, 0, .7)
    # rice sack (centre)
    sack = a.lg([(0, "#f6ecd6"), (.6, "#e0cfa8"), (1, "#a88a58")], 0, 0, 1, 0)
    a.add(f'<path d="M78 82 Q86 72 100 76 Q114 72 122 82 L128 92 Q140 120 136 160 Q134 174 120 174 H80 Q66 174 64 160 Q60 120 72 92Z" fill="{sack}"/>')
    a.add('<path d="M76 90 Q100 98 124 90" stroke="#a88a58" stroke-width="3" fill="none"/>')
    a.add('<path d="M82 76 Q100 66 118 76 Q100 82 82 76Z" fill="#fffaf0"/>')
    for x, y in [(90, 76), (98, 72), (106, 75), (112, 73), (95, 79), (104, 79)]:
        a.add(f'<ellipse cx="{x}" cy="{y}" rx="2.4" ry="1.1" fill="#fff" stroke="#d8ccb0" stroke-width=".4"/>')
    a.add('<rect x="80" y="118" width="40" height="26" rx="5" fill="#0f3d24"/>')
    a.add('<path d="M88 126 H112 M88 134 H104" stroke="#c6f36b" stroke-width="3" stroke-linecap="round"/>')
    a.hi(76, 120, 4, 22, 0, .5)
    # honey jar (front right)
    a.add(f'<rect x="122" y="118" width="48" height="52" rx="12" fill="{a.lg([(0, "#ffd36a"), (.5, "#e09412"), (1, "#a05a04")], 0, 0, 1, 0)}"/>')
    a.add(f'<rect x="124" y="106" width="44" height="14" rx="5" fill="{a.lg([(0, "#e05a4a"), (1, "#8a1a12")])}"/>')
    a.add('<path d="M126 110 H166" stroke="#fff" stroke-width="1.5" opacity=".5"/>')
    a.hi(130, 140, 3, 14, 0, .7)
    save("groceries", a)


def household():
    a = Art(); a.ground(rx=76)
    # paper towel roll (back)
    a.add(f'<rect x="36" y="72" width="52" height="98" rx="6" fill="{a.lg([(0, "#ffffff"), (.6, "#eef2ec"), (1, "#c9d2c6")], 0, 0, 1, 0)}"/>')
    a.add('<ellipse cx="62" cy="72" rx="26" ry="8" fill="#f8faf6" stroke="#d8dfd4"/>')
    a.add('<ellipse cx="62" cy="72" rx="8" ry="3" fill="#b9a27a"/>')
    for yy in (96, 120, 144):
        a.add(f'<path d="M36 {yy} H88" stroke="#d8dfd4" stroke-width="1.2" stroke-dasharray="3 3"/>')
    # spray bottle
    body = a.lg([(0, "#bfefff"), (.5, "#3aa7d8"), (1, "#145a8a")], 0, 0, 1, 0)
    a.add(f'<path d="M98 86 H138 V96 Q148 106 148 122 V164 Q148 172 140 172 H96 Q88 172 88 164 V122 Q88 106 98 96Z" fill="{body}"/>')
    a.add('<rect x="96" y="124" width="44" height="26" rx="4" fill="#fff" opacity=".9"/>')
    a.add('<path d="M104 132 H132 M104 140 H122" stroke="#3aa7d8" stroke-width="3" stroke-linecap="round"/>')
    a.hi(96, 112, 3.5, 18, 0, .7)
    head = a.lg([(0, "#ffffff"), (1, "#c9d2c6")])
    a.add(f'<path d="M104 86 V70 H128 L148 60 V72 L136 78 V86Z" fill="{head}" stroke="#aab4a6" stroke-width="1"/>')
    a.add(f'<path d="M128 76 Q122 92 118 96" stroke="#aab4a6" stroke-width="5" stroke-linecap="round" fill="none"/>')
    a.add(f'<path d="M128 76 Q122 92 118 96" stroke="{a.lg([(0, "#ffffff"), (1, "#dfe6dc")])}" stroke-width="3.5" stroke-linecap="round" fill="none"/>')
    # sponge (front)
    a.add(f'<g transform="rotate(-8 152 160)"><rect x="128" y="146" width="48" height="22" rx="5" fill="{a.lg([(0, "#ffe66a"), (1, "#e0b010")])}"/>'
          f'<rect x="128" y="140" width="48" height="10" rx="4" fill="{a.lg([(0, "#6ad46a"), (1, "#1a7a2a")])}"/>'
          + "".join(f'<circle cx="{x}" cy="{y}" r="1.4" fill="#b88a08" opacity=".5"/>' for x, y in [(136, 156), (146, 160), (158, 154), (166, 162), (152, 164)])
          + '</g>')
    save("household", a)


if __name__ == "__main__":
    for f in (vegetables, kuwaiti_vegetables, fruits, leafy_greens, dates, fruit_baskets, platters, packages, spices,
              nuts, juices, pickles, groceries, household):
        f()
    print("written to", os.path.abspath(OUT))
