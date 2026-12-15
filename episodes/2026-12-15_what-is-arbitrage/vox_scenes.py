#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
BB-20261215-041 'What is arbitrage, and why does it keep prices honest?' (Vox map, North Atlantic).
Usage: python3 vox_scenes.py path/to/spec.json OUT_DIR [--stills]"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "templates", "vox"))
sys.path.insert(0, os.path.join(REPO, "templates"))
import vox as V
from vox import W, H, FPS, ease, ease_out, seg, lerp, back

SPEC_PATH = sys.argv[1]
OUT = sys.argv[2]
STILLS = "--stills" in sys.argv
os.makedirs(OUT, exist_ok=True)
SPEC = json.load(open(SPEC_PATH))
import render_episode as RE
VOICE = RE.narrator_for(SPEC)[0]   # approved-roster rotation from templates/voices.json (never hardcode)
COVER_HOLD = 0.6
LEAD, TAIL = 0.15, 0.32
SPEED_K = 1.0               # keep 1.0 (house length 35-50 s). The 2026-12-07 pilot used 0.90 + holds to reach 63.6 s.
HOLD = {}                   # optional extra visual beats after a scene's narration, e.g. {1: 0.8}

# ---------- narration ----------
def narrate():
    import render_episode as RE
    from kokoro_onnx import Kokoro
    kk = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
    info = []
    for i, sc in enumerate(SPEC["scenes"]):
        p = os.path.join(OUT, f"vo_{i}.wav")
        if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(__file__) - 1e9:
            rng = np.random.default_rng(1000 + i)
            RE.tts_scene(RE.clean_tts(sc["tts"]), VOICE, float(sc.get("speed", 1.05)) * SPEED_K, p, kk, rng, {})
        with wave.open(p) as w:
            d = w.getnframes() / w.getframerate()
        info.append(d)
    return info

VO = narrate()
DUR = [LEAD + d + TAIL + HOLD.get(i, 0) for i, d in enumerate(VO)]
START = []
acc = COVER_HOLD
for d in DUR:
    START.append(acc); acc += d
TOTAL = acc
print("scene durations", [round(d, 2) for d in DUR], "total", round(TOTAL, 2))

# phrase timing: '|' phrases spread over speech by character weight
PH = []
for i, sc in enumerate(SPEC["scenes"]):
    parts = [p.strip() for p in sc["caption"].split("|")]
    wts = [len(p) + 6 for p in parts]
    tot = sum(wts); t = LEAD; out = []
    for p, w_ in zip(parts, wts):
        out.append((t, p)); t += VO[i] * w_ / tot
    PH.append(out)

def cue(i, k):
    return PH[i][min(k, len(PH[i]) - 1)][0]

def cap_chunks(i):
    """Group phrases into on-screen captions of <= ~30 chars (two balanced lines)."""
    ch, cur, t0 = [], "", None
    for t, p in PH[i]:
        if cur and len(cur) + 1 + len(p) > 30:
            ch.append((t0, cur)); cur, t0 = p, t
        else:
            cur = (cur + " " + p).strip(); t0 = t if t0 is None else t0
    ch.append((t0, cur))
    return ch
CAPS = [cap_chunks(i) for i in range(len(PH))]


# ---------- map ----------
L0 = V.MapTex(8, -180, 180, -60, 84, k=1.0)
L1 = V.MapTex(20, -110, 30, 10, 75, k=1.45)
M = V.Map([L0, L1])
M.add_highlight("usa", V.region(names=["United States of America"]))
M.add_highlight("uk", V.region(names=["United Kingdom"]))
NY = (-74.0, 40.7)
LIV = (-3.0, 53.4)
VAL = (-10.3, 51.9)     # Valentia, Ireland (1866 cable)
HC = (-53.4, 47.9)      # Heart's Content, Newfoundland
WIDE = (-38, 47, 112)
CITY = (-38, 46.5, 115)

# ---------- props ----------
def bale(scale=1.0, seed=0):
    w, h = int(150 * scale), int(105 * scale)
    spr, pad = V.paper_sprite(w, h, fill=(238, 235, 226), seed=60 + seed, jag=4)
    d = ImageDraw.Draw(spr)
    for k in range(1, 4):
        x = pad + w * k / 4
        d.line([(x, pad + 4), (x, pad + h - 4)], fill=V.INK2, width=max(2, int(5 * scale)))
    rng = np.random.default_rng(seed)
    for _ in range(26):
        x, y = pad + rng.uniform(8, w - 8), pad + rng.uniform(8, h - 8)
        r = rng.uniform(2, 5) * scale
        d.ellipse([x - r, y - r, x + r, y + r], fill=(205, 200, 190))
    d.rectangle([pad, pad, pad + w, pad + h], outline=V.INK, width=3)
    return spr

def crate(scale=1.0, seed=0):
    w = h = int(110 * scale)
    spr, pad = V.paper_sprite(w, h, fill=(214, 208, 196), seed=70 + seed, jag=3)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad, pad, pad + w, pad + h], outline=V.INK, width=4)
    d.line([(pad, pad), (pad + w, pad + h)], fill=V.INK2, width=4)
    d.line([(pad + w, pad), (pad, pad + h)], fill=V.INK2, width=4)
    return spr

def latte(scale=1.0):
    w, h = int(150 * scale), int(190 * scale)
    lay = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    o = 40
    sh = Image.new("L", lay.size, 0)
    sd = ImageDraw.Draw(sh)
    cup = [(o + 10, o + 30), (o + w - 10, o + 30), (o + w - 30, o + h), (o + 30, o + h)]
    sd.polygon(cup, fill=255); sd.rectangle([o, o + 10, o + w, o + 34], fill=255)
    rim = sh.filter(ImageFilter.MaxFilter(9))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), rim.filter(ImageFilter.GaussianBlur(7)))
    out.paste((248, 246, 240, 255), (0, 0), rim)
    d = ImageDraw.Draw(out)
    d.polygon(cup, fill=(232, 228, 218)); d.line(cup + [cup[0]], fill=V.INK, width=3)
    d.rectangle([o, o + 10, o + w, o + 34], fill=(70, 66, 62), outline=V.INK, width=3)
    d.rectangle([o + 22, o + 80, o + w - 22, o + 130], fill=(150, 146, 140))
    return out

from PIL import ImageFilter
BALE = bale(1.0, 1); BALE2 = bale(1.0, 2); SHIP = V.cut_ship(0.62)
CRATE = [crate(0.8, k) for k in range(3)]
LATTE = latte(1.0)

def city(img, P, ll, name, alpha=1.0, dx=18, dy=-34, anchor="lm", seed=0):
    x, y = P(*ll)
    d = ImageDraw.Draw(img)
    if alpha > 0.05:
        d.ellipse([x - 10, y - 10, x + 10, y + 10], fill=V.INK)
        V.tag(img, x + dx, y + dy, name, alpha=alpha, anchor=anchor, seed=seed, size=28)
    return x, y

def column(img, x, ybase, h, fill, label, alpha=1.0, w=120, seed=0):
    """Paper price column standing on ybase (illustrative)."""
    if alpha <= 0.01 or h < 4:
        return
    spr, pad = V.paper_sprite(w, int(h), fill=fill, seed=80 + seed, jag=3)
    ImageDraw.Draw(spr).rectangle([pad, pad, pad + w, pad + int(h)], outline=V.INK, width=3)
    V.paste_rot(img, spr, x, ybase - h / 2, 0, 1.0, alpha)
    d = ImageDraw.Draw(img)
    V.spaced(d, (x, ybase + 34), label, V.font("serif_sb", 28), V.INK, alpha=alpha, img=img)

def veil(img, a):
    if a <= 0:
        return img
    return Image.blend(img, Image.new("RGB", (W, H), V.PAPER), a)

# ---------- scenes ----------
def s0(img_t, t):
    i = 0
    cam = V.cam_at([(0, WIDE), (DUR[i], CITY)], t)
    img, P = M.render(cam, [("usa", 1), ("uk", 1)])
    V.place_label(img, P, -40, 38, "ATLANTIC  OCEAN", 26, italic=True)
    nx, ny = city(img, P, NY, "NEW YORK", dx=0, dy=60, anchor="mm", seed=1)
    lx, ly = city(img, P, LIV, "LIVERPOOL", dx=0, dy=-60, anchor="mm", seed=2)
    u1 = ease_out(seg(t, cue(i, 1), cue(i, 1) + .35)); u2 = ease_out(seg(t, cue(i, 2), cue(i, 2) + .35))
    V.paste_rot(img, BALE, nx + 40, ny - 130, -4, 0.9 * u1 + 0.01, u1)
    V.paste_rot(img, BALE2, lx - 60, ly + 120, 5, 0.9 * u2 + 0.01, u2)
    V.tag(img, nx + 40, ny - 215, "CHEAPER", alpha=u1, anchor="mm", seed=3)
    V.tag(img, lx - 60, ly + 210, "PRICIER", alpha=u2, anchor="mm", seed=4)
    V.tag(img, W - 60, 1340, "EXAMPLE", alpha=u1, anchor="rm", size=22, seed=5)
    V.fig_card(img, 1, "Same cotton,\ntwo prices", 0, t)
    V.ransom(img, "EASY PROFIT?", W / 2, 1240, t, cue(i, 3), size=104, seed=6)
    return img

def s1(img_t, t):
    i = 1
    cam = V.cam_at([(0, CITY), (DUR[i], (-38, 47, 108))], t)
    img, P = M.render(cam, [("usa", 1), ("uk", 1)])
    nx, ny = city(img, P, NY, "NEW YORK", dx=0, dy=60, anchor="mm", seed=1)
    lx, ly = city(img, P, LIV, "LIVERPOOL", dx=0, dy=-60, anchor="mm", seed=2)
    d = ImageDraw.Draw(img)
    u = ease(seg(t, cue(i, 3), cue(i, 4) + .6))
    V.dashed_line(d, (nx, ny), (lx, ly), ease(seg(t, 0.1, 0.9)), width=5)
    sx, sy = lerp(nx, lx, u), lerp(ny, ly, u)
    V.paste_rot(img, SHIP, sx, sy - 70 + math.sin(t * 5) * 4, math.sin(t * 3) * 3, 1.0)
    V.tag(img, nx, ny + 120, "BUY", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)), anchor="mm", seed=7, size=34)
    V.tag(img, lx, ly - 125, "SELL", alpha=ease(seg(t, cue(i, 4), cue(i, 4) + .3)), anchor="mm", seed=8, size=34)
    V.fig_card(img, 2, "Buy here,\nsell there", 0.1, t)
    V.ransom(img, "ARBITRAGE", W / 2, 1250, t, cue(i, 2), size=112, seed=9)
    return img

COLX = (300, 780); BASE = 1240; LOW, HIGH = 300, 620
def prices(t, i, a, b):
    u = ease(seg(t, a, b))
    mid_lo, mid_hi = 430, 490          # converge to a small residual gap
    return lerp(LOW, mid_lo, u), lerp(HIGH, mid_hi, u), u

def s2(img_t, t):
    i = 2
    cam = V.cam_at([(0, (-38, 47, 108)), (DUR[i], (-38, 47, 100))], t)
    img, P = M.render(cam, [("usa", 1), ("uk", 1)])
    img = veil(img, 0.55 * ease(seg(t, 0, .5)))
    hn = lerp(LOW, 400, ease(seg(t, cue(i, 0) + .2, cue(i, 1) + .5)))
    hl = lerp(HIGH, 520, ease(seg(t, cue(i, 2) + .2, cue(i, 3) + .5)))
    column(img, COLX[0], BASE, hn, (238, 235, 226), "NEW YORK", seed=1)
    column(img, COLX[1], BASE, hl, V.YEL2, "LIVERPOOL", seed=2)
    d = ImageDraw.Draw(img)
    a1 = ease(seg(t, cue(i, 0), cue(i, 0) + .3)); a2 = ease(seg(t, cue(i, 2), cue(i, 2) + .3))
    if a1 > .05:
        V.tag(img, COLX[0], BASE - hn - 60, "UP", alpha=a1, anchor="mm", seed=10, size=34)
    if a2 > .05:
        V.tag(img, COLX[1], BASE - hl - 60, "DOWN", alpha=a2, anchor="mm", seed=11, size=34)
    V.tag(img, W - 60, 1340, "ILLUSTRATIVE", alpha=1, anchor="rm", size=22, seed=12)
    V.fig_card(img, 3, "Prices meet", 0.1, t)
    return img

def s3(img_t, t):
    i = 3
    cam = (-38, 47, 100)
    img, P = M.render(cam, [("usa", 1), ("uk", 1)])
    img = veil(img, 0.55)
    u = ease(seg(t, 0.1, cue(i, 1) + .4))
    hn = lerp(400, 520, u); hl = lerp(520, 560, u)
    column(img, COLX[0], BASE, hn, (238, 235, 226), "NEW YORK", seed=1)
    column(img, COLX[1], BASE, hl, V.YEL2, "LIVERPOOL", seed=2)
    d = ImageDraw.Draw(img)
    ytop_n, ytop_l = BASE - hn, BASE - hl
    # gap bracket between the column tops
    gx = W / 2
    d.line([(COLX[0] + 60, ytop_n), (COLX[1] - 60, ytop_n)], fill=V.INK2, width=3)
    d.line([(COLX[0] + 60, ytop_l), (COLX[1] - 60, ytop_l)], fill=V.INK2, width=3)
    d.rectangle([gx - 50, ytop_l, gx + 50, ytop_n], fill=(150, 146, 140), outline=V.INK, width=3)
    V.tag(img, gx + 80, (ytop_l + ytop_n) / 2, "GAP", alpha=1 - ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="lm", seed=13)
    V.tag(img, gx, ytop_l - 70, "SHIPPING + FEES", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)), anchor="mm", seed=14, size=30)
    V.tag(img, W - 60, 1340, "ILLUSTRATIVE", alpha=1, anchor="rm", size=22, seed=12)
    V.fig_card(img, 4, "What's left", 0.1, t)
    return img

def s4(img_t, t):
    i = 4
    cam = V.cam_at([(0, (-38, 47, 108)), (DUR[i], (-38, 47, 118))], t)
    img, P = M.render(cam, [("usa", 1), ("uk", 1)])
    nx, ny = city(img, P, NY, "NEW YORK", dx=0, dy=60, anchor="mm", seed=1)
    lx, ly = city(img, P, LIV, "LIVERPOOL", dx=0, dy=-60, anchor="mm", seed=2)
    d = ImageDraw.Draw(img)
    V.dashed_line(d, (lx, ly), (nx, ny), 1, width=4)
    u = seg(t, cue(i, 3), DUR[i] - .3)
    sx, sy = lerp(lx, nx, u), lerp(ly, ny, u)
    V.paste_rot(img, SHIP, sx, sy - 70 + math.sin(t * 4) * 4, math.sin(t * 2.5) * 3, 1.0)
    # little newspaper on board
    V.tag(img, sx, sy - 165, "PRICE NEWS", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)), anchor="mm", seed=15, size=22)
    day = 1 + int(9 * u)
    if t > cue(i, 3):
        V.tag(img, W / 2, 1300, f"DAY {day}", alpha=1, anchor="mm", seed=16, size=40)
    if t < cue(i, 4) - .05:
        V.ransom(img, "1860s", W / 2, 1180, t, cue(i, 2), size=110, seed=17)
    if t > cue(i, 5) - .05:
        V.ransom(img, "10 DAYS", W / 2, 1180, t, cue(i, 5), size=110, seed=18)
    V.fig_card(img, 5, "News by boat", 0.1, t)
    return img

def s5(img_t, t):
    i = 5
    cam = V.cam_at([(0, (-38, 47, 118)), (1.2, (-31, 50, 84)), (DUR[i], (-31, 50, 80))], t)
    img, P = M.render(cam, [("usa", .5), ("uk", .5)])
    a, b = P(*VAL), P(*HC)
    d = ImageDraw.Draw(img)
    u = ease(seg(t, cue(i, 1), cue(i, 2) + .6))
    if u > 0:
        ex, ey = lerp(a[0], b[0], u), lerp(a[1], b[1], u)
        d.line([a, (ex, ey)], fill=V.INK, width=12)
        d.line([a, (ex, ey)], fill=V.YEL, width=7)
    for c in (a, b):
        d.ellipse([c[0] - 10, c[1] - 10, c[0] + 10, c[1] + 10], fill=V.INK)
    V.tag(img, a[0] - 10, a[1] - 46, "IRELAND", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="rm", seed=19)
    V.tag(img, b[0] - 20, b[1] + 56, "NEWFOUNDLAND", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)), anchor="lm", seed=20)
    if t > cue(i, 3):
        for k in range(3):
            q = ((t - cue(i, 3)) * 1.6 + k / 3) % 1
            px, py = lerp(b[0], a[0], q), lerp(b[1], a[1], q)
            d.ellipse([px - 14, py - 14, px + 14, py + 14], fill=V.PAPER2, outline=V.INK, width=4)
    V.tag(img, W / 2, 1330, "1866 CABLE · LANDING POINTS", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", seed=21, size=24)
    V.ransom(img, "1866", W / 2, 1150, t, cue(i, 0), size=130, seed=22)
    V.fig_card(img, 6, "News by wire", 0.1, t)
    return img

# illustrative gap series (shape only): wild before, smaller and calmer after
_rng = np.random.default_rng(11)
SERIES = []
for k in range(80):
    if k < 40:
        v = 0.55 + 0.32 * math.sin(k * 0.9) * (0.6 + 0.4 * math.sin(k * 0.23)) + _rng.normal(0, 0.12)
    else:
        v = 0.28 + 0.06 * math.sin(k * 1.1) + _rng.normal(0, 0.03)
    SERIES.append(v)

def s6(img_t, t):
    i = 6
    img, P = M.render((-31, 50, 80), [("usa", .5), ("uk", .5)])
    img = veil(img, 0.5)
    cw, ch = 900, 540
    spr, pad = V.paper_sprite(cw, ch, fill=(246, 244, 238), seed=91, jag=5)
    cd = ImageDraw.Draw(spr)
    x0, x1, yb, yt = pad + 70, pad + cw - 40, pad + ch - 90, pad + 70
    cd.line([(x0, yt), (x0, yb), (x1, yb)], fill=V.INK, width=4)
    xm = lerp(x0, x1, 0.5)
    for yy in range(int(yt), int(yb), 26):
        cd.line([(xm, yy), (xm, yy + 13)], fill=V.INK2, width=3)
    fz = V.font("mono", 26)
    cd.text((xm, yb + 36), "1866", font=fz, fill=V.INK, anchor="mm")
    cd.text((lerp(x0, xm, .5), yb + 36), "BEFORE", font=fz, fill=V.INK2, anchor="mm")
    cd.text((lerp(xm, x1, .5), yb + 36), "AFTER", font=fz, fill=V.INK2, anchor="mm")
    cd.text((x0 - 14, yt - 30), "PRICE GAP", font=V.font("mono", 22), fill=V.INK2, anchor="la")
    u = ease(seg(t, 0.2, cue(i, 2) + .3))
    n = max(2, int(len(SERIES) * u))
    pts = [(lerp(x0, x1, k / (len(SERIES) - 1)), lerp(yb, yt, min(1, max(0, SERIES[k])))) for k in range(n)]
    cd.line(pts[:41], fill=V.INK, width=5, joint="curve")
    if n > 40:
        cd.line(pts[40:], fill=V.YEL, width=7, joint="curve")
    V.paste_rot(img, spr, W / 2, 800, -1, 1.0)
    V.tag(img, W / 2, 1140, "ILLUSTRATIVE SHAPE · STEINWENDER, AER 2018", alpha=1, anchor="mm", size=22, seed=23)
    if t > cue(i, 1):
        V.ransom(img, "SMALLER", 265, 1255, t, cue(i, 1), size=72, seed=24)
    if t > cue(i, 2):
        V.ransom(img, "STEADIER", 790, 1255, t, cue(i, 2), size=72, seed=25)
    V.fig_card(img, 7, "After the cable", 0.1, t)
    return img

def s7(img_t, t):
    i = 7
    cam = V.cam_at([(0, (-31, 50, 80)), (1.3, (-20, 30, 230)), (DUR[i], (-18, 30, 215))], t)
    img, P = M.render(cam)
    pts = [(-95, 40), (15, 50), (110, 30)]
    tgt = (W / 2, 840)
    u = ease(seg(t, cue(i, 1), cue(i, 2) + .4))
    for k, ll in enumerate(pts):
        x, y = P(*ll)
        cx, cy = lerp(x, tgt[0] + (k - 1) * 120, u), lerp(y, tgt[1] - 60, u)
        V.paste_rot(img, CRATE[k], cx, cy, (k - 1) * 6, 1.0, ease_out(seg(t, cue(i, 1) - .3, cue(i, 1))))
    V.tag(img, W / 2, 760 - 90, "ONE PRICE", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)), anchor="mm", seed=26, size=34)
    la = ease_out(seg(t, cue(i, 3), cue(i, 3) + .35))
    V.paste_rot(img, LATTE, 820, 1110, 4, 0.9 * la + 0.01, la)
    V.tag(img, 820, 1260, "STAYS LOCAL", alpha=ease(seg(t, cue(i, 4), cue(i, 4) + .3)), anchor="mm", seed=27)
    V.fig_card(img, 8, "Today", 0.1, t)
    return img

def s8(img_t, t):
    i = 8
    cam = V.cam_at([(0, WIDE), (DUR[i], (-40, 47, 112))], t)
    img, P = M.render(cam, [("usa", 1), ("uk", 1)])
    nx, ny = city(img, P, NY, "NEW YORK", dx=0, dy=60, anchor="mm", seed=1)
    lx, ly = city(img, P, LIV, "LIVERPOOL", dx=0, dy=-60, anchor="mm", seed=2)
    d = ImageDraw.Draw(img)
    V.dashed_line(d, (nx, ny), (lx, ly), 1, width=5)
    V.ink_circle(img, (nx + lx) / 2, (ny + ly) / 2, 420, 220, ease_out(seg(t, cue(i, 0), cue(i, 1) + .4)), seed=3)
    V.ransom(img, "GAPS CLOSE", W / 2, 1230, t, cue(i, 2), size=110, seed=28)
    V.tag(img, W / 2, 1360, "Educational only, not financial advice.", alpha=1, anchor="mm", size=27, seed=29)
    V.fig_card(img, 9, "The takeaway", 0.1, t)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6, s7, s8]

# ---------- cover (= frame 0) ----------
def cover():
    img, P = M.render((-38, 42, 108), [("usa", 1), ("uk", 1)])
    nx, ny = city(img, P, NY, "NEW YORK", dx=0, dy=60, anchor="mm", seed=1)
    lx, ly = city(img, P, LIV, "LIVERPOOL", dx=0, dy=-60, anchor="mm", seed=2)
    d = ImageDraw.Draw(img)
    V.dashed_line(d, (nx, ny), (lx, ly), 1, width=5)
    V.paste_rot(img, SHIP, (nx + lx) / 2, (ny + ly) / 2 - 70, 2, 1.1)
    V.paste_rot(img, BALE, nx + 40, ny - 130, -4, 0.9)
    V.paste_rot(img, BALE2, lx - 60, ly + 120, 5, 0.9)
    V.tag(img, nx + 40, ny - 215, "CHEAPER", anchor="mm", seed=3)
    V.tag(img, lx - 60, ly + 210, "PRICIER", anchor="mm", seed=4)
    V.tag(img, W - 60, 1205, "EXAMPLE", anchor="rm", size=24, seed=5)
    V.fig_card(img, 1, "What is arbitrage?\nWhy price gaps close", 0, 99, x=50, y=250, w=980, size=78)
    V.ransom(img, "EASY PROFIT?", W / 2, 1330, 1, 0, size=124, seed=6, stagger=0)
    return V.paper_finish(img, 0)
def frame(t_global, fi):
    if t_global < COVER_HOLD:
        return COVER
    k = max(j for j in range(len(START)) if START[j] <= t_global + 1e-9)
    t = t_global - START[k]
    img = SCENES[k](None, t)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        V.caption(img, caps[-1][1])
    V.chrome_handle(img)
    img = V.paper_finish(img, fi)
    # dissolve: cover -> scene 1, and a quick paper-flash cross-fade between scenes
    if k == 0 and t < 0.3:
        img = Image.blend(COVER, img, ease(t / 0.3))
    return img

COVER = cover()
COVER.save(os.path.join(OUT, "cover.png"))
COVER.convert("RGB").save(os.path.join(OUT, "cover.jpg"), quality=92)

if STILLS:
    for k in range(len(SCENES)):
        for f_ in (0.15, 0.5, 0.9):
            t = START[k] + DUR[k] * f_
            frame(t, int(t * FPS)).save(os.path.join(OUT, f"still_{k}_{int(f_*100)}.jpg"), quality=85)
    sys.exit(0)

# ---------- render (2 workers) ----------
NF = int(round(TOTAL * FPS))
def worker(wi, nw):
    a, b = NF * wi // nw, NF * (wi + 1) // nw
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                          "-pix_fmt", "yuv420p", os.path.join(OUT, f"part{wi}.mp4")], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(frame(fi / FPS, fi).tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    nw = 2
    pids = []
    for wi in range(nw):
        pid = os.fork()
        if pid == 0:
            worker(wi, nw); os._exit(0)
        pids.append(pid)
    for pid in pids:
        os.waitpid(pid, 0)
    with open(os.path.join(OUT, "parts.txt"), "w") as f:
        for wi in range(nw):
            f.write(f"file 'part{wi}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "parts.txt"),
                    "-c", "copy", os.path.join(OUT, "silent.mp4")], check=True)
    # ---------- audio: narration + paper/pop sfx + room tone ----------
    import render_episode as RE
    import sfx as SFX
    SR = 48000
    n = int(TOTAL * SR) + SR
    mix = np.zeros(n, np.float32)
    for i in range(len(VO)):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(OUT, f"vo_{i}.wav"), "-ar", str(SR),
                              "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32)
        s0_ = int((START[i] + LEAD) * SR)
        mix[s0_:s0_ + len(a)] += a[: n - s0_]
    cues = [{"t": START[0] - 0.05, "sound": "paper"}]
    for i in range(1, len(START)):
        cues.append({"t": START[i], "sound": "whoosh", "gain_db": -6})
    for i, k, snd in ((0, 1, "pop"), (0, 2, "pop"), (0, 3, "stamp"), (1, 2, "stamp"), (1, 3, "register"), (2, 0, "whoosh"),
                      (2, 2, "thump"), (3, 2, "clink"), (4, 2, "stamp"), (4, 5, "stamp"), (5, 0, "stamp"), (5, 3, "beep"),
                      (6, 1, "pop"), (6, 2, "chime"), (7, 2, "pop"), (7, 3, "thump"), (8, 2, "stamp")):
        cues.append({"t": START[i] + cue(i, k), "sound": snd, "gain_db": -5})
    for k in range(9):
        cues.append({"t": START[4] + cue(4, 3) + (DUR[4] - .3 - cue(4, 3)) * k / 9, "sound": "tick", "gain_db": -12})
    fx = SFX.build_track(cues, TOTAL + 1)
    mix[: len(fx)] += fx[: n]
    mus = SPEC.get("music")
    if mus:
        bed = SFX.music_bed(TOTAL + 1, seed=7, peak_db=mus.get("peak_db", -30), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
        mix[: len(bed)] += bed[: n]
    mix += RE.room_tone(n, SR, -50, 5)
    mix = np.clip(mix / max(1.0, np.max(np.abs(mix)) / 0.89), -1, 1)
    mix[: int(TOTAL * SR)].astype(np.float32).tofile(os.path.join(OUT, "mix.f32"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "silent.mp4"), "-f", "f32le", "-ar", str(SR),
                    "-ac", "1", "-i", os.path.join(OUT, "mix.f32"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", os.path.join(OUT, "video.mp4")], check=True)
    # captions.srt
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    rows = []
    for i in range(len(CAPS)):
        for j, (t0, txt) in enumerate(CAPS[i]):
            t1 = CAPS[i][j + 1][0] if j + 1 < len(CAPS[i]) else DUR[i] - 0.05
            rows.append((START[i] + t0, START[i] + t1, txt))
    with open(os.path.join(OUT, "captions.srt"), "w") as f:
        for k, (a, b, txt) in enumerate(rows, 1):
            f.write(f"{k}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
    st = RE.audio_stats(os.path.join(OUT, "video.mp4")) if hasattr(RE, "audio_stats") else {}
    lo, hi = SPEC.get("duration_range", [30, 55])
    qa = {"workflow": "vox", "kit": "templates/vox v1", "duration_s": round(TOTAL, 2), "duration_range": [lo, hi],
          "duration_ok": lo <= TOTAL <= hi, "size": [W, H], "fps": FPS, "first_frame": "cover", "narrator": VOICE,
          "audio": st if isinstance(st, dict) else {}, "scenes": len(SCENES),
          "pass_": lo <= TOTAL <= hi}
    json.dump(qa, open(os.path.join(OUT, "qa-report.json"), "w"), indent=2, default=str)
    print("done", TOTAL, "pass" if qa["pass_"] else "FAIL duration")
