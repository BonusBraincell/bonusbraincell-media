#!/usr/bin/env python3
"""BB-20261210-032 Why did the Tesla-SpaceX merger talks fall apart? (slot B, 2026-12-10). Built on templates/studio3d (plumbing from examples/planes.py).
Negotiating table + boss on both sides, committees, all-stock chip swap, premium columns, table split.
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
SX = 300.0      # shares stage (S3)
PX = 600.0      # premium columns stage (S4)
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

def pawn(name, color="metal", s=1.0):
    """Generic figure (game-piece style, no likeness)."""
    par = S.empty((0, 0, 0), name)
    parts = [S.cyl(0.55 * s, 0.22 * s, (0, 0, 0.11 * s), (0, 0, 0), color),
             S.cone(0.5 * s, 0.26 * s, 1.55 * s, (0, 0, 0.98 * s), (0, 0, 0), color),
             S.cyl(0.36 * s, 0.12 * s, (0, 0, 1.8 * s), (0, 0, 0), color),
             S.sphere(0.42 * s, (0, 0, 2.2 * s), color)]
    S.parent(parts, par)
    return par

def tower(x, y, body, band, name):
    par = S.empty((x, y, 0), name)
    parts = [S.box((1.9, 1.9, 8.6), (0, 0, 4.3), body, bevel=0.05),
             S.box((1.96, 1.96, 0.5), (0, 0, 7.7), band, bevel=0.03),
             S.box((1.5, 0.06, 0.9), (0, -0.97, 6.4), "dark", bevel=0.02)]
    for z in (2.2, 3.1, 4.0, 4.9):
        for xx in (-0.45, 0.45):
            parts.append(S.box((0.5, 0.05, 0.42), (xx, -0.96, z), "glass", bevel=0.01))
    S.parent(parts, par)
    plate = S.empty((0, -1.0, 6.4), name + "_plate"); plate.parent = par
    return par, plate

def half(sign_, name):
    par = S.empty((0, 0, 0), name)
    xc = sign_ * 1.7
    parts = [S.box((3.36, 2.1, 0.22), (xc, 0, 1.65), "white", bevel=0.03)]
    for lx in (xc - 1.4, xc + 1.4):
        for ly in (-0.8, 0.8):
            parts.append(S.box((0.16, 0.16, 1.55), (lx, ly, 0.78), "metal", bevel=0.01))
    S.parent(parts, par)
    return par

def build():
    S.reset()
    B = {}
    # ---------- hero stage: table halves, towers, boss, committees
    S.cyl(10, 0.4, (0, 2.5, -0.2), (0, 0, 0), "ground")
    hL, hR = half(-1, "halfL"), half(1, "halfR")
    tT, plT = tower(-4.45, 1.0, "white", "red", "teslaT")
    tS, plS = tower(4.45, 1.0, "blue", "white", "spacexT")
    B.update(hL=hL, hR=hR, tT=tT, tS=tS, plT=plT, plS=plS)
    # towers lurch in on "merge them?" and bounce back
    fm = G(0, 3)
    for o, x in ((tT, -4.45), (tS, 4.45)):
        kf(o, 0, loc=(x, 1.0, 0)); kf(o, fm, loc=(x, 1.0, 0))
        kf(o, fm + 7, loc=(x * 0.9, 1.0, 0)); kf(o, fm + 14, loc=(x * 1.02, 1.0, 0)); kf(o, fm + 20, loc=(x, 1.0, 0))
    # S5: split
    fs = G(5, 1)
    for o, x0, dx in ((hL, 0, -1.8), (hR, 0, 1.8)):
        kf(o, 0, loc=(x0, 0, 0)); kf(o, fs, loc=(x0, 0, 0)); kf(o, fs + 18, loc=(x0 + dx, 0, 0))
    for o, x in ((tT, -4.45), (tS, 4.45)):
        kf(o, fs, loc=(x, 1.0, 0)); kf(o, fs + 18, loc=(x + (1.8 if x > 0 else -1.8), 1.0, 0))
    kf(tT, G(5, 2), scale=(1, 1, 1)); kf(tT, G(5, 2, 0.5), scale=(1, 1, 0.9))
    # boss + copy
    boss = pawn("boss", "metal", 1.3); boss2 = pawn("boss2", "metal", 1.3)
    B.update(boss=boss, boss2=boss2)
    kf(boss, 0, loc=(0, 1.15, 0)); kf(boss, G(1, 0), loc=(0, 1.15, 0)); kf(boss, G(1, 0, 0.5), loc=(-1.8, 1.15, 0))
    kf(boss2, 0, loc=(1.8, 1.15, 0))
    S.pop(boss2, G(1, 1), G(1, 4, 0.2), dur=8)
    kf(boss, G(1, 4, 0.2), scale=1.0); kf(boss, G(1, 4, 0.2) + 8, scale=0.0001)
    # boss returns small at the back in S6
    kf(boss, G(6) - 1, loc=(0, 4.2, 0), scale=0.0001); kf(boss, G(6, 0), scale=0.0001); kf(boss, G(6, 0) + 9, scale=1.0)
    link = S.tube([(-1.8, 1.15, 3.4), (-0.9, 1.15, 4.0), (0, 1.15, 4.2), (0.9, 1.15, 4.0), (1.8, 1.15, 3.4)], 0.07, "yellow", "link")
    S.grow(link, G(1, 2), G(1, 2) + 10)
    kf(link, G(1, 4, 0.2), scale=1.0); kf(link, G(1, 4, 0.2) + 6, scale=0.0001)
    B["boss_anchor"] = S.empty((0, 0, 3.3), "boss_anchor"); B["boss_anchor"].parent = boss
    B["boss2_anchor"] = S.empty((0, 0, 3.3), "boss2_anchor"); B["boss2_anchor"].parent = boss2
    # committees (children of the halves so they ride the split)
    com = []
    for sgn, par_ in ((-1, hL), (1, hR)):
        for j, x in enumerate((0.75, 1.7, 2.65)):
            p = pawn(f"com{sgn}_{j}", "yellow", 1.0); p.location = (sgn * x, 1.25, 0); p.parent = par_
            S.pop(p, G(2, 1) + j * 3 + (0 if sgn < 0 else 6), None, dur=8, final=1.0)
            com.append(p)
    # S6 bounce on "that's who guards your slice"
    fb = G(6, 4)
    for j, p in enumerate(com):
        x, y, _ = p.location
        kf(p, fb + j, loc=(x, y, 0)); kf(p, fb + j + 5, loc=(x, y, 0.55)); kf(p, fb + j + 10, loc=(x, y, 0))
    B["comL"] = S.empty((-1.7, 1.25, 2.9), "comL_a"); B["comL"].parent = hL
    B["comR"] = S.empty((1.7, 1.25, 2.9), "comR_a"); B["comR"].parent = hR

    # ---------- shares stage (S3): white Tesla chips fly and turn into blue SpaceX chips
    S.cyl(6, 0.2, (SX, 1.0, -0.1), (0, 0, 0), "ground")
    CH = 0.28
    nW = 7; nB = 3
    for i in range(nW - 4):
        S.cyl(0.95, CH * 0.9, (SX - 2.6, 0, CH / 2 + i * CH), (0, 0, 0), "white", bevel=0.03)
    for i in range(nB):
        S.cyl(0.95, CH * 0.9, (SX + 2.6, 0, CH / 2 + i * CH), (0, 0, 0), "blue", bevel=0.03)
    for i in range(4):
        w_ = S.cyl(0.95, CH * 0.9, (0, 0, 0), (0, 0, 0), "white", bevel=0.03, name=f"wch{i}")
        b_ = S.cyl(0.95, CH * 0.9, (0, 0, 0), (0, 0, 0), "blue", bevel=0.03, name=f"bch{i}")
        f0 = G(3, 1) + i * 8; f1 = f0 + 16
        z0 = CH / 2 + (nW - 1 - i) * CH; z1 = CH / 2 + (nB + i) * CH
        for f in range(f0 - 1, f1 + 2):
            u = ease(seg(f, f0, f1))
            x = SX - 2.6 + 5.2 * u; z = z0 + (z1 - z0) * u + 2.6 * math.sin(math.pi * u)
            kf(w_, f, loc=(x, 0, z), scale=1.0 if u < 0.5 else 0.0001)
            kf(b_, f, loc=(x, 0, z), scale=0.0001 if u < 0.5 else 1.0)
        kf(w_, 0, loc=(SX - 2.6, 0, z0), scale=1.0); kf(b_, 0, loc=(SX - 2.6, 0, z0), scale=0.0001)
        set_interp(w_, "CONSTANT"); set_interp(b_, "CONSTANT")
        for o in (w_, b_):
            for fc in fcurves_of(o):
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"

    # ---------- premium stage (S4): today's price + yellow premium caps (ask vs offer) + red gap
    S.cyl(5.5, 0.2, (PX, 1.0, -0.1), (0, 0, 0), "ground")
    BH = 2.4
    for x in (PX - 1.7, PX + 1.7):
        S.box((1.8, 1.8, BH), (x, 0, BH / 2), "white", bevel=0.03)
    capL = S.box((1.8, 1.8, 1.0), (0, 0, 0), "yellow", bevel=0.03, name="capL")
    capR = S.box((1.8, 1.8, 1.0), (0, 0, 0), "yellow", bevel=0.03, name="capR")
    fa, fo = G(4, 0, 0.2), G(4, 2, 0.1)
    def hL_(f): return 0.05 + 1.55 * ease(seg(f, fa, fa + 14))
    def hR_(f): return 0.05 + 1.0 * ease(seg(f, fo, fo + 8)) - 0.6 * ease(seg(f, fo + 10, fo + 22))
    for f in range(G(4) - 2, G(5) + 2, 2):
        a, b = hL_(f), hR_(f)
        kf(capL, f, loc=(PX - 1.7, 0, BH + a / 2), scale=(1, 1, a)); kf(capR, f, loc=(PX + 1.7, 0, BH + b / 2), scale=(1, 1, b))
    set_interp(capL); set_interp(capR)
    gap = S.box((0.18, 0.18, 1.1), (PX, -0.2, BH + 0.45 + 0.55), "red", bevel=0.02, name="gap")
    S.pop(gap, G(4, 3, 0.1), None, dur=8)
    B.update(capL=capL, capR=capR, gap=gap)
    B["baseL"] = (PX - 1.7, -0.9, BH * 0.5); B["baseR"] = (PX + 1.7, -0.9, BH * 0.5)
    B["capL_a"] = (PX - 1.7, -0.9, BH + 1.0); B["capR_a"] = (PX + 1.7, -0.9, BH + 0.3)

    # ---------- camera
    cam, tgt = S.camera(38)
    S.cam_key(cam, tgt, 0, (0.0, -21.5, 5.8), (0.0, 0, 5.4))
    S.cam_key(cam, tgt, G(1) - 1, (0.5, -20.5, 5.6), (0.0, 0, 5.1))
    S.cam_key(cam, tgt, G(2) - 1, (-0.6, -17.5, 4.8), (0.0, 0, 3.9))
    S.cam_key(cam, tgt, G(3) - 1, (0.6, -18.5, 5.0), (0.0, 0, 4.0))
    S.cam_key(cam, tgt, G(3), (SX - 0.6, -15.0, 2.6), (SX, 0, 1.5))
    S.cam_key(cam, tgt, G(4) - 1, (SX + 0.6, -14.2, 2.7), (SX, 0, 1.5))
    S.cam_key(cam, tgt, G(4), (PX - 0.8, -12.5, 3.6), (PX, 0, 2.7))
    S.cam_key(cam, tgt, G(5) - 1, (PX + 0.8, -12.0, 3.5), (PX, 0, 2.7))
    S.cam_key(cam, tgt, G(5), (0.0, -21.0, 5.4), (0.0, 0, 4.4))
    S.cam_key(cam, tgt, G(6) - 1, (0.0, -27.0, 6.2), (0.0, 0, 4.6))
    S.cam_key(cam, tgt, NF, (0.0, -28.0, 7.0), (0.0, 0, 4.6))
    CUTS[:] = [G(3) - 1, G(4) - 1, G(5) - 1]
    for o in (cam, tgt):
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
anchors = {"plT": B["plT"], "plS": B["plS"], "boss": B["boss_anchor"], "boss2": B["boss2_anchor"],
           "comL": B["comL"], "comR": B["comR"], "chipsL": (SX - 2.6, -1.0, 1.0), "chipsR": (SX + 2.6, -1.0, 1.0),
           "baseL": B["baseL"], "baseR": B["baseR"], "capL": B["capL_a"], "capR": B["capR_a"], "gap": (PX, -0.3, 4.2)}
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Why couldn't Musk merge *his own companies?*")

def plate(img, a, nm, text, dark=False, size=40):
    """Name plate on a tower face (projected), text only."""
    x, y, vis = a[nm]
    if not vis or not (0 < x < W and 0 < y < H):
        return img
    d = ImageDraw.Draw(img, "RGBA"); f = S.font("Black", size)
    d.text((x, y), text, font=f, fill=(S.INK if dark else S.NAVY) + (255,), anchor="mm")
    return img

def plates(img, a):
    plate(img, a, "plT", "TESLA", dark=True); plate(img, a, "plS", "SPACEX", dark=True, size=34)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k in (0, 1, 2, 5, 6):
        plates(img, a)
    if k == 0:
        S.title(img, "Why couldn't he *merge them?*", t, cue(0, 2))
        x, y, _ = a["boss"]; S.label(img, x, y, "MUSK: CEO OF BOTH", t, cue(0, 0) + 0.3, dx=0, dy=-150, size=36)
    elif k == 1:
        S.title(img, "Both sides of the *table*", t, 0)
        x, y, _ = a["boss"]
        if t < cue(1, 3):
            S.label(img, x, y, "SELLER: TESLA", t, cue(1, 2), dx=-60, dy=-170, size=34)
        x, y, _ = a["boss2"]
        if t < cue(1, 3):
            S.label(img, x, y, "BUYER: SPACEX", t, cue(1, 2) + 0.3, dx=60, dy=-170, size=34)
        S.big_number(img, "SAME BOSS", W / 2, 1245, t, cue(1, 3), size=110)
    elif k == 2:
        S.title(img, "Enter the *committees*", t, 0)
        x, y, _ = a["comL"]; S.label(img, x, y, "TESLA COMMITTEE", t, cue(2, 1) + 0.4, dx=-40, dy=-190, hi=True, size=32)
        x, y, _ = a["comR"]; S.label(img, x, y, "SPACEX COMMITTEE", t, cue(2, 1) + 0.8, dx=40, dy=-110, hi=True, size=32)
        S.tag(img, 60, 470, "INDEPENDENT DIRECTORS", alpha=min(1, max(0, (t - cue(2, 2)) / 0.3)))
        S.big_number(img, "CAN SAY NO", W / 2, 1245, t, cue(2, 5), size=110)
    elif k == 3:
        S.title(img, "An *all-stock* deal", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["chipsL"]; S.label(img, x, y, "TESLA SHARES", t, cue(3, 1), dx=-40, dy=150, size=34)
        x, y, _ = a["chipsR"]; S.label(img, x, y, "SPACEX SHARES", t, cue(3, 2), dx=40, dy=150, hi=True, size=34)
        S.big_number(img, "1 → ?", W / 2, 640, t, cue(3, 3), size=130, sub="the exchange ratio")
    elif k == 4:
        S.title(img, "The fight: the *premium*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["baseL"]
        if t < cue(4, 4): S.label(img, x, y, "TODAY'S PRICE", t, cue(4, 1), dx=0, dy=0, size=30)
        x, y, _ = a["capL"]; S.label(img, x, y, "SELLERS WANT MORE", t, cue(4, 0) + 0.4, dx=-20, dy=-160, hi=True, size=32)
        x, y, _ = a["capR"]; S.label(img, x, y, "BUYERS WANT LESS", t, cue(4, 2) + 0.2, dx=40, dy=-60, size=32)
        if t >= cue(4, 3):
            S.big_number(img, "NO DEAL", W / 2, 1265, t, cue(4, 4), size=120, sub='8-K: "unable to reach agreement"')
    elif k == 5:
        S.title(img, "Talks *over*", t, 0)
        S.tag(img, 60, 470, "DEC 7, 2026 · TESLA 8-K")
        S.big_number(img, "TESLA ≈ −10%", W / 2, 640, t, cue(5, 2) + 0.2, size=110, sub="stock on Dec 7, 2026")
    elif k == 6:
        if t < cue(6, 2):
            S.title(img, "The boss doesn't *set the price*", t, 0.1)
        else:
            S.title(img, "Who guards *your slice*", t, cue(6, 2))
        S.tag(img, 60, 470, "AS OF DEC 10, 2026", hi=False)
        S.tag(img, 60, 535, "Educational only, not financial advice.", hi=False, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
    plates(img, AN[0])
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in (3, 4, 5)]
cues += [{"t": START[0] + cue(0, 3) + 0.25, "sound": "thump", "gain_db": -6},
         {"t": START[1] + cue(1, 1), "sound": "pop", "gain_db": -7}, {"t": START[1] + cue(1, 3), "sound": "stamp", "gain_db": -6},
         {"t": START[2] + cue(2, 1) + 0.1, "sound": "pop", "gain_db": -8}, {"t": START[2] + cue(2, 5), "sound": "stamp", "gain_db": -6},
         {"t": START[3] + cue(3, 1), "sound": "swoosh_up", "gain_db": -7}, {"t": START[3] + cue(3, 3), "sound": "pop", "gain_db": -7},
         {"t": START[4] + cue(4, 0) + 0.2, "sound": "swoosh_up", "gain_db": -6}, {"t": START[4] + cue(4, 4), "sound": "stamp", "gain_db": -5},
         {"t": START[5] + cue(5, 1) + 0.1, "sound": "crack", "gain_db": -6}, {"t": START[5] + cue(5, 2) + 0.2, "sound": "thump", "gain_db": -5},
         {"t": START[6] + cue(6, 4), "sound": "pop", "gain_db": -7}]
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
