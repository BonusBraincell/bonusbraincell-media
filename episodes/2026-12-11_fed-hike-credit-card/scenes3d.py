#!/usr/bin/env python3
"""BB-20261211-033 The Fed raised rates. Why does your credit card care? (slot A, 2026-12-11). Built on templates/studio3d (plumbing from examples/planes.py).
Follow the quarter point: Fed column -> bank prime column -> card APR stack; $5,000 example; to-scale 22.36% bar.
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
FX, FY, BX, BY, CX, STK = 1.5, 28.0, -1.5, 14.0, 1.5, -2.4   # Fed, bank, card, APR stack: stations step back in depth
FGx, FGy, PGx, PGy = -2.6, 27.6, -4.9, 13.7                 # to-scale rate columns (1 unit = 1 percentage point)
EX = 300.0      # example stage (S4)
PX = 600.0      # to-scale bar stage (S5)
BU = 0.25       # bar units per percentage point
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

def fed_building(x, y=0.0):
    par = S.empty((x, y, 0), "fed")
    p = [S.box((6.0, 4.0, 0.4), (0, 0, 0.2), "metal", bevel=0.03),
         S.box((5.4, 3.5, 0.35), (0, 0, 0.57), "white", bevel=0.03),
         S.box((4.6, 2.2, 3.4), (0, 0.45, 2.45), "white", bevel=0.03),
         S.box((5.6, 3.4, 0.55), (0, 0, 4.42), "white", bevel=0.03),
         S.extrude_profile([(-2.8, 0), (2.8, 0), (0, 1.15)], 3.4, "white", loc=(0, 0, 4.69), name="pediment")]
    for xx in (-2.2, -1.32, -0.44, 0.44, 1.32, 2.2):
        p.append(S.cyl(0.26, 3.4, (xx, -1.35, 2.45), (0, 0, 0), "white", verts=24))
    p.append(S.box((1.0, 0.1, 1.6), (0, -0.7, 1.55), "dark", bevel=0.02))   # door
    S.parent(p, par)
    return par

def bank(x, y=0.0):
    par = S.empty((x, y, 0), "bank")
    p = [S.box((3.8, 2.8, 4.4), (0, 0, 2.2), "white", bevel=0.05),
         S.box((3.96, 2.96, 0.5), (0, 0, 4.15), "navy", bevel=0.03),
         S.cyl(1.0, 0.24, (0, -1.45, 1.9), (math.pi / 2, 0, 0), "metal", verts=48),
         S.torus(0.55, 0.07, (0, -1.6, 1.9), (math.pi / 2, 0, 0), "dark")]
    for xx in (-1.3, 1.3):
        p.append(S.box((0.55, 0.06, 0.9), (xx, -1.41, 3.0), "glass", bevel=0.01))
    S.parent(p, par)
    return par

def card(x, y=0.3, z0=1.0, s=1.0, name="card"):
    par = S.empty((x, y, 0), name)
    w, h = 5.4 * s, 3.4 * s
    p = [S.box((w, 0.14 * s, h), (0, 0, z0 + h / 2), "blue", bevel=0.12 * s),
         S.box((0.8 * s, 0.06 * s, 0.62 * s), (-w * 0.3, -0.08 * s, z0 + h * 0.6), "metal", bevel=0.03 * s),
         S.box((1.8 * s, 0.05 * s, 0.14 * s), (-w * 0.27, -0.08 * s, z0 + h * 0.18), "white", bevel=0.01)]
    for j in range(4):
        p.append(S.box((0.9 * s, 0.05 * s, 0.18 * s), (-w * 0.36 + j * 1.18 * s + 0.45 * s, -0.08 * s, z0 + h * 0.36), "white", bevel=0.01))
    for xx in (-w * 0.3, w * 0.3):
        p.append(S.box((0.25 * s, 0.6 * s, z0 + 0.2 * s), (xx, 0.0, (z0 + 0.2 * s) / 2), "metal", bevel=0.02))
    S.parent(p, par)
    return par

def build():
    S.reset()
    B = {}
    # ---------- hero stage
    S.box((17, 36, 0.3), (0.0, 13.0, -0.15), "ground", bevel=0.1)
    fed_building(FX, FY); bank(BX, BY); card(CX)
    # to-scale rate columns + growing yellow caps
    S.box((1.1, 1.1, 4.0), (FGx, FGy, 2.0), "white", bevel=0.03)
    S.box((1.1, 1.1, 7.0), (PGx, PGy, 3.5), "white", bevel=0.03)
    capF = S.box((1.1, 1.1, 1.0), (0, 0, 0), "yellow", bevel=0.01, name="capF")
    capP = S.box((1.1, 1.1, 1.0), (0, 0, 0), "yellow", bevel=0.01, name="capP")
    # APR stack beside the card (illustrative): prime (white) + quarter-point sliver (yellow) + margin (blue)
    S.box((1.7, 1.7, 2.0), (STK, 0.0, 1.0), "white", bevel=0.03)
    sliver = S.box((1.7, 1.7, 1.0), (0, 0, 0), "yellow", bevel=0.01, name="sliver")
    margin = S.box((1.7, 1.7, 3.0), (STK, 0.0, 3.95), "blue", bevel=0.03, name="margin")
    coin = S.cyl(0.55, 0.16, (FGx, FGy, 6.3), (math.pi / 2, 0, 0), "yellow", verts=48, bevel=0.03, name="coin")
    path1 = S.tube([(FGx, FGy - 1.0, 0.06), (PGx, PGy - 1.0, 0.06)], 0.08, "yellow", "path1")
    path2 = S.tube([(PGx, PGy - 1.0, 0.06), (STK, -1.3, 0.06)], 0.08, "yellow", "path2")
    S.grow(path1, G(2, 0), G(2, 1)); S.grow(path2, G(3, 0), G(3, 1, 0.3))

    fF = G(1, 4); fA0 = G(2, 0, 0.3); fA1 = fA0 + 24; fP = fA1
    fB0 = G(3, 3, -0.2); fB1 = fB0 + 22
    def cF(f): return 0.25 * ease(seg(f, fF, fF + 10))
    def cP(f): return 0.25 * ease(seg(f, fP, fP + 10))
    def sl(f): return 0.45 * ease(seg(f, fB1, fB1 + 10))
    fpop = G(0, 0, 0.3)
    endf = G(4) + 2
    for f in range(0, endf, 1):
        # coin path
        sc = ease(seg(f, fpop, fpop + 8)) if f < fB1 else 1.0 - ease(seg(f, fB1, fB1 + 8))
        sc = max(sc, 0.0001)
        topF = (FGx, FGy, 4.0 + cF(f) + 0.6); topP = (PGx, PGy, 7.0 + cP(f) + 0.6); topS = (STK, 0.0, 2.0 + 0.6)
        if f < fF - 12:
            pos = (FGx, FGy, 5.7 + 0.15 * math.sin(f * 0.18))
        elif f < fA0:
            u = ease(seg(f, fF - 12, fF)); z0 = 5.7 + 0.15 * math.sin((fF - 12) * 0.18)
            pos = (FGx, FGy, z0 + (topF[2] - z0) * u)
        elif f < fB0:
            u = ease(seg(f, fA0, fA1))
            pos = (lerp(topF[0], topP[0], u), lerp(topF[1], topP[1], u), lerp(topF[2], topP[2], u) + 2.6 * math.sin(math.pi * u))
        else:
            u = ease(seg(f, fB0, fB1))
            pos = (lerp(topP[0], topS[0], u), lerp(topP[1], topS[1], u), lerp(topP[2], topS[2], u) + 2.0 * math.sin(math.pi * u))
        kf(coin, f, loc=pos, scale=sc, rot=(math.pi / 2, 0, 0.45 * math.sin(f * 0.07)))
        if f % 2 == 0:
            a, b, c = max(cF(f), 0.0005), max(cP(f), 0.0005), max(sl(f), 0.0005)
            kf(capF, f, loc=(FGx, FGy, 4.0 + a / 2), scale=(1, 1, a))
            kf(capP, f, loc=(PGx, PGy, 7.0 + b / 2), scale=(1, 1, b))
            kf(sliver, f, loc=(STK, 0.0, 2.0 + c / 2), scale=(1, 1, c))
    for o in (coin, capF, capP, sliver):
        set_interp(o)
    B["fed_plate"] = (FX, FY - 1.75, 4.42); B["bank_plate"] = (BX, BY - 1.5, 4.15)
    B["gF"] = (FGx, FGy - 0.55, 4.25); B["gP"] = (PGx, PGy - 0.55, 7.25); B["coin"] = coin
    B["cardtop"] = (CX, 0.1, 4.4)
    B["prime"] = (STK - 0.85, -0.85, 1.0); B["margin"] = (STK - 0.85, -0.85, 3.9); B["mtop"] = (STK, -0.85, 5.45)

    # ---------- example stage (S4): $5,000 balance chips + one small yellow chip
    S.cyl(5.0, 0.2, (EX, 1.0, -0.1), (0, 0, 0), "ground")
    card(EX + 0.6, y=2.4, z0=0.4, s=0.8, name="card2")
    CH = 0.26
    for i in range(10):
        S.cyl(1.0, CH * 0.9, (EX - 0.8, -0.6, CH / 2 + i * CH), (0, 0, 0), "white", bevel=0.03)
    ych = S.cyl(1.0, CH * 0.5, (0, 0, 0), (0, 0, 0), "yellow", bevel=0.02, name="ych")
    fy = G(4, 2, -0.1)
    ztop = 10 * CH + CH * 0.25
    for f in range(G(4) - 2, G(5) + 2, 1):
        u = ease(seg(f, fy - 8, fy + 4))
        kf(ych, f, loc=(EX - 0.8, -0.6, ztop + 2.2 * (1 - u)), scale=1.0 if f >= fy - 8 else 0.0001)
    set_interp(ych)
    B["chips"] = (EX - 1.8, -1.2, 1.4); B["ych"] = (EX - 0.8, -1.2, ztop)

    # ---------- to-scale bar stage (S5): 22.36% average APR, prime 7.25 at the bottom
    S.cyl(4.5, 0.2, (PX, 1.0, -0.1), (0, 0, 0), "ground")
    hp, hr = 7.25 * BU, (22.36 - 7.25) * BU
    barP = S.box((2.6, 1.6, 1.0), (0, 0, 0), "white", bevel=0.02, name="barP")
    barR = S.box((2.6, 1.6, 1.0), (0, 0, 0), "blue", bevel=0.02, name="barR")
    fg = G(5, 1)
    for f in range(G(5) - 2, NF + 2, 2):
        u = max(ease(seg(f, fg, fg + 18)), 0.0005)
        kf(barP, f, loc=(PX, 0, hp * u / 2), scale=(1, 1, hp * u))
        kf(barR, f, loc=(PX, 0, hp * u + hr * u / 2), scale=(1, 1, hr * u))
    set_interp(barP); set_interp(barR)
    B["btop"] = (PX, -0.8, hp + hr); B["bprime"] = (PX + 1.3, -0.8, hp / 2); B["brest"] = (PX + 1.3, -0.8, hp + hr / 2)

    # ---------- camera
    cam, tgt = S.camera(38)
    L = 38
    S.cam_key(cam, tgt, 0, (6.2, -15.5, 10.2), (0.0, 12.0, 3.2), lens=L)
    S.cam_key(cam, tgt, G(1) - 1, (5.2, -14.6, 9.6), (0.0, 12.0, 3.5), lens=L)
    S.cam_key(cam, tgt, G(1), (0.1, 16.2, 4.4), (0.2, 28.0, 3.3), lens=29)
    S.cam_key(cam, tgt, G(2) - 1, (0.4, 16.6, 4.6), (0.2, 28.0, 3.4), lens=29)
    S.cam_key(cam, tgt, G(2), (-3.0, 1.6, 5.8), (-3.0, 14.0, 4.8), lens=29)
    S.cam_key(cam, tgt, G(3) - 1, (-2.6, 2.2, 5.9), (-3.0, 14.0, 4.8), lens=29)
    S.cam_key(cam, tgt, G(3), (0.6, -14.5, 5.0), (0.3, 2.0, 2.9), lens=31)
    S.cam_key(cam, tgt, G(4) - 1, (0.3, -13.8, 4.8), (0.3, 2.0, 2.9), lens=31)
    S.cam_key(cam, tgt, G(4), (EX + 0.8, -10.5, 3.6), (EX, 0, 1.7), lens=L)
    S.cam_key(cam, tgt, G(5) - 1, (EX - 0.6, -10.0, 3.3), (EX, 0, 1.6), lens=L)
    S.cam_key(cam, tgt, G(5), (PX - 1.2, -14.0, 3.4), (PX - 1.6, 0, 2.7), lens=L)
    S.cam_key(cam, tgt, G(6) - 1, (PX - 2.2, -13.6, 3.3), (PX - 1.6, 0, 2.7), lens=L)
    S.cam_key(cam, tgt, G(6), (5.0, -14.0, 9.6), (-1.3, 12.0, 3.0), lens=35)
    S.cam_key(cam, tgt, NF, (6.0, -17.5, 11.0), (-1.3, 12.0, 3.2), lens=35)
    CUTS[:] = [G(1) - 1, G(2) - 1, G(3) - 1, G(4) - 1, G(5) - 1, G(6) - 1]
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
anchors = {k_: B[k_] for k_ in ("fed_plate", "bank_plate", "gF", "gP", "coin", "cardtop", "prime", "margin", "mtop",
                                 "chips", "ych", "btop", "bprime", "brest")}
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "The Fed raised rates. *Why does your card care?*")

def plate(img, a, nm, text, dark=False, size=40):
    """Name text on a building face (projected)."""
    x, y, vis = a[nm]
    if not vis or not (0 < x < W and 0 < y < H):
        return img
    d = ImageDraw.Draw(img, "RGBA"); f = S.font("Black", size)
    d.text((x, y), text, font=f, fill=(S.INK if dark else S.NAVY) + (255,), anchor="mm")
    return img

def plates(img, a, size=40):
    plate(img, a, "fed_plate", "THE FED", size=size); plate(img, a, "bank_plate", "BANK", dark=True, size=size)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k in (0, 1, 2, 3, 6):
        plates(img, a, size=30 if k in (0, 6) else 40)
    if k == 0:
        if t < cue(0, 4):
            S.title(img, "The Fed raised *rates*", t, 0)
        else:
            S.title(img, "Why does *your card* care?", t, cue(0, 4))
        S.tag(img, 60, 470, "DEC 9, 2026", hi=False)
        x, y, _ = a["cardtop"]; S.label(img, x, y, "YOUR CARD", t, cue(0, 4), dx=-60, dy=-120, hi=True, size=36)
    elif k == 1:
        S.title(img, "Step 1: *the Fed*", t, 0)
        S.tag(img, 60, 470, "TO SCALE", hi=False)
        x, y, _ = a["coin"]
        if t < cue(1, 3): S.label(img, x, y, "+0.25 POINT", t, cue(1, 0) + 0.2, dx=200, dy=-40, hi=True, size=34)
        x, y, _ = a["gF"]; S.label(img, x, y, "FED FUNDS TARGET", t, cue(1, 1), dx=150, dy=260, size=32)
        S.big_number(img, "4.00–4.25%", W / 2, 1180, t, cue(1, 4), size=120, sub="+0.25 point · Dec 9, 2026")
    elif k == 2:
        S.title(img, "Step 2: *prime rate*", t, 0)
        S.tag(img, W - 240, 470, "TO SCALE", hi=False)
        x, y, _ = a["gP"]; S.label(img, x, y, "PRIME RATE", t, cue(2, 1), dx=240, dy=150, size=34)
        S.big_number(img, "7.00% → 7.25%", W / 2, 1180, t, cue(2, 3), size=110, sub="Wells Fargo, effective Dec 10, 2026")
    elif k == 3:
        S.title(img, "Step 3: *your card*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["prime"]; S.label(img, x, y, "PRIME", t, cue(3, 0) + 0.3, dx=-40, dy=190, size=34)
        x, y, _ = a["margin"]
        if t < cue(3, 4): S.label(img, x, y, "MARGIN (BANK SETS)", t, cue(3, 1), dx=60, dy=-250, size=34)
        x, y, _ = a["mtop"]; S.label(img, x, y, "YOUR APR ↑", t, cue(3, 4), dx=260, dy=-120, hi=True, size=36)
    elif k == 4:
        S.title(img, "What the hike *costs*", t, 0)
        S.tag(img, 60, 470, "EXAMPLE")
        x, y, _ = a["chips"]; S.label(img, x, y, "$5,000 BALANCE", t, cue(4, 0) + 0.3, dx=-20, dy=-250, size=34)
        S.big_number(img, "≈ $12.50 a year", W / 2, 1215, t, cue(4, 2), size=100, sub="$5,000 × 0.25% · EXAMPLE")
    elif k == 5:
        S.title(img, "The *bigger* number", t, 0)
        S.tag(img, 60, 470, "TO SCALE")
        S.tag(img, 60, 535, "accounts charged interest · Q3 2026 · Fed G.19", hi=False, size=28)
        x, y, _ = a["btop"]; S.label(img, x, y, "AVG CARD APR 22.36%", t, cue(5, 2), dx=0, dy=-70, size=36)
        x, y, _ = a["bprime"]; S.label(img, x, y, "PRIME TODAY 7.25%", t, cue(5, 4), dx=150, dy=80, size=32)
        x, y, _ = a["brest"]; S.label(img, x, y, "THE REST", t, cue(5, 4) + 0.4, dx=170, dy=-40, hi=True, size=34)
    elif k == 6:
        if t < cue(6, 1):
            S.title(img, "The rest: *the bank's margin*", t, 0.1)
        else:
            S.title(img, "Your bank sets *most of the rate*", t, cue(6, 1))
        x, y, _ = a["margin"]; S.label(img, x, y, "MARGIN", t, 0.3, dx=-60, dy=-170, hi=True, size=34)
        S.tag(img, 60, 470, "AS OF DEC 11, 2026", hi=False)
        S.tag(img, 60, 535, "Educational only, not financial advice.", hi=False, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
    plates(img, AN[0], size=30)
    S.title(img, COVER_TITLE, 99, 0, y=330, size=104, max_lines=3)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in (1, 2, 3, 4, 5, 6)]
cues += [{"t": START[0] + 0.3 + LEAD, "sound": "pop", "gain_db": -8},
         {"t": START[1] + cue(1, 4), "sound": "clink", "gain_db": -5}, {"t": START[1] + cue(1, 4) + 0.35, "sound": "stamp", "gain_db": -8},
         {"t": START[2] + LEAD + 0.3, "sound": "swoosh_up", "gain_db": -7}, {"t": START[2] + LEAD + 0.3 + 0.8, "sound": "clink", "gain_db": -5},
         {"t": START[2] + cue(2, 3), "sound": "stamp", "gain_db": -7},
         {"t": START[3] + cue(3, 3) - 0.2, "sound": "swoosh_up", "gain_db": -7}, {"t": START[3] + cue(3, 3) + 0.55, "sound": "thump", "gain_db": -6},
         {"t": START[4] + cue(4, 2) - 0.1, "sound": "coins", "gain_db": -6}, {"t": START[4] + cue(4, 2) + 0.1, "sound": "register", "gain_db": -8},
         {"t": START[5] + cue(5, 1), "sound": "riser", "gain_db": -9}, {"t": START[5] + cue(5, 4), "sound": "stamp", "gain_db": -6},
         {"t": START[6] + 0.3, "sound": "pop", "gain_db": -8}, {"t": START[6] + cue(6, 3), "sound": "pop", "gain_db": -8}]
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
