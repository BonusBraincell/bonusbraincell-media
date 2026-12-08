#!/usr/bin/env python3
"""Bonus Braincell · Vox motion kit v1 (2026-12-08).

Engraved-map explainer look, drawn entirely in code (no image model, no stock):
  * off-white paper with grain that "boils" every 3 frames (stop-motion feel)
  * Mercator map from Natural Earth (public domain): hairline water, ripple contours along
    every coast, hatched land, heavy ink coastline, dashed graticule
  * mustard highlight regions with crosshatch, letter-spaced serif place names
  * torn-paper "FIG. 0n" card top-left with a typed-on serif headline
  * ransom-note tiles for key numbers, grayscale paper cutout props with drop shadows,
    yellow typewriter place tags, hand-drawn ink circles, compass rose
  * camera = (lon, lat, span in degrees of longitude across the frame), eased between keys

Canvas 1080x1920 @30 fps (vertical). Everything a scene needs is a function of t.
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy import ndimage

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "assets")

PAPER = (236, 233, 225)
PAPER2 = (244, 242, 236)
INK = (30, 30, 32)
INK2 = (88, 86, 82)
YEL = (229, 174, 38)
YEL2 = (240, 196, 70)
R_EARTH = 6371.0

# ---------------- fonts ----------------
_fc = {}
def font(kind, size):
    key = (kind, size)
    if key in _fc:
        return _fc[key]
    files = {"serif": "Serif.ttf", "serif_b": "Serif.ttf", "serif_sb": "Serif.ttf", "italic": "SerifItalic.ttf",
             "type": "Typewriter.ttf", "mono": "MonoBold.ttf", "anton": "Anton.ttf"}
    f = ImageFont.truetype(os.path.join(A, files[kind]), size)
    try:
        if kind == "serif":
            f.set_variation_by_name("Regular")
        elif kind == "serif_b":
            f.set_variation_by_name("Bold")
        elif kind == "serif_sb":
            f.set_variation_by_name("SemiBold")
        elif kind == "italic":
            f.set_variation_by_name("Italic")
    except Exception:
        pass
    _fc[key] = f
    return f

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease(u):
    u = clamp(u); return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2

def ease_out(u):
    u = clamp(u); return 1 - (1 - u) ** 3

def back(u, s=1.7):
    u = clamp(u) - 1; return 1 + (s + 1) * u ** 3 + s * u ** 2

def seg(t, a, b):
    return clamp((t - a) / max(1e-6, b - a))

def lerp(a, b, u):
    return a + (b - a) * u

# ---------------- projection ----------------
LAT_MAX, LAT_MIN = 84.0, -60.0

def merc(lat):
    lat = max(-85.0, min(85.0, lat))
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

def inv_merc(y):
    return math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2)

# ---------------- geo data ----------------
def _rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []

_geo = {}
def land_polys():
    if "land" not in _geo:
        g = json.load(open(os.path.join(A, "ne_50m_land.geojson")))
        _geo["land"] = [p for f in g["features"] for p in _rings(f["geometry"])]
    return _geo["land"]

def countries():
    if "c" not in _geo:
        _geo["c"] = json.load(open(os.path.join(A, "ne_50m_countries.geojson")))["features"]
    return _geo["c"]

def region(names=None, continent=None):
    """Polygons (list of [outer, holes...] in lon/lat) for countries by NAME/ADMIN, or a whole continent."""
    out = []
    for f in countries():
        p = f["properties"]
        if (names and (p.get("NAME") in names or p.get("ADMIN") in names)) or \
           (continent and p.get("CONTINENT") == continent):
            out += _rings(f["geometry"])
    return out

def true_shape(polys, lon_t, lat_t, src_center=None):
    """Move a shape to (lon_t, lat_t) at TRUE size (sinusoidal equal-area in, equal-area out),
    the way the True Size map works. Returns polygons in lon/lat."""
    if src_center is None:
        pts = np.array([pt for poly in polys for pt in poly[0]])
        src_center = (float(pts[:, 0].mean()), float(pts[:, 1].mean()))
    lc, pc = src_center
    out = []
    for poly in polys:
        newp = []
        for ring in poly:
            r = np.asarray(ring, float)
            x = np.cos(np.radians(r[:, 1])) * (r[:, 0] - lc)       # deg-equivalent east (equal-area)
            y = r[:, 1] - pc
            lat = lat_t + y
            lon = lon_t + x / np.maximum(0.05, np.cos(np.radians(lat)))
            newp.append(np.stack([lon, lat], 1).tolist())
        out.append(newp)
    return out

# ---------------- map texture (level of detail) ----------------
class MapTex:
    """Engraved map rendered once at ppd px per degree of longitude, for a lon/lat box."""
    def __init__(self, ppd, lon0, lon1, lat0, lat1, k=1.0):
        self.ppd, self.lon0, self.lon1, self.lat0, self.lat1 = ppd, lon0, lon1, lat0, lat1
        self.ppr = ppd * 180 / math.pi              # px per radian (Mercator y uses radians)
        self.w = int(round((lon1 - lon0) * ppd))
        self.ytop = merc(lat1)
        self.h = int(round((merc(lat1) - merc(lat0)) * self.ppr))
        self.k = k                                   # line-weight factor (texture px per "design px")
        self.img = self._build()
        self.hl = {}

    def xy(self, lon, lat):
        return (lon - self.lon0) * self.ppd, (self.ytop - merc(lat)) * self.ppr

    def _poly_xy(self, ring):
        r = np.asarray(ring, float)
        lat = np.clip(r[:, 1], -85, 85)
        x = (r[:, 0] - self.lon0) * self.ppd
        y = (self.ytop - np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))) * self.ppr
        return list(zip(x.tolist(), y.tolist()))

    def mask(self, polys):
        m = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(m)
        for poly in polys:
            d.polygon(self._poly_xy(poly[0]), fill=255)
            for hole in poly[1:]:
                d.polygon(self._poly_xy(hole), fill=0)
        return m

    def _build(self):
        k = self.k
        land = np.asarray(self.mask(land_polys())) > 127
        dw = ndimage.distance_transform_edt(~land)      # water: distance to land
        dl = ndimage.distance_transform_edt(land)       # land: distance to water
        self.land = land
        rng = np.random.default_rng(7)
        a = np.zeros(land.shape, np.float32)            # ink coverage 0..1
        yy, xx = np.mgrid[0:land.shape[0], 0:land.shape[1]]
        # water hairlines (horizontal, slight wave) everywhere at sea
        sp = 8.0 * k
        wave = np.sin(xx / (90 * k)) * 1.2 * k
        hl = np.abs(((yy + wave) % sp) - sp / 2) < 0.55 * k
        a = np.where(~land & hl, 0.26, a)
        # ripple contours hugging every coast (water side)
        for r, w_, al in ((5, .9, .75), (10, .8, .6), (16, .75, .5), (24, .7, .38), (34, .65, .26)):
            ring = (~land) & (np.abs(dw - r * k) < w_ * k)
            a = np.maximum(a, np.where(ring, al, 0))
        # calm halo right at the coast: knock out hairlines within 3px of land
        a = np.where((~land) & (dw < 3.2 * k) & (dw > 1.6 * k), 0.0, a)
        # land: diagonal hatch, lighter inland
        sp2 = 9.0 * k
        hatch = np.abs(((xx + yy) % sp2) - sp2 / 2) < 0.5 * k
        a = np.where(land & hatch, 0.20, a)
        # heavy coastline
        coast = land & (dl <= 2.3 * k)
        a = np.where(coast, 0.95, a)
        # paper + ink
        base = np.empty(land.shape + (3,), np.float32)
        base[:] = PAPER
        base[land] = (232, 229, 220)
        fib = ndimage.gaussian_filter(rng.standard_normal(land.shape).astype(np.float32), 1.2) * 4
        base += fib[..., None]
        ink = np.array(INK, np.float32)
        out = base * (1 - a[..., None]) + ink * a[..., None]
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
        # graticule (dashed) every 10 degrees
        d = ImageDraw.Draw(img)
        dash, gap = 14 * k, 9 * k
        for lon in range(-180, 181, 10):
            if self.lon0 <= lon <= self.lon1:
                x, _ = self.xy(lon, 0)
                y = 0
                while y < self.h:
                    d.line([(x, y), (x, min(self.h, y + dash))], fill=(70, 69, 66), width=max(1, int(1.3 * k)))
                    y += dash + gap
        for lat in range(-80, 85, 10):
            if self.lat0 <= lat <= self.lat1:
                _, y = self.xy(0, lat)
                x = 0
                while x < self.w:
                    d.line([(x, y), (min(self.w, x + dash), y)], fill=(70, 69, 66), width=max(1, int(1.3 * k)))
                    x += dash + gap
        return img

    def highlight(self, name, polys, color=YEL):
        """RGBA layer: mustard fill + crosshatch + re-inked coast, for a region."""
        m = np.asarray(self.mask(polys)) > 127
        m &= self.land | True
        k = self.k
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        sp = 7.0 * k
        ch = (np.abs(((xx + yy) % sp) - sp / 2) < 0.45 * k) | (np.abs(((xx - yy) % sp) - sp / 2) < 0.45 * k)
        dl = ndimage.distance_transform_edt(m)
        rgb = np.empty(m.shape + (3,), np.float32); rgb[:] = color
        rgb = np.where(ch[..., None], rgb * 0.72, rgb)
        rgb = np.where((dl <= 2.3 * k)[..., None], np.array(INK, np.float32), rgb)
        alpha = (m * 255).astype(np.uint8)
        lay = Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha]), "RGBA")
        self.hl[name] = lay
        return lay

class Map:
    """Levels of detail + camera. cam = (lon, lat, span_deg_across_width)."""
    def __init__(self, lods):
        self.lods = sorted(lods, key=lambda m: m.ppd)

    def add_highlight(self, name, polys, color=YEL):
        for m in self.lods:
            m.highlight(name, polys, color)

    def _pick(self, ppd, lon, lat, span):
        half_w = span / 2
        vis_lat_top = inv_merc(merc(lat) + (H / 2) / (ppd * 180 / math.pi))
        vis_lat_bot = inv_merc(merc(lat) - (H / 2) / (ppd * 180 / math.pi))
        best = None
        for m in self.lods:
            covers = (m.lon0 <= lon - half_w and lon + half_w <= m.lon1 and
                      m.lat0 <= vis_lat_bot and vis_lat_top <= m.lat1)
            if covers and (best is None or (best.ppd < ppd * 0.85)):
                best = m
        return best or self.lods[0]

    def render(self, cam, layers=()):
        """layers: [(name, alpha 0..1)] highlight layers. Returns (img RGB, proj fn lon,lat -> screen x,y)."""
        lon, lat, span = cam
        ppd = W / span
        m = self._pick(ppd, lon, lat, span)
        s = ppd / m.ppd                                  # screen px per texture px
        cx, cy = m.xy(lon, lat)
        box = (cx - W / 2 / s, cy - H / 2 / s, cx + W / 2 / s, cy + H / 2 / s)
        img = Image.new("RGB", (W, H), PAPER)
        img.paste(m.img.transform((W, H), Image.EXTENT, box, Image.BICUBIC, fillcolor=PAPER))
        for name, al in layers:
            if al <= 0.01 or name not in m.hl:
                continue
            lay = m.hl[name].transform((W, H), Image.EXTENT, box, Image.BICUBIC)
            if al < 1:
                lay.putalpha(lay.getchannel("A").point(lambda v: int(v * al)))
            img.paste(lay, (0, 0), lay)
        ppr = ppd * 180 / math.pi
        y0 = merc(lat)
        def proj(lo, la):
            return W / 2 + (lo - lon) * ppd, H / 2 - (merc(la) - y0) * ppr
        return img, proj

def cam_at(keys, t):
    """keys: [(t, (lon, lat, span))]; eased per segment; span interpolated in log space."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, c0), (t1, c1) in zip(keys, keys[1:]):
        if t <= t1:
            u = ease(seg(t, t0, t1))
            return (lerp(c0[0], c1[0], u), lerp(c0[1], c1[1], u),
                    math.exp(lerp(math.log(c0[2]), math.log(c1[2]), u)))
    return keys[-1][1]

# ---------------- paper finish ----------------
_grain = []
def paper_finish(img, frame):
    """Grain that changes every 3 frames + soft vignette. In-place-ish; returns new image."""
    if not _grain:
        rng = np.random.default_rng(3)
        yy, xx = np.mgrid[0:H, 0:W]
        vig = 1 - 0.10 * (((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .75)) ** 2)
        for i in range(3):
            g = ndimage.gaussian_filter(rng.standard_normal((H, W)).astype(np.float32), 0.7) * 5.0
            _grain.append((g, vig.astype(np.float32)))
    g, vig = _grain[(frame // 3) % 3]
    a = np.asarray(img, np.float32)
    a = a * vig[..., None] + g[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ---------------- paper helpers ----------------
def torn_poly(w, h, rng, jag=5, step=14):
    pts = []
    for x in np.arange(0, w, step):
        pts.append((x, rng.uniform(0, jag)))
    for y in np.arange(0, h, step):
        pts.append((w - rng.uniform(0, jag), y))
    for x in np.arange(w, 0, -step):
        pts.append((x, h - rng.uniform(0, jag)))
    for y in np.arange(h, 0, -step):
        pts.append((rng.uniform(0, jag), y))
    return pts

def paper_sprite(w, h, fill=PAPER2, seed=0, jag=5, shadow=True, grain=True):
    """Torn-edged paper rectangle as RGBA (with soft drop shadow baked in, offset +8,+10)."""
    rng = np.random.default_rng(seed)
    pad = 30
    spr = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    poly = [(x + pad, y + pad) for x, y in torn_poly(w, h, rng, jag)]
    if shadow:
        sh = Image.new("L", spr.size, 0)
        ImageDraw.Draw(sh).polygon([(x + 7, y + 10) for x, y in poly], fill=95)
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        spr.paste((20, 18, 15, 255), (0, 0), sh)
    body = Image.new("L", spr.size, 0)
    ImageDraw.Draw(body).polygon(poly, fill=255)
    col = Image.new("RGBA", spr.size, fill + (255,))
    if grain:
        n = (np.random.default_rng(seed + 1).standard_normal((spr.size[1], spr.size[0])) * 4).astype(np.float32)
        arr = np.asarray(col, np.float32)
        arr[..., :3] += ndimage.gaussian_filter(n, 0.8)[..., None]
        col = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    spr.paste(col, (0, 0), body)
    return spr, pad

def paste_rot(img, spr, cx, cy, angle=0.0, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    s = spr
    if scale != 1.0:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if angle:
        s = s.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        s = s.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(s, (int(cx - s.width / 2), int(cy - s.height / 2)), s)

# ---------------- type ----------------
def spaced(d, xy, text, f, fill, spacing=0.35, anchor="mm", alpha=1.0, img=None):
    """Letter-spaced caps (map labels)."""
    ws = [d.textlength(c, font=f) for c in text]
    gap = f.size * spacing
    total = sum(ws) + gap * (len(text) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    col = fill if alpha >= 1 else tuple(int(PAPER[i] + (fill[i] - PAPER[i]) * alpha) for i in range(3))
    for c, w_ in zip(text, ws):
        d.text((x, y), c, font=f, fill=col, anchor="l" + anchor[1])
        x += w_ + gap
    return total

def place_label(img, proj, lon, lat, text, size=30, alpha=1.0, italic=False, spacing=0.38, color=INK2):
    if alpha <= 0.01:
        return
    x, y = proj(lon, lat)
    d = ImageDraw.Draw(img)
    f = font("italic" if italic else "serif", size)
    spaced(d, (x, y), text, f, color, spacing, alpha=alpha)

def tag(img, x, y, text, alpha=1.0, size=26, anchor="lm", seed=0):
    """Yellow typewriter tag (like 'WASHINGTON')."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(img)
    f = font("type", size)
    tw = d.textlength(text, font=f)
    w_, h_ = int(tw + size * 0.9), int(size * 1.45)
    spr, pad = paper_sprite(w_, h_, fill=YEL2, seed=seed + 11, jag=2.5, shadow=False, grain=False)
    ImageDraw.Draw(spr).text((pad + w_ / 2, pad + h_ / 2 + 1), text, font=f, fill=INK, anchor="mm")
    cx = x + (w_ / 2 if anchor[0] == "l" else (-w_ / 2 if anchor[0] == "r" else 0))
    paste_rot(img, spr, cx, y, angle=0, alpha=alpha)

def ink_circle(img, cx, cy, rx, ry, u, width=4, seed=0):
    """Hand-drawn ellipse, drawn on progressively (u 0..1), slightly overshooting."""
    if u <= 0.01:
        return
    rng = random.Random(seed)
    d = ImageDraw.Draw(img)
    a0 = rng.uniform(0, 2 * math.pi)
    n = int(80 * u) + 2
    span = 2 * math.pi * 1.12 * u
    pts = []
    for i in range(n):
        a = a0 + span * i / (n - 1)
        wob = 1 + 0.03 * math.sin(a * 3 + seed) + 0.02 * (i / n)
        pts.append((cx + rx * wob * math.cos(a), cy + ry * wob * math.sin(a)))
    d.line(pts, fill=INK, width=width, joint="curve")

def dashed_line(d, p0, p1, u=1.0, dash=18, gap=11, fill=INK, width=4):
    x0, y0 = p0; x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0) * u
    if L <= 0:
        return
    ux, uy = (x1 - x0) / max(1e-6, math.hypot(x1 - x0, y1 - y0)), (y1 - y0) / max(1e-6, math.hypot(x1 - x0, y1 - y0))
    s = 0
    while s < L:
        e = min(L, s + dash)
        d.line([(x0 + ux * s, y0 + uy * s), (x0 + ux * e, y0 + uy * e)], fill=fill, width=width)
        s += dash + gap

# ---------------- FIG card ----------------
_cards = {}
def fig_card(img, n, text, t_in, t, x=56, y=250, w=640, size=66, type_speed=24.0):
    """Torn card, top-left: yellow 'FIG. 0n' tab + serif headline typed on from t_in (chars/s)."""
    key = (w, n)
    lines = text.split("\n")
    h = int(64 + size * 1.12 * len(lines) + 34)
    if (key, h) not in _cards:
        spr, pad = paper_sprite(w, h, fill=(241, 239, 233), seed=40 + n, jag=6)
        _cards[(key, h)] = (spr, pad)
    spr, pad = _cards[(key, h)]
    c = spr.copy()
    d = ImageDraw.Draw(c)
    ft = font("mono", 24)
    lab = f"FIG. {n:02d}"
    tw = d.textlength(lab, font=ft)
    d.rectangle([pad + 22, pad + 18, pad + 22 + tw + 18, pad + 50], fill=YEL2)
    d.text((pad + 31, pad + 34), lab, font=ft, fill=INK, anchor="lm")
    nshow = int(max(0, t - t_in) * type_speed)
    f = font("serif", size)
    yy = pad + 66
    left = nshow
    for ln in lines:
        part = ln[:max(0, left)]
        left -= len(ln)
        d.text((pad + 30, yy), part, font=f, fill=INK, anchor="la")
        yy += size * 1.12
    img.paste(c, (x - pad, y - pad), c)
    return h

# ---------------- ransom-note tiles ----------------
def ransom(img, text, cx, cy, t, t_in, size=120, seed=0, stagger=0.06, max_w=980):
    """Cut-out letters on black / paper / yellow tiles, popping in one by one."""
    rng = random.Random(seed)
    d0 = ImageDraw.Draw(img)
    styles = []
    for i, ch in enumerate(text):
        bg = rng.choice(["ink", "paper", "ink", "yel", "paper"])
        fk = rng.choice(["anton", "serif_b", "type", "mono", "anton"])
        styles.append((ch, bg, fk, rng.uniform(-7, 7), rng.uniform(0.86, 1.08), rng.uniform(-10, 10)))
    tiles, widths = [], []
    for i, (ch, bg, fk, ang, sc, dy) in enumerate(styles):
        if ch == " ":
            tiles.append(None); widths.append(size * 0.35); continue
        f = font(fk, int(size * sc * (0.95 if fk == "anton" else 0.82)))
        tw = d0.textlength(ch, font=f)
        w_, h_ = int(max(tw + size * 0.28, size * 0.62)), int(size * 1.08 * sc)
        fill = {"ink": (22, 22, 24), "paper": (247, 245, 239), "yel": YEL2}[bg]
        tc = {"ink": (246, 244, 238), "paper": (22, 22, 24), "yel": (22, 22, 24)}[bg]
        if bg == "ink" and rng.random() < 0.35:
            tc = YEL2
        spr, pad = paper_sprite(w_, h_, fill=fill, seed=seed * 31 + i, jag=4, shadow=True, grain=bg != "ink")
        ImageDraw.Draw(spr).text((pad + w_ / 2, pad + h_ / 2), ch, font=f, fill=tc, anchor="mm")
        tiles.append((spr, ang, dy)); widths.append(w_ + 6)
    total = sum(widths)
    scale = min(1.0, max_w / max(1, total))
    x = cx - total * scale / 2
    k = 0
    for i, tl in enumerate(tiles):
        w_ = widths[i] * scale
        if tl is not None:
            spr, ang, dy = tl
            u = seg(t, t_in + k * stagger, t_in + k * stagger + 0.22)
            if u > 0:
                paste_rot(img, spr, x + w_ / 2, cy + dy * scale, ang, scale * back(u) , alpha=min(1, u * 3))
            k += 1
        x += w_

# ---------------- compass rose ----------------
def compass(img, cx, cy, r, alpha=1.0, needle=None):
    if alpha <= 0.01:
        return
    lay = Image.new("RGBA", (int(r * 2.6), int(r * 2.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = r * 1.3
    col = INK + (int(255 * alpha * 0.85),)
    d.ellipse([c - r * .55, c - r * .55, c + r * .55, c + r * .55], outline=col, width=2)
    for i in range(16):
        a = i * math.pi / 8
        L = r if i % 4 == 0 else (r * .7 if i % 2 == 0 else r * .45)
        w_ = r * (0.13 if i % 4 == 0 else 0.08)
        tip = (c + L * math.sin(a), c - L * math.cos(a))
        l = (c + w_ * math.sin(a - math.pi / 2), c - w_ * math.cos(a - math.pi / 2))
        rr = (c + w_ * math.sin(a + math.pi / 2), c - w_ * math.cos(a + math.pi / 2))
        d.polygon([tip, l, (c, c)], fill=col)
        d.polygon([tip, rr, (c, c)], outline=col, fill=(PAPER2 + (int(255 * alpha),)))
    if needle is not None:
        a = math.radians(needle)
        d.line([(c, c), (c + r * 1.05 * math.sin(a), c - r * 1.05 * math.cos(a))], fill=YEL + (int(255 * alpha),), width=7)
    f = font("serif_b", int(r * 0.32))
    d.text((c, c - r * 1.18), "N", font=f, fill=col, anchor="mm")
    img.paste(lay, (int(cx - c), int(cy - c)), lay)

# ---------------- grayscale cutouts drawn in code ----------------
def cut_ship(scale=1.0, seed=5):
    """Paper cutout of a sailing ship (generic carrack), grayscale with white rim."""
    s = scale
    w, h = int(260 * s), int(250 * s)
    lay = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    o = 30
    def P(pts): return [(o + x * s, o + y * s) for x, y in pts]
    hull = P([(10, 170), (250, 170), (225, 225), (40, 225)])
    sails = [P([(60, 40), (115, 40), (120, 150), (55, 150)]), P([(135, 20), (195, 20), (200, 150), (130, 150)]),
             P([(205, 70), (245, 160), (205, 160)])]
    masts = [P([(86, 15), (90, 15), (90, 170), (86, 170)]), P([(163, 0), (167, 0), (167, 170), (163, 170)])]
    shape = Image.new("L", lay.size, 0)
    sd = ImageDraw.Draw(shape)
    for poly in [hull] + sails + masts:
        sd.polygon(poly, fill=255)
    rim = shape.filter(ImageFilter.MaxFilter(9))
    sh = rim.filter(ImageFilter.GaussianBlur(7))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), sh)
    out.paste((248, 246, 240, 255), (0, 0), rim)
    d = ImageDraw.Draw(out)
    d.polygon(hull, fill=(70, 66, 62)); d.line(hull + [hull[0]], fill=INK, width=3)
    for i in range(3):
        d.line(P([(30, 185 + i * 12), (238, 185 + i * 12)]), fill=(120, 116, 110), width=2)
    for sp in sails:
        d.polygon(sp, fill=(222, 218, 210)); d.line(sp + [sp[0]], fill=INK, width=3)
    for mp in masts:
        d.polygon(mp, fill=INK)
    return out

def cut_square(side, fill=YEL2, seed=3, label=None):
    spr, pad = paper_sprite(int(side), int(side), fill=fill, seed=seed, jag=3)
    if label:
        f = font("type", max(14, int(side * 0.16)))
        ImageDraw.Draw(spr).text((pad + side / 2, pad + side / 2), label, font=f, fill=INK, anchor="mm")
    return spr

def cutout_poly(img, proj, polys, fill=YEL2, alpha=1.0, outline=INK, shadow=True, rim=6, hatch=True):
    """A region drawn as a paper cutout on top of the map (screen space), e.g. a moved Greenland."""
    if alpha <= 0.01:
        return
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    for poly in polys:
        md.polygon([proj(lo, la) for lo, la in poly[0]], fill=255)
    bb = m.getbbox()
    if not bb:
        return
    x0, y0, x1, y1 = max(0, bb[0] - 40), max(0, bb[1] - 40), min(W, bb[2] + 40), min(H, bb[3] + 40)
    mc = m.crop((x0, y0, x1, y1))
    r = mc.filter(ImageFilter.MaxFilter(rim * 2 + 1)) if rim else mc
    lay = Image.new("RGBA", mc.size, (0, 0, 0, 0))
    if shadow:
        sh = r.filter(ImageFilter.GaussianBlur(8))
        lay.paste((20, 18, 15, 120), (7, 10), sh)
    lay.paste((248, 246, 240, 255), (0, 0), r)
    body = Image.new("RGBA", mc.size, fill + (255,))
    if hatch:
        bd = ImageDraw.Draw(body)
        for k in range(-mc.size[1], mc.size[0], 9):
            bd.line([(k, 0), (k + mc.size[1], mc.size[1])], fill=tuple(int(c * .78) for c in fill), width=1)
    lay.paste(body, (0, 0), mc)
    edge = ImageChops.subtract(mc, mc.filter(ImageFilter.MinFilter(5)))
    lay.paste(outline + (255,), (0, 0), edge)
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(lay, (x0, y0), lay)

# ---------------- captions ----------------
def balance2(text, f, d, maxw=900):
    words = text.split()
    if d.textlength(text, font=f) <= maxw * 0.62 or len(words) < 3:
        return [text]
    best, bi = 1e9, 1
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        la, lb = d.textlength(a, font=f), d.textlength(b, font=f)
        if max(la, lb) > maxw:
            continue
        sc = abs(la - lb) + (400 if len(words[i:]) == 1 or i == 1 else 0)
        if sc < best:
            best, bi = sc, i
    return [" ".join(words[:bi]), " ".join(words[bi:])]

def caption(img, text, y=1430, alpha=1.0):
    """Two balanced lines, serif semibold ink on a cream paper strip (inside platform safe zone)."""
    if not text or alpha <= 0.01:
        return
    d = ImageDraw.Draw(img)
    f = font("serif_sb", 58)
    lines = balance2(text, f, d)
    lw = max(d.textlength(l, font=f) for l in lines)
    w_, h_ = int(lw + 64), int(len(lines) * 70 + 34)
    key = ("cap", w_ // 20, len(lines))
    if key not in _cards:
        _cards[key] = paper_sprite((w_ // 20 + 1) * 20, h_, fill=(246, 244, 238), seed=hash(key) % 997, jag=4)
    spr, pad = _cards[key]
    c = spr.copy()
    cd = ImageDraw.Draw(c)
    cw = c.width
    for i, l in enumerate(lines):
        cd.text((cw / 2, pad + 17 + 35 + i * 70), l, font=f, fill=INK, anchor="mm")
    paste_rot(img, c, W / 2, y + h_ / 2, 0, 1.0, alpha)

def chrome_handle(img, alpha=0.8):
    d = ImageDraw.Draw(img)
    f = font("mono", 24)
    d.text((W - 60, 1660), "@bonusbraincell", font=f, fill=INK2, anchor="rm")
