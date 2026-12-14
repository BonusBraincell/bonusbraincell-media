#!/usr/bin/env python3
"""BB-20261214-039 How does a nuclear power plant make electricity? (slot A, 2026-12-14). Built on templates/studio3d (plumbing via BB-20261212-036).
Plant hero; fission close-up (NOT TO SCALE); simplified pressurized-water loop (sealed loop, steam generator, spinning turbine, generator, condenser); coal vs nuclear; 18% share bar + data center.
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
COVER_HOLD, LEAD, TAIL = 0.5, 0.15, 0.30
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
XA, XR, XC, XD = -60.0, 60.0, 120.0, 180.0      # atom, reactor loop, coal-vs-nuclear, share stages (plant at 0)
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

def spinner(loc, f0, f1, radii, dxs, color="metal", blade="white", turns=6.0, nb=10):
    """Turbine rotor along X: discs + blades parented to an empty that spins about X between f0 and f1 (and keeps spinning)."""
    par = S.empty(loc, "rotor")
    ch = [S.cyl(0.16, (max(dxs) - min(dxs)) + 1.4, (sum(dxs) / len(dxs), 0, 0), (0, math.pi / 2, 0), "metal", verts=16)]
    for r, dx in zip(radii, dxs):
        ch.append(S.cyl(r * 0.45, 0.14, (dx, 0, 0), (0, math.pi / 2, 0), color, verts=32))
        for k in range(nb):
            a = 2 * math.pi * k / nb
            ch.append(S.box((0.07, 0.26, r * 0.62), (dx, -math.sin(a) * r * 0.7, math.cos(a) * r * 0.7), blade, bevel=0.0, rot=(a, 0, 0)))
    S.parent(ch, par)
    par.rotation_euler = (0, 0, 0); par.keyframe_insert("rotation_euler", frame=0); par.keyframe_insert("rotation_euler", frame=f0)
    par.rotation_euler = (2 * math.pi * turns * 0.25, 0, 0); par.keyframe_insert("rotation_euler", frame=f0 + 30)
    par.rotation_euler = (2 * math.pi * turns * (0.25 + (f1 - f0 - 30) / 60.0), 0, 0); par.keyframe_insert("rotation_euler", frame=f1)
    for fc in fcurves_of(par):
        for kp in fc.keyframe_points:
            if kp.co[0] >= f0 + 30:
                kp.interpolation = "LINEAR"
    return par

def orb(az, el, R, c):
    return S.orbit_point(c, R, az, el)

def plant(x0, y0, s=1.0, plume_from=0, plume_to=None, seed=1):
    """Generic plant: dome + hyperboloid cooling tower + turbine hall. Returns tower-top point."""
    S.cyl(2.0 * s, 3.0 * s, (x0 - 2.6 * s, y0 + 0.4 * s, 1.5 * s), (0, 0, 0), "white", verts=64, bevel=0.03)
    S.sphere(2.0 * s, (x0 - 2.6 * s, y0 + 0.4 * s, 3.0 * s), "white", seg_=48)
    S.box((4.2 * s, 2.6 * s, 2.3 * s), (x0 + 1.2 * s, y0 - 0.6 * s, 1.15 * s), "metal", bevel=0.05)
    S.box((4.3 * s, 2.7 * s, 0.25 * s), (x0 + 1.2 * s, y0 - 0.6 * s, 2.35 * s), "navy", bevel=0.03)
    S.box((1.0 * s, 1.0 * s, 1.6 * s), (x0 - 0.6 * s, y0 - 0.2 * s, 0.8 * s), "metal", bevel=0.04)
    tx, ty, h = x0 + 4.2 * s, y0 + 4.6 * s, 7.4 * s
    prof = []
    for k in range(13):
        z = h * k / 12; zz = (z - 0.72 * h) / (0.45 * h)
        prof.append((s * 1.55 * math.sqrt(1 + zz * zz) * (1.0 if k else 1.0), z))
    lathe(prof, (tx, ty, 0), "white", segs=56, name="tower")
    S.torus(prof[-1][0], 0.07 * s, (tx, ty, h), (0, 0, 0), "metal")
    if plume_to:
        def p_plume(rng):
            a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(0, 0.9 * s)
            b = (tx + rr * math.cos(a), ty + rr * math.sin(a), h + 0.2 * s)
            return [b, (b[0] + 0.8 * s, b[1] + 0.3 * s, h + 3.0 * s), (b[0] + 2.2 * s, b[1] + 0.6 * s, h + 6.5 * s)]
        stream(p_plume, plume_from, plume_to, 3, 70, 0.75 * s, "white", seed=seed, grow_to=1.9)
    return (tx, ty, h)

def build():
    S.reset()
    B = {}
    for x in (0.0, XA, XR, XC, XD):
        S.ground(26, 0, "ground").location = (x, 0, -0.02 if x else 0)
    # ================= stage P: plant hero (scenes 0, 8)
    top = plant(0, 0, 1.0, plume_from=-24, plume_to=NF, seed=3)
    for kx in (-6.5, -5.2):            # small trees for scale feel
        S.cone(0.55, 0, 1.6, (kx, -2.6, 1.1), (0, 0, 0), "green", verts=12)
        S.cyl(0.12, 0.4, (kx, -2.6, 0.2), (0, 0, 0), "dark", verts=8)
    B.update({"dome": (-2.6, 0.4, 5.0), "tower": (top[0], top[1], top[2] * 0.55), "hall": (1.2, -1.9, 1.5)})
    # ================= stage A: fission close-up (scenes 1-2), NOT TO SCALE
    N0, N1, N2 = (XA - 1.0, 0, 3.4), (XA + 3.4, 0, 6.0), (XA + 3.4, 0, 0.9)
    fs = G(1, 1, 0.1)                      # split 1 on "split apart"
    f2 = G(2, 1, 0.1)                      # splits 2+3 on "that split more atoms"
    nucs = []
    for c in (N0, N1, N2):
        o = S.sphere(1.05, (0, 0, 0), "green", seg_=32); o.location = c; nucs.append(o)
    def split(o, c, f, axis=(0, 0.0, 1.0), seed=0):
        o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=f - 2)
        o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f)
        for sgn in (1, -1):
            h_ = S.sphere(0.78, (0, 0, 0), "green", seg_=28)
            show(h_, f - 1, d=3)
            d = (axis[0] * sgn, axis[1] * sgn, axis[2] * sgn)
            move(h_, [(f - 1, c), (f + 40, (c[0] + 1.9 * d[0], c[1] + 1.9 * d[1], c[2] + 1.9 * d[2]))])
        flash = S.sphere(1.1, (0, 0, 0), "yellow", seg_=24); flash.location = c
        flash.scale = (0.0001,) * 3; flash.keyframe_insert("scale", frame=0); flash.keyframe_insert("scale", frame=f - 1)
        flash.scale = (1.7,) * 3; flash.keyframe_insert("scale", frame=f + 5)
        flash.scale = (0.0001,) * 3; flash.keyframe_insert("scale", frame=f + 16)
        rng = random.Random(seed)
        for j in range(10):                 # heat specks radiate out
            a = 2 * math.pi * j / 10 + rng.uniform(-0.2, 0.2)
            puff([c, (c[0] + 3.0 * math.cos(a), c[1] - 0.6, c[2] + 3.0 * math.sin(a))], f + 2, 26, 0.2, "yellow")
    split(nucs[0], N0, fs, (0.6, 0, 0.8), seed=1)
    split(nucs[1], N1, f2, (0.9, 0, 0.45), seed=2)
    split(nucs[2], N2, f2 + 4, (0.9, 0, -0.45), seed=3)
    def neutron(path, f0, f1, hide_at=None):
        o = S.sphere(0.26, (0, 0, 0), "sky", seg_=16)
        show(o, f0, hide_at, d=3)
        cum = plen(path)
        o.location = path[0]; o.keyframe_insert("location", frame=0)
        for p, c in zip(path, cum):
            o.location = p; o.keyframe_insert("location", frame=f0 + (f1 - f0) * c / cum[-1])
        linear(o); return o
    neutron([(XA - 7.5, 0, 3.0), (N0[0] - 1.0, 0, N0[2] - 0.15)], G(1, 0, 0.1), fs - 1, hide_at=fs)
    neutron([N0, N1], fs + 4, f2 - 1, hide_at=f2)
    neutron([N0, N2], fs + 6, f2 + 3, hide_at=f2 + 4)
    neutron([N1, (XA + 8.5, 0, 8.6)], f2 + 3, f2 + 40, hide_at=f2 + 40)
    neutron([N1, (XA + 8.5, 0, 5.2)], f2 + 5, f2 + 42, hide_at=f2 + 42)
    fr = G(2, 3, 0.0)                        # control rod on "Control rods soak up neutrons"
    rod = S.box((0.7, 0.7, 7.0), (0, 0, 0), "dark", bevel=0.05, name="crod")
    move(rod, [(fr - 2, (XA + 6.4, 0, 11.5)), (fr + 16, (XA + 6.4, 0, 3.0))]); show(rod, fr - 2, d=4)
    neutron([N2, (XA + 6.2, 0, 1.6)], fr + 10, fr + 26, hide_at=fr + 27)
    puff([(XA + 6.0, -0.4, 1.6), (XA + 6.0, -0.45, 1.65)], fr + 26, 14, 0.45, "sky")   # absorbed blip
    B.update({"u0": N0, "n0": (XA - 5.0, 0, 3.0), "heat0": (N0[0] + 2.0, -0.6, N0[2] + 2.0), "rod": (XA + 6.4, 0, 5.5),
              "u1": N1, "u2": N2})
    # ================= stage R: simplified pressurized-water loop (scenes 3-5)
    VX, SX = XR - 6.0, XR - 1.5
    lathe([(1.45, 0.3), (1.45, 4.6)], (VX, 0, 0), "metal", segs=40, a0=0.0, a1=math.pi, name="vessel")   # back half: cutaway
    S.cyl(1.45, 0.3, (VX, 0, 0.3), (0, 0, 0), "metal", verts=40)
    for i, dx in enumerate((-0.9, -0.45, 0.0, 0.45, 0.9)):
        for dy in (-0.35, 0.35):
            S.cyl(0.13, 2.4, (VX + dx, dy, 1.75), (0, 0, 0), "yellow", verts=12, bevel=0.0)
    for dx in (-0.675, 0.225):
        S.box((0.18, 0.18, 2.6), (VX + dx, 0, 3.6), "dark", bevel=0.0)
    S.cyl(0.95, 4.8, (SX, 0, 2.6), (0, 0, 0), "metal", verts=40, bevel=0.03)
    S.sphere(0.95, (SX, 0, 5.0), "metal", seg_=32)
    PRI = [(VX, 0, 3.4), (VX + 2.3, 0, 3.4), (SX - 0.5, 0, 3.4), (SX - 0.5, 0, 1.2), (VX + 2.3, 0, 1.2), (VX, 0, 1.2), (VX, 0, 3.4)]
    S.tube([(VX + 1.4, 0, 3.4), (SX - 0.9, 0, 3.4)], 0.2, "orange", "hotleg")
    S.tube([(SX - 0.9, 0, 1.2), (VX + 1.4, 0, 1.2)], 0.2, "orange", "coldleg")
    beads(PRI, G(3, 0, 0.2), G(6) + 2, 14, 3.2, r=0.17, color="orange")
    TX, GX = XR + 4.2, XR + 8.6                  # turbine rotor centre, generator
    STEAM = [(SX, 0, 5.8), (SX, 0, 6.6), (TX - 2.4, 0, 6.6), (TX - 2.4, 0, 3.0)]
    S.tube(STEAM, 0.2, "white", "steampipe")
    S.box((5.0, 0.12, 0.6), (TX, 1.6, 1.9), "navy", bevel=0.0)           # turbine stand
    rot = spinner((TX, 0, 3.0), G(4, 0, 0.1), G(6) + 2, (1.2, 1.5, 1.8), (-1.3, 0.0, 1.3), color="metal", blade="white", turns=7.0)
    S.box((0.3, 2.4, 2.6), (TX + 2.25, 0.9, 3.0), "navy", bevel=0.03)   # bearing wall behind rotor end
    S.cyl(0.16, 2.2, (TX + 3.2, 0, 3.0), (0, math.pi / 2, 0), "metal", verts=16)
    gen = S.cyl(1.25, 2.4, (GX, 0, 3.0), (0, math.pi / 2, 0), "blue", verts=40, bevel=0.04)
    S.box((2.6, 2.2, 1.7), (GX, 0, 0.85), "navy", bevel=0.04)
    pyl = XR + 11.6
    for dy in (-0.6, 0.6):
        S.box((0.18, 0.18, 7.5), (pyl, dy, 3.75), "metal", bevel=0.0)
    S.box((0.22, 3.0, 0.2), (pyl, 0, 6.8), "metal", bevel=0.0)
    S.box((0.22, 2.2, 0.2), (pyl, 0, 5.8), "metal", bevel=0.0)
    pw = S.tube([(GX, 0, 4.3), (GX, 0, 6.8), (pyl, 0, 6.8)], 0.14, "yellow", "power")
    fp = G(4, 3, -0.1); S.grow(pw, fp, fp + 18)
    COND = (TX + 0.0, 0, 0.75)
    S.box((3.6, 2.0, 1.3), COND, "sky", bevel=0.05)
    S.tube([(TX + 1.2, 0, 1.8), (TX + 1.2, 0, 1.3)], 0.22, "white", "exhaust")
    RET = [(TX - 1.8, 0, 0.5), (SX + 1.6, 0, 0.5), (SX + 1.6, 0, 2.2), (SX + 0.9, 0, 2.2)]
    S.tube(RET, 0.13, "white", "feed")
    SEC = [(SX, 0, 2.2)] + [(SX, 0, 5.0)] + STEAM + [(TX - 1.5, 0, 3.0), (TX + 1.2, 0, 3.0), (TX + 1.2, 0, 1.2), (TX - 1.8, 0, 0.6)] + RET[1:] + [(SX, 0, 2.2)]
    beads(SEC, G(3, 2, 0.0), G(6) + 2, 22, 5.5, r=0.15, color="white")
    RIV = (TX, 4.2, 0.08)
    S.box((9.0, 3.0, 0.14), RIV, "blue", bevel=0.0)
    CW = [(TX - 1.0, 3.2, 0.25), (TX - 1.0, 0.9, 0.8), (TX + 1.0, 0.9, 0.8), (TX + 1.0, 3.2, 0.25)]
    S.tube(CW[:2], 0.14, "blue", "cw_in"); S.tube(CW[2:], 0.14, "blue", "cw_out")
    beads(CW, G(5, 0), G(6) + 2, 8, 2.2, r=0.14, color="sky")
    def p_core(rng):
        x = VX + rng.uniform(-0.9, 0.9)
        return [(x, rng.uniform(-0.4, 0.4), rng.uniform(1.0, 2.6)), (VX + rng.uniform(-0.4, 0.4), 0.0, 3.4), (VX + 1.6, 0, 3.4)]
    stream(p_core, G(3, 0) - 20, G(4, 0), 5, 30, 0.16, seed=11)
    B.update({"core": (VX, -0.4, 2.4), "loop": (VX + 2.6, 0, 3.4), "sg": (SX, 0, 5.4), "steam": (TX - 2.4, 0, 5.6),
              "turb": (TX - 0.5, -1.2, 4.4), "gen": (GX, -1.0, 3.8), "elec": (pyl, 0, 7.0), "cond": (TX - 1.0, -1.0, 0.9),
              "cw": (TX + 3.0, 3.6, 0.2)})
    # ================= stage C: same steam, different fire (scene 6)
    L0, R0 = XC - 3.8, XC + 3.8
    for x in (L0, R0):
        S.cyl(1.0, 2.6, (x, 0, 3.0), (0, 0, 0), "metal", verts=40, bevel=0.03)
        S.sphere(1.0, (x, 0, 4.3), "metal", seg_=32)
        S.tube([(x, 0, 5.2), (x, 0, 6.2), (x + 1.6, 0, 6.2), (x + 1.6, 0, 5.4)], 0.16, "white", "cpipe")
        spinner((x + 2.4, 0, 4.4), G(6, 0, 0.2), G(7) + 2, (0.9, 1.1), (-0.3, 0.3), color="metal", blade="white", turns=6.0, nb=8)
        beads([(x, 0, 4.6), (x, 0, 6.2), (x + 1.6, 0, 6.2), (x + 1.6, 0, 5.0)], G(6, 0), G(7) + 2, 5, 1.2, r=0.14, color="white")
    S.box((2.4, 2.2, 1.5), (L0, 0, 0.9), "dark", bevel=0.04)
    S.cyl(0.38, 6.5, (L0 - 1.9, 1.4, 3.25), (0, 0, 0), "dark", verts=24)
    for i, dx in enumerate((-0.6, 0.0, 0.6)):
        fl = S.cone(0.32, 0.0, 0.9, (0, 0, 0), (0, 0, 0), "orange", verts=12)
        fl.location = (L0 + dx, -1.15, 1.0)
        for f in range(0, NF + 1, 5):
            sc = 1.0 + 0.25 * math.sin(f * 0.9 + i * 2.1)
            fl.scale = (1, 1, sc); fl.keyframe_insert("scale", frame=f)
    def p_smoke(rng):
        b = (L0 - 1.9 + rng.uniform(-0.2, 0.2), 1.4, 6.6)
        return [b, (b[0] - 0.6, b[1] + 0.2, 8.6), (b[0] - 1.6, b[1] + 0.5, 11.0)]
    stream(p_smoke, G(6) - 60, G(7) + 2, 4, 50, 0.45, "metal", seed=21, grow_to=1.8)
    S.box((2.4, 2.2, 1.5), (R0, 0, 0.9), "white", bevel=0.04)
    for dx in (-0.7, -0.35, 0.0, 0.35, 0.7):
        S.cyl(0.12, 1.0, (R0 + dx, -1.12, 0.95), (0, 0, 0), "yellow", verts=10, bevel=0.0)
    def p_heat(rng, x=R0):
        return [(x + rng.uniform(-0.8, 0.8), -0.5, 1.7), (x + rng.uniform(-0.4, 0.4), -0.2, 2.6)]
    stream(p_heat, G(6) - 10, G(7) + 2, 6, 24, 0.16, seed=22)
    stream(lambda rng: p_heat(rng, L0), G(6) - 10, G(7) + 2, 6, 24, 0.16, seed=23)
    B.update({"coal": (L0, -1.2, 1.4), "nuc": (R0, -1.2, 1.4), "smoke": (L0 - 1.9, 1.4, 7.5)})
    # ================= stage D: share bar + data center (scene 7)
    bx, bz = XD - 3.0, 6.2
    S.box((6.0, 0.9, 0.9), (XD, 0, bz), "navy", bevel=0.04)
    seg_ = S.box((1.08, 1.0, 1.0), (0.54, 0, 0), "yellow", bevel=0.03)          # mesh spans x 0..1.8 -> grows from the left
    seg_.location = (bx, -0.02, bz)
    fb = G(7, 0, 0.2)
    seg_.scale = (0.0001, 1, 1); seg_.keyframe_insert("scale", frame=0); seg_.keyframe_insert("scale", frame=fb)
    seg_.scale = (1, 1, 1); seg_.keyframe_insert("scale", frame=fb + 20)
    for k in range(1, 10):
        S.box((0.04, 0.95, 0.95), (bx + 0.6 * k, -0.01, bz), "dark", bevel=0.0)
    plant(XD - 4.2, 2.5, 0.55, seed=31)
    DC = (XD + 3.6, 0.4, 1.3)
    S.box((4.6, 2.6, 2.6), DC, "dark", bevel=0.05)
    for r_ in range(3):
        for c_ in range(6):
            S.box((0.42, 0.06, 0.18), (DC[0] - 1.8 + c_ * 0.72, DC[1] - 1.32, 0.6 + r_ * 0.6), "sky", bevel=0.0)
    cab = S.tube([(XD - 2.8, -0.4, 0.3), (XD + 0.9, -0.4, 0.3), (XD + 1.3, -0.4, 1.0)], 0.12, "yellow", "cable")
    fc_ = G(7, 2, 0.0); S.grow(cab, fc_, fc_ + 20)
    B.update({"bar": (bx + 0.54, -0.5, bz - 0.45), "dc": (DC[0], DC[1] - 1.3, 2.6), "mini": (XD - 5.6, 2.7, 3.0)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 52
    cP = (0.6, 1.6, 3.6)
    S.cam_key(cam, tgt, 0, orb(-24, 8, 19.0, cP), (0.8, 1.6, 4.3), lens=35)
    S.cam_key(cam, tgt, G(1) - 1, orb(-16, 8, 16.5, cP), (0.6, 1.6, 4.0), lens=35)
    cA = (XA, 0, 3.2)
    S.cam_key(cam, tgt, G(1), orb(-10, 6, 12.0, cA), (XA - 0.8, 0, 3.4), lens=35)
    S.cam_key(cam, tgt, G(2) - 1, orb(-2, 8, 11.5, cA), (XA - 0.2, 0, 3.6), lens=35)
    cA2 = (XA + 2.6, 0, 3.6)
    S.cam_key(cam, tgt, G(2), orb(-8, 6, 15.5, cA2), (XA + 2.8, 0, 3.6), lens=35)
    S.cam_key(cam, tgt, G(3) - 1, orb(2, 8, 15.0, cA2), (XA + 3.0, 0, 3.6), lens=35)
    cR1 = (VX + 2.2, 0, 2.8)
    S.cam_key(cam, tgt, G(3), orb(-14, 10, 13.5, cR1), (VX + 2.2, 0, 3.0), lens=33)
    S.cam_key(cam, tgt, G(4) - 1, orb(-6, 12, 13.0, cR1), (VX + 2.4, 0, 3.1), lens=33)
    cR2 = (TX + 2.6, 0, 3.6)
    S.cam_key(cam, tgt, G(4), orb(12, 8, 15.0, cR2), (TX + 2.6, 0, 3.8), lens=33)
    S.cam_key(cam, tgt, G(5) - 1, orb(4, 10, 15.5, cR2), (TX + 2.8, 0, 3.9), lens=33)
    cR3 = (XR + 3.0, 1.0, 3.0)
    S.cam_key(cam, tgt, G(5), orb(-8, 26, 21.0, cR3), (XR + 3.0, 1.0, 4.2), lens=33)
    S.cam_key(cam, tgt, G(6) - 1, orb(2, 30, 22.0, cR3), (XR + 3.0, 1.0, 4.4), lens=33)
    cC = (XC, 0, 4.0)
    S.cam_key(cam, tgt, G(6), orb(-4, 8, 21.0, cC), (XC, 0, 2.6), lens=35)
    S.cam_key(cam, tgt, G(7) - 1, orb(4, 10, 20.0, cC), (XC, 0, 2.6), lens=35)
    cD = (XD, 0.5, 4.0)
    S.cam_key(cam, tgt, G(7), orb(-6, 8, 21.0, cD), (XD, 0.5, 3.6), lens=35)
    S.cam_key(cam, tgt, G(8) - 1, orb(4, 10, 20.0, cD), (XD, 0.5, 3.6), lens=35)
    S.cam_key(cam, tgt, G(8), orb(-14, 10, 20.0, cP), (0.6, 1.6, 4.4), lens=35)
    S.cam_key(cam, tgt, NF, orb(-32, 14, 26.0, cP), (0.6, 1.6, 4.4), lens=35)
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
ANK = ("dome", "tower", "hall", "u0", "n0", "heat0", "rod", "u1", "u2", "core", "loop", "sg", "steam", "turb", "gen", "elec",
       "cond", "cw", "coal", "nuc", "smoke", "bar", "dc", "mini")
anchors = {k_: B[k_] for k_ in ANK}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does a nuclear plant *make electricity?*")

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
        S.title(img, "A giant *kettle*", t, 0.25, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "tower", "COOLING TOWER", t, cue(0, 1) + 0.1, dx=-60, dy=-260)
        L(img, a, "dome", "REACTOR", t, cue(0, 1) + 0.5, dx=-60, dy=-200, hi=True)
    elif k == 1:
        S.title(img, "Step 1 · *Split atoms*", t, 0)
        S.tag(img, 60, 470, "NOT TO SCALE")
        L(img, a, "u0", "URANIUM ATOM", t, cue(1, 0) + 0.2, dx=-40, dy=-260)
        if t < cue(1, 1) + 0.1: L(img, a, "n0", "NEUTRON", t, cue(1, 0) + 0.5, dx=160, dy=200)
        if t >= cue(1, 2): S.big_number(img, "FISSION", W / 2, 1180, t, cue(1, 2), size=120)
        L(img, a, "heat0", "HEAT", t, cue(1, 3) + 0.1, dx=150, dy=-150, hi=True)
    elif k == 2:
        S.title(img, "*Chain* reaction", t, 0)
        S.tag(img, 60, 470, "NOT TO SCALE")
        if t < cue(2, 3):
            L(img, a, "u1", "MORE SPLITS", t, cue(2, 1) + 0.3, dx=200, dy=-60, hi=True)
        L(img, a, "rod", "CONTROL ROD", t, cue(2, 3) + 0.5, dx=-260, dy=-60)
        if t >= cue(2, 4): note(img, "absorbs neutrons → steady heat", y=1250, t=t, t_in=cue(2, 4), size=40)
    elif k == 3:
        S.title(img, "Step 2 · *Boil water*", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED · ONE REACTOR TYPE")
        L(img, a, "core", "REACTOR CORE", t, 0.4, dx=-60, dy=-330, hi=True)
        L(img, a, "loop", "SEALED LOOP", t, cue(3, 1), dx=60, dy=-230)
        L(img, a, "sg", "STEAM", t, cue(3, 3) + 0.1, dx=150, dy=-170)
    elif k == 4:
        S.title(img, "Step 3 · *Spin*", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED")
        L(img, a, "turb", "TURBINE", t, cue(4, 0) + 0.2, dx=-80, dy=-250)
        L(img, a, "gen", "GENERATOR", t, cue(4, 2), dx=60, dy=260)
        L(img, a, "elec", "ELECTRICITY", t, cue(4, 3) + 0.2, dx=-120, dy=-150, hi=True)
    elif k == 5:
        S.title(img, "Step 4 · *Cool & repeat*", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED")
        L(img, a, "cond", "CONDENSER", t, cue(5, 0) + 0.2, dx=-260, dy=-170)
        L(img, a, "cw", "COOLING WATER", t, cue(5, 1), dx=60, dy=-260)
        L(img, a, "sg", "BACK TO BOILER", t, cue(5, 2), dx=-80, dy=-230, hi=True)
    elif k == 6:
        S.title(img, "Same steam, *different fire*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "coal", "COAL: BURNS FUEL", t, cue(6, 0) + 0.2, dx=60, dy=130)
        L(img, a, "nuc", "NUCLEAR: SPLITS ATOMS", t, cue(6, 2), dx=-60, dy=110, hi=True)
    elif k == 7:
        S.title(img, "*18%* of U.S. power", t, 0)
        S.tag(img, 60, 470, "BAR TO SCALE · ART ILLUSTRATIVE")
        note(img, "Nuclear share of U.S. utility-scale electricity, 2025 · EIA", y=575, t=t, t_in=0.4)
        L(img, a, "bar", "18%", t, cue(7, 0) + 0.3, dx=60, dy=150, hi=True, size=44)
        L(img, a, "dc", "AI DATA CENTER", t, cue(7, 2), dx=-60, dy=-230)
        if t >= cue(7, 2): note(img, "Meta deals: Constellation (2025) · Oklo, Vistra, TerraPower (2026)", y=625, t=t, t_in=cue(7, 2) + 0.2)
    elif k == 8:
        S.title(img, "Atoms → *steam* → spin", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "dome", "SPLIT ATOMS", t, cue(8, 0) + 0.0, dx=-80, dy=-220, hi=True)
        L(img, a, "dome", "BOILING WATER", t, cue(8, 0) + 0.6, dx=330, dy=-90)
        L(img, a, "hall", "SPINNING TURBINE", t, cue(8, 1) + 0.0, dx=160, dy=-150)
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
cues += [{"t": START[0] + cue(0, 1) + 0.1, "sound": "pop", "gain_db": -8},
         {"t": G(1, 1, 0.1) / FPS, "sound": "crack", "gain_db": -6}, {"t": START[1] + cue(1, 2), "sound": "stamp", "gain_db": -8},
         {"t": START[1] + cue(1, 3) + 0.1, "sound": "chime", "gain_db": -10},
         {"t": G(2, 1, 0.1) / FPS, "sound": "crack", "gain_db": -7}, {"t": G(2, 3, 0.5) / FPS, "sound": "thump", "gain_db": -6},
         {"t": START[3] + cue(3, 1), "sound": "pop", "gain_db": -9}, {"t": START[3] + cue(3, 3), "sound": "swoosh_up", "gain_db": -8},
         {"t": G(4, 0, 0.1) / FPS, "sound": "riser", "gain_db": -9}, {"t": START[4] + cue(4, 3) + 0.2, "sound": "chime", "gain_db": -8},
         {"t": START[5] + cue(5, 0) + 0.2, "sound": "clink", "gain_db": -8},
         {"t": START[6] + cue(6, 2), "sound": "pop", "gain_db": -8},
         {"t": G(7, 0, 0.2) / FPS, "sound": "register", "gain_db": -8}, {"t": START[7] + cue(7, 2), "sound": "pop", "gain_db": -8},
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

