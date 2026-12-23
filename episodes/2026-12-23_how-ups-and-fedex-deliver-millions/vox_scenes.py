#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
BB-20261223-056 "Why do packages fly through Memphis?" (Vox map, U.S. hub-and-spoke; based on the Dec 21 railroads episode script).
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
LEAD, TAIL = 0.08, 0.12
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
from PIL import ImageFilter
L0 = V.MapTex(8, -180, 180, -60, 84, k=1.0)
L2 = V.MapTex(18, -130, -60, 18, 56, k=1.4)      # U.S. detail
M = V.Map([L0, L2])

# 25 city dots (Memphis hub excluded). EBSCO names ROC MIA CLE CHI DET PIT IND NOL (+OKC); the rest are illustrative.
CITY = dict(ROC=(-77.61, 43.16), MIA=(-80.19, 25.76), CLE=(-81.69, 41.5), CHI=(-87.63, 41.88), DET=(-83.05, 42.33),
            NOL=(-90.07, 29.95), NYC=(-74.0, 40.7), BOS=(-71.06, 42.36), PHL=(-75.16, 39.95), PIT=(-80.0, 40.44),
            ATL=(-84.39, 33.75), STL=(-90.2, 38.63), KC=(-94.58, 39.1), DAL=(-96.8, 32.78), HOU=(-95.37, 29.76),
            MSP=(-93.27, 44.98), CIN=(-84.5, 39.1), IND=(-86.16, 39.77), MIL=(-87.91, 43.04), BAL=(-76.61, 39.29),
            CLT=(-80.84, 35.23), JAX=(-81.66, 30.33), TPA=(-82.46, 27.95), OMA=(-95.93, 41.26), BHM=(-86.8, 33.52))
KEYS = list(CITY)
assert len(KEYS) == 25
MEM = (-90.05, 35.15)
LOU = (-85.76, 38.25)
PAIRS = [(a, b) for i, a in enumerate(KEYS) for b in KEYS[i + 1:]]
assert len(PAIRS) == 300
WIDE = (-85.0, 33.0, 33)

def dot(img, x, y, r=10, col=V.INK):
    ImageDraw.Draw(img).ellipse([x - r, y - r, x + r, y + r], fill=col)

def note(img, x, y, text, size=24, alpha=1.0, anchor="mm"):
    """Small typewriter source/date note on cream paper (not yellow: yellow = focus)."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(img)
    f = V.font("mono", size)
    tw = d.textlength(text, font=f)
    w_, h_ = int(tw + size), int(size * 1.6)
    spr, pad = V.paper_sprite(w_, h_, fill=V.PAPER2, seed=len(text), jag=2, shadow=True, grain=False)
    ImageDraw.Draw(spr).text((pad + w_ / 2, pad + h_ / 2 + 1), text, font=f, fill=V.INK, anchor="mm")
    cx = x + (w_ / 2 if anchor[0] == "l" else (-w_ / 2 if anchor[0] == "r" else 0))
    V.paste_rot(img, spr, cx, y, 0, 1.0, alpha)

def counter(img, x, y, n, word="ROUTES", alpha=1.0):
    """Big typewriter counter on a torn card (number changes every frame, so no ransom tiles)."""
    if alpha <= 0.01:
        return
    txt = f"{int(round(n)):,} {word}"
    f = V.font("mono", 58)
    d = ImageDraw.Draw(img)
    tw = d.textlength(txt, font=f)
    spr, pad = V.paper_sprite(int(tw + 60), 96, fill=(241, 239, 233), seed=9, jag=4)
    ImageDraw.Draw(spr).text((pad + (tw + 60) / 2, pad + 50), txt, font=f, fill=V.INK, anchor="mm")
    V.paste_rot(img, spr, x, y, 0, 1.0, alpha)

def stamp(img, cx, cy, text, t, t_in, size=64, angle=-12):
    if t < t_in:
        return
    u = ease_out(seg(t, t_in, t_in + 0.18))
    f = V.font("mono", size)
    d0 = ImageDraw.Draw(img)
    tw = d0.textlength(text, font=f)
    w_, h_ = int(tw + 50), int(size * 1.6)
    lay = Image.new("RGBA", (w_ + 20, h_ + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([10, 10, 10 + w_, 10 + h_], outline=(150, 40, 34, 230), width=7)
    d.text((10 + w_ / 2, 10 + h_ / 2), text, font=f, fill=(150, 40, 34, 230), anchor="mm")
    V.paste_rot(img, lay, cx, cy, angle, lerp(1.6, 1.0, u), u)

def veil(img, a):
    if a <= 0:
        return img
    return Image.blend(img, Image.new("RGB", (W, H), V.PAPER), a)

def silhouette(w, h, draw_shape, draw_detail, rim=9):
    o = 30
    shape = Image.new("L", (w + 2 * o, h + 2 * o), 0)
    draw_shape(ImageDraw.Draw(shape), o)
    r = shape.filter(ImageFilter.MaxFilter(rim))
    out = Image.new("RGBA", shape.size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), r.filter(ImageFilter.GaussianBlur(7)))
    out.paste((248, 246, 240, 255), (0, 0), r)
    draw_detail(ImageDraw.Draw(out), o)
    return out

def plane(s=1.0):
    """Generic cargo jet, top view, nose pointing right (no livery, no logo)."""
    w, h = int(220 * s), int(200 * s)
    cy = h / 2
    def body(d, o, fill, out=None):
        wd = 3 if out else 0
        d.polygon([(o + 132 * s, o + cy - 8 * s), (o + 82 * s, o + 8 * s), (o + 64 * s, o + 8 * s), (o + 96 * s, o + cy - 8 * s)], fill=fill, outline=out)
        d.polygon([(o + 132 * s, o + cy + 8 * s), (o + 82 * s, o + h - 8 * s), (o + 64 * s, o + h - 8 * s), (o + 96 * s, o + cy + 8 * s)], fill=fill, outline=out)
        d.polygon([(o + 44 * s, o + cy - 4 * s), (o + 22 * s, o + cy - 44 * s), (o + 8 * s, o + cy - 44 * s), (o + 12 * s, o + cy - 4 * s)], fill=fill, outline=out)
        d.polygon([(o + 44 * s, o + cy + 4 * s), (o + 22 * s, o + cy + 44 * s), (o + 8 * s, o + cy + 44 * s), (o + 12 * s, o + cy + 4 * s)], fill=fill, outline=out)
        d.rounded_rectangle([o + 4 * s, o + cy - 13 * s, o + 215 * s, o + cy + 13 * s], radius=int(13 * s), fill=fill, outline=out, width=wd)
    def sh(d, o):
        body(d, o, 255)
    def det(d, o):
        body(d, o, (176, 172, 166), V.INK)
        d.ellipse([o + 196 * s, o + cy - 6 * s, o + 208 * s, o + cy + 6 * s], fill=(70, 66, 62))
    return silhouette(w, h, sh, det, rim=7)

def building(w=620, h=420):
    """Paper sort-building cutout seen from above: inbound lane, sorter, three outbound lanes."""
    spr, pad = V.paper_sprite(w, h, fill=(214, 210, 202), seed=31, jag=4)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad + 8, pad + 8, pad + w - 8, pad + h - 8], outline=V.INK, width=4)
    return spr, pad

def box_spr(side=34, fill=(200, 176, 132), seed=0, yel=False):
    spr, pad = V.paper_sprite(side, side, fill=V.YEL2 if yel else fill, seed=seed, jag=1.5, shadow=True, grain=False)
    d = ImageDraw.Draw(spr)
    d.line([(pad + side / 2, pad + 2), (pad + side / 2, pad + side - 2)], fill=V.INK2, width=2)
    return spr

def gift(s=1.0):
    side = int(80 * s)
    spr, pad = V.paper_sprite(side, side, fill=V.YEL2, seed=88, jag=2)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad + side * .43, pad, pad + side * .57, pad + side], fill=(150, 40, 34))
    d.rectangle([pad, pad + side * .43, pad + side, pad + side * .57], fill=(150, 40, 34))
    d.rectangle([pad, pad, pad + side, pad + side], outline=V.INK, width=3)
    return spr

PLANE = plane(0.62)
PLANE_S = plane(0.42)
BOXES = [box_spr(30, seed=k) for k in range(6)]
GIFT = gift(1.0)

def path_pt(pts, u):
    seglen = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    s_ = max(0, min(1, u)) * sum(seglen)
    for (a, b), l in zip(zip(pts, pts[1:]), seglen):
        if s_ <= l:
            f = s_ / max(l, 1e-6)
            return lerp(a[0], b[0], f), lerp(a[1], b[1], f), -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        s_ -= l
    a, b = pts[-2], pts[-1]
    return b[0], b[1], -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))

def partial(d, a, b, u, fill, width):
    if u <= 0:
        return
    e = (lerp(a[0], b[0], min(1, u)), lerp(a[1], b[1], min(1, u)))
    d.line([a, e], fill=fill, width=width)

def spokes(img, P, u=1.0, hub=MEM, yel=True, width=4, order_stagger=0.6, col=V.INK):
    d = ImageDraw.Draw(img)
    hx, hy = P(*hub)
    for k, c in enumerate(KEYS):
        x, y = P(*CITY[c])
        f = k / len(KEYS)
        uu = ease(seg(u, f * order_stagger, f * order_stagger + (1 - order_stagger)))
        if yel:
            partial(d, (x, y), (hx, hy), uu, V.YEL2, width + 8)
        partial(d, (x, y), (hx, hy), uu, col, width)

def city_dots(img, P, u=1.0, r=9, gray=None):
    for k, c in enumerate(KEYS):
        a = ease(seg(u, k / 25 * 0.8, k / 25 * 0.8 + 0.2))
        if a <= 0.01:
            continue
        x, y = P(*CITY[c])
        g = gray(c) if gray else 0
        col = tuple(int(lerp(V.INK[j], 170, g)) for j in range(3))
        dot(img, x, y, r * (0.4 + 0.6 * a), col)

def hub_dot(img, P, hub=MEM, r=20, label="MEMPHIS", alpha=1.0, lab_dx=30, lab_dy=0, anchor="lm"):
    x, y = P(*hub)
    if alpha > 0.01:
        d = ImageDraw.Draw(img)
        d.ellipse([x - r, y - r, x + r, y + r], fill=V.YEL2, outline=V.INK, width=5)
        if label:
            V.tag(img, x + lab_dx, y + lab_dy, label, alpha=alpha, anchor=anchor, size=28, seed=len(label))
    return x, y

# ---------- scenes ----------
def s0(img_t, t):
    i = 0
    img, P = M.render(V.cam_at([(0, (-86.5, 36.6, 21)), (DUR[i], (-87.5, 36.4, 23))], t))
    V.place_label(img, P, -80.5, 44.6, "GREAT  LAKES", 22, italic=True)
    ch, de, me = P(*CITY["CHI"]), P(*CITY["DET"]), P(*MEM)
    d = ImageDraw.Draw(img)
    V.dashed_line(d, ch, de, ease(seg(t, 0.1, cue(i, 1))), width=4)
    route = [ch, me, de]
    u = ease(seg(t, cue(i, 2) - 0.1, DUR[i] - 0.1))
    if u > 0:
        # yellow route drawn on to u
        tot = math.hypot(me[0] - ch[0], me[1] - ch[1]) + math.hypot(de[0] - me[0], de[1] - me[1])
        x, y, ang = path_pt(route, u)
        pts = [ch] + ([me] if u * tot > math.hypot(me[0] - ch[0], me[1] - ch[1]) else []) + [(x, y)]
        d.line(pts, fill=V.YEL2, width=14, joint="curve")
        d.line(pts, fill=V.INK, width=4, joint="curve")
        V.paste_rot(img, PLANE, x, y, ang, 1.0)
    for p, lab, dx, an in ((ch, "CHICAGO", -26, "rm"), (de, "DETROIT", 26, "lm")):
        dot(img, p[0], p[1], 12)
        V.tag(img, p[0] + dx, p[1] - 44, lab, anchor=an, size=28, seed=len(lab))
    hub_dot(img, P, alpha=ease(seg(t, cue(i, 2) - .2, cue(i, 2) + .2)))
    note(img, W - 50, 1170, "EXAMPLE ROUTE", size=22, anchor="rm", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)))
    V.fig_card(img, 1, "The long way?", 0, t)
    V.ransom(img, "THE LONG WAY?", W / 2, 1270, t, cue(i, 2), size=90, seed=2)
    return img

def s1(img_t, t):
    i = 1
    img, P = M.render(V.cam_at([(0, (-87, 35.0, 24)), (DUR[i], WIDE)], t))
    city_dots(img, P, seg(t, cue(i, 0), cue(i, 2) + .3))
    spokes(img, P, seg(t, cue(i, 3), cue(i, 4) + .4))
    hub_dot(img, P)
    V.ransom(img, "1973", 880, 330, t, cue(i, 1), size=96, seed=21)
    V.ransom(img, "186 PACKAGES", W / 2, 1310, t, cue(i, 2), size=80, seed=22)
    note(img, W - 50, 490, "25 CITIES · DOT POSITIONS ILLUSTRATIVE", size=18, anchor="rm", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)))
    note(img, W - 50, 445, "FEDEX NEWSROOM · EBSCO", size=19, anchor="rm", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.fig_card(img, 2, "April 17, 1973", 0.1, t)
    return img

def web(img, P, u, fade=0.0):
    if u <= 0 or fade >= 1:
        return 0
    d = ImageDraw.Draw(img)
    n = int(300 * u)
    g = int(lerp(60, 236, fade))
    for (a, b) in PAIRS[:n]:
        d.line([P(*CITY[a]), P(*CITY[b])], fill=(g, g, g - 4 if g > 4 else g), width=2)
    return n

def s2(img_t, t):
    i = 2
    img, P = M.render(V.cam_at([(0, WIDE), (DUR[i], (-85.0, 32.8, 31))], t))
    u = ease(seg(t, cue(i, 1), cue(i, 2) + 0.5))
    n = web(img, P, u)
    city_dots(img, P, 1.0)
    if t < cue(i, 2) + 0.5:
        counter(img, W / 2, 1310, n, alpha=ease(seg(t, cue(i, 1) - .2, cue(i, 1))))
    else:
        V.ransom(img, "300 ROUTES", W / 2, 1310, t, cue(i, 2) + 0.5, size=80, seed=31)
    note(img, W - 50, 445, "25 x 24 / 2 = 300 PAIRS", size=24, anchor="rm", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)))
    V.fig_card(img, 3, "Point to point", 0.1, t)
    return img

def s3(img_t, t):
    i = 3
    img, P = M.render(V.cam_at([(0, (-85.0, 32.8, 31)), (DUR[i], WIDE)], t))
    fade = ease(seg(t, 0.1, cue(i, 1) + .2))
    web(img, P, 1.0, fade)
    su = ease(seg(t, cue(i, 1), cue(i, 2) + .1))
    spokes(img, P, su, order_stagger=0.3)
    city_dots(img, P, 1.0)
    hub_dot(img, P, alpha=ease(seg(t, cue(i, 0), cue(i, 0) + .3)))
    nshow = lerp(300, 25, ease(seg(t, cue(i, 1), cue(i, 2) + .1)))
    if t < cue(i, 2) + 0.1:
        counter(img, W / 2, 1310, nshow)
    else:
        V.ransom(img, "JUST 25", W / 2, 1310, t, cue(i, 2) + 0.1, size=90, seed=41)
    V.fig_card(img, 4, "Hub and spoke", 0.1, t)
    return img

LANES_OUT = ("CHI", "MIA", "NYC")
def s4(img_t, t):
    i = 4
    img, P = M.render(V.cam_at([(0, WIDE), (DUR[i], (-89.6, 34.6, 18))], t))
    spokes(img, P, 1.0)
    city_dots(img, P, 1.0)
    hx, hy = hub_dot(img, P, label=None)
    # planes converge on the hub along four spokes (first half), then leave (second half)
    for k, c in enumerate(("CHI", "MIA", "DAL", "NYC")):
        x0, y0 = P(*CITY[c])
        q_in = ease(seg(t, 0.1 + 0.15 * k, cue(i, 2)))
        q_out = ease(seg(t, cue(i, 4), DUR[i]))
        if q_out > 0:
            x, y, ang = path_pt([(hx, hy), (x0, y0)], 0.15 + 0.6 * q_out)
        else:
            x, y, ang = path_pt([(x0, y0), (hx, hy)], 0.85 * q_in)
        V.paste_rot(img, PLANE_S, x, y, ang, 1.0, ease(seg(t, 0.05 + .15 * k, .3 + .15 * k)))
    # the sort building (paper cutout) slides in over the hub
    bu = ease_out(seg(t, cue(i, 2) - .2, cue(i, 2) + .3))
    if bu > 0.01:
        bw, bh = 640, 420
        spr, pad = building(bw, bh)
        c = spr.copy(); d = ImageDraw.Draw(c)
        x0, y0 = pad + 40, pad + 60
        # inbound lane (left), sorter column, three outbound lanes (right)
        d.rectangle([x0, y0 + 130, x0 + 220, y0 + 170], fill=(236, 233, 225), outline=V.INK, width=2)
        d.rectangle([x0 + 230, y0, x0 + 280, y0 + 300], fill=(236, 233, 225), outline=V.INK, width=2)
        for j in range(3):
            yy = y0 + 20 + j * 120
            d.rectangle([x0 + 290, yy, x0 + 540, yy + 40], fill=(236, 233, 225), outline=V.INK, width=2)
            d.text((x0 + 548, yy + 20), LANES_OUT[j], font=V.font("mono", 22), fill=V.INK, anchor="lm")
        d.text((pad + 24, pad + 22), "SORT", font=V.font("mono", 26), fill=V.INK, anchor="lm")
        tt = max(0, t - cue(i, 2))
        for b in range(14):
            q = (tt * 0.55 + b / 14) % 1
            lane = b % 3
            if q < 0.45:
                bx, by = x0 + q / 0.45 * 220, y0 + 150
            elif q < 0.6:
                yy = y0 + 40 + lane * 120
                bx, by = x0 + 255, lerp(y0 + 150, yy, (q - 0.45) / 0.15)
            else:
                bx, by = x0 + 290 + (q - 0.6) / 0.4 * 240, y0 + 40 + lane * 120
            V.paste_rot(c, BOXES[b % 6], bx, by, 0, 1.0)
        V.paste_rot(img, c, W / 2, 900, 0, lerp(0.6, 1.0, bu), bu)
        V.tag(img, W / 2 - 300, 680, "MEMPHIS HUB", alpha=bu, anchor="lm", size=28, seed=4)
    V.ransom(img, "OVERNIGHT", W / 2, 1240, t, cue(i, 4), size=96, seed=51)
    note(img, W - 50, 1130, "SIMPLIFIED", size=20, anchor="rm", alpha=bu)
    V.fig_card(img, 5, "The sort", 0.1, t)
    return img

def bar(img, x, ybase, hpx, w, label, value, alpha=1.0, yel=False):
    if alpha <= 0.01 or hpx < 2:
        return
    d = ImageDraw.Draw(img)
    d.rectangle([x - w / 2 + 6, ybase - hpx + 8, x + w / 2 + 6, ybase + 8], fill=(20, 18, 15))
    d.rectangle([x - w / 2, ybase - hpx, x + w / 2, ybase], fill=V.YEL2 if yel else (200, 196, 188), outline=V.INK, width=4)
    for k in range(int(hpx // 22)):
        yy = ybase - 11 - k * 22
        d.line([(x - w / 2 + 8, yy), (x + w / 2 - 8, yy)], fill=(170, 150, 90) if yel else (176, 172, 166), width=2)
    V.tag(img, x, ybase - hpx - 40, value, anchor="mm", size=34, seed=len(value))
    V.tag(img, x, ybase + 44, label, anchor="mm", size=26, seed=len(label) + 3)

def s5(img_t, t):
    i = 5
    img, P = M.render(V.cam_at([(0, (-87.6, 33.4, 13)), (DUR[i], (-88.0, 33.0, 12))], t))
    img = veil(img, 0.45)
    for hub, lab, dx in ((LOU, "LOUISVILLE · UPS", 30), (MEM, "MEMPHIS · FEDEX", 30)):
        x, y = P(*hub)
        dot(img, x, y, 16)
    lx, ly = P(*LOU); mx, my = P(*MEM)
    V.tag(img, lx + 26, ly - 40, "LOUISVILLE", anchor="lm", size=26, seed=5)
    V.tag(img, mx + 26, my - 40, "MEMPHIS", anchor="lm", size=26, seed=6)
    base, full = 1220, 420    # to scale: 484,000 -> 420 px
    u1 = ease(seg(t, cue(i, 1), cue(i, 2) + .3)); u2 = ease(seg(t, cue(i, 3), cue(i, 4) + .3))
    bar(img, lx, base, full * 416 / 484 * u1, 190, "UPS", "416,000 / HR", u1 > 0.01, yel=False)
    bar(img, mx, base, full * u2, 190, "FEDEX", "484,000 / HR", u2 > 0.01, yel=True)
    note(img, W / 2, 1335, "SORT CAPACITY, 'UP TO' · UPS (MAR. 2026) · FEDEX (OCT. 2024)", size=17,
         alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.fig_card(img, 6, "Two giant hubs", 0.1, t)
    return img

def s6(img_t, t):
    i = 6
    img, P = M.render(V.cam_at([(0, (-85.5, 33.0, 31)), (DUR[i], (-86.0, 32.8, 34))], t))
    spokes(img, P, 1.0, hub=LOU, yel=False, width=2, col=V.INK2)
    spokes(img, P, 1.0)
    city_dots(img, P, 1.0)
    hub_dot(img, P, label="MEMPHIS", lab_dx=-30, lab_dy=46, anchor="rm")
    hub_dot(img, P, hub=LOU, r=16, label="LOUISVILLE", lab_dx=26, lab_dy=-40)
    dens = 1 + int(3 * ease(seg(t, 0.2, cue(i, 3))))
    for hub in (MEM, LOU):
        hx, hy = P(*hub)
        for k, c in enumerate(KEYS):
            x, y = P(*CITY[c])
            for j in range(dens):
                q = (t * 0.45 + j / dens + k * 0.137) % 1
                V.paste_rot(img, BOXES[(k + j) % 6], lerp(x, hx, q), lerp(y, hy, q), 0, 0.55)
    V.ransom(img, "2.4 BILLION", W / 2, 1300, t, cue(i, 3), size=104, seed=61)
    note(img, W - 50, 445, "FORECAST, PEAK SEASON · SHIPMATRIX VIA FREIGHTWAVES (NOV. 2026)", size=17, anchor="rm",
         alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.fig_card(img, 7, "Peak season", 0.1, t)
    return img

def s7(img_t, t):
    i = 7
    img, P = M.render(V.cam_at([(0, WIDE), (DUR[i], (-85.5, 32.8, 30))], t))
    hx, hy = P(*MEM)
    brk = ease(seg(t, cue(i, 2), cue(i, 4)))
    dist = {c: math.hypot(*(a - b for a, b in zip(P(*CITY[c]), (hx, hy)))) for c in KEYS}
    dmax = max(dist.values())
    gray = lambda c: ease(seg(brk, dist[c] / dmax * 0.7, dist[c] / dmax * 0.7 + 0.3))
    d = ImageDraw.Draw(img)
    for c in KEYS:
        x, y = P(*CITY[c])
        g = gray(c)
        if g < 0.5:
            d.line([(x, y), (hx, hy)], fill=V.YEL2, width=12)
            d.line([(x, y), (hx, hy)], fill=V.INK, width=4)
        else:
            V.dashed_line(d, (x, y), (hx, hy), 1.0, dash=10, gap=12, fill=(160, 156, 150), width=3)
    city_dots(img, P, 1.0, gray=gray)
    hub_dot(img, P, label=None)
    stamp(img, hx + 10, hy - 110, "STALLED", t, cue(i, 1), size=60)
    note(img, W - 50, 445, "ILLUSTRATION", size=20, anchor="rm", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.ransom(img, "RUN LATE", W / 2, 1300, t, cue(i, 4), size=96, seed=71)
    V.fig_card(img, 8, "The catch", 0.1, t)
    return img

def s8(img_t, t):
    i = 8
    img, P = M.render(V.cam_at([(0, WIDE), (DUR[i], (-88.5, 34.2, 24))], t))
    spokes(img, P, 1.0)
    city_dots(img, P, 1.0)
    hx, hy = hub_dot(img, P)
    x0, y0 = P(*CITY["CHI"])
    x, y, _ = path_pt([(x0, y0), (hx, hy)], ease(seg(t, 0.1, cue(i, 1))))
    V.paste_rot(img, GIFT, x, y - 10, -6, 1.0, ease(seg(t, 0.0, 0.3)))
    V.ink_circle(img, hx, hy, 120, 100, ease_out(seg(t, cue(i, 1), cue(i, 1) + .6)), seed=5)
    V.ransom(img, "MIDDLE FIRST", W / 2, 1300, t, cue(i, 1), size=96, seed=81)
    V.fig_card(img, 9, "The takeaway", 0.1, t)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6, s7, s8]

# ---------- cover (= frame 0) ----------
def cover():
    img, P = M.render((-84.5, 32.6, 31))
    spokes(img, P, 1.0, width=5)
    city_dots(img, P, 1.0, r=11)
    hx, hy = hub_dot(img, P, r=26, label="MEMPHIS", lab_dx=-36, lab_dy=56, anchor="rm")
    V.ink_circle(img, hx, hy, 130, 110, 1.0, width=5, seed=3)
    x0, y0 = P(*CITY["CHI"])
    x, y, ang = path_pt([(x0, y0), (hx, hy)], 0.45)
    V.paste_rot(img, PLANE, x, y, ang, 1.25)
    cx, cy = P(*CITY["CHI"]); V.tag(img, cx - 24, cy + 36, "CHICAGO", anchor="rm", size=28, seed=7)
    dx_, dy_ = P(*CITY["DET"]); V.tag(img, dx_ + 22, dy_ + 36, "DETROIT", anchor="lm", size=28, seed=8)
    V.fig_card(img, 1, "Why do packages fly\nthrough Memphis?", 0, 99, x=50, y=250, w=980, size=82)
    V.ransom(img, "THE LONG WAY?", W / 2, 1450, 1, 0, size=100, seed=6, stagger=0)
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
    nw = max(2, min(6, (os.cpu_count() or 2) - 1))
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
    for i, k, snd in ((0, 1, "pop"), (0, 2, "whoosh"), (0, 2, "pop"), (1, 0, "pop"), (1, 1, "stamp"), (1, 2, "stamp"),
                      (2, 1, "riser"), (2, 2, "stamp"), (3, 1, "whoosh"), (3, 2, "stamp"), (4, 2, "paper"), (4, 4, "stamp"),
                      (5, 1, "thump"), (5, 3, "thump"), (6, 3, "stamp"), (7, 1, "crack"), (7, 4, "stamp"), (8, 1, "chime")):
        cues.append({"t": START[i] + cue(i, k), "sound": snd, "gain_db": -5})
    for k in range(10):
        cues.append({"t": START[2] + cue(2, 1) + 0.12 * k, "sound": "tick", "gain_db": -14})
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
