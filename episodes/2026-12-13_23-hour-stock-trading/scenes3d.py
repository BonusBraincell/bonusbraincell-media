#!/usr/bin/env python3
"""BB-20261213-038 Stocks now trade 23 hours a day. What changes? (slot B, 2026-12-13). Built on templates/studio3d (plumbing from examples/planes.py).
Stage 1: 24-hour dial (white regular, blue early/late, yellow new overnight, dark 8-9 p.m. pause). Stage 2: illustrative order book whose yellow spread widens at night.
Usage: python3 scenes3d.py spec.json OUT_DIR [--stills]
Internals: --part k n renders Blender frames for worker k of n (called by the main process)."""
import json, math, os, subprocess, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
def _find_templates():
    d = HERE
    for _ in range(5):
        if os.path.isdir(os.path.join(d, "templates", "studio3d")):
            return os.path.join(d, "templates")
        if os.path.basename(d) == "templates":
            return d
        d = os.path.dirname(d)
    raise SystemExit("templates/ not found")
TPL = _find_templates()
sys.path.insert(0, os.path.join(TPL, "studio3d")); sys.path.insert(0, TPL)
import s3d as S
from s3d import W, H, FPS, ease, ease_out, seg, lerp

SPEC_PATH, OUT = sys.argv[1], sys.argv[2]
STILLS = "--stills" in sys.argv
PART = None
if "--part" in sys.argv:
    k = sys.argv.index("--part"); PART = (int(sys.argv[k + 1]), int(sys.argv[k + 2]))
os.makedirs(OUT, exist_ok=True)
SPEC = json.load(open(SPEC_PATH))
import render_episode as RE
VOICE = RE.narrator_for(SPEC)[0]          # approved-roster rotation (templates/voices.json); never hardcode
COVER_HOLD, LEAD, TAIL = 0.5, 0.15, 0.38
SPEED_K = 1.0
HOLD = {}                                 # extra beats after a scene's narration, e.g. {5: 0.6}

# ---------------------------------------------------------------- narration + timing (same as Vox kit)
def narrate():
    info = []; kk = None
    for i, sc in enumerate(SPEC["scenes"]):
        p = os.path.join(OUT, f"vo_{i}.wav")
        if not os.path.exists(p):
            if kk is None:
                from kokoro_onnx import Kokoro
                kk = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
            RE.tts_scene(RE.clean_tts(sc["tts"]), VOICE, float(sc.get("speed", 1.05)) * SPEED_K, p, kk,
                         np.random.default_rng(1000 + i), {})
        with wave.open(p) as w:
            info.append(w.getnframes() / w.getframerate())
    return info
VO = narrate()
DUR = [LEAD + d + TAIL + HOLD.get(i, 0) for i, d in enumerate(VO)]
START, acc = [], COVER_HOLD
for d in DUR:
    START.append(acc); acc += d
TOTAL = acc
NF = int(round(TOTAL * FPS))
PH = []
for i, sc in enumerate(SPEC["scenes"]):
    parts = [p.strip() for p in sc["caption"].split("|")]
    wts = [len(p) + 6 for p in parts]; tot = sum(wts); t = LEAD; out = []
    for p, w_ in zip(parts, wts):
        out.append((t, p)); t += VO[i] * w_ / tot
    PH.append(out)
def cue(i, k):
    return PH[i][min(k, len(PH[i]) - 1)][0]
def G(i, k=None, dt=0.0):
    """Global frame number of scene i start, or of its phrase k."""
    return int(round((START[i] + (cue(i, k) if k is not None else 0) + dt) * FPS))
def cap_chunks(i):
    ch, cur, t0 = [], "", None
    for t, p in PH[i]:
        if cur and len(cur) + 1 + len(p) > 30:
            ch.append((t0, cur)); cur, t0 = p, t
        else:
            cur = (cur + " " + p).strip(); t0 = t if t0 is None else t0
    ch.append((t0, cur)); return ch
CAPS = [cap_chunks(i) for i in range(len(PH))]

# ---------------------------------------------------------------- 3D BUILD (Blender)
CZ, R = 4.0, 3.0            # dial centre height, ring radius (stage 1 at x=0)
X0 = 60.0                   # order book stage (stage 2)
CUTS = []

def fcurves_of(o):
    ad = o.animation_data
    if not (ad and ad.action):
        return []
    try:
        return list(ad.action.fcurves)
    except Exception:
        fcs = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    fcs += list(bag.fcurves)
        return fcs

def kf(o, f, loc=None, scale=None, rot=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        o.keyframe_insert("scale", frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)

def set_interp(o, it="LINEAR"):
    for fc in fcurves_of(o):
        for kp in fc.keyframe_points:
            kp.interpolation = it

def dial_pt(h, r, y=0.0, dz=0.0):
    th = 2 * math.pi * h / 24.0
    return (r * math.sin(th), y, CZ + dz + r * math.cos(th))

def kind(h):
    if 20 <= h < 21: return None
    if h >= 21 or h < 4: return "yellow"
    if 9.5 <= h < 16: return "white"
    return "blue"

def build():
    S.reset()
    B = {}
    # ---------- stage 1: 24-hour dial
    S.box((12, 6, 0.3), (0, 2.0, -0.15), "ground", bevel=0.1)
    S.cyl(R + 0.75, 0.35, (0, 0.35, CZ), (math.pi / 2, 0, 0), "navy", verts=96, bevel=0.04)
    S.box((2.4, 1.2, CZ - R - 0.6), (0, 0.4, (CZ - R - 0.6) / 2), "navy", bevel=0.05)
    for k in range(48):
        h = k / 2 + 0.25
        th = 2 * math.pi * h / 24
        S.box((0.34, 0.2, 0.8), dial_pt(h, R, y=0.05), "dark", bevel=0.03, rot=(0, th, 0))
    f_ov = G(1, 2)                # yellow pops on "from 9 p.m."
    f_wb = G(2, 0)                # white/blue pulse
    segs = []
    for k in range(48):
        h = k / 2 + 0.25; c = kind(k / 2)
        if c is None:
            continue
        th = 2 * math.pi * h / 24
        o = S.box((0.36, 0.3, 0.82), (0, 0, 0), c, bevel=0.03, name=f"seg{k}")
        loc = dial_pt(h, R, y=-0.12)
        if c == "yellow":
            # order: 9 p.m. -> 4 a.m. clockwise
            hh = (k / 2 - 21) % 24
            fin = f_ov + int(hh * 2.2)
            kf(o, 0, loc=loc, scale=1.0, rot=(0, th, 0))
            kf(o, G(1) + 2, scale=1.0)
            kf(o, G(1) + 10, scale=0.0001)
            kf(o, fin, scale=0.0001)
            kf(o, fin + 6, scale=1.0)
        else:
            hh = (k / 2 - 4) % 24
            fp = f_wb + int(hh * 1.6)
            kf(o, 0, loc=loc, scale=1.0, rot=(0, th, 0))
            kf(o, fp, scale=1.0); kf(o, fp + 5, scale=1.18); kf(o, fp + 11, scale=1.0)
        segs.append(o)
    # hub + hand pointing at 2 a.m.
    S.cyl(0.42, 0.5, (0, -0.25, CZ), (math.pi / 2, 0, 0), "white", verts=48, bevel=0.03)
    th2 = 2 * math.pi * 2 / 24
    S.box((0.16, 0.14, 2.0), dial_pt(2, 1.0, y=-0.45), "white", bevel=0.03, rot=(0, th2, 0))
    B["d_top"] = dial_pt(0, R - 1.0, y=-0.5); B["d_right"] = dial_pt(6, R - 1.05, y=-0.5)
    B["d_bot"] = dial_pt(12, R - 1.0, y=-0.5); B["d_left"] = dial_pt(18, R - 1.05, y=-0.5)
    B["ov"] = dial_pt(0.5, R + 0.4, y=-0.3); B["pause"] = dial_pt(20.5, R + 0.4, y=-0.3)
    B["reg"] = dial_pt(12.75, R + 0.4, y=-0.3); B["early"] = dial_pt(6.75, R + 0.4, y=-0.3)
    B["late"] = dial_pt(18.0, R + 0.4, y=-0.3); B["hand"] = dial_pt(2, 2.0, y=-0.5)

    # ---------- stage 2: illustrative order book
    S.box((11, 7, 0.3), (X0, 1.5, -0.15), "ground", bevel=0.1)
    S.box((8.4, 0.5, 0.12), (X0, 0, 0.06), "metal", bevel=0.02)
    SP, W0 = 0.7, 0.55
    dayB = [1.8, 2.4, 2.9, 2.5, 2.0]; dayA = [1.7, 2.3, 2.8, 2.6, 2.1]
    ngtB = [0.0, 0.0, 0.9, 1.1, 0.7]; ngtA = [0.0, 0.0, 0.8, 1.2, 0.6]
    fbR, faR = G(3, 1), G(3, 2)
    fN0 = G(5, 1, -0.2); fN1 = fN0 + 34
    stacks = []
    for side, day, ngt, f_r, col in ((-1, dayB, ngtB, fbR, "blue"), (1, dayA, ngtA, faR, "white")):
        for i in range(5):
            o = S.box((W0, 0.9, 1.0), (0, 0, 0), col, bevel=0.03, name=f"st{side}{i}")
            x = X0 + side * (W0 + SP * i)
            for f in range(G(3) - 4, NF + 3, 2):
                u = ease(seg(f, f_r + 2 * i, f_r + 2 * i + 14))
                v = ease(seg(f, fN0 + (4 - i) * 2, fN1 + (4 - i) * 2))
                hgt = max(0.0005, u * lerp(day[i], ngt[i], v))
                kf(o, f, loc=(x, 0, 0.12 + hgt / 2), scale=(1, 1, hgt))
            set_interp(o); stacks.append(o)
    bar = S.box((1.0, 0.6, 0.22), (0, 0, 0), "yellow", bevel=0.02, name="spread")
    w_day = 2 * (W0 - W0 / 2); w_ngt = 2 * (W0 + 2 * SP - W0 / 2)
    fbar = G(4, 2)
    for f in range(G(3) - 4, NF + 3, 2):
        u = ease(seg(f, fbar, fbar + 9))
        v = ease(seg(f, fN0 + 6, fN1 + 4))
        w = max(0.0005, lerp(w_day, w_ngt, v) * u)
        kf(bar, f, loc=(X0, -0.2, 0.25), scale=(w, 1, max(0.0005, u)))
    set_interp(bar)
    # S7: limit flag drops into the gap near the ask side
    flag = S.empty((0, 0, 0), "flag")
    p = [S.cyl(0.06, 2.4, (0, 0, 1.2), (0, 0, 0), "white", verts=16, bevel=0.0),
         S.box((0.9, 0.08, 0.55), (0.45, 0, 2.1), "white", bevel=0.02)]
    S.parent(p, flag)
    fl = G(7, 1)
    kf(flag, 0, loc=(X0 + 1.05, -0.2, 9.0)); kf(flag, fl, loc=(X0 + 1.05, -0.2, 9.0)); kf(flag, fl + 10, loc=(X0 + 1.05, -0.2, 0.2))
    B["bids"] = (X0 - W0 - SP * 3, 0, 3.2); B["asks"] = (X0 + W0 + SP * 3, 0, 3.2)
    B["bbid"] = (X0 - W0, -0.3, 2.0); B["bask"] = (X0 + W0, -0.3, 1.9)
    B["bar"] = (X0, -0.5, 0.35); B["nbid"] = (X0 - W0 - 2 * SP, -0.3, 1.0); B["nask"] = (X0 + W0 + 2 * SP, -0.3, 0.9)
    B["flag"] = (X0 + 1.5, -0.2, 2.5)

    # ---------- camera (one move per sentence)
    cam, tgt = S.camera(34)
    S.cam_key(cam, tgt, 0, (0.0, -13.8, 6.0), (0.0, 0.0, 5.45), lens=34)
    S.cam_key(cam, tgt, G(1) - 1, (0.6, -14.4, 6.2), (0.0, 0.0, 5.5), lens=34)
    S.cam_key(cam, tgt, G(1), (-1.2, -13.4, 6.6), (0.0, 0.0, 5.3), lens=36)
    S.cam_key(cam, tgt, G(2) - 1, (-0.6, -13.0, 6.6), (0.0, 0.0, 5.3), lens=36)
    S.cam_key(cam, tgt, G(2), (1.6, -15.2, 4.6), (0.0, 0.0, 4.5), lens=33)
    S.cam_key(cam, tgt, G(3) - 1, (1.0, -15.6, 4.8), (0.0, 0.0, 4.5), lens=33)
    S.cam_key(cam, tgt, G(3), (X0 - 0.8, -11.0, 6.0), (X0, 0.0, 1.1), lens=28)
    S.cam_key(cam, tgt, G(4) - 1, (X0 - 0.3, -10.4, 5.8), (X0, 0.0, 1.1), lens=28)
    S.cam_key(cam, tgt, G(4), (X0 + 0.3, -8.6, 4.6), (X0, 0.0, 1.2), lens=30)
    S.cam_key(cam, tgt, G(5) - 1, (X0, -8.2, 4.5), (X0, 0.0, 1.2), lens=30)
    S.cam_key(cam, tgt, G(5), (X0 - 0.6, -10.6, 5.6), (X0, 0.0, 1.0), lens=28)
    S.cam_key(cam, tgt, G(6) - 1, (X0, -10.0, 5.4), (X0, 0.0, 1.0), lens=28)
    S.cam_key(cam, tgt, G(6), (X0 + 1.6, -10.8, 6.6), (X0, 0.0, 0.9), lens=28)
    S.cam_key(cam, tgt, G(7) - 1, (X0 + 1.2, -10.4, 6.4), (X0, 0.0, 0.9), lens=28)
    S.cam_key(cam, tgt, G(7), (X0 + 0.6, -8.4, 4.4), (X0 + 0.4, 0.0, 1.3), lens=30)
    S.cam_key(cam, tgt, G(8) - 1, (X0 + 0.4, -8.0, 4.3), (X0 + 0.4, 0.0, 1.3), lens=30)
    S.cam_key(cam, tgt, G(8), (0.0, -14.0, 5.6), (0.0, 0.0, 4.8), lens=34)
    S.cam_key(cam, tgt, NF, (0.0, -16.0, 5.4), (0.0, 0.0, 4.8), lens=34)
    CUTS[:] = [G(i) - 1 for i in range(1, 9)]
    for o in (cam, tgt, cam.data):
        for fc in fcurves_of(o):
            for kp in fc.keyframe_points:
                if int(kp.co[0]) in CUTS:
                    kp.interpolation = "CONSTANT"
                if int(kp.co[0]) - 1 in CUTS:
                    kp.handle_left_type = "VECTOR"; kp.handle_right_type = "VECTOR"
            fc.update()
    return B

# ---------------------------------------------------------------- render Blender frames (worker mode)
FR = os.path.join(OUT, "frames")
if PART is not None:
    B = build()
    k, n = PART
    a, b = NF * k // n, NF * (k + 1) // n - 1
    S.render_range(FR, a, b)
    sys.exit(0)

# ---------------------------------------------------------------- main: anchors for 2D labels
import bpy  # noqa: E402
B = build()
anchors = dict(B)
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Stocks now trade *23 hours a day*")

def plate(img, a, nm, text, size=30, col=None):
    x, y, vis = a[nm]
    if not vis or not (0 < x < W and 0 < y < H):
        return img
    d = ImageDraw.Draw(img, "RGBA"); f = S.font("Black", size)
    d.text((x, y), text, font=f, fill=(col or S.MUTED) + (255,), anchor="mm")
    return img

def dial_plates(img, a):
    for nm, tx in (("d_top", "12 AM"), ("d_right", "6 AM"), ("d_bot", "NOON"), ("d_left", "6 PM")):
        plate(img, a, nm, tx, size=30, col=S.INK)

def lab(img, a, nm, text, t, t_in, dx, dy, hi=False, size=34):
    x, y, vis = a[nm]
    if vis:
        S.label(img, x, y, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k in (0, 1, 2, 8):
        dial_plates(img, a)
    if k == 0:
        if t < cue(0, 2):
            S.title(img, "Stocks now trade *23 hours a day*", t, 0)
        else:
            S.title(img, "Why can *2 a.m.* cost you?", t, cue(0, 2))
            lab(img, a, "hand", "2 A.M.", t, cue(0, 2) + 0.1, 230, -60, size=32)
    elif k == 1:
        S.title(img, "New since *Dec. 6*", t, 0)
        lab(img, a, "ov", "NEW: 9 P.M.–4 A.M. ET", t, cue(1, 2), 150, -90, hi=True, size=32)
    elif k == 2:
        S.title(img, "*23 of 24* hours", t, 0)
        lab(img, a, "early", "EARLY 4–9:30 A.M.", t, cue(2, 0) + 0.2, -60, 150, size=28)
        lab(img, a, "late", "LATE 4–8 P.M.", t, cue(2, 1), 40, -170, size=28)
        lab(img, a, "reg", "REGULAR 9:30–4", t, cue(2, 1) + 0.3, 170, -200, size=28)
        lab(img, a, "pause", "PAUSE 8–9 P.M.", t, cue(2, 2), -10, -230, size=28)
    elif k == 3:
        S.title(img, "Every trade has *two sides*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        lab(img, a, "bids", "BIDS (BUYERS)", t, cue(3, 1), -40, -220, size=32)
        lab(img, a, "asks", "ASKS (SELLERS)", t, cue(3, 2), 40, -220, size=32)
    elif k == 4:
        S.title(img, "The *spread*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        S.tag(img, W - 200, 540, "NOON", hi=False)
        lab(img, a, "bbid", "BEST BID", t, cue(4, 0) + 0.3, -190, -250, size=30)
        lab(img, a, "bask", "BEST ASK", t, cue(4, 1), 190, -250, size=30)
        lab(img, a, "bar", "SPREAD", t, cue(4, 2), 0, 230, hi=True, size=34)
    elif k == 5:
        S.title(img, "The gap *widens*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        S.tag(img, W - 200, 540, "2 A.M.", hi=False)
        lab(img, a, "bar", "SPREAD", t, cue(5, 2), 0, -330, hi=True, size=34)
        S.tag(img, 60, 1250, "SEC Investor.gov, Dec. 7, 2026", hi=False, size=28)
    elif k == 6:
        S.title(img, "Week one *data*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE BOOK")
        S.big_number(img, "15 of 15", W / 2, 1150, t, cue(6, 1), size=150,
                     sub="Top 15 tickers, wider overnight · Massive")
    elif k == 7:
        S.title(img, "*Limit* orders", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        lab(img, a, "flag", "YOUR LIMIT", t, cue(7, 1) + 0.4, 160, -200, size=34)
        S.tag(img, 60, 1250, "SEC Investor.gov", hi=False, size=28)
    elif k == 8:
        S.title(img, "Open isn't *busy*", t, 0)
        S.tag(img, 60, 470, "AS OF DEC. 13, 2026", hi=False)
        S.tag(img, 60, 535, "Educational only, not financial advice.", hi=False, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
    dial_plates(img, AN[0])
    S.title(img, COVER_TITLE, 99, 0, y=330, size=104, max_lines=2)
    return img

def frame(fi):
    if fi / FPS < COVER_HOLD:
        return COVER
    img = S.composite(BG, os.path.join(FR, f"f_{fi:04d}.png"))
    img = overlays(img, fi)
    k0 = int(round(START[0] * FPS))
    if fi - k0 < 9:
        img = Image.blend(COVER, img, ease((fi - k0) / 9))
    return img

if STILLS:
    SD = os.path.join(OUT, "stills_raw"); os.makedirs(SD, exist_ok=True)
    picks = [0] + [int(round((START[k] + DUR[k] * f_) * FPS)) for k in range(len(START)) for f_ in (0.15, 0.5, 0.9)]
    for fi in picks:
        if not os.path.exists(os.path.join(SD, f"f_{fi:04d}.png")):
            S.render_still(os.path.join(SD, f"f_{fi:04d}.png"), fi)
    FR = SD
    COVER = cover_from(os.path.join(SD, "f_0000.png"))
    COVER.save(os.path.join(OUT, "cover.png")); COVER.convert("RGB").save(os.path.join(OUT, "cover.jpg"), quality=92)
    for fi in picks[1:]:
        frame(fi).save(os.path.join(OUT, f"still_{fi:04d}.jpg"), quality=85)
    print("stills", len(picks), "total", round(TOTAL, 2)); sys.exit(0)

# Blender frames in 2 parallel workers (each rebuilds the scene; Workbench ~1 s/frame at 720x1280)
if any(not os.path.exists(os.path.join(FR, f"f_{fi:04d}.png")) for fi in range(NF)):
    procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), SPEC_PATH, OUT, "--part", str(k), "2"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for k in range(2)]
    for p in procs:
        p.wait()
missing = [fi for fi in range(NF) if not os.path.exists(os.path.join(FR, f"f_{fi:04d}.png"))]
if missing:
    raise SystemExit(f"Blender frames missing: {missing[:5]}... ({len(missing)})")
COVER = cover_from(os.path.join(FR, "f_0000.png"))
COVER.save(os.path.join(OUT, "cover.png")); COVER.convert("RGB").save(os.path.join(OUT, "cover.jpg"), quality=92)

def worker(wi, nw):
    a, b = NF * wi // nw, NF * (wi + 1) // nw
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", os.path.join(OUT, f"part{wi}.mp4")], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(frame(fi).convert("RGB").tobytes())
    p.stdin.close(); p.wait()
pids = []
for wi in range(2):
    pid = os.fork()
    if pid == 0:
        worker(wi, 2); os._exit(0)
    pids.append(pid)
for pid in pids:
    os.waitpid(pid, 0)
with open(os.path.join(OUT, "parts.txt"), "w") as f:
    for wi in range(2):
        f.write(f"file 'part{wi}.mp4'\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "parts.txt"),
                "-c", "copy", os.path.join(OUT, "silent.mp4")], check=True)

# ---------------------------------------------------------------- audio: narration + sfx + music + room tone
import sfx as SFX  # noqa: E402
SR = 48000; n = int(TOTAL * SR) + SR; mix = np.zeros(n, np.float32)
for i in range(len(VO)):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(OUT, f"vo_{i}.wav"), "-ar", str(SR), "-ac", "1",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    au = np.frombuffer(raw, np.float32); s0_ = int((START[i] + LEAD) * SR); mix[s0_:s0_ + len(au)] += au[: n - s0_]
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, len(START))]
cues += [{"t": START[0] + cue(0, 2), "sound": "tock", "gain_db": -8},
         {"t": START[1] + cue(1, 2), "sound": "chime", "gain_db": -8},
         {"t": START[2] + cue(2, 0) + 0.2, "sound": "pop", "gain_db": -9}, {"t": START[2] + cue(2, 2), "sound": "thump", "gain_db": -8},
         {"t": START[3] + cue(3, 2), "sound": "swoosh_up", "gain_db": -9}, {"t": START[3] + cue(3, 3), "sound": "swoosh_up", "gain_db": -9},
         {"t": START[4] + cue(4, 2), "sound": "pop", "gain_db": -7},
         {"t": START[5] + cue(5, 1), "sound": "riser", "gain_db": -9}, {"t": START[5] + cue(5, 3), "sound": "stamp", "gain_db": -7},
         {"t": START[6] + cue(6, 1), "sound": "stamp", "gain_db": -7},
         {"t": START[7] + cue(7, 1) + 0.3, "sound": "thump", "gain_db": -7},
         {"t": START[8] + cue(8, 2), "sound": "chime", "gain_db": -8}]
fx = SFX.build_track(cues, TOTAL + 1); mix[: len(fx)] += fx[: n]
mus = SPEC.get("music")
if mus:
    bed = SFX.music_bed(TOTAL + 1, seed=7, peak_db=mus.get("peak_db", -30), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
    mix[: len(bed)] += bed[: n]
mix += RE.room_tone(n, SR, -50, 5)
mix = np.clip(mix / max(1.0, np.max(np.abs(mix)) / 0.89), -1, 1)
mix[: int(TOTAL * SR)].astype(np.float32).tofile(os.path.join(OUT, "mix.f32"))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "silent.mp4"), "-f", "f32le", "-ar", str(SR), "-ac", "1",
                "-i", os.path.join(OUT, "mix.f32"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                os.path.join(OUT, "video.mp4")], check=True)
def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
rows = []
for i in range(len(CAPS)):
    for j, (t0, txt) in enumerate(CAPS[i]):
        t1 = CAPS[i][j + 1][0] if j + 1 < len(CAPS[i]) else DUR[i] - 0.05
        rows.append((START[i] + t0, START[i] + t1, txt))
with open(os.path.join(OUT, "captions.srt"), "w") as f:
    for k, (a, b, txt) in enumerate(rows, 1):
        f.write(f"{k}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
st = RE.audio_stats(os.path.join(OUT, "video.mp4"))
lo, hi = SPEC.get("duration_range", [30, 55])
qa = {"workflow": "studio3d", "kit": "templates/studio3d v1", "duration_s": round(TOTAL, 2), "duration_range": [lo, hi],
      "duration_ok": lo <= TOTAL <= hi, "size": [W, H], "fps": FPS, "first_frame": "cover", "narrator": VOICE,
      "audio": st if isinstance(st, dict) else {}, "scenes": len(SPEC["scenes"]), "pass_": lo <= TOTAL <= hi}
json.dump(qa, open(os.path.join(OUT, "qa-report.json"), "w"), indent=2, default=str)
print("done", round(TOTAL, 2), "pass" if qa["pass_"] else "FAIL duration")
