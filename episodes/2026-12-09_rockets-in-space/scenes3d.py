#!/usr/bin/env python3
"""BB-20261209-030 How do rockets work in space? (slot B, 2026-12-09). Built on templates/studio3d (plumbing from examples/planes.py).
Engine-section cutaway (illustrative), tanks reveal, two-worlds air vs space (illustrative arrows).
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
COVER_HOLD, LEAD, TAIL = 0.6, 0.15, 0.45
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
CY = -400.0                    # engine-section stage (far from the space stage; camera clip hides the rest)
WX = 400.0                     # two-worlds stage
RNG = np.random.default_rng(42)
CUTS = []                      # frames where the camera hard-cuts (filled in build)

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

def kf(o, f, loc=None, scale=None):
    """Fast keyframe (no per-call interpolation pass)."""
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        o.keyframe_insert("scale", frame=f)

def set_interp(o, loc="LINEAR", scale="CONSTANT"):
    for fc in fcurves_of(o):
        it = loc if fc.data_path == "location" else scale if fc.data_path == "scale" else None
        if it:
            for kp in fc.keyframe_points:
                kp.interpolation = it

def rocket(name, plume=True):
    """Toy rocket, base of the body at the empty's origin, pointing +Z (NOT TO SCALE)."""
    par = S.empty((0, 0, 0), name); R = {"root": par}
    R["bell"] = S.cone(0.85, 0.45, 1.0, (0, 0, -0.5), (0, 0, 0), "metal", metallic=0.6)
    R["shell"] = S.cyl(1.0, 7.0, (0, 0, 3.5), (0, 0, 0), "white")
    R["ring"] = S.cyl(1.03, 0.35, (0, 0, 6.6), (0, 0, 0), "navy")
    R["ox"] = S.cyl(0.92, 3.3, (0, 0, 5.15), (0, 0, 0), "sky")
    R["fuel"] = S.cyl(0.92, 3.3, (0, 0, 1.75), (0, 0, 0), "blue")
    R["nose"] = S.cone(1.0, 0.0, 2.6, (0, 0, 8.3), (0, 0, 0), "white")
    fins = []
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        fins.append(S.box((1.3, 0.14, 1.8), (1.45 * math.cos(a), 1.45 * math.sin(a), 0.9), "navy", rot=(0, 0, a)))
    parts = [R["bell"], R["shell"], R["ring"], R["ox"], R["fuel"], R["nose"]] + fins
    if plume:
        R["plume"] = S.cone(0.15, 0.8, 4.6, (0, 0, -3.3), (0, 0, 0), "orange")
        R["core"] = S.cone(0.05, 0.48, 2.8, (0, 0, -2.4), (0, 0, 0), "yellow")
        parts += [R["plume"], R["core"]]
    S.parent(parts, par)
    return R

def flicker(o, f0, f1, amp=0.08):
    for f in range(f0, f1 + 1, 3):
        s = 1 + amp * float(RNG.uniform(-1, 1))
        kf(o, f, scale=(1 + amp * 0.5 * float(RNG.uniform(-1, 1)), 1, s))

def tri(v, a, b):
    """Reflect v into [a, b] (bouncing)."""
    L = b - a; m = (v - a) % (2 * L)
    return a + (m if m < L else 2 * L - m)

def build():
    S.reset()
    B = {}
    # ---------- space stage: stars + hero rocket
    for _ in range(160):
        S.sphere(float(RNG.uniform(0.08, 0.2)), (float(RNG.uniform(-45, 45)), float(RNG.uniform(45, 90)), float(RNG.uniform(-25, 75))), "white", seg_=8)
    R = rocket("hero"); B["hero"] = R
    hz = lambda f: (0.0 if f < G(1) else 5.0 if f < G(5) else 5.0 + 1.0 * seg(f, G(5), G(6)) if f < G(7) else 6.0)
    S.key(R["root"], 0, loc=(0, 0, 0)); S.key(R["root"], G(1) - 1, loc=(0, 0, 5.0))
    S.key(R["root"], G(5), loc=(0, 0, 5.0)); S.key(R["root"], G(6) - 1, loc=(0, 0, 6.0))
    S.key(R["root"], G(7), loc=(0, 0, 6.0)); S.key(R["root"], NF, loc=(0, 0, 32.0))
    flicker(R["plume"], 0, NF); flicker(R["core"], 0, NF, 0.12)
    for o in (R["plume"], R["core"]):
        set_interp(o, scale="LINEAR")
    # S5: shell + ring pop away to reveal the tanks; back before S7
    for o in (R["shell"], R["ring"]):
        S.key(o, G(5, 1) - 1, scale=1.0); S.key(o, G(5, 1) + 6, scale=(0.85, 0.85, 1.0))
        S.key(o, G(5, 1) + 7, scale=0.0001); S.key(o, G(7) - 1, scale=0.0001); S.key(o, G(7), scale=1.0)
        set_interp(o, scale="CONSTANT")
        fc = [c for c in fcurves_of(o) if c.data_path == "scale"]
        for c in fc:
            for kp in c.keyframe_points:
                if int(kp.co[0]) == G(5, 1) - 1:
                    kp.interpolation = "LINEAR"

    # ---------- engine-section stage (illustrative section of a combustion chamber + nozzle)
    CH = S.empty((0, CY, 0), "chamber"); B["chamber"] = CH
    walls = [S.box((3.45, 2.0, 0.36), (0, 0, 3.2), "white"),
             S.box((0.36, 2.0, 3.4), (-1.55, 0, 1.68), "metal"), S.box((0.36, 2.0, 3.4), (1.55, 0, 1.68), "metal"),
             S.box((3.2, 0.1, 3.1), (0, 0.95, 1.55), "dark", bevel=0)]
    conv = [(-1.375, 0.05), (-0.45, -0.7), (-0.8, -0.82), (-1.73, 0.05)]
    div = [(-0.45, -0.7), (-1.15, -2.6), (-1.5, -2.6), (-0.8, -0.82)]
    for poly in (conv, div):
        walls.append(S.extrude_profile(poly, 2.0, "metal", name="nz"))
        walls.append(S.extrude_profile([(-x, z) for x, z in poly][::-1], 2.0, "metal", name="nz"))
    S.parent(walls, CH)
    plug = S.box((1.25, 1.9, 0.3), (0, 0, -0.72), "metal"); plug.parent = CH; B["plug"] = plug
    t_open = G(2, 0, 0.55)
    S.key(plug, t_open - 1, loc=(0, 0, -0.72), scale=1.0); S.key(plug, t_open + 10, loc=(0, 0, -5.0), scale=0.0001)
    # chamber slides forward (up) in S3 (illustrative distance)
    tA, tB = G(3, 0), G(4, 0)
    def dz(f): return 2.4 * ease(seg(f, tA, tB))
    for f in list(range(G(1) - 1, G(5) + 1, 3)) + [G(5)]:
        kf(CH, f, loc=(0, CY, dz(f)))
    set_interp(CH)
    # gas particles (illustrative): bounce while sealed, then stream out of the nozzle
    N = 34; t_stream = G(2, 1); f_end = G(5) + 2; Tp = 1.15 * FPS
    parts = []
    for i in range(N):
        o = S.sphere(0.15, (0, 0, 0), "red", seg_=12); parts.append(o)
        x0, z0 = float(RNG.uniform(-1.2, 1.2)), float(RNG.uniform(0.25, 2.8))
        vx, vz = float(RNG.uniform(-2.6, 2.6)), float(RNG.uniform(-2.6, 2.6))
        yy = CY - 0.2 - 0.4 * float(RNG.uniform(0, 1))
        bounce = lambda f: (tri(x0 + vx * f / FPS, -1.2, 1.2), tri(z0 + vz * f / FPS, 0.3, 2.8))
        tr = t_stream + int(i / N * 0.8 * FPS)
        kf(o, 0, scale=0.0001); kf(o, G(1) - 1, scale=0.0001); kf(o, G(1), scale=1.0)
        sx, sz = bounce(tr); xe = float(RNG.uniform(-0.9, 0.9)); cyc0 = tr; wraps = []
        for f in range(G(1), f_end):
            if f < tr:
                x, z = bounce(f); wz = z + dz(f)
            else:
                c = int((f - cyc0) // Tp); u = ((f - cyc0) % Tp) / Tp
                if c > 0 and u * Tp < 1:
                    wraps.append(f)
                if c > 0:
                    r2 = np.random.default_rng(i * 100 + c)
                    sx, sz = float(r2.uniform(-1.1, 1.1)), float(r2.uniform(1.6, 2.8)); xe = float(r2.uniform(-0.9, 0.9))
                if u < 0.45:
                    v = (u / 0.45) ** 2
                    x, z = sx * (1 - v), sz + (-0.72 - sz) * v; wz = z + dz(f)
                else:
                    v = (u - 0.45) / 0.55
                    x, z = xe * v * 1.6, -0.72 - 8.5 * v
                    fth = cyc0 + c * Tp + 0.45 * Tp
                    wz = z + dz(fth)
            kf(o, f, loc=(x, yy, CY * 0 + wz))
        for f in wraps:
            kf(o, f - 1, scale=1.0); kf(o, f, scale=0.0001); kf(o, f + 1, scale=1.0)
        kf(o, f_end, scale=0.0001)
        set_interp(o)
    B["parts"] = parts
    # pressure arrows on every wall (orange), front-wall push (yellow), net arrow (yellow)
    press = []
    def parr(loc, rot, f_in, f_out=None, col="white", L=0.85, r=0.08):
        a = S.arrow(L, r, col, loc, rot); a.parent = CH
        S.pop(a, f_in, f_out, dur=7); return a
    f_p = G(1, 3)
    tops = [parr((x, -0.55, 2.0), (0, 0, 0), f_p + 2 * k, G(2, 3)) for k, x in enumerate((-0.8, 0.0, 0.8))]
    sides = [parr((-0.3, -0.55, z), (0, math.radians(-90), 0), f_p + 4 + 2 * k) for k, z in enumerate((0.9, 2.1))]
    sides += [parr((0.3, -0.55, z), (0, math.radians(90), 0), f_p + 5 + 2 * k) for k, z in enumerate((0.9, 2.1))]
    down = parr((0, -0.55, 0.85), (math.pi, 0, 0), f_p + 9, t_open)
    yel = [parr((x, -0.55, 1.45), (0, 0, 0), G(2, 3) + 2 * k, None, "yellow", 1.45, 0.12) for k, x in enumerate((-0.8, 0.0, 0.8))]
    net = S.arrow(1.8, 0.22, "yellow", (0, 0, 3.55)); net.parent = CH; S.pop(net, G(3, 0, 0.2), None, dur=8)
    B["net"] = net

    # ---------- two-worlds stage (illustrative): in air vs in space
    LR, RR = rocket("air_r"), rocket("space_r")
    for RR_, x in ((LR, WX - 3.2), (RR, WX + 3.2)):
        RR_["root"].scale = (0.55,) * 3; RR_["root"].location = (x, 0, -1.5)
        flicker(RR_["plume"], G(6) - 2, G(7) + 2); set_interp(RR_["plume"], scale="LINEAR")
    S.box((0.06, 0.06, 26), (WX, 1.5, 3.0), "white", bevel=0)
    mols = []
    for k in range(70):
        while True:
            x, z = float(RNG.uniform(-6.6, -0.4)), float(RNG.uniform(-6.5, 11.5))
            if abs(x + 3.2) > 0.9 or z > 4.0 or z < -4.5:
                if not (abs(x + 3.2) < 0.7 and -5 < z < -1.6):
                    break
        m = S.sphere(0.16, (WX + x, float(RNG.uniform(-1.5, 1.5)), z), "sky", seg_=10)
        S.pop(m, G(6, 0, 0.3) + (k % 12), None, dur=6); mols.append(m)
    for _ in range(28):
        S.sphere(float(RNG.uniform(0.06, 0.14)), (WX + float(RNG.uniform(0.4, 6.8)), 8.0, float(RNG.uniform(-8, 13))), "white", seg_=8)
    la = S.arrow(2.6, 0.2, "yellow", (WX - 3.2, 0, 4.3)); ra = S.arrow(2.6, 0.2, "yellow", (WX + 3.2, 0, 4.3))
    S.pop(la, G(6, 1, 0.3), None, dur=8, final=0.8); S.pop(ra, G(6, 1, 0.6), None, dur=8, final=1.0)

    # ---------- camera
    cam, tgt = S.camera(38)
    def clip(f, v):
        cam.data.clip_end = v; cam.data.keyframe_insert("clip_end", frame=f)
    clip(G(1) - 1, 500); clip(G(1), 60); clip(G(5) - 1, 60); clip(G(5), 500)
    def at(z, r, az, el):
        c = (0, 0, z); return S.orbit_point(c, r, az, el), c
    p, c = at(4.2, 20, 22, 6); S.cam_key(cam, tgt, 0, p, c)
    p, c = at(5 + 4.4, 18, 8, -4); S.cam_key(cam, tgt, G(1) - 1, p, c)
    # engine section (front-right view), follows half the forward slide
    S.cam_key(cam, tgt, G(1), (3.4, CY - 15.2, 0.9), (0, CY, 0.15))
    S.cam_key(cam, tgt, G(2) - 1, (2.4, CY - 15.6, 0.7), (0, CY, 0.05))
    S.cam_key(cam, tgt, G(3) - 1, (1.6, CY - 18.0, 1.4), (0, CY, 0.9))
    S.cam_key(cam, tgt, G(4) - 1, (2.4, CY - 20.0, 2.8), (0, CY, 1.9))
    S.cam_key(cam, tgt, G(5) - 1, (4.6, CY - 23.0, 2.9), (0, CY, 1.7))
    # tanks reveal (close on the hero body)
    p, c = at(5 + 4.0, 15, 28, 8); S.cam_key(cam, tgt, G(5), p, c)
    p, c = at(6 + 4.0, 13.5, 14, 4); S.cam_key(cam, tgt, G(6) - 1, p, c)
    # two worlds (front)
    S.cam_key(cam, tgt, G(6), (WX, -24.0, 3.0), (WX, 0, 2.6))
    S.cam_key(cam, tgt, G(7) - 1, (WX, -23.0, 3.0), (WX, 0, 2.6))
    # climb away
    p, c = at(6 + 4.2, 20, -18, 2); S.cam_key(cam, tgt, G(7), p, c)
    S.cam_key(cam, tgt, NF, S.orbit_point((0, 0, 22), 34, -8, -6), (0, 0, 33))
    CUTS[:] = [G(1) - 1, G(5) - 1, G(6) - 1, G(7) - 1]
    for o in (cam, tgt, R["root"]):
        for fc in fcurves_of(o):
            for kp in fc.keyframe_points:
                if int(kp.co[0]) in CUTS:
                    kp.interpolation = "CONSTANT"
                if int(kp.co[0]) - 1 in CUTS:      # first key after a cut: no handle pull from the far-away pre-cut key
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
anchors = {"gas": (0.0, CY - 0.4, 1.6), "topwall": (0.0, CY - 1.0, 3.0), "exit": (0.0, CY - 0.5, -2.9),
           "net_tip": (0.0, CY, 6.0), "ox": B["hero"]["ox"], "fuel": B["hero"]["fuel"], "hero": B["hero"]["root"],
           "air_nose": (WX - 3.2, 0, 4.0), "space_nose": (WX + 3.2, 0, 4.0)}
AN = S.project(anchors, range(0, NF + 1))
# tank anchors: side of each tank (object origin is the tank center; push to the +x surface in screen space)

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does a rocket fly in *empty space?*")

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, "Nothing to *push against?*", t, cue(0, 1))
    elif k == 1:
        S.title(img, "Inside the *engine*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["gas"]; S.label(img, x, y, "HOT GAS", t, cue(1, 1), dx=-250, dy=-40)
        x, y, _ = a["topwall"]; S.label(img, x, y, "PRESSURE ON EVERY WALL", t, cue(1, 3) + 0.3, dx=0, dy=-110, hi=True, size=36)
    elif k == 2:
        S.title(img, "One end is *open*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["exit"]; S.label(img, x, y, "GAS OUT", t, cue(2, 1) + 0.3, dx=260, dy=-60)
        x, y, _ = a["topwall"]; S.label(img, x, y, "FRONT WALL PUSHED", t, cue(2, 3) + 0.2, dx=0, dy=-110, hi=True)
    elif k == 3:
        S.title(img, "Action, *reaction*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        S.big_number(img, "NEWTON", W / 2, 1150, t, cue(3, 3), size=130, sub="3rd law")
    elif k == 4:
        S.title(img, "Pushes on *its own gas*", t, 0)
        S.big_number(img, "NOT AIR", W / 2, 1150, t, cue(4, 1) + 0.2, size=140)
    elif k == 5:
        S.title(img, "It brings *its own oxygen*", t, 0)
        S.tag(img, 60, 470, "NOT TO SCALE")
        x, y, _ = a["ox"]; S.label(img, x, y, "OXIDIZER", t, cue(5, 1) + 0.4, dx=290, dy=-40, hi=True)
        x, y, _ = a["fuel"]; S.label(img, x, y, "FUEL", t, cue(5, 2) + 0.2, dx=290, dy=40)
    elif k == 6:
        S.title(img, "Even *better* in space", t, 0)
        S.tag(img, 60, 470, "ARROWS: ILLUSTRATIVE")
        x, y, _ = a["air_nose"]; S.label(img, x, y, "IN AIR", t, cue(6, 0) + 0.4, dx=-60, dy=-200)
        x, y, _ = a["space_nose"]; S.label(img, x, y, "IN SPACE", t, cue(6, 1) + 0.2, dx=60, dy=-200, hi=True)
    elif k == 7:
        S.title(img, "A can of pressure, *one open end*", t, 0)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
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
        S.render_still(os.path.join(SD, f"f_{fi:04d}.png"), fi)
    FR = SD
    for fi in picks[-3:]:
        bpy.context.scene.frame_set(fi); print("DBG", fi, tuple(round(v, 2) for v in B["hero"]["root"].matrix_world.translation),
              tuple(round(v, 2) for v in bpy.context.scene.camera.matrix_world.translation))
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -7} for i in (1, 5, 6, 7)]
cues += [{"t": START[2] + cue(2, 0) + 0.55, "sound": "thump", "gain_db": -4}, {"t": START[2] + cue(2, 3) + 0.1, "sound": "pop", "gain_db": -8},
         {"t": START[3] + cue(3, 0) + 0.2, "sound": "swoosh_up", "gain_db": -5}, {"t": START[3] + cue(3, 3), "sound": "stamp", "gain_db": -5},
         {"t": START[4] + cue(4, 1) + 0.2, "sound": "stamp", "gain_db": -4}, {"t": START[5] + cue(5, 1) + 0.2, "sound": "pop", "gain_db": -6},
         {"t": START[6] + cue(6, 1) + 0.6, "sound": "chime", "gain_db": -9}]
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
