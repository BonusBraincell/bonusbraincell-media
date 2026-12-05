"""Custom scenes · Why does Greenland look as big as Africa? (v4, CALCULATION_REVEAL / SCALE_REVEAL + DATA_STORY)

All geography is real data: Natural Earth 1:110m country outlines (public domain), projected in code.
Opening: a Mercator world map where yellow Greenland and outlined Africa look the same size (on this projection
Greenland's drawn area is ~1.08x Africa's). Then the real sizes in an equal-area view at one scale: Africa next to
14 Greenland tiles (areas Britannica: 30.37M vs 2.17M km2 = 14.0x). Mercator 1569: a straight line = one compass
heading. Central sequence: a window of the globe (orthographic) unrolls into the Mercator rectangle; equal yellow
circles (Tissot indicatrices, 8 deg radius) at 0, 30 and 60 deg N grow to 1x, 1.15x and 2x across. The 60 deg circle's
square holds four equator squares (area x4); the ladder continues (70 deg x8.5, 80 deg x33 = sec^2). Then Greenland is
slid to the equator, re-projected every frame, and shrinks. Payoff: small Greenland on Africa, ghost of the big one.
Yellow = the thing to track (circles in the stretch scenes, Greenland elsewhere). Environment: sea_chart (new).
"""
import math, json, os
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (169, 196, 218); WHITE = (255, 255, 255)
SEA = (15, 59, 94); SEA_D = (10, 44, 72); GRAT = (40, 88, 124)
LAND = (196, 187, 162); LAND_D = (150, 143, 124); AFR = (226, 218, 196); RED = (226, 96, 72)
SRC_AREA = "Areas: Britannica · 30.37M vs 2.17M km²"
SRC_MAP = "Outlines: Natural Earth (public domain)"

_GEO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "geo110.json")))
WORLD = [r for r in _GEO["world"] if max(c[0] for c in r) - min(c[0] for c in r) < 300]
GREEN = _GEO["greenland"]
AFRICA = _GEO["africa"]
G_LON = (min(c[0] for r in GREEN for c in r) + max(c[0] for r in GREEN for c in r)) / 2   # bbox centre
G_LAT = (min(c[1] for r in GREEN for c in r) + max(c[1] for r in GREEN for c in r)) / 2


def ym(lat):
    lat = max(-85.0, min(85.0, lat))
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

class MercView:
    """Mercator, R px per radian, lon0 at x = cx, lat_top at y = ytop."""
    def __init__(self, R, lon0, cx, lat_top, ytop):
        self.R, self.lon0, self.cx, self.yt, self.ytop = R, lon0, cx, ym(lat_top), ytop
    def __call__(self, lon, lat):
        return (self.cx + self.R * math.radians(lon - self.lon0), self.ytop + self.R * (self.yt - ym(lat)))

MAIN = MercView(246, -10, 540, 84, 392)      # hook / ship / slide / payoff view (lon -80..60, lat -35..84)

def poly(d, ring, P, fill=None, outline=None, width=0, dlon=0.0, dlat=0.0):
    pts = [P(c[0] + dlon, c[1] + dlat) for c in ring]
    if len(pts) > 2:
        d.polygon(pts, fill=fill, outline=None)
        if outline:
            d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")
    return pts

def graticule(d, P, lons=range(-180, 181, 15), lats=range(-75, 90, 15), col=GRAT, w=2):
    for lo in lons:
        d.line([P(lo, la) for la in range(-80, 86, 2)], fill=col, width=w)
    for la in lats:
        d.line([P(lo, la) for lo in range(-180, 181, 3)], fill=col, width=w)

_base = {}
def base_map(key, P, africa=AFR, greenland=None, w=1080, h=1920):
    """Cached sea + graticule + land (Greenland optional). Returns an RGBA layer."""
    if key in _base:
        return _base[key]
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    graticule(d, P)
    for r in WORLD:
        poly(d, r, P, fill=LAND)
    for r in AFRICA:
        poly(d, r, P, fill=africa)
    if greenland:
        for r in GREEN:
            poly(d, r, P, fill=greenland)
    _base[key] = lay
    return lay

def paste(img, lay):
    img.paste(lay, (0, 0), lay)
    return ImageDraw.Draw(img)

def africa_outline(d, P, a=1.0, w=6, e=None):
    col = WD.lerp(e["bottom"], WHITE, a) if e else WHITE
    for r in AFRICA:
        if len(r) > 20:
            pts = [P(*c) for c in r]
            d.line(pts + [pts[0]], fill=col, width=w, joint="curve")

def greenland(img, d, P, dlon=0.0, dlat=0.0, col=Y, glow_a=0, outline=None):
    if glow_a:
        cx, cy = P(G_LON + dlon, G_LAT + dlat)
        WD.glow(img, cx, cy, 150, Y, glow_a); d = ImageDraw.Draw(img)
    for r in GREEN:
        poly(d, r, P, fill=col, outline=outline, width=4, dlon=dlon, dlat=dlat)
    return d

def badge(d, xy, s, e, a=1.0):
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (6, 24, 40), a), fg=MUTED, role="badge", a=a)

def _vec(lon, lat):
    l, p = math.radians(lon), math.radians(lat)
    return (math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p))

def _rot(v, k, ang):
    """Rodrigues rotation of vector v about unit axis k by ang radians."""
    c, s_ = math.cos(ang), math.sin(ang)
    kv = (k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0])
    kd = k[0] * v[0] + k[1] * v[1] + k[2] * v[2]
    return tuple(v[i] * c + kv[i] * s_ + k[i] * kd * (1 - c) for i in range(3))

TARGET = (20.0, 2.0)   # over central Africa, near the equator

def moved_rings(u):
    """Greenland rotated on the sphere (shape and true size kept) along the great circle from its centre to
    TARGET, fraction u; returned as lon/lat rings for Mercator re-projection."""
    a, b = _vec(G_LON, G_LAT), _vec(*TARGET)
    k = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    n = math.sqrt(sum(x * x for x in k)); k = tuple(x / n for x in k)
    ang = math.acos(max(-1, min(1, sum(a[i] * b[i] for i in range(3))))) * u
    out = []
    for r in GREEN:
        rr = []
        for lon, lat in r:
            v = _rot(_vec(lon, lat), k, ang)
            rr.append((math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(max(-1, min(1, v[2]))))))
        out.append(rr)
    return out

def moved_greenland(img, d, P, u, glow_a=0):
    rings = moved_rings(u)
    if glow_a:
        pts = [P(*c) for r in rings for c in r]
        cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts)
        WD.glow(img, cx, cy, 150, Y, glow_a); d = ImageDraw.Draw(img)
    for r in rings:
        poly(d, r, P, fill=Y)
    return d

def source(d, xy, s, e, a=1.0):
    """Source line on a dark pill so it reads over land."""
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (6, 24, 40), a), fg=MUTED, role="source", a=a)


# ---------------- equal-area helper (scene 2) ----------------
def laea(lon0, lat0, scale, cx, cy):
    """Lambert azimuthal equal-area centred on (lon0, lat0), scale px per km (R = 6371 km)."""
    l0, p0 = math.radians(lon0), math.radians(lat0)
    def f(lon, lat):
        l, p = math.radians(lon), math.radians(lat)
        k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l - l0)))
        x = k * math.cos(p) * math.sin(l - l0)
        y = k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l - l0))
        return (cx + x * 6371 * scale, cy - y * 6371 * scale)
    return f


# ---------------- scenes ----------------
def gm_hook(img, d, t, p, ctx):
    """Opening: Mercator map, yellow Greenland pulsing, Africa outlined in white; both labeled. On 'isn't even
    close' a red chip lands. Slow pull-out from Greenland."""
    e = ctx["env"]
    d = paste(img, base_map("main", MAIN))
    pulse = 0.5 + 0.5 * math.sin(t * 4)
    d = greenland(img, d, MAIN, glow_a=int(50 + 50 * pulse))
    africa_outline(d, MAIN, e=e)
    a1 = WD.ease_out(WD.seg(t, 0.2, 0.6))
    WD.label(d, "GREENLAND", MAIN(-40, 74), (640, 640), e, role="label", color=Y, a=a1, maxw=300)
    a2 = WD.ease_out(WD.seg(t, 0.5, 0.9))
    WD.label(d, "AFRICA", MAIN(22, 2), (300, 1060), e, role="label", color=WHITE, a=a2, maxw=260)
    a3 = WD.ease_out(WD.seg(t, p.get("no_at", 3.0), p.get("no_at", 3.0) + 0.3))
    if a3 > 0.02:
        WD.chip(d, (720, 820), "not even close", e, fill=RED, fg=WHITE, role="label", a=a3)
    badge(d, (840, 560), "MERCATOR MAP", e)
    z = 1.10 - 0.10 * WD.ease_io(WD.seg(t, 0, min(p["_dur"], 3.5)))
    return WD.zoom(img, z, 420, 760)

def gm_true(img, d, t, p, ctx):
    """Real sizes: Africa and Greenland in Lambert equal-area views at one scale. Fourteen Greenland tiles pop in
    two rows of 7 under Africa while a counter climbs to 14. Source line."""
    e = ctx["env"]
    sc = 0.042   # px per km, same for all shapes
    PA = laea(18, 2, sc, 560, 790)
    for r in AFRICA:
        poly(d, r, PA, fill=AFR)
    africa_outline(d, PA, w=4, e=e)
    WD.T(d, (560, 790), "AFRICA", "label", NAVY, "mm", maxw=300)
    n = int(14 * WD.seg(t, 0.4, p.get("n_at", 2.4)) + 0.0001)
    n = max(1, n) if t > 0.25 else 0
    for i in range(n):
        cx = 540 + (i % 7 - 3) * 84; cy = 1062 + (i // 7) * 112
        PG = laea(G_LON, G_LAT, sc, cx, cy)
        for r in GREEN:
            poly(d, r, PG, fill=Y)
    if n:
        WD.T(d, (205, 800), f"×{n}", "value", Y, "mm", maxw=220, size=88)
    WD.T(d, (540, 1268), SRC_AREA, "source", MUTED, "mm", maxw=760)
    badge(d, (540, 560), "REAL SIZES · SAME SCALE", e)
    return img

def gm_ship(img, d, t, p, ctx):
    """Mercator 1569: on the map, a ship sails a straight dashed line across the Atlantic and its compass
    needle never turns. Label: one compass heading."""
    e = ctx["env"]
    d = paste(img, base_map("main_g", MAIN, greenland=LAND))
    A, B = MAIN(-9, 38), MAIN(-66, 18)      # off Lisbon -> Caribbean (illustration)
    for k in range(0, 40, 2):
        d.line([WD.lerp(A, B, k / 40), WD.lerp(A, B, (k + 1) / 40)], fill=WHITE, width=5)
    u = WD.ease_io(WD.seg(t, 0.3, p["_dur"] - 0.3))
    sx, sy = WD.lerp(A, B, u)
    WD.glow(img, sx, sy, 50, Y, 90); d = ImageDraw.Draw(img)
    d.polygon([(sx - 26, sy - 4), (sx + 26, sy - 4), (sx + 16, sy + 14), (sx - 16, sy + 14)], fill=Y)
    d.polygon([(sx - 2, sy - 44), (sx - 2, sy - 6), (sx - 24, sy - 8)], fill=WHITE)
    # compass rose with a fixed needle (bearing of the straight line on the map)
    cx, cy, r = 520, 1130, 66
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(8, 34, 56), outline=MUTED, width=4)
    WD.T(d, (cx, cy - r + 18), "N", "badge", MUTED, "mm", maxw=60)
    ang = math.atan2(B[1] - A[1], B[0] - A[0])
    d.line([(cx - (r - 24) * math.cos(ang), cy - (r - 24) * math.sin(ang)), (cx + (r - 22) * math.cos(ang), cy + (r - 22) * math.sin(ang))], fill=Y, width=8)
    d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=INK)
    a = WD.ease_out(WD.seg(t, p.get("line_at", 2.0), p.get("line_at", 2.0) + 0.4))
    if a > 0.02:
        WD.T(d, (cx, cy + r + 34), "one compass heading", "small", INK, "mm", maxw=360, a=a)
    badge(d, (780, 560), "MERCATOR · 1569", e)
    source(d, (800, 1250), "route: illustration", e)
    return img


# ---- central sequence: the globe window unrolls into the Mercator rectangle ----
GLOBE_C = (540, 960); GLOBE_R = 330; G_LON0, G_LAT0 = -30, 25
MORPH = MercView(190, -30, 540, 84, 590)       # lat 84 at y 562, equator ~1140
CIRCLE_LON = 15; CIRCLE_LATS = (0, 30, 60); CIRCLE_RAD = 8.0

def ortho(lon, lat):
    l, p = math.radians(lon - G_LON0), math.radians(lat)
    p0 = math.radians(G_LAT0)
    x = GLOBE_R * math.cos(p) * math.sin(l)
    y = GLOBE_R * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
    return (GLOBE_C[0] + x, GLOBE_C[1] - y)

def morph_P(u):
    def f(lon, lat):
        a = ortho(lon, lat); b = MORPH(lon, lat)
        return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
    return f

def tissot(lat0, lon0=CIRCLE_LON, rad=CIRCLE_RAD, n=48):
    """Small circle of angular radius rad around (lon0, lat0), as lon/lat points (exact, spherical)."""
    p1, l1, dd = math.radians(lat0), math.radians(lon0), math.radians(rad)
    out = []
    for k in range(n):
        b = 2 * math.pi * k / n
        p2 = math.asin(math.sin(p1) * math.cos(dd) + math.cos(p1) * math.sin(dd) * math.cos(b))
        l2 = l1 + math.atan2(math.sin(b) * math.sin(dd) * math.cos(p1), math.cos(dd) - math.sin(p1) * math.sin(p2))
        out.append((math.degrees(l2), math.degrees(p2)))
    return out

WIN_LON = (-90, 30); WIN_LAT = (-35, 84)

def window_ring():
    lo0, lo1 = WIN_LON; la0, la1 = WIN_LAT
    return ([(lo, la0) for lo in range(lo0, lo1 + 1, 3)] + [(lo1, la) for la in range(la0, la1 + 1, 3)] +
            [(lo, la1) for lo in range(lo1, lo0 - 1, -3)] + [(lo0, la) for la in range(la1, la0 - 1, -3)])

def clip_ring(r):
    return [c for c in r if WIN_LON[0] <= c[0] <= WIN_LON[1] and WIN_LAT[0] <= c[1] <= WIN_LAT[1]]

def draw_morph(img, d, u, e, circles_a=1.0):
    P = morph_P(u)
    d.polygon([P(*c) for c in window_ring()], fill=SEA_D, outline=None)
    for lo in range(WIN_LON[0], WIN_LON[1] + 1, 15):
        d.line([P(lo, la) for la in range(WIN_LAT[0], WIN_LAT[1] + 1, 3)], fill=GRAT, width=3)
    for la in range(-30, 85, 15):
        d.line([P(lo, la) for lo in range(WIN_LON[0], WIN_LON[1] + 1, 3)], fill=GRAT, width=3)
    for r in WORLD + AFRICA + GREEN:
        rr = clip_ring(r)
        if len(rr) > 2:
            d.polygon([P(*c) for c in rr], fill=LAND_D)
    d.line([P(*c) for c in window_ring()], fill=MUTED, width=3)
    rads = []
    for la in CIRCLE_LATS:
        pts = [P(*c) for c in tissot(la)]
        d.polygon(pts, fill=WD.lerp(SEA_D, Y, circles_a), outline=None)
        cx = sum(q[0] for q in pts) / len(pts); cy = sum(q[1] for q in pts) / len(pts)
        rads.append((cx, cy, (max(q[0] for q in pts) - min(q[0] for q in pts)) / 2))
    return rads

def gm_unroll(img, d, t, p, ctx):
    """Central sequence: a window of the globe (orthographic, real coastlines) with three equal yellow circles
    at 0, 30, 60 deg N. On 'flat rectangle' it unrolls into the Mercator rectangle (every point interpolated
    from its globe position to its Mercator position); the circles stay round and grow. Labels 1x / 1.15x / 2x
    across appear on 'up and down'."""
    e = ctx["env"]
    u = WD.ease_io(WD.seg(t, p.get("flat_at", 2.6), p.get("flat_at", 2.6) + 2.4))
    rads = draw_morph(img, d, u, e)
    a = WD.ease_out(WD.seg(t, 0.3, 0.7)) * (1 - WD.seg(u, 0.0, 0.2))
    if a > 0.02:
        WD.label(d, "same size on the globe", (rads[2][0] + rads[2][2], rads[2][1]), (760, 700), e, role="small", color=Y, a=a, maxw=300)
    a2 = WD.ease_out(WD.seg(t, p.get("ud_at", 6.0), p.get("ud_at", 6.0) + 0.4))
    if a2 > 0.02:
        for (cx, cy, rr), txt in zip(rads, ("1×", "1.15×", "2×")):
            WD.T(d, (cx + rr + 70, cy), txt, "label", Y, "mm", maxw=160, a=a2)
        source(d, (540, 1300), "width on the map · scale = 1/cos(latitude)", e, a=a2)
    badge(d, (540, 560), "GLOBE → FLAT MAP · REAL COASTLINES", e)
    return img

def gm_four(img, d, t, p, ctx):
    """Same world continues (cut): the Mercator rectangle. Around the equator circle a small square; around the
    60 deg circle a square twice as wide and tall. Four copies of the small square fly into it (area x4). Then
    a ladder on the right: 70 deg x8.5, 80 deg x33 area, with Greenland's band (60-84 N) bracketed."""
    e = ctx["env"]
    rads = draw_morph(img, d, 1.0, e, circles_a=0.55)
    (x0, y0, r0), _, (x6, y6, r6) = rads
    s0 = 2 * r0; s6 = 2 * r6
    d.rectangle([x0 - r0, y0 - r0, x0 + r0, y0 + r0], outline=Y, width=4)
    d.rectangle([x6 - r6, y6 - r6, x6 + r6, y6 + r6], outline=WHITE, width=4)
    cells = [(x6 - r6, y6 - r6), (x6, y6 - r6), (x6 - r6, y6), (x6, y6)]
    st = p.get("four_at", 2.4)
    for i, (cx, cy) in enumerate(cells):
        k = WD.ease_io(WD.seg(t, 0.6 + 0.35 * i, 1.1 + 0.35 * i))
        if k <= 0:
            continue
        px = x0 - r0 + (cx - (x0 - r0)) * k; py = y0 - r0 + (cy - (y0 - r0)) * k
        d.rectangle([px + 3, py + 3, px + s0 - 3, py + s0 - 3], fill=WD.lerp(SEA_D, Y, 0.85), outline=NAVY, width=2)
    a = WD.ease_out(WD.seg(t, st, st + 0.3))
    if a > 0.02:
        WD.chip(d, (540, y6 + r6 + 40), "2× wide · 2× tall = ×4 area", e, fill=Y, fg=NAVY, role="small", a=a)
    a2 = WD.ease_out(WD.seg(t, p.get("north_at", 4.2), p.get("north_at", 4.2) + 0.4))
    if a2 > 0.02:
        for la, txt in ((70, "70°N · ×8.5 area"), (80, "80°N · ×33 area")):
            yy = MORPH(0, la)[1]
            WD.chip(d, (540, yy), txt, e, fill=WD.lerp(e["bottom"], (6, 24, 40), a2), fg=INK, role="small", a=a2)
        ya, yb = MORPH(0, 84)[1], MORPH(0, 60)[1]
        gx = MORPH(-75, 0)[0] - 26
        d.line([(gx, ya), (gx, yb)], fill=WD.lerp(SEA, Y, a2), width=6)
        WD.T(d, (gx - 14, (ya + yb) / 2), "Greenland", "small", Y, "rm", maxw=200, a=a2)
        source(d, (540, 1300), "area on the map = 1/cos²(latitude)", e, a=a2)
    badge(d, (540, 560), "MERCATOR · HOW MUCH STRETCH", e)
    return img

def gm_slide(img, d, t, p, ctx):
    """Central reveal: Greenland leaves a ghost outline and slides down the Mercator map to the equator over
    Africa, re-projected every frame, so it shrinks as it goes."""
    e = ctx["env"]
    d = paste(img, base_map("main", MAIN))
    africa_outline(d, MAIN, w=5, e=e)
    for r in GREEN:   # ghost of where it was drawn
        poly(d, r, MAIN, fill=None, outline=MUTED, width=3)
    u = WD.ease_io(WD.seg(t, p.get("go_at", 0.6), p.get("go_at", 0.6) + 2.4))
    d = moved_greenland(img, d, MAIN, u, glow_a=60)
    a = WD.ease_out(WD.seg(t, 0.2, 0.5))
    WD.label(d, "drawn up here", MAIN(-30, 80), (600, 670), e, role="small", color=MUTED, a=a * (1 - WD.seg(u, 0.6, 0.9)), maxw=320)
    badge(d, (800, 560), "SAME ISLAND, MOVED", e)
    source(d, (540, 1268), SRC_MAP, e)
    return img

def gm_payoff(img, d, t, p, ctx):
    """Payoff: small Greenland sitting on Africa at the equator, the big ghost up north. Chip 'Africa = 14
    Greenlands' + area source; label 'Mercator: true shapes, wrong sizes'. Slow push in."""
    e = ctx["env"]
    d = paste(img, base_map("main", MAIN))
    africa_outline(d, MAIN, w=5, e=e)
    for r in GREEN:
        poly(d, r, MAIN, fill=None, outline=MUTED, width=3)
    d = moved_greenland(img, d, MAIN, 1.0, glow_a=int(50 + 30 * math.sin(t * 3)))
    a = WD.ease_out(WD.seg(t, 0.2, 0.6))
    if a > 0.02:
        WD.chip(d, (540, 650), "keeps shapes · breaks sizes", e, fill=WD.lerp(e["bottom"], (6, 24, 40), a), fg=INK, role="label", a=a)
    a2 = WD.ease_out(WD.seg(t, p.get("eq_at", 3.0), p.get("eq_at", 3.0) + 0.4))
    if a2 > 0.02:
        WD.chip(d, (540, 1222), "Africa = 14 Greenlands", e, fill=Y, fg=NAVY, role="label", a=a2)
        source(d, (540, 1294), SRC_AREA, e, a=a2)
    z = 1.0 + 0.05 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 560, 980)


# ---------------- cover ----------------
COVER = MercView(240, -10, 560, 84, 640)

def gm_cover(img, d, t, p, ctx):
    """Cover (map_hero): a big Mercator map; yellow Greenland glowing and Africa outlined, the same size."""
    e = ctx["env"]
    d = paste(img, base_map("cover", COVER))
    d = greenland(img, d, COVER, glow_a=110)
    africa_outline(d, COVER, w=7, e=e)
    WD.label(d, "GREENLAND", COVER(-40, 74), (700, 760), e, role="label", color=Y, maxw=300)
    WD.label(d, "AFRICA", COVER(22, 5), (500, 1250), e, role="label", color=WHITE, maxw=260)
    sc = Image.new("RGBA", img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sc)
    for y in range(1530, 1920):   # fade the bottom so the lockup reads
        sd.line([(0, y), (img.size[0], y)], fill=SEA_D + (int(235 * min(1, (y - 1530) / 110)),))
    img.paste(sc, (0, 0), sc)
    return img
