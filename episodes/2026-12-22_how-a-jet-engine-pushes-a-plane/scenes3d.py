#!/usr/bin/env python3
"""BB-20261222-054 How does a jet engine push a plane? (slot A, 2026-12-22). Built on templates/studio3d (plumbing via BB-20261221-053).
Turbofan under a wing; cutaway opens; core stream squeezed/burned/turbine; shaft to fan; bypass stream (80-90%); thrust arrows; six-bill fuel share (BTS 16.8%).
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


# ================================================================ jet engine model
XM = 40.0                                # money stage (bills); engine at x=0
ZE = 2.2                                 # engine axis height
Y_, W_ = "yellow", "white"
RY = (0, math.pi / 2, 0)                 # lathe axis (local Z) -> world +X

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

def keys(o, ks, scale=False):
    f0, v0 = ks[0]
    if f0 > 0:
        ks = [(0, v0)] + ks
    for f, v in ks:
        if scale: S.key(o, f, scale=v)
        else: S.key(o, f, loc=v)

def shell(prof, color, half, name):
    """Half (0 = back, a 0..pi; 1 = front, a pi..2pi) of a surface of revolution around the engine axis."""
    a0, a1 = (0.0, math.pi) if half == 0 else (math.pi, 2 * math.pi)
    o = lathe(prof, (0, 0, ZE), color, segs=32, a0=a0, a1=a1, name=name)
    o.rotation_euler = RY
    return o

def spinner(name, x, n, r0, r1, chord, color, twist=0.5, thick=0.05):
    """Ring of n radial blades around the X axis, parent empty at (x, 0, ZE)."""
    par = S.empty((x, 0, ZE), name)
    rm, L = (r0 + r1) / 2, r1 - r0
    for j in range(n):
        ph = 2 * math.pi * j / n
        b = S.box((chord, thick, L), (0, -rm * math.sin(ph), rm * math.cos(ph)), color, bevel=0.01)
        b.rotation_mode = "ZXY"; b.rotation_euler = (ph, 0, twist)
        b.parent = par
    return par

def spin(o, rev_s, f0=0, f1=None):
    f1 = NF if f1 is None else f1
    S.key(o, f0, rot=(0, 0, 0)); S.key(o, f1, rot=(2 * math.pi * rev_s * (f1 - f0) / FPS, 0, 0))
    linear(o)

def build():
    S.reset()
    B = {}
    for x in (0.0, XM):
        S.ground(26, 0, "ground").location = (x, 0, 0)
    # ---- wing + pylon (recognition: engine under a wing)
    S.box((4.6, 10.0, 0.26), (0.9, 4.6, 4.55), W_, bevel=0.06)
    S.box((3.4, 0.34, 1.05), (0.9, 0.0, 4.0), "metal", bevel=0.05)
    # ---- nacelle: back half fixed, front half slides away in scene 2 and returns in scene 9
    outer = [(1.50, -3.05), (1.64, -2.8), (1.70, -2.2), (1.68, -0.2), (1.56, 0.9), (1.40, 1.55)]
    inner = [(1.44, -3.05), (1.47, -2.6), (1.47, 0.9), (1.36, 1.55)]
    core = [(0.70, -2.05), (0.80, -1.3), (0.80, 1.2), (0.66, 2.35)]
    backs = [shell(outer, W_, 0, "nac_o0"), shell(inner, "metal", 0, "nac_i0"), shell(core, "metal", 0, "core0")]
    fr = S.empty((0, 0, 0), "front")
    for o in (shell(outer, W_, 1, "nac_o1"), shell(inner, "metal", 1, "nac_i1"), shell(core, "metal", 1, "core1")):
        o.parent = fr
    lip = S.torus(1.47, 0.07, (-3.05, 0, ZE), RY, "metal")
    f_open, f_close = G(2, 0, 0.2), G(9, 0, 0.0)
    keys(fr, [(0, (0, 0, 0)), (f_open, (0, 0, 0)), (f_open + 14, (0, -7.0, -1.5))])
    S.key(fr, 0, scale=1.0); S.key(fr, f_open, scale=1.0); S.key(fr, f_open + 14, scale=0.0001)
    S.key(fr, f_close - 1, scale=0.0001); S.key(fr, f_close - 1, loc=(0, -7.0, -1.5))
    S.key(fr, f_close + 14, scale=1.0); S.key(fr, f_close + 14, loc=(0, 0, 0))
    # ---- fan (the thing to track), spinner cone, shaft, core parts
    fan = spinner("fan", -2.55, 20, 0.40, 1.42, 0.30, Y_, twist=0.35)
    S.cyl(0.42, 0.25, (-2.55, 0, ZE), RY, "metal")
    S.cone(0.44, 0.0, 0.85, (-3.0, 0, ZE), (0, -math.pi / 2, 0), "white")
    spin(fan, 0.55)
    S.cyl(0.08, 4.4, (-0.4, 0, ZE), RY, "dark")
    shaft_y = S.cyl(0.13, 4.25, (-0.45, 0, ZE), RY, Y_)
    vis(shaft_y, G(4, 0, 0.3), G(5) - 6, d=5)
    comp = S.empty((0, 0, 0), "comp")
    for j in range(6):
        x = -1.75 + 0.27 * j; r = 0.60 - 0.035 * j
        d_ = S.cyl(r * 0.55, 0.08, (x, 0, ZE), RY, "navy"); d_.parent = comp
        sp = spinner(f"cs{j}", x, 14, r * 0.5, r, 0.16, "blue", twist=0.5, thick=0.04)
        spin(sp, 0.8 if j % 2 == 0 else 0.6)
    burner = S.torus(0.46, 0.14, (0.25, 0, ZE), RY, "orange")
    glow = S.sphere(0.36, (0.4, 0, ZE), "orange", scale=(1.6, 1, 1))
    S.key(glow, 0, scale=0.0001); S.key(glow, G(3, 1, -0.2), scale=0.0001); S.key(glow, G(3, 1, 0.3), scale=1.0)
    turbs = []
    for j in range(3):
        x = 1.0 + 0.28 * j; r = 0.50 + 0.04 * j
        S.cyl(r * 0.5, 0.08, (x, 0, ZE), RY, "dark")
        sp = spinner(f"ts{j}", x, 16, r * 0.45, r, 0.16, "red", twist=-0.5, thick=0.04)
        spin(sp, 0.55); turbs.append(sp)
    S.cone(0.42, 0.06, 1.1, (2.75, 0, ZE), RY, "metal")
    # ---- air dots in a side section (y slightly in front of the axis, visible once the cutaway opens)
    YB, YC = -0.62, -0.70
    def bypass(s):
        return [(-6.5, YB, ZE + s * 1.12), (-3.1, YB, ZE + s * 1.12), (-2.55, YB, ZE + s * 1.12), (0.9, YB, ZE + s * 1.12),
                (1.6, YB, ZE + s * 1.05), (6.5, YB, ZE + s * 0.95)]
    def core_in(s):
        return [(-6.5, YC, ZE + s * 0.30), (-2.8, YC, ZE + s * 0.32), (-1.8, YC, ZE + s * 0.30), (0.15, YC, ZE + s * 0.22)]
    def core_out(s):
        return [(0.15, YC, ZE + s * 0.22), (1.0, YC, ZE + s * 0.26), (2.2, YC, ZE + s * 0.30), (6.5, YC, ZE + s * 0.22)]
    end = G(8) + 6                                       # money stage starts at scene 8 (engine hidden by clip_end)
    rng = random.Random(3)
    f = G(3, 0, -0.6); k = 0
    while f < end:                                       # core stream from scene 3: blue in, orange out
        s = 1 if k % 2 == 0 else -1
        ti, to = 26, 22
        puff(core_in(s), int(f), ti, r=0.11, color="sky")
        if f >= G(3, 1, -0.4) - ti:
            puff(core_out(s), int(f) + ti, to, r=0.12, color="orange")
        else:
            puff(core_out(s), int(f) + ti, to, r=0.11, color="sky")
        f += 9; k += 1
    f = G(5, 0, 0.1); k = 0
    while f < end:                                       # bypass stream from scene 5: many dots, outside the core
        s = 1 if k % 2 == 0 else -1
        puff(bypass(s), int(f), 34, r=0.13, color=W_)
        f += 2.2; k += 1
    # ---- thrust (scenes 6-7): exhaust arrows back, yellow thrust arrow forward
    exh = []
    for j, z in enumerate((ZE + 1.0, ZE - 1.0, ZE + 0.25)):
        a_ = S.arrow(1.5 if j < 2 else 1.1, 0.11, W_, (2.9, -0.6, z), (0, math.pi / 2, 0), name=f"ex{j}")
        vis(a_, G(6, 0, 0.1) + 3 * j, G(8) - 2, d=6); exh.append(a_)
    th = S.arrow(3.0, 0.2, Y_, (1.4, -0.6, ZE - 1.85), (0, -math.pi / 2, 0), name="thrust")
    S.key(th, 0, scale=0.0001); S.key(th, G(6, 1, -0.2), scale=0.0001); S.key(th, G(6, 1, 0.3), scale=1.0)
    S.key(th, G(7, 2, -0.2), scale=1.0); S.key(th, G(7, 2, 0.6), scale=(1.0, 1.0, 1.45))
    S.key(th, G(8) - 2, scale=(1.0, 1.0, 1.45)); S.key(th, G(8), scale=0.0001)
    drop = S.sphere(0.2, (0.25, -0.75, ZE + 0.75), "orange", scale=(1, 1, 1.35))
    vis(drop, G(7, 1, 0.0), G(8) - 3, d=5)
    B.update({"fan": (-2.55, -0.3, ZE + 1.0), "fan_c": (-2.6, -0.5, ZE - 0.9), "exhaust": (2.9, -0.4, ZE + 0.3),
              "core": (-0.2, -0.8, ZE + 0.75), "comp": (-1.2, -0.75, ZE + 0.45), "burn": (0.3, -0.75, ZE - 0.5),
              "turb": (1.3, -0.75, ZE + 0.5), "shaft": (-1.0, -0.2, ZE), "bypass": (-0.6, YB, ZE + 1.12),
              "thrust": (-0.4, -0.6, ZE - 1.85), "exh": (3.8, -0.6, ZE + 1.0), "drop": (0.25, -0.75, ZE + 1.0)})
    # ================= money stage (scene 8): six $ bills, one yellow (fuel, 16.8% ~ 1 in 6)
    for j in range(6):
        x = XM - 2.5 + 1.0 * j
        bill = S.empty((x, 0, 0.1), f"bill{j}")
        for o in (S.box((0.92, 0.12, 2.0), (0, 0, 1.1), "green", bevel=0.03),
                  S.cyl(0.24, 0.05, (0, -0.07, 1.25), (math.pi / 2, 0, 0), W_, bevel=0.01),
                  S.box((0.6, 0.05, 0.08), (0, -0.07, 0.55), W_, bevel=0.005)):
            o.parent = bill
        vis(bill, G(8, 0, -0.2) + 3 * j, None, d=5)
    yb = S.box((1.0, 0.16, 2.08), (XM - 2.5 + 1.0 * 5, -0.04, 1.2), Y_, bevel=0.03)
    vis(yb, G(8, 1, 0.1), None, d=6)
    B.update({"fuelbill": (XM - 2.5 + 5.0, -0.15, 2.3), "bills": (XM, -0.1, 2.3)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 30
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, ZE), c1=None, lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            cc = c if c1 is None else tuple(lerp(a, b, u) for a, b in zip(c, c1))
            S.cam_key(cam, tgt, f, S.orbit_point(cc, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), cc, lens=lens)
    C0 = (-1.0, 0, ZE + 0.35)
    orbit(0, G(1) - 1, -32, -27, 10.8, 10.4, 8, 11, c=C0)                       # cover / hook: 3/4 front
    orbit(G(1), G(2) - 1, -72, -80, 9.0, 8.4, 4, 6, c=(-2.4, 0, ZE + 0.7))     # into the intake
    orbit(G(2), G(3) - 1, -20, -5, 12.0, 11.5, 6, 8, c=(0.0, 0, ZE + 0.5))      # cutaway opens
    orbit(G(3), G(4) - 1, -4, 4, 9.5, 9.0, 4, 5, c=(0.0, 0, ZE + 0.6))          # core close-up
    orbit(G(4), G(5) - 1, -10, -16, 11.5, 11.0, 6, 8, c=(-0.9, 0, ZE + 0.6))    # shaft
    orbit(G(5), G(6) - 1, 6, -2, 12.5, 12.0, 4, 6, c=(0.0, 0, ZE + 0.4))        # bypass stream
    orbit(G(6), G(7) - 1, -6, -12, 13.5, 13.0, 6, 7, c=(0.2, 0, ZE - 0.7))     # thrust arrows
    orbit(G(7), G(8) - 1, 10, 4, 13.5, 13.0, 7, 9, c=(0.2, 0, ZE - 0.7))       # more thrust, same fuel
    orbit(G(8), G(9) - 1, -6, 4, 12.5, 12.0, 5, 7, c=(XM, 0, 1.3))              # bills
    orbit(G(9), NF, -24, -38, 10.5, 12.0, 7, 10, c=C0)                          # recap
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
COVER_TITLE = SPEC.get("cover_title", "Is it the *fire* that pushes a jet?")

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
        S.title(img, COVER_TITLE, 99, 0, y=300, size=96, maxw=1000, max_lines=3)
        cover_labels(img, a, t)
    elif k == 1:
        S.title(img, "The real workhorse: the *fan*", t, 0)
        L(img, a, "fan", "FAN", t, cue(1, 0) + 0.5, dx=220, dy=-260, hi=True, size=46)
    elif k == 2:
        S.title(img, "Inside: the *core*", t, 0)
        S.tag(img, 60, 470, "CUTAWAY · NOT TO SCALE", size=28)
        L(img, a, "core", "CORE", t, cue(2, 1), dx=60, dy=-300, hi=True, size=46)
    elif k == 3:
        S.title(img, "Squeeze, *burn*, spin", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED · NOT TO SCALE", size=28)
        L(img, a, "comp", "COMPRESSOR", t, cue(3, 0) + 0.2, dx=-120, dy=-250, size=36)
        L(img, a, "burn", "BURNER", t, cue(3, 1), dx=-40, dy=230, hi=True, size=40)
        L(img, a, "turb", "TURBINE", t, cue(3, 3) - 0.1, dx=140, dy=-220, size=36)
    elif k == 4:
        S.title(img, "The turbine turns the *fan*", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED", size=28)
        L(img, a, "shaft", "SHAFT", t, cue(4, 0) + 0.5, dx=40, dy=260, hi=True, size=44)
    elif k == 5:
        S.title(img, "Most air goes *around*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE", size=28)
        if t >= cue(5, 1): S.big_number(img, "80-90%", W / 2, 1090, t, cue(5, 1), size=130, sub="OF THE AIR BYPASSES THE CORE")
        note(img, "Source: National Academies of Sciences (2016)", y=1290, t=t, t_in=cue(5, 1) + 0.3, size=28)
    elif k == 6:
        if t < cue(6, 2): S.title(img, "Air back, plane *forward*", t, 0)
        else: S.title(img, "Fan air: *most of the thrust*", t, cue(6, 2))
        L(img, a, "exh", "AIR OUT", t, cue(6, 0) + 0.4, dx=-60, dy=-170, size=36)
        L(img, a, "thrust", "THRUST", t, cue(6, 1), dx=-300, dy=-110, hi=True, size=44)
        note(img, "Action and reaction (NASA) · Most thrust: National Academies", y=1290, t=t, t_in=cue(6, 0) + 0.3, size=28)
    elif k == 7:
        S.title(img, "More thrust, *nearly the same fuel*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE", size=28)
        L(img, a, "drop", "NEARLY SAME FUEL", t, cue(7, 1) + 0.1, dx=160, dy=-240, size=36)
        L(img, a, "thrust", "MORE THRUST", t, cue(7, 2), dx=-280, dy=-110, hi=True, size=44)
        note(img, "NASA: more thrust for nearly the same fuel", y=1290, t=t, t_in=cue(7, 1), size=28)
    elif k == 8:
        S.title(img, "Fuel: about *1 in 6* dollars", t, 0)
        L(img, a, "fuelbill", "FUEL", t, cue(8, 1) + 0.2, dx=-60, dy=-230, hi=True, size=46)
        if t >= cue(8, 1): S.big_number(img, "16.8%", W / 2, 1110, t, cue(8, 1), size=140, sub="OF U.S. AIRLINE OPERATING COSTS, 2025")
        note(img, "Source: Bureau of Transportation Statistics", y=1290, t=t, t_in=cue(8, 1) + 0.3, size=28)
    elif k == 9:
        S.title(img, "A giant *fan*, with a fire inside", t, 0)
        L(img, a, "fan_c", "FAN", t, 0.3, dx=-120, dy=-380, hi=True, size=44)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_labels(img, a, t):
    L(img, a, "fan_c", "FAN", t, 0, dx=-170, dy=260, hi=True, size=48)
    L(img, a, "exhaust", "FIRE INSIDE?", t, 0, dx=-60, dy=300, size=40)

def cover_from(png):
    img = S.composite(BG, png)
    S.title(img, COVER_TITLE, 99, 0, y=300, size=96, maxw=1000, max_lines=3)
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
cues += [{"t": G(2, 0, 0.3) / FPS, "sound": "swoosh_up", "gain_db": -9},
         {"t": G(3, 0, 0.2) / FPS, "sound": "tick", "gain_db": -12}, {"t": G(3, 1) / FPS, "sound": "thump", "gain_db": -8},
         {"t": G(3, 3) / FPS, "sound": "riser", "gain_db": -11},
         {"t": G(4, 0, 0.4) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(5, 1) / FPS, "sound": "riser", "gain_db": -9}, {"t": G(5, 1, 0.4) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(6, 0, 0.2) / FPS, "sound": "swoosh_up", "gain_db": -9}, {"t": G(6, 1, 0.1) / FPS, "sound": "thump", "gain_db": -7},
         {"t": G(7, 2) / FPS, "sound": "swoosh_up", "gain_db": -9},
         {"t": G(8, 0, 0.1) / FPS, "sound": "paper", "gain_db": -8}, {"t": G(8, 1, 0.2) / FPS, "sound": "register", "gain_db": -8},
         {"t": G(9, 0, 0.3) / FPS, "sound": "thump", "gain_db": -10}, {"t": G(9, 2) / FPS, "sound": "chime", "gain_db": -9}]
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


