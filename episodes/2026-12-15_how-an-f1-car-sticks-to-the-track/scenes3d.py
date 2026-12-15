#!/usr/bin/env python3
"""BB-20261215-042 How does a Formula 1 car stick to the track? (slot B, 2026-12-15). Built on templates/studio3d (plumbing via BB-20261214-039).
Hero car on a curve; airplane wing flipped (lift -> downforce); illustrative flow + pressure; floor side cutaway; tire grip; downforce vs weight with speed (Mercedes figure); 2026 movable wing (drag); roof-box SUV (fueleconomy.gov).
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
COVER_HOLD, LEAD, TAIL = 0.5, 0.12, 0.20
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

XW, XF, XS, XR = 60.0, 120.0, 180.0, 240.0      # wing, floor, straight, roof-box stages (hero track at 0)
RT, WRAD = 9.0, 0.30                             # hero track radius (m), car angular speed (rad/s)
WZ = 5.0
AOA = math.radians(5)
RAW = [(x - 2.0, z) for x, z in S.naca4("2412", 4.0, 70)]
FOIL = [(x * math.cos(AOA) + z * math.sin(AOA), -x * math.sin(AOA) + z * math.cos(AOA)) for x, z in RAW]
nh = len(FOIL) // 2
UP = sorted(FOIL[: nh + 1]); LO = sorted([FOIL[0]] + FOIL[nh + 1:] + [FOIL[nh]])
def zu(x): return np.interp(x, [p[0] for p in UP], [p[1] for p in UP])
def zl(x): return np.interp(x, [p[0] for p in LO], [p[1] for p in LO])
XLE, XTE = min(p[0] for p in FOIL), max(p[0] for p in FOIL)

def stream_z(x, h):
    """Illustrative streamline around the (upright) wing; mirrored for the inverted wing. Qualitative, not CFD."""
    sig = 1 / (1 + np.exp(-(x - 0.8) / 0.9))
    hump = (0.45 if h > 0 else -0.1) * np.exp(-abs(h) / 2.5) * np.exp(-((x + 0.8) / 1.9) ** 2)
    up = 0.18 * np.exp(-abs(h) / 3) * np.exp(-((x + 3.0) / 1.4) ** 2)
    z = h + hump + up - 1.2 * np.exp(-abs(h) / 3.2) * sig
    inside = (x > XLE - 0.3) & (x < XTE + 0.3)
    if h > 0:
        z = np.where(inside, np.maximum(z, zu(np.clip(x, XLE, XTE)) + 0.22 + 0.25 * (h - 0.9)), z)
    else:
        z = np.where(inside, np.minimum(z, zl(np.clip(x, XLE, XTE)) - 0.22 - 0.25 * (-h - 0.8)), z)
    return np.convolve(np.pad(z, 6, mode="edge"), np.ones(13) / 13, mode="valid")
XS_ = np.arange(-7, 7.01, 0.1)

def car_parts(white="white"):
    """Generic open-wheel race car along +X (toy model, no livery). Returns (parts, flap)."""
    P = []
    P.append(S.box((5.4, 1.7, 0.08), (0, 0, 0.24), "dark", bevel=0.02))
    P.append(S.box((2.6, 0.9, 0.5), (0.1, 0, 0.58), white))
    P.append(S.cone(0.34, 0.12, 2.3, (2.5, 0, 0.5), (0, math.pi / 2, 0), white, verts=24))
    for sy in (-1, 1):
        P.append(S.box((1.8, 0.5, 0.42), (-0.25, sy * 0.66, 0.5), "blue", bevel=0.08))
        P.append(S.box((0.95, 0.05, 0.38), (3.3, sy * 1.06, 0.3), "metal", bevel=0.0))
        P.append(S.box((1.0, 0.05, 0.85), (-2.6, sy * 0.78, 0.98), "metal", bevel=0.0))
    P.append(S.box((1.9, 0.55, 0.55), (-1.3, 0, 0.82), white, bevel=0.1))
    P.append(S.box((1.1, 0.06, 0.45), (-1.75, 0, 1.22), white, bevel=0.0))
    P.append(S.cyl(0.17, 0.32, (-0.45, 0, 1.18), (0, 0, 0), "dark", verts=16))
    P.append(S.box((0.75, 0.5, 0.1), (0.55, 0, 0.85), "dark", bevel=0.0))
    P.append(S.sphere(0.2, (0.38, 0, 0.98), "sky", seg_=16))
    P.append(S.torus(0.36, 0.045, (0.6, 0, 1.12), (0, 0, 0), "dark"))
    P.append(S.box((0.05, 0.05, 0.3), (0.98, 0, 0.98), "dark", bevel=0.0))
    P.append(S.box((0.75, 2.15, 0.06), (3.3, 0, 0.18), "metal", bevel=0.0, rot=(0, -0.08, 0)))
    P.append(S.box((0.45, 2.05, 0.05), (3.1, 0, 0.33), "metal", bevel=0.0, rot=(0, -0.38, 0)))
    P.append(S.box((0.58, 1.52, 0.07), (-2.45, 0, 0.92), "metal", bevel=0.0, rot=(0, 0.12, 0)))
    P.append(S.box((0.1, 0.1, 0.6), (-2.35, 0, 0.62), "metal", bevel=0.0))
    flap = S.box((0.48, 1.52, 0.06), (0, 0, 0), "metal", bevel=0.0); flap.location = (-2.6, 0, 1.24); flap.rotation_euler = (0, 0.75, 0)
    P.append(flap)
    for wx, r in ((1.8, 0.38), (-1.7, 0.42)):
        for sy in (-1, 1):
            P.append(S.cyl(r, 0.44, (wx, sy * 0.98, r), (math.pi / 2, 0, 0), "dark", verts=32, bevel=0.04))
            P.append(S.cyl(r * 0.45, 0.46, (wx, sy * 0.98, r), (math.pi / 2, 0, 0), "metal", verts=16, bevel=0.0))
    return P, flap

def car(loc, heading=0.0, name="car"):
    par = S.empty(loc, name); par.rotation_euler = (0, 0, heading)
    P, flap = car_parts()
    S.parent(P, par)
    return par, flap

def child_point(par, p, name="pt"):
    e = S.empty(p, name); e.parent = par; return e

def column(base, w, h, color):
    par = S.empty(base, "col")
    b = S.box((w, w, h), (0, 0, h / 2), color, bevel=0.03); b.parent = par
    return par

def carpos(f):
    a = -1.2 + WRAD * f / FPS
    return RT * math.cos(a), RT * math.sin(a), a + math.pi / 2

def chase_keys(cam, tgt, f0, f1, az0, az1, d0, d1, el0, el1, tz=0.7, lens=35, step=3):
    """Camera that follows the hero car; az measured from the car's nose (0 = in front), degrees."""
    fs = list(range(f0, f1, step)) + [f1]
    for f in fs:
        u = ease((f - f0) / max(1, f1 - f0))
        az, d, el = math.radians(lerp(az0, az1, u)), lerp(d0, d1, u), math.radians(lerp(el0, el1, u))
        x, y, h = carpos(f)
        lx, ly, lz = d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)
        wx, wy = x + lx * math.cos(h) - ly * math.sin(h), y + lx * math.sin(h) + ly * math.cos(h)
        S.cam_key(cam, tgt, f, (wx, wy, lz + 0.4), (x, y, tz), lens=lens)

def stripes(x0, y0, fa, fb, speed_fn, n=14, gap=4.0, y_off=(-2.4, 2.4)):
    """Road dashes sliding toward -X to fake speed; speed_fn(f) in units/s."""
    objs = []
    for yo in y_off:
        for j in range(n):
            o = S.box((1.6, 0.16, 0.03), (0, 0, 0), "white", bevel=0.0); objs.append((o, x0 + 26 - j * gap, yo))
    pos = 0.0; L = n * gap
    for f in range(0, NF + 1):
        if fa <= f <= fb:
            pos += speed_fn(f) / FPS
        for o, xs, yo in objs:
            if fa - 1 <= f <= fb + 1:
                x = x0 + 26 - ((x0 + 26 - xs) + pos) % L
                o.location = (x, y0 + yo, 0.06); o.keyframe_insert("location", frame=f)
    for o, _, _ in objs:
        for fc in fcurves_of(o):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"

def build():
    S.reset()
    B = {}
    for x in (0.0, XW, XF, XS, XR):
        S.ground(26, 0, "ground").location = (x, 0, -0.02 if x else 0)
    # ================= stage H: hero car on a curve (scenes 0, 4, 8)
    lathe([(RT - 2.0, 0.03), (RT + 2.0, 0.03)], (0, 0, 0), "dark", segs=120, name="track")
    for r_ in (RT - 2.05, RT + 2.05):
        for k in range(48):                       # red/white kerb blocks
            a = 2 * math.pi * k / 48
            S.box((0.25, 1.15, 0.08), (r_ * math.cos(a), r_ * math.sin(a), 0.06), "red" if k % 2 else "white", bevel=0.0, rot=(0, 0, a))
    H, _ = car((0, 0, 0), 0, "hero")
    for f in range(0, NF + 1, 2):
        x, y, h = carpos(f)
        H.location = (x, y, 0); H.keyframe_insert("location", frame=f)
        H.rotation_euler = (0, 0, h); H.keyframe_insert("rotation_euler", frame=f)
    linear(H)
    arrs = []
    for lx in (3.1, 0.2, -2.5):                   # downforce arrows (illustrative)
        a = S.arrow(1.15, 0.12, "yellow", (lx, 0, 2.75), (math.pi, 0, 0)); a.parent = H; arrs.append(a)
    for a in arrs:                               # visible on cover; pulse on "presses" (S4) and on S8
        S.key(a, 0, scale=1.0); S.key(a, G(4, 0) - 1, scale=1.0); S.key(a, G(4, 0, 0.35), scale=1.35); S.key(a, G(4, 1, 0.2), scale=1.0)
    pats = []
    for wx in (1.8, -1.7):
        for sy in (-1, 1):
            p = S.cyl(0.66, 0.04, (wx, sy * 0.98, 0.03), (0, 0, 0), "yellow", verts=24, bevel=0.0); p.parent = H; pats.append(p)
            S.key(p, 0, scale=0.0001); S.key(p, G(4, 0) + 2, scale=0.0001); S.key(p, G(4, 0) + 10, scale=(1.0, 1.0, 1.0))
    B.update({"h_nose": child_point(H, (3.4, 0, 0.4)), "h_top": child_point(H, (0.2, 0, 3.6)),
              "h_tire": child_point(H, (1.8, -1.0, 0.1)), "h_tail": child_point(H, (-2.6, 0, 1.5)),
              "h_rtire": child_point(H, (-1.7, -1.0, 0.1))})
    # ================= stage W: wing section, flipped (scenes 1-2)
    wing = S.extrude_profile(FOIL, 3.0, "metal", loc=(XW, 0, WZ), name="wing", rough=0.3)
    la = S.arrow(2.6, 0.2, "yellow", (0.25, 0, 0)); la.parent = wing
    ff0, ff1 = G(1, 1, 0.2), G(1, 2, 0.4)
    S.key(wing, 0, rot=(0, 0, 0)); S.key(wing, ff0, rot=(0, 0, 0)); S.key(wing, ff1, rot=(math.pi, 0, 0))
    S.key(la, 0, scale=1.0); S.key(la, G(2, 3), scale=1.0); S.key(la, G(2, 4, 0.3), scale=1.3)
    tubes = []
    for k, h in enumerate((0.9, 1.7, 2.6, -0.8, -1.6, -2.5)):
        zs = -stream_z(XS_, -h)                   # mirrored field for the inverted wing
        tb = S.tube([(XW + x, -1.7 - 0.05 * k, WZ + z) for x, z in zip(XS_, zs)], 0.05, "white", f"st{k}")
        S.grow(tb, G(2, 0) + 2 * k, G(2, 1) + 2 * k); tubes.append((h, zs))
    for h, zs in tubes:                           # beads: faster under the inverted wing (illustrative)
        path = [(XW + x, -1.75, WZ + z) for x, z in zip(XS_[::4], zs[::4])]
        fast = h < 0 and abs(h) < 2.0
        beads(path, G(2, 0, 0.3), G(3) + 2, 4 if fast else 3, 1.1 if fast else 2.4, r=0.16 if fast else 0.13,
              color="yellow" if fast else "white", step=1)
    low = S.sphere(1.0, (XW - 0.1, 0.6, WZ - 1.2), "blue", scale=(2.2, 1.6, 0.35))
    high = S.sphere(1.0, (XW + 0.2, 0.6, WZ + 0.9), "orange", scale=(2.0, 1.6, 0.3))
    S.pop(low, G(2, 1), G(3) - 2, dur=8); S.pop(high, G(2, 2), G(3) - 2, dur=8)
    for x in (-1.0, 0.3, 1.5):
        a = S.arrow(0.9, 0.07, "orange", (XW + x, -1.7, WZ + 2.4), (math.pi, 0, 0)); S.pop(a, G(2, 3), G(3) - 2, dur=6)
    B.update({"w_top": (XW + 0.3, -1.7, WZ + 1.2), "w_arrow_up": (XW + 0.25, 0, WZ + 2.2), "w_arrow_dn": (XW + 0.25, 0, WZ - 2.4),
              "w_fast": (XW - 1.5, -1.8, WZ - 1.0), "w_low": (XW - 0.1, 0, WZ - 1.3), "w_high": (XW + 0.2, 0, WZ + 1.0)})
    # ================= stage F: floor side cutaway (scene 3)
    Fc, _ = car((XF, 0, 0), 0, "floorcar")
    slab = S.sphere(1.0, (XF - 0.3, 0.1, 0.12), "blue", scale=(2.6, 0.7, 0.1))
    S.pop(slab, G(3, 1), G(4) - 2, dur=8)
    UNDER = [(XF + 5.5, -0.7, 0.55), (XF + 3.0, -0.7, 0.13), (XF - 2.4, -0.7, 0.12), (XF - 3.6, -0.7, 0.42), (XF - 5.5, -0.7, 0.62)]
    OVER = [(XF + 5.5, -0.7, 1.1), (XF + 2.0, -0.7, 1.45), (XF - 1.0, -0.7, 1.9), (XF - 5.5, -0.7, 1.7)]
    beads(UNDER, G(3, 0), G(4) + 2, 10, 0.9, r=0.085, color="yellow", step=1)
    beads(OVER, G(3, 0), G(4) + 2, 6, 2.2, r=0.1, color="white", step=1)
    for x in (1.6, -0.6):
        a = S.arrow(1.2, 0.1, "yellow", (XF + x, -0.2, 3.0), (math.pi, 0, 0)); S.pop(a, G(3, 2), G(4) - 2, dur=7)
    B.update({"f_gap": (XF + 0.4, -0.8, 0.12), "f_low": (XF - 0.3, -0.8, 0.05), "f_arrow": (XF + 0.5, -0.2, 2.6)})
    # ================= stage S: straight (scenes 5-6)
    Sc, flap = car((XS, 0, 0), 0, "straightcar")
    flap.data.materials.clear(); flap.data.materials.append(S.mat("yellow"))     # the part to track in S6
    S.box((70, 7.0, 0.04), (XS, 0, 0.02), "dark", bevel=0.0)
    f5a, f5b = G(5, 0), G(5, 2, 0.3)
    def spd(f):
        if f < f5a: return 6.0
        return lerp(6.0, 40.0, ease(min(1.0, (f - f5a) / max(1, f5b - f5a))))
    stripes(XS, 0, G(5) - 4, G(7), spd, n=16, gap=4.0, y_off=(-3.0, 3.0))
    wc = column((XS - 0.6, 4.6, 0.0), 0.9, 3.0, "white")
    dc = column((XS + 0.8, 4.6, 0.0), 0.9, 3.0, "yellow")
    S.key(wc, 0, scale=1.0); S.key(wc, G(6) - 1, scale=1.0); S.key(wc, G(6), scale=0.0001)
    S.key(dc, 0, scale=(1, 1, 0.0001)); S.key(dc, f5a, scale=(1, 1, 0.02)); S.key(dc, f5b, scale=(1, 1, 1.0))
    S.key(dc, G(6) - 1, scale=(1, 1, 1.0)); S.key(dc, G(6), scale=0.0001)
    da = S.arrow(2.4, 0.16, "orange", (XS - 3.3, 0, 1.0), (0, -math.pi / 2, 0))
    fo, fc_ = G(6, 2, 0.1), G(6, 4, 0.1)
    S.key(da, 0, scale=0.0001); S.key(da, G(6, 0) - 1, scale=0.0001); S.key(da, G(6, 0, 0.35), scale=1.0)
    S.key(da, fo, scale=1.0); S.key(da, fo + 14, scale=0.45); S.key(da, fc_, scale=0.45); S.key(da, fc_ + 14, scale=1.0)
    S.key(flap, 0, rot=(0, 0.95, 0)); S.key(flap, fo, rot=(0, 0.95, 0)); S.key(flap, fo + 12, rot=(0, 0.02, 0))
    S.key(flap, fc_, rot=(0, 0.02, 0)); S.key(flap, fc_ + 12, rot=(0, 0.95, 0))
    B.update({"s_wcol": (XS - 0.6, 4.6, 3.1), "s_dcol": (XS + 0.8, 4.6, 3.1), "s_car": (XS + 1.0, 0, 1.2),
              "s_drag": (XS - 4.6, 0, 1.0), "s_flap": (XS - 2.6, 0, 1.4)})
    # ================= stage R: roof-box SUV (scene 7)
    sv = [S.box((4.4, 1.9, 0.95), (XR, 0, 0.85), "blue", bevel=0.12),
          S.box((2.7, 1.8, 0.8), (XR - 0.35, 0, 1.7), "glass", bevel=0.12),
          S.box((2.75, 1.84, 0.1), (XR - 0.35, 0, 2.12), "blue", bevel=0.04)]
    for wx in (1.4, -1.4):
        for sy in (-1, 1):
            S.cyl(0.45, 0.35, (XR + wx, sy * 0.95, 0.45), (math.pi / 2, 0, 0), "dark", verts=32, bevel=0.04)
    for sy in (-0.6, 0.6):
        S.box((0.08, 0.38, 0.16), (XR + 2.2, sy, 1.0), "white", bevel=0.0)
    S.box((70, 7.0, 0.04), (XR, 0, 0.02), "dark", bevel=0.0)
    stripes(XR, 0, G(7) - 4, NF, lambda f: 26.0, n=16, gap=4.0, y_off=(-3.0, 3.0))
    rb = S.box((2.1, 1.25, 0.5), (XR - 0.4, 0, 2.45), "white", bevel=0.18)
    S.pop(rb, G(7, 1, -0.1), dur=8)
    ra = S.arrow(2.2, 0.15, "orange", (XR - 2.4, 0, 1.7), (0, -math.pi / 2, 0))
    S.key(ra, 0, scale=0.0001); S.key(ra, G(7, 0) - 1, scale=0.0001); S.key(ra, G(7, 0, 0.3), scale=0.6)
    S.key(ra, G(7, 1, 0.2), scale=0.6); S.key(ra, G(7, 2, 0.1), scale=1.25)
    B.update({"r_box": (XR - 0.4, 0, 2.75), "r_drag": (XR - 4.2, 0, 1.7), "r_suv": (XR + 1.2, -0.9, 1.0)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 45
    chase_keys(cam, tgt, 0, G(1) - 1, -30, -42, 9.6, 10.3, 12, 11, tz=1.35)
    cWs = lambda dx, dy, dz: (XW + 0.8 + dx, -12.5 + dy, WZ + dz)
    S.cam_key(cam, tgt, G(1), cWs(-0.4, 1.0, 1.2), (XW + 0.6, 0, WZ), lens=38)
    S.cam_key(cam, tgt, G(2) - 1, cWs(0.3, 2.0, 0.8), (XW + 0.8, 0, WZ), lens=38)
    S.cam_key(cam, tgt, G(2), cWs(-1.2, 0.0, 1.6), (XW + 0.4, 0, WZ - 0.2), lens=38)
    S.cam_key(cam, tgt, G(3) - 1, cWs(-2.5, 1.0, 2.0), (XW + 0.4, 0, WZ - 0.2), lens=38)
    S.cam_key(cam, tgt, G(3), (XF + 0.6, -11.5, 0.9), (XF + 0.2, 0, 0.75), lens=30)
    S.cam_key(cam, tgt, G(4) - 1, (XF - 0.4, -10.8, 0.8), (XF - 0.2, 0, 0.7), lens=30)
    chase_keys(cam, tgt, G(4), G(5) - 1, -95, -75, 11.5, 10.5, 30, 26, tz=0.7)
    S.cam_key(cam, tgt, G(5), (XS + 9.0, -9.0, 2.6), (XS + 0.6, 1.8, 1.6), lens=35)
    S.cam_key(cam, tgt, G(6) - 1, (XS + 8.0, -8.5, 2.9), (XS + 0.6, 1.8, 1.6), lens=35)
    S.cam_key(cam, tgt, G(6), (XS - 7.5, -5.5, 3.0), (XS - 2.0, 0, 1.0), lens=35)
    S.cam_key(cam, tgt, G(7) - 1, (XS - 6.8, -4.8, 2.8), (XS - 2.2, 0, 1.0), lens=35)
    S.cam_key(cam, tgt, G(7), (XR + 7.5, -9.0, 3.2), (XR - 0.6, 0, 1.5), lens=35)
    S.cam_key(cam, tgt, G(8) - 1, (XR + 6.5, -9.5, 3.4), (XR - 0.8, 0, 1.6), lens=35)
    chase_keys(cam, tgt, G(8), NF, -50, -80, 11.0, 19.0, 12, 30, tz=0.8)
    CUTS[:] = [G(k) - 1 for k in range(1, 9)]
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
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does an F1 car *stick* to the track?")

def L(img, a, key, text, t, t_in, dx=0, dy=-140, hi=False, size=34):
    x, y, ok = a[key]
    if ok:
        S.label(img, x, y, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def note(img, text, y=1265, t=99, t_in=0, size=30):
    """Small source line under the stage."""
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
        S.title(img, COVER_TITLE, 99, 0, y=330, size=98, maxw=1000, max_lines=3)
        S.tag(img, 60, 560, "ILLUSTRATIVE · GENERIC CAR", alpha=ease(seg(t, 0.4, 0.8)))
    elif k == 1:
        S.title(img, "Wings, *upside down*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t < cue(1, 2) + 0.2:
            L(img, a, "w_arrow_up", "AIRPLANE WING: LIFT", t, cue(1, 1) - 0.4, dx=230, dy=-120)
        else:
            L(img, a, "w_arrow_dn", "F1 WING: DOWNFORCE", t, cue(1, 2) + 0.3, dx=230, dy=-330, hi=True)
    elif k == 2:
        S.title(img, "*Downforce*", t, 0, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE FLOW")
        if t < cue(2, 4):
            L(img, a, "w_fast", "FASTER AIR", t, cue(2, 0) + 0.4, dx=-140, dy=170, hi=True)
            L(img, a, "w_low", "LOW PRESSURE", t, cue(2, 1), dx=260, dy=150)
        L(img, a, "w_high", "HIGH PRESSURE", t, cue(2, 2), dx=180, dy=-230)
        if t >= cue(2, 4): S.big_number(img, "PUSHED DOWN", W / 2, 1250, t, cue(2, 4), size=88)
    elif k == 3:
        S.title(img, "The *floor* is a wing too", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE · SIDE CUTAWAY")
        L(img, a, "f_gap", "FAST AIR UNDER THE FLOOR", t, cue(3, 0) + 0.3, dx=60, dy=160, hi=True)
        L(img, a, "f_arrow", "PULLED DOWN", t, cue(3, 2), dx=200, dy=-170)
    elif k == 4:
        S.title(img, "Push down = *grip*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t < cue(4, 3): L(img, a, "h_tire", "TIRES PRESSED IN", t, cue(4, 0) + 0.4, dx=-250, dy=110, hi=True)
        if t >= cue(4, 3): S.big_number(img, "FASTER CORNERS", W / 2, 1250, t, cue(4, 3), size=88)
    elif k == 5:
        S.title(img, "Faster = *more push*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE · NOT TO SCALE")
        u = ease(seg(t, cue(5, 0), cue(5, 2) + 0.3))
        mph = int(round(93 * u))
        if t < cue(5, 3): S.big_number(img, f"{mph} MPH", W / 2, 1215, t, 0.15, size=120)
        L(img, a, "s_wcol", "CAR WEIGHT", t, 0.3, dx=-250, dy=40)
        L(img, a, "s_dcol", "DOWNFORCE", t, cue(5, 0), dx=230, dy=40, hi=True)
        if t >= cue(5, 3): S.big_number(img, "≈ CAR'S WEIGHT", W / 2, 1215, t, cue(5, 3), size=84)
        note(img, "Mercedes-AMG F1, pre-2026 car: about 150 km/h (93 mph)", y=1305, t=t, t_in=cue(5, 1))
    elif k == 6:
        S.title(img, "The catch: *drag*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "s_drag", "DRAG", t, cue(6, 0) + 0.3, dx=-40, dy=-200)
        if cue(6, 2) <= t < cue(6, 4):
            L(img, a, "s_flap", "STRAIGHT MODE: WING OPEN", t, cue(6, 2) + 0.3, dx=120, dy=-300, hi=True)
        elif t >= cue(6, 4):
            L(img, a, "s_flap", "CORNER MODE: WING CLOSED", t, cue(6, 4) + 0.3, dx=120, dy=-300, hi=True)
        if t >= cue(6, 2): note(img, "2026 F1 rules · movable front and rear wings", y=1270, t=t, t_in=cue(6, 2))
    elif k == 7:
        S.title(img, "Your car pays for *drag*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE · GENERIC SUV")
        L(img, a, "r_box", "ROOF BOX", t, cue(7, 1), dx=60, dy=-200)
        L(img, a, "r_drag", "DRAG", t, cue(7, 0) + 0.3, dx=-20, dy=-170)
        if t >= cue(7, 2):
            S.big_number(img, "up to 25%", W / 2, 1150, t, cue(7, 2), size=130, sub="less fuel economy at 65-75 mph")
            note(img, "Large, blunt roof box · fueleconomy.gov (DOE/EPA)", y=1310, t=t, t_in=cue(7, 2) + 0.2)
    elif k == 8:
        S.title(img, "Air → *grip*", t, 0, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "h_top", "FASTER AIR", t, cue(8, 0), dx=-230, dy=80)
        L(img, a, "h_top", "LOWER PRESSURE", t, cue(8, 0) + 0.5, dx=230, dy=160)
        L(img, a, "h_tire", "MORE GRIP", t, cue(8, 1), dx=-40, dy=200, hi=True)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img


def cover_from(png):
    img = S.composite(BG, png)
    S.title(img, COVER_TITLE, 99, 0, y=330, size=98, maxw=1000, max_lines=3)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 9)]
cues += [{"t": G(1, 1, 0.2) / FPS, "sound": "swoosh_up", "gain_db": -9}, {"t": START[1] + cue(1, 2) + 0.3, "sound": "stamp", "gain_db": -9},
         {"t": START[2] + cue(2, 1), "sound": "pop", "gain_db": -9}, {"t": START[2] + cue(2, 2), "sound": "pop", "gain_db": -9},
         {"t": START[2] + cue(2, 4), "sound": "thump", "gain_db": -6},
         {"t": START[3] + cue(3, 2), "sound": "thump", "gain_db": -7},
         {"t": G(4, 0, 0.3) / FPS, "sound": "stamp", "gain_db": -8}, {"t": START[4] + cue(4, 3), "sound": "chime", "gain_db": -9},
         {"t": START[5] + cue(5, 0), "sound": "riser", "gain_db": -9}, {"t": START[5] + cue(5, 3), "sound": "register", "gain_db": -8},
         {"t": START[6] + cue(6, 0) + 0.3, "sound": "thump", "gain_db": -8}, {"t": START[6] + cue(6, 2) + 0.1, "sound": "clink", "gain_db": -8},
         {"t": START[6] + cue(6, 4) + 0.1, "sound": "clink", "gain_db": -8},
         {"t": START[7] + cue(7, 1), "sound": "pop", "gain_db": -8}, {"t": START[7] + cue(7, 2), "sound": "register", "gain_db": -8},
         {"t": START[8] + cue(8, 1), "sound": "chime", "gain_db": -8}]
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

