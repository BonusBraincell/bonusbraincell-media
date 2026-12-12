#!/usr/bin/env python3
"""BB-20261212-036 How does a refrigerator make cold? (slot B, 2026-12-12). Built on templates/studio3d (plumbing from examples/planes.py via BB-20261212-035).
Cutaway fridge: refrigerant loop (evaporator, compressor, condenser, valve), yellow heat puffs; open-door counterfactual; AC house.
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
import random
X0 = 100.0                                 # house stage (far from the fridge stage)
CEN = (0.0, 0.3, 2.9)                      # fridge centre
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

def vis(o, events, d=6, s1=1.0):
    """events: [(frame, on_bool)], first entry is the state at frame 0."""
    st = events[0][1]
    o.scale = (s1 if st else 0.0001,) * 3; o.keyframe_insert("scale", frame=0)
    for f, on in events[1:]:
        o.scale = (s1 if st else 0.0001,) * 3; o.keyframe_insert("scale", frame=max(1, f - 1))
        st = on
        o.scale = (s1 if st else 0.0001,) * 3; o.keyframe_insert("scale", frame=f + d)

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

def puff(path, f0, travel, r=0.17, color="yellow"):
    o = S.sphere(r, (0, 0, 0), color, seg_=12)   # kit applies location into the mesh: build at origin, animate location
    cum = plen(path)
    o.scale = (0.0001,) * 3
    o.keyframe_insert("scale", frame=0)
    if f0 > 1: o.keyframe_insert("scale", frame=f0 - 1)
    o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f0 + 5); o.keyframe_insert("scale", frame=f0 + travel - 7)
    o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f0 + travel)
    for p, c in zip(path, cum):
        o.location = p; o.keyframe_insert("location", frame=f0 + travel * c / cum[-1])
    o.location = path[0]; o.keyframe_insert("location", frame=0)
    linear(o)
    return o

def stream(make_path, fa, fb, every, travel, r=0.17, color="yellow", seed=1):
    rng = random.Random(seed); f = fa
    while f < fb:
        puff(make_path(rng), int(f), travel, r, color); f += every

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

def orb(az, el, R, c=CEN):
    return S.orbit_point(c, R, az, el)

# fridge refrigerant loop (simplified generic layout)
EZ = [5.05, 4.8, 4.55, 4.3, 4.05]
EVAP = []
for i, z in enumerate(EZ):
    xs = (-0.8, 0.8) if i % 2 == 0 else (0.8, -0.8)
    EVAP += [(xs[0], 0.9, z), (xs[1], 0.9, z)]
SUCT = [(0.8, 0.9, 4.05), (0.8, 1.38, 4.05), (0.8, 1.38, 0.85), (0.8, 1.98, 0.85), (0.6, 1.98, 0.85)]
CZ = [1.4 + 0.5 * k for k in range(8)]
DISC = [(-0.2, 1.98, 0.85), (-0.95, 1.98, 0.85), (-0.95, 1.68, 1.4)]
COND = []
for i, z in enumerate(CZ):
    xs = (-0.95, 0.95) if i % 2 == 0 else (0.95, -0.95)
    COND += [(xs[0], 1.68, z), (xs[1], 1.68, z)]
CAP = [(-0.95, 1.68, 4.9), (-0.95, 1.68, 5.22), (-0.95, 0.9, 5.22), (-0.8, 0.9, 5.22), (-0.8, 0.9, 5.05)]
LOOP = EVAP + SUCT[1:] + [(0.2, 1.98, 0.85)] + DISC + COND[1:] + CAP[1:]

def build():
    S.reset()
    B = {}
    S.ground(40, 0, "ground")
    S.ground(40, 0, "ground").location = (X0, 0, -0.02)
    # ---------- fridge shell
    S.box((0.14, 2.4, 5.0), (1.13, 0, 2.9), "white", bevel=0.04)          # right wall
    S.box((2.4, 0.14, 5.0), (0, 1.13, 2.9), "white", bevel=0.04)          # back wall
    S.box((2.4, 2.4, 0.14), (0, 0, 5.33), "white", bevel=0.04)            # top
    S.box((2.4, 2.4, 0.14), (0, 0, 0.47), "white", bevel=0.04)            # bottom
    for (fx, fy) in ((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)):
        S.cyl(0.1, 0.4, (fx, fy, 0.2), (0, 0, 0), "dark", verts=16)
    left = S.box((0.14, 2.4, 5.0), (0, 0, 0), "white", bevel=0.04, name="leftwall")
    fw = G(1, 0, 0.2)
    left.location = (-1.13, 0, 2.9); left.keyframe_insert("location", frame=0); left.keyframe_insert("location", frame=fw)
    left.location = (-1.13, 0, 11.0); left.keyframe_insert("location", frame=fw + 16)
    left.scale = (1, 1, 1); left.keyframe_insert("scale", frame=fw + 6)
    left.scale = (0.0001,) * 3; left.keyframe_insert("scale", frame=fw + 16)
    # door on a hinge (right front edge)
    hinge = S.empty((1.2, -1.2, 2.9), "hinge")
    door = S.box((2.4, 0.2, 5.0), (-1.2, -0.1, 0), "white", bevel=0.05)
    handle = S.box((0.14, 0.16, 1.5), (-2.05, -0.3, 0.6), "metal", bevel=0.04)
    seam = S.box((2.36, 0.04, 0.05), (-1.2, -0.21, 1.2), "metal", bevel=0.0)
    hin2 = S.box((0.12, 0.16, 0.9), (-2.05, -0.3, -1.7), "metal", bevel=0.04)
    S.parent([door, handle, seam, hin2], hinge)
    fo = G(6, 0, 0.3)
    hinge.rotation_euler = (0, 0, 0); hinge.keyframe_insert("rotation_euler", frame=0); hinge.keyframe_insert("rotation_euler", frame=fo)
    hinge.rotation_euler = (0, 0, 1.75); hinge.keyframe_insert("rotation_euler", frame=fo + 22)
    B["t_door"] = fo
    # ---------- inside: shelves, food, drawer
    for z in (2.0, 3.4):
        S.box((2.1, 1.9, 0.06), (0, -0.15, z), "glass", bevel=0.0)
    S.box((1.9, 1.5, 0.6), (0, -0.3, 0.9), "glass", bevel=0.04)
    S.box((0.45, 0.45, 0.9), (-0.5, -0.45, 3.88), "white", bevel=0.03)
    S.box((0.47, 0.47, 0.14), (-0.5, -0.45, 4.38), "sky", bevel=0.02)
    S.cyl(0.24, 0.5, (0.3, -0.5, 3.68), (0, 0, 0), "green", verts=24, bevel=0.03)
    S.cyl(0.2, 0.42, (0.6, 0.15, 3.64), (0, 0, 0), "red", verts=24, bevel=0.03)
    S.box((0.8, 0.55, 0.4), (-0.35, -0.3, 2.23), "sky", bevel=0.03)
    S.cyl(0.17, 0.9, (0.5, -0.4, 2.48), (0, 0, 0), "green", verts=24, bevel=0.03)
    S.sphere(0.2, (0.15, 0.25, 2.23), "red", seg_=16)
    # ---------- refrigerant loop
    S.tube(EVAP, 0.075, "sky", "evap")
    S.tube(SUCT, 0.075, "blue", "suction")
    S.tube(DISC + COND, 0.08, "red", "cond")
    S.tube(CAP, 0.045, "white", "cap")
    comp = S.empty((0.2, 1.98, 0.8), "comp")
    body = S.sphere(0.5, (0, 0, 0), "metal", seg_=24, scale=(1.0, 0.8, 0.8))
    base = S.box((1.1, 0.8, 0.14), (0, 0, -0.38), "dark", bevel=0.03)
    S.parent([body, base], comp)
    hot = S.sphere(0.53, (0, 0, 0), "red", seg_=24, scale=(1.0, 0.8, 0.8)); hot.location = (0.2, 1.98, 0.8)
    vis(hot, [(0, False), (G(3, 2), True)], d=6)
    fq = G(3, 0, 0.2)
    for k_ in range(5):
        f_ = fq + 6 * k_
        comp.scale = (1, 1, 1); comp.keyframe_insert("scale", frame=f_)
        comp.scale = (1.08, 1.08, 0.9); comp.keyframe_insert("scale", frame=f_ + 3)
    comp.scale = (1, 1, 1); comp.keyframe_insert("scale", frame=fq + 30); comp.keyframe_insert("scale", frame=0)
    S.box((0.3, 0.3, 0.28), (-0.95, 1.68, 5.22), "metal", bevel=0.04, name="valve")
    beads(LOOP, G(2, 0), NF, 34, 7.0, r=0.1)
    # ---------- kitchen counter beside the fridge
    S.box((2.6, 2.2, 1.9), (2.7, 0.05, 0.95), "navy", bevel=0.04)
    S.box((2.75, 2.35, 0.12), (2.7, 0.05, 1.96), "white", bevel=0.03)
    # ---------- heat streams (yellow = heat)
    def food_pt(rng):
        return rng.choice([(-0.5, -0.45, 4.2), (0.3, -0.5, 3.95), (0.6, 0.15, 3.9), (-0.35, -0.3, 2.5), (0.5, -0.4, 2.9)])
    def p_demo(rng):
        x = rng.uniform(-0.6, 0.6); a = food_pt(rng)
        return [a, (x * 0.5, 0.6, 4.4), (x * 0.5, 1.9, 4.6), (x * 0.6, 3.8, 5.3)]
    stream(p_demo, G(1, 2), G(2) - 20, 5, 48, 0.2, seed=2)
    def p_in(rng):
        a = food_pt(rng)
        return [a, (rng.uniform(-0.7, 0.7), 0.85, rng.choice(EZ))]
    stream(p_in, G(2, 3), G(7) - 25, 7, 34, 0.16, seed=3)
    def p_out(rng):
        x = rng.uniform(-0.85, 0.85); z = rng.uniform(1.5, 4.8)
        return [(x, 1.72, z), (x * 1.2, 2.7, z + 0.4), (x * 1.4, 4.0, z + 1.0)]
    stream(p_out, G(0, 2), G(6, 0), 6, 42, 0.18, seed=4)
    stream(p_out, G(6, 0), G(7) - 25, 3, 42, 0.2, seed=5)
    def p_comp(rng):
        return [(0.2, 2.0, 1.25), (rng.uniform(0, 0.5), 3.0, 1.9), (rng.uniform(0, 0.8), 4.1, 2.7)]
    stream(p_comp, G(6, 1), G(7) - 25, 7, 40, 0.2, seed=6)
    def p_cold(rng):
        x = rng.uniform(-0.8, 0.8); z = rng.uniform(1.4, 4.6)
        return [(x, -0.7, z), (x, -2.0, z - 0.4), (x * 1.2, -3.2, z - 1.0)]
    stream(p_cold, fo + 12, G(7) - 25, 8, 40, 0.15, "sky", seed=7)
    # ---------- house stage (air conditioner)
    S.box((9.0, 7.0, 0.2), (X0, 0, 0.1), "metal", bevel=0.03)
    S.box((9.0, 0.22, 4.4), (X0, 3.4, 2.3), "white", bevel=0.04)
    S.box((0.22, 7.0, 4.4), (X0 + 4.5, 0, 2.3), "white", bevel=0.04)
    S.box((2.2, 0.06, 1.5), (X0 - 2.2, 3.27, 2.6), "glass", bevel=0.0)
    S.box((3.2, 1.2, 0.55), (X0 - 1.0, 1.9, 0.5), "blue", bevel=0.08)
    S.box((3.2, 0.35, 1.1), (X0 - 1.0, 2.55, 0.95), "blue", bevel=0.08)
    S.box((3.0, 2.0, 0.03), (X0 - 1.0, 0.2, 0.22), "navy", bevel=0.0)
    S.box((1.4, 0.8, 0.5), (X0 - 1.0, -0.4, 0.45), "dark", bevel=0.05)
    S.box((2.4, 0.5, 0.7), (X0 + 1.7, 3.0, 3.5), "white", bevel=0.08)
    S.box((2.0, 0.05, 0.1), (X0 + 1.7, 2.74, 3.3), "sky", bevel=0.0)
    S.box((1.6, 1.4, 1.4), (X0 + 5.6, -4.7, 0.9), "metal", bevel=0.06)
    S.cyl(0.55, 0.06, (X0 + 5.6, -4.7, 1.62), (0, 0, 0), "dark", verts=32)
    S.box((0.9, 0.06, 0.9), (X0 + 5.6, -5.42, 0.9), "dark", bevel=0.0)
    HS = [(X0 + 2.9, 3.0, 3.45), (X0 + 4.75, 3.0, 3.45), (X0 + 4.75, 3.0, 1.0), (X0 + 4.75, -4.7, 1.0), (X0 + 4.85, -4.7, 1.0)]
    HR = [(X0 + 4.85, -4.45, 1.3), (X0 + 4.68, -4.45, 1.3), (X0 + 4.68, 3.2, 1.3), (X0 + 4.68, 3.2, 3.6), (X0 + 2.9, 3.2, 3.6)]
    S.tube(HS, 0.075, "blue", "hs"); S.tube(HR, 0.05, "white", "hr")
    HL = [(X0 + 0.5, 3.0, 3.45)] + HS + [(X0 + 6.2, -4.7, 1.0), (X0 + 6.2, -4.45, 1.3)] + HR + [(X0 + 0.5, 3.2, 3.6), (X0 + 0.5, 3.0, 3.45)]
    beads(HL, G(7) - 3, NF, 16, 5.0, r=0.1)
    def p_room(rng):
        return [(X0 + rng.uniform(-3.5, 1.5), rng.uniform(-1.5, 1.8), rng.uniform(1.0, 2.6)), (X0 + rng.uniform(0.8, 2.6), 2.75, 3.4)]
    stream(p_room, G(7, 0), NF, 6, 42, 0.2, seed=8)
    def p_ac(rng):
        return [(X0 + 5.6 + rng.uniform(-0.4, 0.4), -4.7, 1.7), (X0 + 6.2, -4.7 + rng.uniform(-0.6, 0.6), 2.8), (X0 + 7.0, -4.7 + rng.uniform(-1, 1), 4.2)]
    stream(p_ac, G(7, 0, 0.6), NF, 4, 40, 0.2, seed=9)
    # anchors
    B.update({"back": (0.3, 1.7, 3.6), "evap": (-0.2, 0.9, 4.9), "evap2": (0.8, 0.9, 4.05), "food": (-0.5, -0.45, 4.4),
              "comp": (0.2, 1.98, 1.25), "cond": (-0.5, 1.7, 2.4), "valve": (-0.95, 1.68, 5.4), "heatout": (0.0, 3.6, 5.2),
              "front": (0.0, -2.6, 2.6), "hin": (X0 + 1.7, 2.9, 3.9), "hout": (X0 + 5.6, -4.7, 1.8), "fridge": (0.0, -1.2, 5.4)})
    # ---------- camera
    cam, tgt = S.camera(35)
    S.cam_key(cam, tgt, 0, orb(-32, 12, 11.2), (0.3, 0.4, 3.3), lens=35)
    S.cam_key(cam, tgt, G(0, 2), orb(-80, 16, 13.0), (0.1, 0.6, 2.8), lens=35)
    S.cam_key(cam, tgt, G(1) - 1, orb(-135, 16, 12.5), (0.0, 0.9, 2.9), lens=35)
    S.cam_key(cam, tgt, G(1), orb(-112, 14, 14.0), (0.2, 1.6, 3.2), lens=33)
    S.cam_key(cam, tgt, G(2) - 1, orb(-104, 16, 14.0), (0.2, 1.6, 3.2), lens=33)
    S.cam_key(cam, tgt, G(2), orb(-80, 18, 7.4, (0, 0.4, 4.1)), (0.0, 0.4, 3.9), lens=33)
    S.cam_key(cam, tgt, G(3) - 1, orb(-74, 20, 7.0, (0, 0.4, 4.1)), (0.0, 0.4, 3.9), lens=33)
    S.cam_key(cam, tgt, G(3), orb(-132, 14, 6.2, (0.2, 1.8, 1.2)), (0.2, 1.8, 1.25), lens=33)
    S.cam_key(cam, tgt, G(4) - 1, orb(-142, 16, 5.8, (0.2, 1.8, 1.2)), (0.2, 1.8, 1.25), lens=33)
    S.cam_key(cam, tgt, G(4), orb(-165, 12, 10.5, (0, 1.5, 3.0)), (0.0, 1.8, 3.4), lens=33)
    S.cam_key(cam, tgt, G(5) - 1, orb(-175, 12, 10.5, (0, 1.5, 3.0)), (0.0, 1.8, 3.4), lens=33)
    S.cam_key(cam, tgt, G(5), orb(-128, 22, 14.5, (0, 0.9, 3.0)), (0.0, 1.0, 3.1), lens=33)
    S.cam_key(cam, tgt, G(6) - 1, orb(-120, 24, 14.5, (0, 0.9, 3.0)), (0.0, 1.0, 3.1), lens=33)
    S.cam_key(cam, tgt, G(6), orb(-52, 18, 13.0, (0, 0.2, 2.9)), (0.0, 0.6, 2.9), lens=31)
    S.cam_key(cam, tgt, G(7) - 1, orb(-68, 18, 13.0, (0, 0.2, 2.9)), (0.0, 0.6, 2.9), lens=31)
    S.cam_key(cam, tgt, G(7), (X0 - 3.0, -15.5, 10.5), (X0 + 2.6, 1.2, 1.5), lens=24)
    S.cam_key(cam, tgt, NF, (X0 - 1.5, -16.5, 11.0), (X0 + 2.8, 1.2, 1.5), lens=24)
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
ANK = ("back", "evap", "evap2", "food", "comp", "cond", "valve", "heatout", "front", "hin", "hout", "fridge")
anchors = {k_: B[k_] for k_ in ANK}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does a fridge *make cold?*")

def L(img, a, key, text, t, t_in, dx=0, dy=-140, hi=False, size=34):
    x, y, ok = a[key]
    if ok:
        S.label(img, x, y, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, COVER_TITLE, t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "back", "WARM", t, cue(0, 3) + 0.1, dx=-160, dy=-170, hi=True)
    elif k == 1:
        S.title(img, "It *moves heat*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "heatout", "HEAT → KITCHEN", t, cue(1, 3) + 0.2, dx=-60, dy=-170, hi=True)
    elif k == 2:
        S.title(img, "1 · *Soak up* heat", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "evap", "EVAPORATOR", t, cue(2, 1) + 0.1, dx=-120, dy=-170)
        L(img, a, "evap2", "REFRIGERANT", t, cue(2, 0) + 0.4, dx=140, dy=-120)
        L(img, a, "food", "HEAT FROM FOOD", t, cue(2, 3) + 0.2, dx=-60, dy=200, hi=True)
    elif k == 3:
        S.title(img, "2 · *Squeeze* it", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "comp", "COMPRESSOR", t, cue(3, 0) + 0.3, dx=-120, dy=230)
        S.big_number(img, "HOTTER", W / 2, 640, t, cue(3, 2) + 0.2, size=130, sub="than your kitchen")
    elif k == 4:
        S.title(img, "3 · *Give it away*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "cond", "CONDENSER", t, cue(4, 0) + 0.3, dx=-200, dy=160)
        L(img, a, "heatout", "HEAT OUT", t, cue(4, 1) + 0.2, dx=120, dy=-120, hi=True)
        L(img, a, "back", "GAS → LIQUID", t, cue(4, 2) + 0.3, dx=220, dy=220)
    elif k == 5:
        S.title(img, "4 · *Drop the pressure*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t < cue(5, 3):
            L(img, a, "valve", "VALVE", t, cue(5, 0) + 0.3, dx=-120, dy=-150)
            L(img, a, "evap", "COLD LIQUID", t, cue(5, 2) + 0.2, dx=160, dy=-200)
        if t >= cue(5, 3): S.big_number(img, "THE LOOP", W / 2, 640, t, cue(5, 3) + 0.1, size=110, sub="over and over")
    elif k == 6:
        S.title(img, "Open door = *warmer room*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "front", "COLD AIR OUT", t, cue(6, 0) + 1.0, dx=-120, dy=170)
        if t < cue(6, 3): L(img, a, "heatout", "MORE HEAT OUT", t, cue(6, 2) + 0.1, dx=230, dy=-40, hi=True)
        S.big_number(img, "WARMER", W / 2, 640, t, cue(6, 3) + 0.2, size=130, sub="in the long run")
    elif k == 7:
        S.title(img, "Your house *is the box*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "hin", "INDOOR UNIT", t, cue(7, 0) + 0.3, dx=-160, dy=-150)
        L(img, a, "hout", "OUTDOOR UNIT", t, cue(7, 1) + 0.1, dx=-250, dy=-40, hi=False)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in (1, 2, 3, 4, 5, 6, 7)]
cues += [{"t": START[0] + cue(0, 3) + 0.15, "sound": "pop", "gain_db": -7},
         {"t": G(1, 0, 0.2) / FPS, "sound": "swoosh_up", "gain_db": -8},
         {"t": START[2] + cue(2, 1) + 0.1, "sound": "pop", "gain_db": -8}, {"t": START[2] + cue(2, 3), "sound": "chime", "gain_db": -9},
         {"t": START[3] + cue(3, 0) + 0.2, "sound": "thump", "gain_db": -6}, {"t": START[3] + cue(3, 2) + 0.2, "sound": "stamp", "gain_db": -7},
         {"t": START[4] + cue(4, 1), "sound": "swoosh_up", "gain_db": -8},
         {"t": START[5] + cue(5, 0) + 0.3, "sound": "clink", "gain_db": -7}, {"t": START[5] + cue(5, 3), "sound": "chime", "gain_db": -9},
         {"t": B["t_door"] / FPS, "sound": "swoosh_up", "gain_db": -8}, {"t": START[6] + cue(6, 3) + 0.2, "sound": "stamp", "gain_db": -7},
         {"t": START[7] + cue(7, 2), "sound": "chime", "gain_db": -8}]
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
