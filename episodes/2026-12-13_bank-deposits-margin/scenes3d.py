#!/usr/bin/env python3
"""BB-20261213-037 How does your bank make money off your deposits? (slot A, 2026-12-13). Built on templates/studio3d (plumbing from examples/planes.py).
Follow the coins: savings jar -> bank -> borrowers -> bank; trickle back; illustrative IN/OUT bars with a yellow gap.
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
JX, JY = -5.2, 0.0          # savings jar
BX, BY = 0.0, 3.0           # bank
HX, HY = 5.4, 4.2           # house (borrower)
SX, SY = 5.6, -0.6          # shop (borrower)
GX, GY = -3.3, 4.6          # IN/OUT bars beside the bank (illustrative)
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

def jar(x, y):
    par = S.empty((x, y, 0), "jar")
    p = [S.cyl(1.05, 2.2, (0, 0, 1.1), (0, 0, 0), "glass", verts=48, bevel=0.04),
         S.cyl(1.12, 0.3, (0, 0, 2.35), (0, 0, 0), "metal", verts=48, bevel=0.04)]
    for i in range(4):
        p.append(S.cyl(0.55, 0.16, (-0.3 + 0.25 * (i % 2), -0.1, 0.12 + i * 0.17), (0, 0, 0), "yellow", verts=32, bevel=0.02))
    S.parent(p, par)
    return par

def house(x, y):
    par = S.empty((x, y, 0), "house")
    p = [S.box((2.6, 2.4, 1.9), (0, 0, 0.95), "white", bevel=0.04),
         S.extrude_profile([(-1.6, 0), (1.6, 0), (0, 1.3)], 2.7, "blue", loc=(0, 0, 1.9), name="roof"),
         S.box((0.6, 0.06, 1.1), (0.4, -1.22, 0.55), "dark", bevel=0.01),
         S.box((0.6, 0.06, 0.5), (-0.6, -1.22, 1.2), "glass", bevel=0.01)]
    S.parent(p, par)
    return par

def shop(x, y):
    par = S.empty((x, y, 0), "shop")
    p = [S.box((2.8, 2.2, 2.1), (0, 0, 1.05), "white", bevel=0.04),
         S.box((3.0, 2.4, 0.3), (0, 0, 2.2), "navy", bevel=0.03),
         S.box((2.7, 0.9, 0.12), (0, -1.45, 1.75), "orange", bevel=0.02, rot=(0.35, 0, 0)),
         S.box((1.8, 0.06, 0.9), (0, -1.12, 0.95), "glass", bevel=0.01)]
    S.parent(p, par)
    return par

def flow(name, A, B, f0, f1, n, period, arc=2.2, size=1.0, step=2):
    """n yellow coins looping A -> B between frames f0 and f1 (fade in/out at the ends)."""
    coins = []
    for j in range(n):
        o = S.cyl(0.42 * size, 0.12 * size, (0, 0, 0), (0, 0, 0), "yellow", verts=32, bevel=0.02, name=f"{name}{j}")
        kf(o, max(0, f0 - step), loc=A, scale=0.0001)
        for f in range(f0, f1 + 1, step):
            ph = (f - f0) / period - j / n
            u = ph % 1.0
            env = min(ease(seg(f, f0, f0 + 8)), 1 - ease(seg(f, f1 - 8, f1)))
            s = max(0.0001, size * env * min(1.0, u * 7, (1 - u) * 7)) if ph >= 0 else 0.0001
            pos = (lerp(A[0], B[0], u), lerp(A[1], B[1], u), lerp(A[2], B[2], u) + arc * math.sin(math.pi * u))
            kf(o, f, loc=pos, scale=s, rot=(math.pi / 2, 0, 2.0 * u))
        kf(o, f1 + step, scale=0.0001)
        set_interp(o)
        coins.append(o)
    return coins

def build():
    S.reset()
    B = {}
    S.box((22, 16, 0.3), (0.0, 2.0, -0.15), "ground", bevel=0.1)
    bank(BX, BY); jar(JX, JY); house(HX, HY); shop(SX, SY)
    top_j, door = (JX, JY, 2.6), (BX, BY - 1.6, 1.4)
    top_h, top_s = (HX, HY - 1.2, 1.6), (SX, SY - 1.2, 1.4)
    endf = NF + 2
    # S0-S1: deposit stream jar -> bank
    flow("dep", top_j, door, -30, G(1, 2), 6, 42, arc=2.4)
    # S1 onwards: thin trickle bank -> jar (small coins)
    flow("tri", door, top_j, G(1, 1), endf, 3, 70, arc=2.0, size=0.45)
    # S2: loans bank -> house / shop
    flow("lnH", door, top_h, G(2, 0), G(3, 1), 5, 40, arc=2.4)
    flow("lnS", door, top_s, G(2, 1), G(3, 1), 5, 40, arc=2.0)
    # S3 onwards: interest in, heavy stream house/shop -> bank
    flow("inH", top_h, door, G(3, 0), endf, 7, 46, arc=2.6, size=1.1)
    flow("inS", top_s, door, G(3, 0, 0.3), endf, 7, 46, arc=2.2, size=1.1)
    # IN / OUT bars (illustrative) + yellow gap cap that grows at S6
    HIN0, HOUT0 = 3.2, 0.9
    barI = S.box((1.0, 1.0, 1.0), (0, 0, 0), "blue", bevel=0.02, name="barI")
    barO = S.box((1.0, 1.0, 1.0), (0, 0, 0), "white", bevel=0.02, name="barO")
    gap = S.box((1.0, 1.0, 1.0), (0, 0, 0), "yellow", bevel=0.02, name="gap")
    fb = G(3, 2, -0.2); fg = G(3, 3); f6 = G(6, 2)
    for f in range(G(3) - 2, endf, 2):
        u = ease(seg(f, fb, fb + 14)); ug = ease(seg(f, fg, fg + 12))
        hin = HIN0 + 0.9 * ease(seg(f, G(5, 2), G(5, 2) + 16))
        hout = HOUT0 + 0.25 * ease(seg(f, f6 - 10, f6 + 6))
        hi_, ho = max(hin * u, 0.0005), max(hout * u, 0.0005)
        kf(barI, f, loc=(GX - 0.6, GY, hi_ / 2), scale=(1, 1, hi_))
        kf(barO, f, loc=(GX + 0.6, GY, ho / 2), scale=(1, 1, ho))
        hg = max((hin - hout) * ug, 0.0005)
        kf(gap, f, loc=(GX + 0.6, GY, ho + hg / 2), scale=(1, 1, hg))
    for o in (barI, barO, gap):
        set_interp(o)
    # S5: loan-rate arrow over the borrowers (yellow, jumps); S6: savings arrow over the jar (white, small)
    arL = S.arrow(2.6, 0.16, "yellow", loc=((HX + SX) / 2 + 0.4, (HY + SY) / 2, 3.4), name="arL")
    arS = S.arrow(2.6, 0.16, "white", loc=(JX + 1.7, JY, 2.4), name="arS")
    fa = G(5, 2)
    S.key(arL, fa - 1, scale=0.0001); S.key(arL, fa + 10, scale=1.0)
    fs = G(6, 2)
    S.key(arS, fs - 1, scale=0.0001); S.key(arS, fs + 12, scale=(1.0, 1.0, 0.32))
    B["bank_plate"] = (BX, BY - 1.5, 4.15); B["jar"] = (JX, JY - 1.1, 2.1); B["house"] = (HX, HY - 1.2, 2.6)
    B["shop"] = (SX, SY - 1.2, 2.3); B["door"] = door
    B["barI"] = (GX - 0.6, GY - 0.5, 3.4); B["barO"] = (GX + 0.6, GY - 0.5, 0.6); B["gap"] = (GX + 1.1, GY - 0.5, 2.6)
    B["arL"] = ((HX + SX) / 2 + 0.4, (HY + SY) / 2, 6.0); B["arS"] = (JX + 1.7, JY, 3.3)
    B["trickle"] = (lerp(door[0], top_j[0], 0.5), lerp(door[1], top_j[1], 0.5), 3.4)

    # ---------- camera (one move per sentence)
    cam, tgt = S.camera(34)
    S.cam_key(cam, tgt, 0, (-2.6, -12.6, 6.4), (-1.9, 2.0, 1.7), lens=33)
    S.cam_key(cam, tgt, G(1) - 1, (-2.0, -11.8, 6.1), (-1.7, 2.0, 1.7), lens=33)
    S.cam_key(cam, tgt, G(1), (-6.6, -8.8, 4.6), (-3.6, 1.8, 2.2), lens=32)
    S.cam_key(cam, tgt, G(2) - 1, (-6.0, -8.2, 4.5), (-3.4, 1.8, 2.2), lens=32)
    S.cam_key(cam, tgt, G(2), (1.2, -12.0, 6.6), (3.0, 2.0, 2.0), lens=32)
    S.cam_key(cam, tgt, G(3) - 1, (2.2, -11.4, 6.3), (3.2, 2.0, 2.0), lens=32)
    S.cam_key(cam, tgt, G(3), (0.4, -14.6, 7.8), (0.0, 2.0, 1.6), lens=30)
    S.cam_key(cam, tgt, G(4) - 1, (-0.4, -13.8, 7.4), (0.0, 2.0, 1.6), lens=30)
    S.cam_key(cam, tgt, G(4), (-4.6, -8.6, 4.6), (-2.2, 3.6, 1.9), lens=32)
    S.cam_key(cam, tgt, G(5) - 1, (-4.0, -8.0, 4.5), (-2.2, 3.6, 1.9), lens=32)
    S.cam_key(cam, tgt, G(5), (3.6, -12.4, 6.4), (3.6, 2.2, 3.0), lens=32)
    S.cam_key(cam, tgt, G(6) - 1, (4.4, -11.6, 6.4), (3.8, 2.2, 3.2), lens=32)
    S.cam_key(cam, tgt, G(6), (-5.0, -12.2, 6.0), (-3.6, 2.2, 2.2), lens=32)
    S.cam_key(cam, tgt, G(7) - 1, (-5.4, -11.4, 5.8), (-3.6, 2.2, 2.2), lens=32)
    S.cam_key(cam, tgt, G(7), (0.0, -13.4, 7.2), (0.0, 2.0, 1.6), lens=30)
    S.cam_key(cam, tgt, NF, (0.5, -15.6, 8.4), (0.0, 2.0, 1.6), lens=30)
    CUTS[:] = [G(1) - 1, G(2) - 1, G(3) - 1, G(4) - 1, G(5) - 1, G(6) - 1, G(7) - 1]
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
anchors = {k_: B[k_] for k_ in ("bank_plate", "jar", "house", "shop", "door", "barI", "barO", "gap", "arL", "arS", "trickle")}
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does your bank make money *off your deposits?*")

def plate(img, a, nm, text, dark=False, size=40):
    x, y, vis = a[nm]
    if not vis or not (0 < x < W and 0 < y < H):
        return img
    d = ImageDraw.Draw(img, "RGBA"); f = S.font("Black", size)
    d.text((x, y), text, font=f, fill=(S.INK if dark else S.NAVY) + (255,), anchor="mm")
    return img

def plates(img, a, size=40):
    plate(img, a, "bank_plate", "BANK", dark=True, size=size)

def lab(img, a, nm, text, t, t_in, dx, dy, hi=False, size=34):
    x, y, vis = a[nm]
    if vis:
        S.label(img, x, y, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    plates(img, a, size=34)
    if k == 0:
        if t < cue(0, 2):
            S.title(img, "How does your bank make money *off your deposits?*", t, 0)
        else:
            S.title(img, "It *borrows* them from you", t, cue(0, 2))
        lab(img, a, "jar", "YOUR SAVINGS", t, 0.2, -20, 200, hi=True)
    elif k == 1:
        S.title(img, "What it *pays you*", t, 0)
        lab(img, a, "jar", "YOUR SAVINGS", t, 0.1, 160, -330)
        S.big_number(img, "0.39%", W / 2, 1180, t, cue(1, 1), size=150, sub="National savings rate · FDIC, Nov 2026")
    elif k == 2:
        S.title(img, "Then it *lends it out*", t, 0)
        lab(img, a, "shop", "BUSINESSES", t, cue(2, 2), -60, 260, hi=True)
        lab(img, a, "house", "PEOPLE", t, cue(2, 1), 120, -300, hi=True)
    elif k == 3:
        S.title(img, "The *gap*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        lab(img, a, "barI", "INTEREST IN", t, cue(3, 2), -60, -200, size=32)
        lab(img, a, "barO", "INTEREST OUT", t, cue(3, 2) + 0.3, -40, 230, size=32)
        lab(img, a, "gap", "THE GAP", t, cue(3, 3), 220, -120, hi=True, size=34)
    elif k == 4:
        S.title(img, "*Net interest margin*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE BARS")
        lab(img, a, "gap", "THE GAP", t, 0.1, 230, -140, hi=True, size=34)
        S.big_number(img, "3.39%", W / 2, 1170, t, cue(4, 3), size=150, sub="All FDIC-insured banks · Q3 2026")
    elif k == 5:
        S.title(img, "Prime rate *rises*", t, 0)
        S.tag(img, 60, 470, "FED +0.25 POINT · DEC 9, 2026", hi=False)
        lab(img, a, "arL", "PRIME RATE", t, cue(5, 2), -260, -40, hi=True)
        S.big_number(img, "7.00% → 7.25%", W / 2, 1180, t, cue(5, 3), size=110, sub="Wells Fargo prime · effective Dec 10, 2026")
    elif k == 6:
        S.title(img, "Savings rates *lag*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        lab(img, a, "arS", "DEPOSIT RATES: RISE LESS THAN THE FED'S", t, cue(6, 1), 80, -240, size=30)
        S.tag(img, W - 560, 470, "NY Fed, Liberty Street (2022)", hi=False, size=28)
    elif k == 7:
        S.title(img, "Your savings = *raw material*", t, 0)
        S.tag(img, 60, 470, "AS OF DEC 13, 2026", hi=False)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, len(START))]
cues += [{"t": START[0] + LEAD + 0.3, "sound": "coins", "gain_db": -9},
         {"t": START[1] + cue(1, 1), "sound": "pop", "gain_db": -7},
         {"t": START[2] + cue(2, 1), "sound": "swoosh_up", "gain_db": -8},
         {"t": START[3] + cue(3, 0), "sound": "coins", "gain_db": -6}, {"t": START[3] + cue(3, 3), "sound": "register", "gain_db": -7},
         {"t": START[4] + cue(4, 3), "sound": "stamp", "gain_db": -7},
         {"t": START[5] + cue(5, 2), "sound": "riser", "gain_db": -9}, {"t": START[5] + cue(5, 3), "sound": "clink", "gain_db": -6},
         {"t": START[6] + cue(6, 2), "sound": "thump", "gain_db": -7}, {"t": START[6] + cue(6, 3), "sound": "chime", "gain_db": -8},
         {"t": START[7] + cue(7, 2), "sound": "pop", "gain_db": -8}]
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
