#!/usr/bin/env python3
"""BB-20261222-055 Jobless claims at a 1969 low, but jobs fell (slot B, 2026-12-22). Built on templates/studio3d (plumbing via BB-20261221-053).
Bathtub job market: faucet = hiring, drain = quits (white) + layoffs (yellow) -> claims box; to-scale JOLTS bars; waterline; 25-figure grid (28%); cyberattack caveat.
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
COVER_HOLD, LEAD, TAIL = 0.5, 0.10, 0.14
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
import random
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

def linear(o):
    for fc in fcurves_of(o):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

def plen(pts):
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    return cum

def at(pts, cum, u):
    u = u % cum[-1]
    for i in range(len(pts) - 1):
        if cum[i + 1] >= u:
            w = (u - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
            return tuple(pts[i][j] + (pts[i + 1][j] - pts[i][j]) * w for j in range(3))
    return pts[-1]

def puff(path, f0, travel, r=0.17, color="yellow", grow_to=1.0):
    o = S.sphere(r, (0, 0, 0), color, seg_=12)
    cum = plen(path)
    o.scale = (0.0001,) * 3
    o.keyframe_insert("scale", frame=0)
    if f0 > 1: o.keyframe_insert("scale", frame=f0 - 1)
    o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f0 + 5)
    if f0 + 5 <= 0: o.scale = (lerp(1, grow_to, -(f0 + 5) / max(1, travel - 12)),) * 3; o.keyframe_insert("scale", frame=0)
    o.scale = (grow_to,) * 3; o.keyframe_insert("scale", frame=f0 + travel - 7)
    o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f0 + travel)
    for p, c in zip(path, cum):
        o.location = p; o.keyframe_insert("location", frame=f0 + travel * c / cum[-1])
    if f0 >= 0: o.location = path[0]; o.keyframe_insert("location", frame=0)
    linear(o)
    return o

def stream(make_path, fa, fb, every, travel, r=0.17, color="yellow", seed=1, grow_to=1.0):
    rng = random.Random(seed); f = fa
    while f < fb:
        puff(make_path(rng), int(f), travel, r, color, grow_to); f += every

def beads(loop, f0, f1, n, lap_s, r=0.1, color="white", step=2):
    cum = plen(loop); L = cum[-1]; v = L / (lap_s * FPS)
    for j in range(n):
        o = S.sphere(r, (0, 0, 0), color, seg_=12)
        o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=max(1, f0 - 1))
        o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f0 + 6)
        u0 = L * j / n
        for f in range(max(0, f0 - 2), f1 + 1, step):
            o.location = at(loop, cum, u0 + v * (f - f0)); o.keyframe_insert("location", frame=f)
        linear(o)

def show(o, f_in, f_out=None, d=6):
    o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=max(1, f_in - 1))
    o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f_in + d)
    if f_out is not None:
        o.keyframe_insert("scale", frame=f_out); o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f_out + d)

def move(o, keys):
    """keys: [(frame, (x,y,z))]; first key also set at frame 0."""
    o.location = keys[0][1]; o.keyframe_insert("location", frame=0)
    for f, p in keys:
        o.location = p; o.keyframe_insert("location", frame=f)

def lathe(prof, loc, color="white", segs=48, a0=0.0, a1=2 * math.pi, name="lathe"):
    """Surface of revolution of (r, z) profile around Z; partial a0..a1 gives a cutaway shell."""
    import bpy, bmesh
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new(); full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    na = segs if full else segs + 1
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(a0 + (a1 - a0) * k / segs), r * math.sin(a0 + (a1 - a0) * k / segs), z)) for k in range(na)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % na
            bm.faces.new([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o.location = loc
    return S._finish(o, color)


XB = 120.0                                # stage 2: unemployed grid (scene 7)
Y_, W_ = "yellow", "white"
ZW = 1.35                                 # water surface
SPX, SPY, SPZ = -1.75, 0.45, 2.25         # faucet spout tip
MOUTH = (3.25, 0.0, 0.78)                 # drain pipe mouth
CBX = (4.05, -0.75, 0.0)                  # claims box base

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

def drop(path, f0, travel, color, r=0.11):
    o = S.sphere(r, (0, 0, 0), color, seg_=10)
    cum = plen(path)
    o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=0)
    if f0 > 1: o.keyframe_insert("scale", frame=f0 - 1)
    o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f0 + 3)
    o.keyframe_insert("scale", frame=f0 + travel - 3)
    o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f0 + travel)
    for p, c in zip(path, cum):
        o.location = p; o.keyframe_insert("location", frame=f0 + travel * c / cum[-1])
    linear(o)

def person(loc, color, s=1.0, name="p"):
    par = S.empty(loc, name)
    b = S.cyl(0.2 * s, 0.55 * s, (0, 0, 0.275 * s), color=color, bevel=0.05); b.parent = par
    h = S.sphere(0.17 * s, (0, 0, 0.55 * s + 0.2 * s), W_ if color != W_ else "metal"); h.parent = par
    return par

def build():
    S.reset()
    B = {}
    S.ground(60, 0, "ground")
    S.ground(30, 0, "ground").location = (XB, 0, 0)
    # ================= tub
    L_, Wd, Hh, T = 4.4, 2.3, 1.15, 0.16
    z0 = 0.42
    S.box((L_, Wd, T), (0, 0, z0 + T / 2), W_, bevel=0.05)
    for sx in (-1, 1):
        S.box((T, Wd, Hh), (sx * (L_ / 2 - T / 2), 0, z0 + Hh / 2), W_, bevel=0.05)
        S.box((L_, T, Hh), (0, sx * (Wd / 2 - T / 2), z0 + Hh / 2), W_, bevel=0.05)
    for sx in (-1, 1):                                                       # rim strips (open top)
        S.box((0.26, Wd + 0.12, 0.1), (sx * (L_ / 2 - 0.07), 0, z0 + Hh), W_, bevel=0.04)
        S.box((L_ + 0.12, 0.26, 0.1), (0, sx * (Wd / 2 - 0.07), z0 + Hh), W_, bevel=0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            S.sphere(0.17, (sx * (L_ / 2 - 0.35), sy * (Wd / 2 - 0.3), 0.2), "metal")
    S.box((L_ - 2 * T - 0.02, Wd - 2 * T - 0.02, ZW - z0 - T), (0, 0, (ZW + z0 + T) / 2), "sky", bevel=0.0)
    # rim hides the water from low angles; inner rim opening is fine because water sits a bit under the top
    # waterline ring (yellow) scenes 6+
    ring = S.empty((0, 0, ZW + 0.01), "ring")
    for o in (S.box((L_ - 2 * T, 0.06, 0.03), (0, Wd / 2 - T - 0.03, 0), Y_, bevel=0.0), S.box((L_ - 2 * T, 0.06, 0.03), (0, -(Wd / 2 - T - 0.03), 0), Y_, bevel=0.0),
              S.box((0.06, Wd - 2 * T, 0.03), (L_ / 2 - T - 0.03, 0, 0), Y_, bevel=0.0), S.box((0.06, Wd - 2 * T, 0.03), (-(L_ / 2 - T - 0.03), 0, 0), Y_, bevel=0.0)):
        o.parent = ring
    vis(ring, G(6, 0, -0.1), G(7) - 2)
    # ================= faucet (left end, behind)
    post = S.cyl(0.12, 1.4, (-2.05, SPY, z0 + Hh + 0.6), color="metal")
    arm = S.cyl(0.1, 0.42, (-1.9, SPY, z0 + Hh + 1.25), rot=(0, math.radians(90), 0), color="metal")
    tip = S.cyl(0.12, 0.22, (SPX, SPY, SPZ + 0.12), color="metal")
    knob = S.empty((-2.05, SPY, z0 + Hh + 1.42), "knob")
    for o in (S.cyl(0.2, 0.12, (0, 0, 0), color="blue"), S.box((0.55, 0.1, 0.1), (0, 0, 0.08), "blue", bevel=0.02)):
        o.parent = knob
    S.key(knob, 0, rot=(0, 0, 0)); S.key(knob, G(4, 1, -0.2), rot=(0, 0, 0)); S.key(knob, G(4, 1, 0.4), rot=(0, 0, math.radians(-70)))
    # faucet drops (blue): every 4 frames until scene 4 phrase 1, then every 9
    rng = random.Random(3); f = -24; slow_at = G(4, 1, 0.2)
    while f < NF:
        jx = rng.uniform(-0.05, 0.05)
        drop([(SPX + jx, SPY, SPZ), (SPX + jx, SPY, ZW - 0.05)], int(f), 14, "blue", r=0.1)
        f += 4 if f < slow_at else 9
    # ================= drain pipe (right end) to mouth
    pp = [(1.6, 0.0, z0 + 0.1), (1.6, 0.0, 0.2), (2.6, 0.0, 0.2), (2.9, 0.0, MOUTH[2]), MOUTH]
    S.tube([(1.6, 0.0, z0 + 0.15), (1.6, 0.0, 0.28), (2.55, 0.0, 0.28), (2.95, 0.0, MOUTH[2]), MOUTH], r=0.14, color="metal", name="pipe")
    S.cyl(0.2, 0.08, (1.6, 0.0, z0 + T + 0.01), color="metal")                # drain plate
    # claims box (navy bin, yellow lip) + red light
    cb = S.empty(CBX, "cbox")
    parts = [S.box((1.0, 1.0, 0.1), (0, 0, 0.05), "navy", bevel=0.02)]
    for sx in (-1, 1):
        parts += [S.box((0.1, 1.0, 0.75), (sx * 0.45, 0, 0.375), "navy", bevel=0.02), S.box((1.0, 0.1, 0.75), (0, sx * 0.45, 0.375), "navy", bevel=0.02),
                  S.box((0.14, 1.1, 0.07), (sx * 0.48, 0, 0.77), Y_, bevel=0.01), S.box((1.1, 0.14, 0.07), (0, sx * 0.48, 0.77), Y_, bevel=0.01)]
    for o in parts:
        o.parent = cb
    red = S.sphere(0.13, (CBX[0] + 0.38, CBX[1] - 0.38, 0.9), "red")
    vis(red, G(8, 0, 0.3), None, d=3)
    # floor grate for quits
    S.box((1.0, 0.8, 0.05), (4.6, 1.2, 0.03), "metal", bevel=0.01)
    # out drops: quits (white) to grate, layoffs (yellow) to claims box. Layoff share thins in scene 3; scene 8 some miss.
    rng = random.Random(9); f = -24; slow_out = G(4, 1, 0.2)
    thin_at = G(3, 1, 0.0); miss_at = G(8, 0, 0.4); n_y = 0
    while f < NF:
        p_y = 0.45 if f < thin_at else 0.2
        is_y = rng.random() < p_y
        start = [(1.6, 0.0, z0 + 0.55), (1.6, 0.0, z0 + 0.2)]
        if is_y:
            n_y += 1
            if f >= miss_at and n_y % 2 == 0:
                end = [(MOUTH[0] + 0.45, -0.3, 0.6), (MOUTH[0] + 0.55, -0.15, 0.08)]    # lands beside the box: missed
            else:
                end = [(MOUTH[0] + 0.45, -0.4, 1.05), (CBX[0] + rng.uniform(-0.15, 0.15), CBX[1], 0.25)]
            drop(start + [(1.6, 0, 0.28), (2.55, 0, 0.28), (2.95, 0, MOUTH[2]), MOUTH] + end, int(f), 26, Y_, r=0.12)
        else:
            end = [(MOUTH[0] + 0.5, 0.4, 0.85), (4.6 + rng.uniform(-0.2, 0.2), 1.2, 0.08)]
            drop(start + [(1.6, 0, 0.28), (2.55, 0, 0.28), (2.95, 0, MOUTH[2]), MOUTH] + end, int(f), 26, W_, r=0.1)
        f += 4 if f < slow_out else 9
    # ================= to-scale bars (scene 5-6): 0.5 unit per million
    K = 0.5
    for j, (val, col, x) in enumerate(((5.4, "blue", -1.1), (5.2, W_, 1.1))):
        bp = S.empty((x, 2.1, 0), f"bar{j}")
        b_ = S.box((1.1, 0.5, 1.0), (0, 0, 0.5), col, bevel=0.03); b_.parent = bp
        fa = G(5, 1 + j, -0.2)
        S.key(bp, 0, scale=(1, 1, 0.0001)); S.key(bp, fa, scale=(1, 1, 0.0001)); S.key(bp, fa + 14, scale=(1, 1, val * K))
        S.key(bp, G(7) - 2, scale=(1, 1, val * K)); S.key(bp, G(7), scale=(1, 1, 0.0001))
    B.update({"water": (-0.6, -0.4, ZW), "drain": (1.6, -0.3, 0.3), "mouth": MOUTH, "cbox": (CBX[0], CBX[1] - 0.5, 0.8),
              "faucet": (SPX, SPY, SPZ + 0.1), "stream": (SPX, SPY, 1.8), "bar_in": (-1.1, 1.85, 5.4 * K), "bar_out": (1.1, 1.85, 5.2 * K),
              "ring": (0.9, -1.0, ZW), "red": (CBX[0] + 0.38, CBX[1] - 0.38, 0.95), "grate": (4.6, 1.2, 0.1), "tub": (0, -1.15, 1.0)})
    # ================= stage 2: 25 unemployed, 7 out of work 27+ weeks (28%)
    yel = {2, 6, 9, 13, 17, 20, 23}
    for i in range(25):
        r_, c_ = divmod(i, 5)
        p = person((XB - 2.0 + c_ * 1.0, -1.6 + r_ * 0.85, 0), Y_ if i in yel else "sky", s=1.0, name=f"u{i}")
        vis(p, G(7, 0, 0.2) + i, None, d=5)
    B.update({"grid": (XB, -1.8, 0.9), "gridy": (XB - 2.0 + 2 * 1.0, -1.6, 0.9), "gridtop": (XB, 1.8, 1.0)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 55
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), c1=None, lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            cc = c if c1 is None else tuple(lerp(a, b, u) for a, b in zip(c, c1))
            S.cam_key(cam, tgt, f, S.orbit_point(cc, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), cc, lens=lens)
    HC = (0.8, 0, 1.25)
    orbit(0, G(1) - 1, 34, 30, 9.6, 9.3, 30, 31, c=(1.5, 0, 1.9))
    orbit(G(1), G(2) - 1, 8, 2, 11.5, 11.0, 30, 28, c=(0.6, 0, 1.0))
    orbit(G(2), G(3) - 1, 24, 18, 8.0, 7.6, 18, 16, c=(3.0, -0.2, 0.75))
    orbit(G(3), G(4) - 1, 16, 10, 7.6, 7.2, 16, 18, c=(3.2, -0.3, 0.7))
    orbit(G(4), G(5) - 1, -28, -20, 7.5, 7.2, 14, 16, c=(-1.4, 0.2, 1.7))
    orbit(G(5), G(6) - 1, -4, 4, 13.0, 12.5, 18, 20, c=(0.4, 0.8, 1.7))
    orbit(G(6), G(7) - 1, 6, -2, 11.5, 11.8, 32, 30, c=(0.7, 0, 1.2))
    orbit(G(7), G(8) - 1, -6, 4, 10.0, 9.6, 34, 38, c=(XB, 0.4, 0.4))
    orbit(G(8), G(9) - 1, 22, 14, 8.0, 7.6, 18, 16, c=(3.4, -0.4, 0.75))
    orbit(G(9), NF, -4, -14, 12.0, 13.0, 24, 26, c=(1.3, 0, 1.4))
    CUTS[:] = [G(k) - 1 for k in range(1, 10)]
    import bpy
    for o in list(bpy.data.objects) + [cam.data]:
        for fc in fcurves_of(o):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) in CUTS:
                    kp.interpolation = "CONSTANT"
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
B_ = B
anchors = {k_: v_ for k_, v_ in B.items() if k_ != "COLF"}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Jobless claims at a 1969 low. So why did jobs *fall*?")

def L(img, a, key, text, t, t_in, dx=0, dy=-140, hi=False, size=34):
    x, y, ok = a[key]
    if ok:
        S.label(img, x, y, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def note(img, text, y=1265, t=99, t_in=0, size=30):
    u = ease_out(seg(t, t_in, t_in + 0.3))
    if u <= 0: return
    d = ImageDraw.Draw(img, "RGBA")
    d.text((W / 2, y), text, font=S.font("SemiBold", size), fill=(222, 230, 245, int(235 * u)), anchor="mm",
           stroke_width=4, stroke_fill=(5, 16, 36, int(220 * u)))

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, COVER_TITLE, 99, 0, y=300, size=92, maxw=1000, max_lines=3)
        cover_labels(img, a, t)
    elif k == 1:
        S.title(img, "Jobs = water in a *tub*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "water", "JOBS", t, 0.3, dx=-120, dy=-260, hi=True, size=44)
        L(img, a, "mouth", "OUT: LAID OFF OR QUIT", t, cue(1, 1), dx=-60, dy=190, size=36)
    elif k == 2:
        S.title(img, "Claims count *layoffs*", t, 0)
        L(img, a, "grate", "QUIT", t, 0.3, dx=40, dy=-260, size=38)
        L(img, a, "cbox", "CLAIMS FILED", t, cue(2, 0) + 0.5, dx=-140, dy=200, hi=True, size=40)
    elif k == 3:
        S.title(img, "Layoffs: a *trickle*", t, 0)
        L(img, a, "cbox", "CLAIMS", t, 0.1, dx=-140, dy=200, size=38)
        if t >= cue(3, 1) - 0.1:
            S.big_number(img, "181,000", W / 2, 640, t, cue(3, 1) - 0.1, size=150, sub="new claims in one week")
        note(img, "Week ending Dec 12 · U.S. Labor Department", y=1290, t=t, t_in=cue(3, 1) + 0.3, size=28)
    elif k == 4:
        S.title(img, "Hiring: *slow too*", t, 0)
        L(img, a, "stream", "HIRING", t, cue(4, 1), dx=230, dy=60, hi=True, size=44)
    elif k == 5:
        S.title(img, "October: *in vs out*", t, 0)
        S.tag(img, 60, 470, "BARS TO SCALE", size=30)
        L(img, a, "bar_in", "IN 5.4M HIRED", t, cue(5, 1) + 0.3, dx=-120, dy=-150, size=38)
        L(img, a, "bar_out", "OUT 5.2M LEFT", t, cue(5, 2) + 0.3, dx=120, dy=-150, size=38)
        note(img, "BLS job openings & turnover survey (JOLTS), Oct 2026", y=1290, t=t, t_in=0.4, size=28)
    elif k == 6:
        S.title(img, "Level: *barely moves*", t, 0)
        L(img, a, "ring", "JOB LEVEL", t, 0.3, dx=60, dy=200, hi=True, size=40)
        if t >= cue(6, 2) - 0.1:
            S.big_number(img, "−6,000", W / 2, 640, t, cue(6, 2) - 0.1, size=160, sub="November payrolls")
        note(img, "BLS: \u201cessentially unchanged\u201d", y=1290, t=t, t_in=cue(6, 2) + 0.3, size=30)
    elif k == 7:
        S.title(img, "Easy to *keep* a job. Hard to *find* one.", t, 0, size=76)
        S.tag(img, 60, 470, "1 FIGURE = 4% OF UNEMPLOYED", size=28)
        if t >= cue(7, 1) + 0.6:
            S.big_number(img, "28%", W / 2, 640, t, cue(7, 1) + 0.6, size=150, sub="out of work 27+ weeks")
        note(img, "BLS, November 2026", y=1290, t=t, t_in=cue(7, 1) + 0.9, size=28)
    elif k == 8:
        S.title(img, "One *catch*", t, 0)
        L(img, a, "red", "6 STATES ESTIMATED", t, cue(8, 0) + 0.6, dx=-200, dy=-230, hi=True, size=38)
        note(img, "DOL release · AP: cyberattacks hit 17+ states", y=1250, t=t, t_in=cue(8, 1), size=27)
        note(img, "Bloomberg Economics: claims \u201clikely were artificially depressed\u201d", y=1295, t=t, t_in=cue(8, 2), size=27)
    elif k == 9:
        S.title(img, "Low fire, *low hire*", t, 0, size=92)
        L(img, a, "faucet", "SLOW IN", t, 0.4, dx=-60, dy=-200, size=38)
        L(img, a, "mouth", "SLOW OUT", t, 0.7, dx=0, dy=200, size=38)
        note(img, "As of Dec 22, 2026", y=1290, t=t, t_in=0.4, size=28)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_labels(img, a, t):
    L(img, a, "cbox", "CLAIMS: 1969 LOW", t, 0, dx=-120, dy=-260, hi=True, size=42)
    L(img, a, "water", "JOBS: −6,000 IN NOV", t, 0, dx=-60, dy=-200, size=40)

def cover_from(png):
    img = S.composite(BG, png)
    S.title(img, COVER_TITLE, 99, 0, y=300, size=92, maxw=1000, max_lines=3)
    cover_labels(img, AN[0], 99)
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
_have = all(os.path.exists(os.path.join(FR, f"f_{fi:04d}.png")) for fi in range(NF))
procs = [] if _have else [subprocess.Popen([sys.executable, os.path.abspath(__file__), SPEC_PATH, OUT, "--part", str(k), "2"],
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 10)]
cues += [{"t": G(0, 1) / FPS, "sound": "tick", "gain_db": -12}, {"t": G(0, 2) / FPS, "sound": "thump", "gain_db": -9},
         {"t": G(1, 1) / FPS, "sound": "swoosh_up", "gain_db": -10},
         {"t": G(2, 0, 0.6) / FPS, "sound": "paper", "gain_db": -9},
         {"t": G(3, 1) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(4, 1, 0.2) / FPS, "sound": "tick", "gain_db": -10},
         {"t": G(5, 1, -0.2) / FPS, "sound": "swoosh_up", "gain_db": -10}, {"t": G(5, 2, -0.2) / FPS, "sound": "swoosh_up", "gain_db": -10},
         {"t": G(6, 2) / FPS, "sound": "thump", "gain_db": -8},
         {"t": G(7, 1, 0.6) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(8, 0, 0.3) / FPS, "sound": "riser", "gain_db": -10}, {"t": G(8, 1) / FPS, "sound": "stamp", "gain_db": -9},
         {"t": G(9, 0, 0.5) / FPS, "sound": "chime", "gain_db": -9}]

fx = SFX.build_track(cues, TOTAL + 1); mix[: len(fx)] += fx[: n]
mus = SPEC.get("music")
if mus:
    bed = SFX.music_bed(TOTAL + 1, seed=11, peak_db=mus.get("peak_db", -30), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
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


