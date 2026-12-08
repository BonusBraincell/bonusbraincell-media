#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
Episode BB-20261208-028 'How does a tiny snail spread across an island?' (adapted from examples/greenland.py).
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
LEAD, TAIL = 0.15, 0.45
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
L0 = V.MapTex(12, 100, 180, 0, 52, k=1.0)
L1 = V.MapTex(40, 118, 166, 12, 46, k=1.0)
L2 = V.MapTex(180, 136, 148, 22, 32, k=1.0)
L3 = V.MapTex(900, 141.5, 142.8, 26.0, 27.4, k=1.4)
L4 = V.MapTex(4500, 141.98, 142.34, 26.42, 26.92, k=2.2)
M = V.Map([L0, L1, L2, L3, L4])
HAHA = [p for p in V.land_polys() if 142.0 < p[0][0][0] < 142.3 and 26.5 < p[0][0][1] < 26.8]
M.add_highlight("haha", HAHA)
HC = (142.155, 26.668)          # Hahajima centre
NW = (142.122, 26.712); SE = (142.183, 26.627)   # opposite corners (inside the outline)
TOKYO = (139.69, 35.68)

# ---------- code-drawn cutouts ----------
def _rimmed(shape_mask, draw_fn, size):
    rim = shape_mask.filter(ImageFilter.MaxFilter(9))
    sh = rim.filter(ImageFilter.GaussianBlur(7))
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), sh)
    out.paste((248, 246, 240, 255), (0, 0), rim)
    draw_fn(out)
    return out

_snail_cache = {}
def cut_snail(scale=1.0, fill=(200, 196, 188), flip=False):
    """Generic tall-spired land snail, side view (grayscale paper cutout; mustard when it's the one to track)."""
    key = (round(scale, 3), fill, flip)
    if key in _snail_cache:
        return _snail_cache[key]
    s = scale
    w, h = int(230 * s) + 60, int(230 * s) + 60
    o = 30
    def P(pts): return [(o + x * s, o + y * s) for x, y in pts]
    shell = P([(70, 10), (40, 60), (22, 115), (20, 160), (40, 182), (110, 186), (128, 160), (118, 110), (100, 60)])
    body = P([(10, 200), (40, 170), (130, 168), (200, 178), (226, 196), (210, 210), (30, 212)])
    head = P([(196, 182), (214, 160), (222, 166), (210, 186)])
    t1 = P([(206, 166), (212, 120), (218, 121), (214, 168)])
    t2 = P([(214, 170), (234, 132), (240, 135), (220, 172)])
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    for poly in (shell, body, head, t1, t2):
        md.polygon(poly, fill=255)
    def dr(out):
        d = ImageDraw.Draw(out)
        bodyc = (120, 116, 110)
        d.polygon(body, fill=bodyc, outline=V.INK); d.polygon(head, fill=bodyc)
        d.polygon(t1, fill=bodyc); d.polygon(t2, fill=bodyc)
        d.ellipse(P([(208, 114), (220, 126)])[0] + P([(208, 114), (220, 126)])[1], fill=V.INK)
        d.ellipse(P([(232, 126), (244, 138)])[0] + P([(232, 126), (244, 138)])[1], fill=V.INK)
        d.polygon(shell, fill=fill); d.line(shell + [shell[0]], fill=V.INK, width=max(2, int(3 * s)))
        # whorl sutures
        for k, yy in enumerate((48, 82, 118, 152)):
            x0 = 70 - (yy - 10) * 0.33 - 2; x1 = 70 + (yy - 10) * 0.38 + 4
            d.arc(P([(x0, yy - 14), (x1, yy + 14)])[0] + P([(x0, yy - 14), (x1, yy + 14)])[1], 10, 170,
                  fill=V.INK, width=max(2, int(2.5 * s)))
        d.ellipse(P([(86, 150), (118, 182)])[0] + P([(86, 150), (118, 182)])[1], outline=V.INK, width=max(2, int(2.5 * s)))
    out = _rimmed(mask, dr, (w, h))
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    _snail_cache[key] = out
    return out

_bird_cache = {}
def cut_bird(kind="whiteeye", scale=1.0, wing=0.0, flip=False):
    """Generic small songbird, side view, grayscale paper cutout. kind: whiteeye (eye ring) or bulbul (crest, long tail)."""
    key = (kind, round(scale, 3), round(wing, 2), flip)
    if key in _bird_cache:
        return _bird_cache[key]
    s = scale
    w, h = int(330 * s) + 60, int(260 * s) + 60
    o = 30
    def P(pts): return [(o + x * s, o + y * s) for x, y in pts]
    def E(x0, y0, x1, y1):
        a, b = P([(x0, y0), (x1, y1)]); return [a[0], a[1], b[0], b[1]]
    tail_len = 120 if kind == "bulbul" else 80
    body = E(70, 90, 250, 190)
    headb = E(205, 60, 290, 140)
    beak = P([(284, 92), (318, 104), (284, 112)])
    tail = P([(90, 130), (90 - tail_len, 150), (90 - tail_len + 10, 178), (100, 165)])
    wy = -60 * wing
    wingp = P([(110, 120), (230, 118), (200, 160 + wy * 0.2), (120, 150 + wy)])
    legs = [P([(160, 185), (164, 185), (156, 235), (152, 235)]), P([(185, 185), (189, 185), (184, 235), (180, 235)])]
    crest = P([(222, 70), (238, 20), (252, 66)]) if kind == "bulbul" else None
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(body, fill=255); md.ellipse(headb, fill=255); md.polygon(beak, fill=255); md.polygon(tail, fill=255)
    md.polygon(wingp, fill=255)
    for lg in legs: md.polygon(lg, fill=255)
    if crest: md.polygon(crest, fill=255)
    def dr(out):
        d = ImageDraw.Draw(out)
        bc = (150, 146, 140) if kind == "whiteeye" else (112, 108, 104)
        d.polygon(tail, fill=(90, 86, 82), outline=V.INK)
        for lg in legs: d.polygon(lg, fill=V.INK)
        d.ellipse(body, fill=bc, outline=V.INK, width=3)
        if crest: d.polygon(crest, fill=(70, 66, 62), outline=V.INK)
        d.ellipse(headb, fill=bc, outline=V.INK, width=3)
        d.polygon(beak, fill=(60, 58, 55))
        d.polygon(wingp, fill=(96, 92, 88), outline=V.INK)
        for k in range(3):
            d.line(P([(130 + k * 25, 128), (150 + k * 25, 148 + wy * 0.3)]), fill=(200, 196, 188), width=2)
        if kind == "whiteeye":
            d.ellipse(E(250, 82, 276, 108), fill=(250, 249, 245), outline=V.INK, width=2)
        d.ellipse(E(257, 89, 269, 101), fill=V.INK)
    out = _rimmed(mask, dr, (w, h))
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    _bird_cache[key] = out
    return out

def paper_veil(img, a):
    return Image.blend(img, Image.new("RGB", (W, H), V.PAPER), a)

# ---------- dot boards (exact counts: 119 white-eye, 55 bulbul; 17 and 9 survived) ----------
PITCH = 36
LB = [(110 + PITCH * (k % 11), 790 + PITCH * (k // 11)) for k in range(119)]
RB = [(610 + PITCH * (k % 11), 790 + PITCH * (k // 11)) for k in range(55)]
_rng = np.random.default_rng(8)
L_SURV = sorted(_rng.choice(119, 17, replace=False).tolist())
R_SURV = sorted(_rng.choice(55, 9, replace=False).tolist())

def boards(img, t, fill_u, surv_u, fade_u):
    """fill_u: share of dots placed; surv_u: share of survivors lit; fade_u: non-survivors fade."""
    d = ImageDraw.Draw(img)
    for pts, surv in ((LB, L_SURV), (RB, R_SURV)):
        n = int(round(len(pts) * fill_u))
        nlit = int(round(len(surv) * surv_u))
        lit = set(surv[:nlit])
        order = sorted(surv)
        for k, (x, y) in enumerate(pts[:n]):
            if k in lit:
                d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=V.YEL2, outline=V.INK, width=3)
            else:
                g = int(lerp(150, 214, fade_u)); o_ = V.INK if fade_u < 0.5 else (170, 168, 162)
                d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(g, g - 3, g - 8), outline=o_, width=2)
    return nlit

def counters(img, t, txt_l, txt_r, alpha=1.0):
    V.tag(img, 290, 1205, txt_l, alpha=alpha, anchor="mm", size=30, seed=51)
    V.tag(img, 790, 995, txt_r, alpha=alpha, anchor="mm", size=30, seed=52)

def desk_birds(img, alpha=1.0):
    V.paste_rot(img, cut_bird("whiteeye", 0.62), 300, 605, 0, 1.0, alpha)
    V.paste_rot(img, cut_bird("bulbul", 0.62), 800, 605, 0, 1.0, alpha)
    V.tag(img, 290, 735, "WHITE-EYE", alpha=alpha, anchor="mm", size=26, seed=53)
    V.tag(img, 790, 735, "BULBUL", alpha=alpha, anchor="mm", size=26, seed=54)

# ---------- scenes ----------
C0a = (139.3, 31.0, 30); C0b = (141.2, 28.6, 22)
C1 = (142.05, 27.25, 5)
CI = (HC[0], HC[1] - 0.01, 0.24)

def s0(img_t, t):
    i = 0
    cam = V.cam_at([(0, C0a), (DUR[i], C0b)], t)
    img, P = M.render(cam, [("haha", 1)])
    V.place_label(img, P, 137.5, 37.4, "JAPAN", 34)
    tx, ty = P(*TOKYO)
    d = ImageDraw.Draw(img); d.ellipse([tx - 8, ty - 8, tx + 8, ty + 8], fill=V.INK)
    V.tag(img, tx + 18, ty + 30, "TOKYO", anchor="lm", seed=2)
    hx, hy = P(*HC)
    V.ink_circle(img, hx, hy, 70, 62, ease_out(seg(t, cue(i, 1), cue(i, 1) + .7)), seed=1)
    V.tag(img, hx + 84, hy, "HAHAJIMA", alpha=ease(seg(t, cue(i, 1) + .3, cue(i, 1) + .7)), anchor="lm", seed=3)
    a = ease_out(seg(t, 0.1, 0.6))
    V.paste_rot(img, cut_snail(1.05), 820, 720 + 8 * math.sin(t * 2), -4, 1.0, a)
    V.tag(img, 820, 875, "2.5 MM LONG", alpha=a, anchor="mm", seed=4)
    V.fig_card(img, 1, "One tiny snail", 0, t)
    V.ransom(img, "EATEN.", W / 2, 1300, t, cue(i, 3), size=128, seed=6)
    return img

def s1(img_t, t):
    i = 1
    cam = V.cam_at([(0, C0b), (1.6, C1), (DUR[i], (C1[0], C1[1] - 0.15, 4.6))], t)
    img, P = M.render(cam, [("haha", 1)])
    hx, hy = P(*HC)
    V.ink_circle(img, hx, hy, 58, 52, 1, seed=1)
    V.tag(img, hx + 74, hy, "HAHAJIMA", anchor="lm", seed=3)
    d = ImageDraw.Draw(img)
    u = ease(seg(t, cue(i, 3) - .2, cue(i, 3) + .5))
    if u > 0:
        V.dashed_line(d, (hx - 10, hy - 70), (hx - 10 - 40 * u, hy - 70 - 380 * u), 1, width=4)
        V.tag(img, hx - 60, hy - 470, "TOKYO THIS WAY", alpha=ease(seg(t, cue(i, 3) + .3, cue(i, 3) + .6)), anchor="mm", seed=8)
    # Part 1 -> Part 2 tag
    p1 = ease(seg(t, 0.1, 0.4)) * (1 - ease(seg(t, cue(i, 1) + .5, cue(i, 1) + .75)))
    V.tag(img, W / 2 + 40, 560, "PART 1: DUCKS + FISH EGGS", alpha=p1, anchor="mm", size=28, seed=9)
    p2 = ease(seg(t, cue(i, 1) + .75, cue(i, 1) + 1.05)) * (1 - ease(seg(t, cue(i, 4) - .3, cue(i, 4))))
    V.tag(img, W / 2 + 40, 560, "PART 2: SNAILS", alpha=p2, anchor="mm", size=34, seed=10)
    if p2 > 0.01:
        V.paste_rot(img, cut_snail(0.9), 820, 760, 0, 1.0, p2)
    # exhibit card: dropping with an unbroken shell
    e = ease_out(seg(t, cue(i, 4), cue(i, 4) + .5))
    if e > 0:
        spr, pad = V.paper_sprite(360, 300, fill=(244, 242, 236), seed=60, jag=5)
        c = spr.copy(); cd = ImageDraw.Draw(c)
        cd.text((pad + 22, pad + 16), "EXHIBIT A", font=V.font("mono", 24), fill=V.INK)
        rr = np.random.default_rng(3)
        blob = [(pad + 180 + (110 + rr.uniform(-14, 14)) * math.cos(a_) , pad + 175 + (62 + rr.uniform(-10, 10)) * math.sin(a_))
                for a_ in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
        cd.polygon(blob, fill=(214, 211, 203), outline=(120, 116, 110))
        for k in range(14):
            x_, y_ = pad + 180 + rr.uniform(-80, 80), pad + 175 + rr.uniform(-40, 40)
            cd.ellipse([x_ - 4, y_ - 3, x_ + 4, y_ + 3], fill=(150, 146, 140))
        sn = cut_snail(0.42)
        c.paste(sn, (int(pad + 180 - sn.width / 2 + 10), int(pad + 175 - sn.height / 2 - 6)), sn)
        V.paste_rot(img, c, lerp(1300, 770, e), 820, 3, 1.0, 1)
        V.tag(img, 900, 650, "ILLUSTRATION", alpha=e, anchor="mm", size=20, seed=12)
        V.tag(img, 770, 1010, "UNBROKEN", alpha=ease(seg(t, cue(i, 7), cue(i, 7) + .3)), anchor="mm", size=32, seed=11)
    V.fig_card(img, 2, "Part 2: the snail", 0, t)
    return img

def s2(img_t, t):
    i = 2
    img, P = M.render(V.cam_at([(0, (C1[0], C1[1] - 0.15, 4.6)), (DUR[i], (C1[0], C1[1] - 0.3, 4.2))], t))
    img = paper_veil(img, 0.82 * ease(seg(t, 0, 0.5)))
    a = ease(seg(t, 0.2, 0.7))
    desk_birds(img, a)
    fu = ease(seg(t, cue(i, 1), cue(i, 3)))
    boards(img, t, fu, 0, 0)
    counters(img, t, f"{int(round(119 * fu))}", f"{int(round(55 * fu))}", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.ransom(img, "174", 790, 1110, t, cue(i, 1) + .2, size=130, seed=21)
    V.fig_card(img, 3, "The feeding test", 0, t)
    return img

def s3(img_t, t):
    i = 3
    img, P = M.render((C1[0], C1[1] - 0.3, 4.2))
    img = paper_veil(img, 0.82)
    desk_birds(img, 1)
    su = ease(seg(t, cue(i, 0) + .2, cue(i, 2)))
    fade = ease(seg(t, cue(i, 0), cue(i, 0) + .6))
    boards(img, t, 1, su, fade)
    nl = int(round(17 * su)); nr = int(round(9 * su))
    counters(img, t, f"{nl} OF 119 ALIVE", f"{nr} OF 55 ALIVE")
    V.ransom(img, "1 IN 7", W / 2, 1305, t, cue(i, 2) - 0.1, size=118, seed=31)
    V.tag(img, 790, 1110, "LAB FEEDING TEST", alpha=ease(seg(t, 0.2, 0.6)), anchor="mm", size=26, seed=32)
    V.fig_card(img, 4, "Out alive", 0, t)
    return img

def s4(img_t, t):
    i = 4
    img, P = M.render((C1[0], C1[1] - 0.3, 4.2))
    img = paper_veil(img, 0.82)
    a = ease_out(seg(t, 0, 0.35))
    V.paste_rot(img, cut_snail(2.3, fill=V.YEL2), W / 2 - 60, 860, -3, lerp(0.7, 1.0, a), a)
    babies = [(800, 1040, 6), (880, 1010, -8), (950, 1050, 4)]
    for k, (x, y, ang) in enumerate(babies):
        u = seg(t, cue(i, 0) + 0.5 + k * 0.18, cue(i, 0) + 0.75 + k * 0.18)
        if u > 0:
            V.paste_rot(img, cut_snail(0.32), x, y, ang, back(u), min(1, u * 3))
    V.tag(img, 880, 1130, "ILLUSTRATION", alpha=ease(seg(t, cue(i, 0) + .6, cue(i, 0) + 1.0)), anchor="mm", size=24, seed=41)
    V.ransom(img, "BIRTH", W / 2, 1290, t, cue(i, 0) + 0.35, size=124, seed=42)
    V.fig_card(img, 5, "Then this", 0, t)
    return img

def shell_section(img, t, i):
    """Simplified cross-section: tall shell, body inside, mucus seal across the opening, juice drops bounce off."""
    cx = W / 2
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    apex = (cx, 540); bl = (cx - 230, 1090); br = (cx + 230, 1090)
    outer = [apex, (cx - 120, 700), (cx - 200, 900), bl, (cx - 120, 1130), (cx + 120, 1130), br, (cx + 200, 900), (cx + 120, 700)]
    d.polygon([(x + 8, y + 12) for x, y in outer], fill=(20, 18, 15, 70))
    d.polygon(outer, fill=(232, 229, 220, 255), outline=V.INK + (255,))
    d.line(outer + [outer[0]], fill=V.INK + (255,), width=5)
    # inner cavity (cut face) with whorl walls
    for k, yy in enumerate((660, 760, 870, 980)):
        hw = 50 + (yy - 560) * 0.33
        d.line([(cx - hw, yy), (cx + hw, yy + 26)], fill=V.INK + (255,), width=4)
    d.line([(cx, 560), (cx, 1060)], fill=V.INK2 + (255,), width=6)       # central column
    body = [(cx - 150, 1000), (cx - 40, 930), (cx + 80, 940), (cx + 160, 1010), (cx + 150, 1100), (cx - 150, 1100)]
    d.polygon(body, fill=(130, 126, 120, 255), outline=V.INK + (255,))
    for k in range(20):
        x_ = cx - 130 + k * 14
        d.line([(x_, 1040), (x_ + 6, 1052)], fill=(170, 166, 160, 255), width=2)
    seal = ease(seg(t, cue(i, 2) - .1, cue(i, 2) + .5))
    if seal > 0:
        x0, x1 = cx - 170, cx - 170 + 340 * seal
        d.line([(x0, 1124), (x1, 1124)], fill=V.YEL2 + (255,), width=18)
        d.line([(x0, 1114), (x1, 1114)], fill=V.INK + (255,), width=2); d.line([(x0, 1134), (x1, 1134)], fill=V.INK + (255,), width=2)
    img.paste(lay, (0, 0), lay)
    # drops rise toward the opening and bounce back down once sealed
    d2 = ImageDraw.Draw(img)
    t0 = cue(i, 3) - 0.3
    for k in range(5):
        tk = t - t0 - k * 0.22
        if tk <= 0:
            continue
        ph = (tk % 1.3) / 1.3
        y = 1330 - 190 * math.sin(math.pi * ph)
        x = cx - 140 + k * 70
        d2.polygon([(x, y - 22), (x - 13, y + 4), (x + 13, y + 4)], fill=(96, 92, 88))
        d2.ellipse([x - 13, y - 8, x + 13, y + 16], fill=(96, 92, 88), outline=V.INK)

def s5(img_t, t):
    i = 5
    img, P = M.render((C1[0], C1[1] - 0.3, 4.2))
    img = paper_veil(img, 0.86)
    shell_section(img, t, i)
    V.tag(img, 850, 520, "SIMPLIFIED", alpha=ease(seg(t, 0.2, 0.5)), anchor="mm", size=24, seed=61)
    V.tag(img, 860, 1190, "MUCUS SEAL", alpha=ease(seg(t, cue(i, 2) + .3, cue(i, 2) + .6)), anchor="mm", size=26, seed=62)
    V.tag(img, 210, 1350, "DIGESTIVE JUICE", alpha=ease(seg(t, cue(i, 3) - .2, cue(i, 3) + .2)), anchor="mm", size=24, seed=63)
    V.tag(img, 860, 1350, "HYPOTHESIS", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=30, seed=64)
    V.fig_card(img, 6, "Sealed in?", 0, t)
    return img

def flight(u):
    """Bird path NW corner -> SE corner as an arc (lon, lat)."""
    lo = lerp(NW[0], SE[0], u) + 0.03 * math.sin(math.pi * u)
    la = lerp(NW[1], SE[1], u) + 0.018 * math.sin(math.pi * u)
    return lo, la

def snail_group(img, P, lon, lat, seed, n=4, alpha=1.0):
    x0, y0 = P(lon, lat)
    rr = np.random.default_rng(seed)
    for k in range(n):
        V.paste_rot(img, cut_snail(0.28, flip=bool(k % 2)), x0 + rr.uniform(-50, 50), y0 + rr.uniform(-34, 34), rr.uniform(-10, 10), 1.0, alpha)

def s6(img_t, t):
    i = 6
    cam = V.cam_at([(0, (C1[0], C1[1] - 0.3, 4.2)), (1.4, CI), (DUR[i], (CI[0], CI[1], 0.22))], t)
    img, P = M.render(cam, [("haha", 1)])
    img = paper_veil(img, 0.82 * (1 - ease(seg(t, 0, 0.6))))
    ga = ease(seg(t, cue(i, 1), cue(i, 1) + .4))
    if ga > 0:
        snail_group(img, P, *NW, seed=3, alpha=ga)
        snail_group(img, P, *SE, seed=4, alpha=ga)
    d = ImageDraw.Draw(img)
    u = ease(seg(t, cue(i, 3), cue(i, 5) + .3))
    if u > 0:
        pts = [P(*flight(k / 40)) for k in range(41)]
        nshow = int(40 * u)
        for k in range(0, nshow, 2):
            d.line([pts[k], pts[k + 1]], fill=V.INK, width=4)
    if cue(i, 3) < t:
        V.tag(img, W / 2, 480, "AS RELATED AS NEIGHBORS", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)), anchor="mm", size=30, seed=71)
    b = ease(seg(t, cue(i, 5), DUR[i] - 0.3))
    if b > 0 and t >= cue(i, 5):
        bx, by = P(*flight(b))
        V.paste_rot(img, cut_bird("whiteeye", 0.45, wing=0.5 + 0.5 * math.sin(t * 14), flip=False), bx, by - 40, -8, 1.0, 1)
    V.tag(img, 900, 1340, "SIMPLIFIED OUTLINE", alpha=0.9 * ease(seg(t, 1.2, 1.6)), anchor="mm", size=20, seed=72)
    V.ransom(img, "BIRDS", W / 2, 1300, t, cue(i, 6) - 0.05, size=120, seed=73)
    V.fig_card(img, 7, "The genes fit", 0, t)
    return img

def s7(img_t, t):
    i = 7
    cam = V.cam_at([(0, (CI[0], CI[1], 0.22)), (DUR[i], (CI[0], CI[1] + 0.05, 0.9))], t)
    img, P = M.render(cam, [("haha", 1)])
    u = ease(seg(t, 0.1, DUR[i] - 0.4))
    sx, sy = P(lerp(SE[0] + 0.02, NW[0] - 0.05, u), lerp(SE[1] - 0.02, NW[1] + 0.05, u))
    sx = min(max(sx, 200), 880)
    flap = 0.5 + 0.5 * math.sin(t * 14)
    V.paste_rot(img, cut_bird("whiteeye", 0.62, wing=flap, flip=True), sx, sy - 70, 6, 1.0, 1)
    V.paste_rot(img, cut_snail(0.36, fill=V.YEL2), sx + 10, sy + 40, 0, 1.0, 1)
    V.tag(img, W / 2, 560, "LAB RESULT", alpha=ease(seg(t, cue(i, 0), cue(i, 0) + .3)), anchor="mm", size=30, seed=81)
    V.tag(img, W / 2, 630, "WILD ODDS UNKNOWN", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=30, seed=82)
    if t < cue(i, 6):
        V.ransom(img, "A RIDE", W / 2, 1300, t, cue(i, 4), size=110, seed=83)
    V.fig_card(img, 8, "A ride, not the end", 0, t)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6, s7]

# ---------- cover (= frame 0) ----------
def cover():
    img, P = M.render((140.6, 30.6, 26), [("haha", 1)])
    V.place_label(img, P, 137.5, 37.4, "JAPAN", 34)
    tx, ty = P(*TOKYO)
    d = ImageDraw.Draw(img); d.ellipse([tx - 8, ty - 8, tx + 8, ty + 8], fill=V.INK)
    V.tag(img, tx + 18, ty + 30, "TOKYO", anchor="lm", seed=2)
    hx, hy = P(*HC)
    V.ink_circle(img, hx, hy, 70, 62, 1, seed=1)
    V.tag(img, hx + 84, hy, "HAHAJIMA", anchor="lm", seed=3)
    V.paste_rot(img, cut_bird("whiteeye", 1.0, wing=0.3), 800, 900, -6, 1.0, 1)
    V.paste_rot(img, cut_snail(1.25, fill=V.YEL2), 280, 1180, 4, 1.0, 1)
    V.fig_card(img, 1, "How does a tiny snail\nspread across an island?", 0, 99, x=50, y=250, w=980, size=76)
    V.ransom(img, "IT GETS EATEN", W / 2, 1460, 1, 0, size=112, seed=4, stagger=0)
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
        cues.append({"t": START[i], "sound": "whoosh", "gain_db": -7})
    for i, k, s, g in ((0, 3, "stamp", -4), (1, 7, "crack", -6), (2, 1, "stamp", -5), (3, 2, "stamp", -4),
                       (4, 0, "chime", -6), (5, 2, "thump", -6), (6, 6, "stamp", -4), (7, 4, "swoosh_up", -6)):
        cues.append({"t": START[i] + cue(i, k) + (0.35 if (i == 4) else 0), "sound": s, "gain_db": g})
    t0, t1 = cue(3, 0) + .2, cue(3, 2)
    for k in range(9):
        cues.append({"t": START[3] + t0 + (t1 - t0) * k / 8, "sound": "pop", "gain_db": -11})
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
