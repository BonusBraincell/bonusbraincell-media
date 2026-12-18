#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
BB-20261218-048 "Why are most top chips made in Taiwan?" (Vox map, East Asia + U.S.).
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
LEAD, TAIL = 0.10, 0.18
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
L1 = V.MapTex(22, 80, 165, -25, 62, k=1.5)      # East Asia detail
L2 = V.MapTex(16, -140, -55, -5, 66, k=1.4)     # North America detail
M = V.Map([L0, L1, L2])
M.add_highlight("taiwan", V.region(names=["Taiwan"]))
TW = (121.0, 23.7)
TX = (-96.3, 30.6)      # Brazos County, Texas
CA = (-121.9, 37.4)     # Silicon Valley, California (generic design example)
AZ = (-112.1, 33.5)     # Phoenix, Arizona
EA = (121.0, 26.0, 30)      # East Asia view (Taiwan centred)
EA_CLOSE = (121.0, 24.2, 17)
US = (-104.0, 33.0, 46)
WORLD = (3.0, 22.0, 305)

# ---------- props ----------
from PIL import ImageFilter
def silhouette(w, h, draw_shape, draw_detail, rim=9):
    """Grayscale paper cutout with white rim + drop shadow (like cut_ship)."""
    o = 30
    shape = Image.new("L", (w + 2 * o, h + 2 * o), 0)
    draw_shape(ImageDraw.Draw(shape), o)
    r = shape.filter(ImageFilter.MaxFilter(rim))
    out = Image.new("RGBA", shape.size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), r.filter(ImageFilter.GaussianBlur(7)))
    out.paste((248, 246, 240, 255), (0, 0), r)
    draw_detail(ImageDraw.Draw(out), o)
    return out

def factory(s=1.0):
    w, h = int(300 * s), int(230 * s)
    def body(o):
        # saw-tooth roof hall + tall stack block
        pts = [(o, o + h), (o, o + 90 * s)]
        for k in range(4):
            x = o + k * 50 * s
            pts += [(x, o + 90 * s), (x + 50 * s, o + 60 * s)]
        pts += [(o + 200 * s, o + 90 * s), (o + 200 * s, o + 20 * s), (o + 300 * s, o + 20 * s), (o + 300 * s, o + h)]
        return pts
    def sh(d, o):
        d.polygon(body(o), fill=255)
    def det(d, o):
        p = body(o)
        d.polygon(p, fill=(214, 210, 202)); d.line(p + [p[0]], fill=V.INK, width=3)
        d.rectangle([o + 200 * s, o + 20 * s, o + 300 * s, o + h], fill=(150, 146, 140), outline=V.INK, width=3)
        for r in range(3):
            for c in range(2):
                x0, y0 = o + (214 + c * 44) * s, o + (45 + r * 52) * s
                d.rectangle([x0, y0, x0 + 30 * s, y0 + 30 * s], fill=(236, 233, 225), outline=V.INK, width=2)
        for k in range(4):
            x0 = o + (12 + k * 46) * s
            d.rectangle([x0, o + 130 * s, x0 + 30 * s, o + 170 * s], fill=(120, 116, 110), outline=V.INK, width=2)
        d.rectangle([o + 70 * s, o + 190 * s, o + 120 * s, o + h], fill=(70, 66, 62))
    return silhouette(w, h, sh, det)

def chip(side=70, seed=0):
    """Mustard chip die with pins (the thing to track)."""
    s = side
    o = 30
    lay = Image.new("RGBA", (int(s + 2 * o), int(s + 2 * o)), (0, 0, 0, 0))
    def sh(d, o):
        d.rectangle([o - 8, o - 8, o + s + 8, o + s + 8], fill=255)
    def det(d, o):
        n = 5
        for k in range(n):
            q = o + s * (k + 0.5) / n
            for a, b in (((q, o - 10), (q, o)), ((q, o + s), (q, o + s + 10)), ((o - 10, q), (o, q)), ((o + s, q), (o + s + 10, q))):
                d.line([a, b], fill=V.INK, width=3)
        d.rectangle([o, o, o + s, o + s], fill=V.YEL2, outline=V.INK, width=3)
        d.rectangle([o + s * .28, o + s * .28, o + s * .72, o + s * .72], outline=V.INK, width=2)
    return silhouette(int(s), int(s), sh, det, rim=7)

def blueprint(w=230, h=170, seed=0):
    spr, pad = V.paper_sprite(w, h, fill=(214, 220, 226), seed=40 + seed, jag=3)
    d = ImageDraw.Draw(spr)
    for k in range(1, 6):
        d.line([(pad + w * k / 6, pad + 8), (pad + w * k / 6, pad + h - 8)], fill=(170, 178, 186), width=1)
    for k in range(1, 5):
        d.line([(pad + 8, pad + h * k / 5), (pad + w - 8, pad + h * k / 5)], fill=(170, 178, 186), width=1)
    cx, cy, r = pad + w / 2, pad + h / 2, min(w, h) * .3
    d.rectangle([cx - r, cy - r, cx + r, cy + r], outline=V.INK, width=3)
    d.rectangle([cx - r * .45, cy - r * .45, cx + r * .45, cy + r * .45], outline=V.INK, width=2)
    for k in range(5):
        q = -r + 2 * r * (k + .5) / 5
        d.line([(cx + q, cy - r - 14), (cx + q, cy - r)], fill=V.INK, width=2)
        d.line([(cx + q, cy + r), (cx + q, cy + r + 14)], fill=V.INK, width=2)
    d.rectangle([pad, pad, pad + w, pad + h], outline=V.INK2, width=2)
    return spr

def money(s=1.0, seed=0):
    w, h = int(140 * s), int(40 * s)
    spr, pad = V.paper_sprite(w, h, fill=(200, 204, 190), seed=50 + seed, jag=2)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad, pad, pad + w, pad + h], outline=V.INK, width=2)
    d.rectangle([pad + w * .42, pad, pad + w * .58, pad + h], fill=(150, 146, 140))
    return spr

def phone(s=1.0):
    w, h = int(150 * s), int(280 * s)
    def sh(d, o):
        d.rounded_rectangle([o, o, o + w, o + h], radius=int(26 * s), fill=255)
    def det(d, o):
        d.rounded_rectangle([o, o, o + w, o + h], radius=int(26 * s), fill=(70, 66, 62), outline=V.INK, width=3)
        d.rounded_rectangle([o + 12 * s, o + 30 * s, o + w - 12 * s, o + h - 30 * s], radius=int(8 * s), fill=(222, 218, 210))
        for k in range(4):
            for c in range(3):
                x0, y0 = o + (24 + c * 38) * s, o + (50 + k * 46) * s
                d.rounded_rectangle([x0, y0, x0 + 26 * s, y0 + 26 * s], radius=int(6 * s), fill=(150, 146, 140))
    return silhouette(w, h, sh, det)

def server(s=1.0):
    w, h = int(170 * s), int(300 * s)
    def sh(d, o):
        d.rectangle([o, o, o + w, o + h], fill=255)
    def det(d, o):
        d.rectangle([o, o, o + w, o + h], fill=(90, 86, 82), outline=V.INK, width=3)
        for k in range(7):
            y0 = o + (14 + k * 40) * s
            d.rectangle([o + 12 * s, y0, o + w - 12 * s, y0 + 28 * s], fill=(214, 210, 202), outline=V.INK, width=2)
            d.ellipse([o + w - 34 * s, y0 + 9 * s, o + w - 24 * s, y0 + 19 * s], fill=V.YEL)
    return silhouette(w, h, sh, det)

FAB = factory(1.0); FAB_S = factory(0.7)
CHIPS = [chip(64, k) for k in range(6)]
CHIP_S = chip(40)
BP = blueprint(); BPS = [blueprint(120, 90, k) for k in range(6)]
MONEY = [money(1.0, k) for k in range(4)]
PHONE = phone(1.0); SERVER = server(0.95)

def dot(img, x, y, r=10):
    ImageDraw.Draw(img).ellipse([x - r, y - r, x + r, y + r], fill=V.INK)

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

FAN = [(-70, -380), (300, -330), (380, 40), (330, 420), (-330, 380), (-400, 20)]   # screen offsets for chips fanning out

def taiwan_fan(img, P, u, t=0.0):
    tx, ty = P(*TW)
    d = ImageDraw.Draw(img)
    for k, (dx, dy) in enumerate(FAN):
        uk = ease(seg(u, k * 0.08, 0.55 + k * 0.08))
        if uk <= 0:
            continue
        ex, ey = tx + dx * uk, ty + dy * uk
        V.dashed_line(d, (tx, ty), (ex, ey), 1, width=3)
        V.paste_rot(img, CHIPS[k], ex, ey, (k - 2.5) * 6 + math.sin(t * 2 + k) * 2, 0.9)

# ---------- scenes ----------
def s0(img_t, t):
    i = 0
    cam = V.cam_at([(0, (121, 25.5, 26)), (DUR[i], EA)], t)
    img, P = M.render(cam, [("taiwan", 1)])
    V.place_label(img, P, 112, 33, "CHINA", 30)
    V.place_label(img, P, 137.5, 37.5, "JAPAN", 30)
    V.place_label(img, P, 127.8, 36.3, "S. KOREA", 24)
    V.place_label(img, P, 122, 15.5, "PHILIPPINES", 24)
    V.place_label(img, P, 130.5, 21.5, "PACIFIC  OCEAN", 26, italic=True)
    taiwan_fan(img, P, seg(t, 0.0, DUR[i] * 0.9), t)
    tx, ty = P(*TW)
    V.paste_rot(img, FAB_S, tx + 8, ty - 150, 0, 0.8)
    V.tag(img, tx + 70, ty + 70, "TAIWAN", anchor="lm", seed=1, size=30)
    V.fig_card(img, 1, "Made in Taiwan", 0, t)
    V.ransom(img, "MOST TOP CHIPS", W / 2, 1250, t, cue(i, 0) + 0.2, size=96, seed=2)
    return img

def s1(img_t, t):
    i = 1
    cam = V.cam_at([(0, (-104, 33, 60)), (cue(i, 1) + .4, US), (DUR[i], (-99, 32, 40))], t)
    img, P = M.render(cam)
    V.place_label(img, P, -100, 41, "UNITED  STATES", 30)
    V.place_label(img, P, -103, 24, "MEXICO", 26)
    V.place_label(img, P, -90, 25.5, "GULF", 22, italic=True)
    x, y = P(*TX)
    dot(img, x, y)
    u = ease_out(seg(t, cue(i, 1), cue(i, 1) + .35))
    V.paste_rot(img, FAB, x, y - 170 + (1 - u) * -120, 0, 0.9, u)
    V.tag(img, x, y + 60, "TEXAS", alpha=ease(seg(t, cue(i, 1) + .3, cue(i, 1) + .6)), anchor="mm", seed=3, size=30)
    note(img, W / 2, 1110, "TSMC PLAN · DEC. 17, 2026", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.fig_card(img, 2, "This week", 0.1, t)
    V.ransom(img, "WHY TAIWAN?", W / 2, 1250, t, cue(i, 3), size=108, seed=4)
    return img

def s2(img_t, t):
    i = 2
    cam = V.cam_at([(0, (-99, 32, 40)), (DUR[i], (-114, 36, 34))], t)
    img, P = M.render(cam)
    V.place_label(img, P, -100, 41, "UNITED  STATES", 30)
    x, y = P(*CA)
    dot(img, x, y)
    u = ease_out(seg(t, cue(i, 0), cue(i, 0) + .4))
    V.paste_rot(img, BP, x + 230, y - 150, -3, 1.15 * u + 0.01, u)
    V.tag(img, x + 230, y - 290, "DESIGN", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", seed=5, size=32)
    V.tag(img, x - 20, y + 50, "CALIFORNIA", alpha=u, anchor="lm", seed=6, size=24)
    stamp(img, x + 260, y + 120, "NO FACTORY", t, cue(i, 3), size=56)
    note(img, W / 2, 1180, "U.S.-BASED FIRMS: 51% OF ALL CHIP DESIGN · SIA/BCG 2024", size=22, alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.tag(img, W - 60, 1330, "EXAMPLE", alpha=u, anchor="rm", size=22, seed=7)
    V.fig_card(img, 3, "Step 1: design", 0.1, t)
    return img

def s3(img_t, t):
    i = 3
    t_cut = cue(i, 1)                  # "to a foundry": cut from the U.S. to East Asia
    if t < t_cut:
        img, P = M.render(V.cam_at([(0, (-114, 36, 34)), (t_cut, (-118, 36, 40))], t))
        x, y = P(*CA)
        u = ease(seg(t, 0.05, t_cut))
        V.paste_rot(img, BP, lerp(x + 230, -200, u), y - 150 - 60 * u, -3 - 8 * u, 1.15)
    else:
        tt = t - t_cut
        img, P = M.render(V.cam_at([(0, (128, 25, 34)), (DUR[i] - t_cut, (121, 25, 26))], tt), [("taiwan", 1)])
        V.place_label(img, P, 112, 33, "CHINA", 30)
        tx, ty = P(*TW)
        u = ease(seg(tt, 0, 0.9))
        V.paste_rot(img, FAB, tx + 10, ty - 150, 0, 0.85)
        V.paste_rot(img, BP, lerp(W + 200, tx + 10, u), lerp(ty - 420, ty - 300, u), lerp(8, -2, u), lerp(1.0, 0.6, u))
        V.tag(img, tx, ty + 80, "FOUNDRY", alpha=ease(seg(tt, 0.2, 0.5)), anchor="mm", seed=8, size=34)
        note(img, tx, ty + 150, "MAKES CHIPS FOR OTHERS", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)))
        c = ease_out(seg(t, cue(i, 3), cue(i, 3) + .5))
        for k in range(3):
            V.paste_rot(img, CHIPS[k], tx + 220 + k * 30 * c, ty - 140 + (k - 1) * 110 * c, (k - 1) * 8, 0.8 * c + 0.01, c)
    V.fig_card(img, 4, "Step 2: build", 0.1, t)
    return img

def s4(img_t, t):
    i = 4
    img, P = M.render((121, 25, 26), [("taiwan", 1)])
    img = veil(img, 0.6 * ease(seg(t, 0, .4)))
    cw, ch = 940, 470
    spr, pad = V.paper_sprite(cw, ch, fill=(246, 244, 238), seed=91, jag=5)
    d = ImageDraw.Draw(spr)
    bx0, bx1, by0, by1 = pad + 20, pad + cw - 20, pad + 150, pad + 270
    L = bx1 - bx0                                    # 100% = L px (to scale)
    shares = [("TSMC", 74.0, V.YEL2), ("SAMSUNG", 5.4, (150, 146, 140)), ("ALL OTHERS", 20.6, (214, 210, 202))]
    grow = ease(seg(t, cue(i, 2) - 0.1, cue(i, 2) + 0.9))
    x = bx0
    for k, (nm, pc, col) in enumerate(shares):
        wpx = L * pc / 100.0
        fill_w = wpx * (grow if k == 0 else ease(seg(t, cue(i, 2) + 0.7, cue(i, 2) + 1.1)))
        if fill_w > 1:
            d.rectangle([x, by0, x + fill_w, by1], fill=col, outline=V.INK, width=3)
        x += wpx
    d.rectangle([bx0, by0, bx1, by1], outline=V.INK, width=4)
    fz = V.font("mono", 28)
    if grow > 0.6:
        d.text((bx0 + 10, by0 - 50), "TSMC 74%", font=V.font("mono", 40), fill=V.INK, anchor="la")
    if t > cue(i, 2) + 0.9:
        d.text((bx0 + L * 0.74 + 4, by1 + 26), "SAMSUNG 5.4%", font=fz, fill=V.INK, anchor="la")
        d.text((bx1, by0 - 40), "ALL OTHERS", font=fz, fill=V.INK2, anchor="ra")
    d.text((pad + cw / 2, pad + ch - 50), "FOUNDRY MARKET SHARE · 3Q 2026 · TRENDFORCE", font=V.font("mono", 22), fill=V.INK2, anchor="mm")
    V.paste_rot(img, spr, W / 2, 800, -1, 1.0)
    V.tag(img, W / 2, 470, "TAIWAN'S TSMC", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", seed=9, size=32)
    V.ransom(img, "74%", W / 2, 1210, t, cue(i, 2) + 0.5, size=150, seed=10)
    V.fig_card(img, 5, "One giant", 0.1, t)
    return img

def s5(img_t, t):
    i = 5
    cam = V.cam_at([(0, (-104, 33, 40)), (DUR[i], (-97, 31, 26))], t)
    img, P = M.render(cam)
    x, y = P(*TX)
    dot(img, x, y)
    V.paste_rot(img, FAB, x - 120, y - 170, 0, 0.9)
    V.tag(img, x - 120, y + 50, "TEXAS", anchor="mm", seed=3, size=28)
    g = seg(t, cue(i, 1), cue(i, 4) + 0.6)
    n = int(18 * g)
    for k in range(n):
        col, row = k % 3, k // 3
        V.paste_rot(img, MONEY[k % 4], x + 140 + col * 120 + (row % 2) * 10, y - 40 - row * 34, (k % 5 - 2) * 2, 0.75)
    V.tag(img, W - 60, 1340, "MONEY STACKS ILLUSTRATIVE", alpha=1, anchor="rm", size=20, seed=12)
    note(img, W / 2, 1110, "TSMC ESTIMATE · TEXAS SITE", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)))
    V.ransom(img, "$22.6 BILLION", W / 2, 1240, t, cue(i, 4), size=100, seed=13)
    V.fig_card(img, 6, "The price", 0.1, t)
    return img

ARR = [(-560, -520), (620, -480), (680, 120), (560, 620), (-200, 720), (-640, 300), (-620, -100), (200, -720)]
def s6(img_t, t):
    i = 6
    cam = V.cam_at([(0, (121, 25, 34)), (DUR[i], (121, 24.5, 28))], t)
    img, P = M.render(cam, [("taiwan", 1)])
    V.place_label(img, P, 112, 33, "CHINA", 30)
    tx, ty = P(*TW)
    V.paste_rot(img, FAB, tx + 10, ty - 150, 0, 0.85)
    for k in range(24):
        a = (k * 0.9 + 0.1) % 2.2
        t0 = cue(i, 0) + a
        u = ease(seg(t, t0, t0 + 1.0))
        if u <= 0 or u >= 0.99:
            continue
        dx, dy = ARR[k % len(ARR)]
        dx *= 1 + 0.1 * (k // 8); dy *= 1 + 0.1 * (k // 8)
        V.paste_rot(img, BPS[k % 6], lerp(tx + dx, tx + 10, u), lerp(ty + dy, ty - 150, u), (k % 7 - 3) * 4, lerp(0.8, 0.3, u))
    c = ease(seg(t, cue(i, 3), cue(i, 4) + .4))
    if t > cue(i, 3) - 0.05:
        V.ransom(img, f"{int(round(534 * c))} CUSTOMERS", W / 2, 1240, t, cue(i, 3), size=92, seed=14, stagger=0)
        note(img, W / 2, 1110, "TSMC, 2025 · COMPANY PROFILE")
    V.tag(img, tx, ty + 80, "TSMC", anchor="mm", seed=8, size=30)
    V.fig_card(img, 7, "Everyone's factory", 0.1, t)
    return img

def s7(img_t, t):
    i = 7
    cam = V.cam_at([(0, (121, 25, 30)), (1.1, WORLD), (DUR[i], (3, 22, 298))], t)
    img, P = M.render(cam, [("taiwan", 1)])
    ax, ay = P(*AZ); tx, ty = P(*TW)
    dot(img, ax, ay, 8); dot(img, tx, ty, 8)
    a1 = ease(seg(t, cue(i, 0), cue(i, 0) + .3)); a2 = ease(seg(t, cue(i, 3), cue(i, 3) + .3))
    V.paste_rot(img, FAB_S, ax + 60, ay - 110, 0, 0.6 * a1 + .01, a1)
    V.tag(img, max(40, ax - 30), ay + 70, "ARIZONA: 4NM", alpha=a1, anchor="lm", seed=15, size=28)
    note(img, max(40, ax - 30), ay + 130, "SINCE LATE 2024", size=22, alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="lm")
    V.paste_rot(img, FAB_S, tx - 60, ty - 110, 0, 0.6)
    V.tag(img, min(W - 40, tx + 40), ty + 70, "TAIWAN: NEWEST", alpha=a2, anchor="rm", seed=16, size=28)
    note(img, W / 2, 1150, "1.6 & 1.4NM: TAIWAN ONLY BY 2030", size=24, alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)))
    note(img, W / 2, 1205, "TAIWAN ECONOMY MINISTER · FOCUS TAIWAN, DEC. 16, 2026", size=19, alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)))
    V.ransom(img, "BY 2030", W / 2, 1310, t, cue(i, 4), size=100, seed=17)
    V.fig_card(img, 8, "The newest", 0.1, t)
    return img

def s8(img_t, t):
    i = 8
    cam = V.cam_at([(0, (128, 24, 40)), (DUR[i], (126, 24, 36))], t)
    img, P = M.render(cam, [("taiwan", 1)])
    tx, ty = P(*TW)
    V.paste_rot(img, FAB_S, tx, ty - 150, 0, 0.75)
    px, py = 820, 560; sx, sy = 830, 1000
    a1 = ease_out(seg(t, cue(i, 1), cue(i, 1) + .35))
    V.paste_rot(img, PHONE, px, py, 6, 0.9 * a1 + .01, a1)
    V.paste_rot(img, SERVER, sx, sy, -4, 0.85 * a1 + .01, a1)
    V.tag(img, px, py + 170, "NEW IPHONES", alpha=a1, anchor="mm", seed=18, size=26)
    V.tag(img, sx, sy + 180, "AI CHIPS", alpha=a1, anchor="mm", seed=19, size=26)
    d = ImageDraw.Draw(img)
    for k, (gx, gy) in enumerate(((px - 60, py), (sx - 70, sy))):
        V.dashed_line(d, (tx + 40, ty - 60), (gx, gy), ease(seg(t, cue(i, 3), cue(i, 3) + .6)), width=3)
        if t > cue(i, 3):
            for j in range(2):
                q = ((t - cue(i, 3)) * 0.7 + j / 2 + k * .25) % 1
                V.paste_rot(img, CHIP_S, lerp(tx + 40, gx, q), lerp(ty - 60, gy, q), 0, 0.8)
    note(img, 300, 1120, "TRENDFORCE, 3Q 2026", size=22, alpha=ease(seg(t, cue(i, 0), cue(i, 0) + .3)))
    V.fig_card(img, 9, "Why you care", 0.1, t)
    return img

def s9(img_t, t):
    i = 9
    cam = V.cam_at([(0, EA), (DUR[i], EA_CLOSE)], t)
    img, P = M.render(cam, [("taiwan", 1)])
    tx, ty = P(*TW)
    V.place_label(img, P, 114, 30, "CHINA", 30)
    V.ink_circle(img, tx + 5, ty, 190, 280, ease_out(seg(t, cue(i, 0), cue(i, 1) + .4)), seed=3)
    for k in range(4):
        ang = k * 1.57 + t * 0.6
        V.paste_rot(img, CHIP_S, tx + 300 * math.cos(ang), ty + 360 * math.sin(ang), 0, 0.9)
    V.ransom(img, "BUILT IN TAIWAN", W / 2, 1240, t, cue(i, 1), size=92, seed=20)
    note(img, W / 2, 1360, "AS OF DEC. 18, 2026", size=22)
    note(img, W / 2, 1120, "ADVANCED CHIPMAKING: OVER 70% IN TAIWAN · SIA/BCG 2024", size=19)
    V.fig_card(img, 10, "The takeaway", 0.1, t)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9]

# ---------- cover (= frame 0) ----------
def cover():
    img, P = M.render((121, 24.0, 24), [("taiwan", 1)])
    V.place_label(img, P, 114, 31, "CHINA", 32)
    V.place_label(img, P, 127.5, 19, "PACIFIC  OCEAN", 26, italic=True)
    taiwan_fan(img, P, 1.0, 0.7)
    tx, ty = P(*TW)
    V.paste_rot(img, FAB_S, tx + 8, ty - 150, 0, 0.8)
    V.tag(img, tx + 70, ty + 70, "TAIWAN", anchor="lm", seed=1, size=32)
    V.fig_card(img, 1, "Why are most top\nchips made in Taiwan?", 0, 99, x=50, y=250, w=980, size=72)
    V.ransom(img, "ONE ISLAND", W / 2, 1330, 1, 0, size=120, seed=6, stagger=0)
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
    for i, k, snd in ((0, 0, "pop"), (0, 1, "stamp"), (1, 1, "thump"), (1, 3, "stamp"), (2, 0, "paper"), (2, 3, "stamp"),
                      (3, 1, "whoosh"), (3, 3, "pop"), (4, 2, "riser"), (4, 3, "stamp"), (5, 1, "register"), (5, 4, "stamp"),
                      (6, 3, "stamp"), (7, 0, "pop"), (7, 3, "pop"), (7, 4, "stamp"), (8, 1, "pop"), (8, 3, "chime"), (9, 1, "stamp")):
        cues.append({"t": START[i] + cue(i, k), "sound": snd, "gain_db": -5})
    for k in range(8):
        cues.append({"t": START[6] + cue(6, 3) + 0.12 * k, "sound": "tick", "gain_db": -13})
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
