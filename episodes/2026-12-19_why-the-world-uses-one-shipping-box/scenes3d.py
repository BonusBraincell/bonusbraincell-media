#!/usr/bin/env python3
"""BB-20261219-050 Why does the world use one box? (slot B, 2026-12-19). Built on templates/studio3d (plumbing via BB-20261219-049).
Code-built port: container ship, two gantry cranes, truck, train; one yellow box moves ship -> truck -> train unopened; break-bulk contrast, Ideal X 58 boxes, to-scale loading-cost bars, TEU sizes, doors open + trade yard.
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
S.C["yellow"] = "#FFE81A"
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

# ---------------------------------------------------------------- episode models
XB, XC, XD, XE, XF = 60.0, 120.0, 180.0, 240.0, 300.0     # break-bulk, Ideal X, cost bars, TEU, end/yard (hero port at 0)
Y_, W_ = "yellow", "white"
BL, BWd, BHt = 1.2, 0.48, 0.52            # ship box (20 ft unit) size
QZ = 0.4                                  # quay top
SHIP_Y = 1.7
BOXC = ["blue", "red", "green", "white", "metal", "navy", "sky"]
YB_SHIP = (0.0, SHIP_Y - 2 * 0.52, 1.75 + 2 * BHt + BHt / 2)
TRUCK_Y, TRAIN_Y = -3.6, -5.9
TRUCK_Z = QZ + 0.62 + BHt / 2            # box centre on the truck chassis
TRAIN_Z = QZ + 0.5 + BHt / 2             # box centre on a flatcar
X2 = 8.0                                  # rail crane x

def hull(length, height, depth, loc, color="dark", rake=1.4, stern=0.3, name="hull"):
    L = length / 2
    pts = [(-L + stern, 0.0), (L - rake, 0.0), (L, height), (-L, height)]
    return S.extrude_profile(pts, depth, color, loc=loc, name=name)

def keys(o, lst, attr="loc"):
    for f, v in lst:
        S.key(o, f, **{attr: v})

def interp(lst, f):
    if f <= lst[0][0]: return lst[0][1]
    for (fa, va), (fb, vb) in zip(lst, lst[1:]):
        if f <= fb:
            u = ease((f - fa) / max(1e-6, fb - fa))
            return tuple(a + (b - a) * u for a, b in zip(va, vb))
    return lst[-1][1]

def crane(x, y_water, y_land, top, boom_y0, boom_y1, name):
    """Gantry: four legs, cross beams, boom along Y; returns (trolley empty, spreader empty, cable empty)."""
    for lx in (-1.2, 1.2):
        for ly in (y_water, y_land):
            S.box((0.22, 0.22, top - QZ), (x + lx, ly, QZ + (top - QZ) / 2), "red", bevel=0.02)
        S.box((0.2, abs(y_water - y_land) + 0.2, 0.22), (x + lx, (y_water + y_land) / 2, top - 0.9), "red", bevel=0.02)
    for ly in (y_water, y_land):
        S.box((2.6, 0.24, 0.24), (x, ly, top - 0.1), "red", bevel=0.02)
    S.box((0.9, abs(boom_y1 - boom_y0), 0.36), (x, (boom_y0 + boom_y1) / 2, top + 0.2), "red", bevel=0.03)
    S.box((1.0, 1.2, 0.9), (x, y_land - 0.4, top + 0.75), W_, bevel=0.04)          # machinery house
    tr = S.empty((x, 0, top - 0.05), name + "_tr")
    tb = S.box((0.8, 0.7, 0.22), (0, 0, 0), "dark", bevel=0.02); tb.parent = tr
    sp = S.empty((x, 0, top - 2), name + "_sp")
    sb = S.box((BL + 0.06, BWd + 0.06, 0.1), (0, 0, 0.05), "dark", bevel=0.01); sb.parent = sp
    cab = S.empty((x, 0, top - 0.1), name + "_cab")
    for cx in (-0.45, 0.45):
        c = S.box((0.035, 0.035, 1.0), (cx, 0, -0.5), "dark", bevel=0.0); c.parent = cab
    return tr, sp, cab

def drive_crane(tr, sp, cab, x, top, lst):
    """lst: [(frame, (y, spreader_z))]; keys trolley y, spreader z and cable length."""
    for f, (y, z) in lst:
        S.key(tr, f, loc=(x, y, top - 0.05)); S.key(sp, f, loc=(x, y, z))
        S.key(cab, f, loc=(x, y, top - 0.12), scale=(1, 1, max(0.05, top - 0.12 - z - 0.1)))

def box20(loc, color, name="box", ribs=False):
    b = S.box((BL, BWd, BHt), loc, color, bevel=0.02, name=name)
    return b

def build():
    S.reset()
    B = {}
    for x in (0.0, XB, XC, XD, XE, XF):
        S.ground(24, 0, "ground").location = (x, 0, 0)
    rnd = random.Random(7)
    # ================= hero port (scenes 0, 1, 4, 6 wide, 8)
    S.box((46, 9, 0.04), (0, SHIP_Y + 3.2, 0.02), "navy", bevel=0.0)                       # water
    S.box((40, 7.8, QZ), (0, -4.0, QZ / 2), "metal", bevel=0.03)                             # quay
    S.box((40, 0.12, 0.03), (0, TRUCK_Y - 0.55, QZ + 0.01), W_, bevel=0.0)                 # lane line
    for dy in (-0.36, 0.36):
        S.box((40, 0.08, 0.06), (0, TRAIN_Y + dy, QZ + 0.03), "dark", bevel=0.0)            # rails
    hull(15.0, 1.75, 2.9, (0.6, SHIP_Y, 0.0), "dark", name="ship")
    S.box((15.0, 2.92, 0.16), (0.3, SHIP_Y, 0.25), "red", bevel=0.0)                        # boot stripe
    S.box((1.3, 2.6, 2.4), (-6.0, SHIP_Y, 1.75 + 1.2), W_, bevel=0.04)                      # deckhouse
    S.box((1.34, 2.64, 0.22), (-6.0, SHIP_Y, 1.75 + 2.1), "dark", bevel=0.0)                # bridge windows
    S.cyl(0.32, 1.0, (-6.3, SHIP_Y, 4.6), color="orange")                                   # funnel
    xs = [-3.84 + 1.28 * j for j in range(9)]
    for bx_ in xs:
        for r in range(5):
            for tz in range(3):
                y_ = SHIP_Y - 2 * 0.52 + 0.52 * r
                z_ = 1.75 + BHt * tz + BHt / 2
                if abs(bx_) < 0.1 and r == 0 and tz == 2:
                    continue
                if tz == 2 and rnd.random() < 0.18:
                    continue
                box20((bx_ + 0.0, y_, z_), rnd.choice(BOXC))
    # yellow box (the one to track) + door detail on its +x end
    yb = S.empty(YB_SHIP, "yb")
    core = S.box((BL, BWd, BHt), (0, 0, 0), Y_, bevel=0.02); core.parent = yb
    for dy in (-0.11, 0.11):
        bar = S.box((0.03, 0.03, BHt * 0.86), (-BL / 2 - 0.01, dy, 0), "dark", bevel=0.0); bar.parent = yb
    seal = S.cyl(0.035, 0.05, (-BL / 2 - 0.03, 0.0, -0.05), rot=(0, math.radians(90), 0), color="red"); seal.parent = yb
    # crane 1 (ship <-> truck), crane 2 (truck <-> train)
    TOP1, TOP2 = 6.6, 3.6
    tr1, sp1, cb1 = crane(0.0, -0.4, -4.6, TOP1, -5.2, 3.9, "c1")
    tr2, sp2, cb2 = crane(X2, -2.7, -6.9, TOP2, -7.3, -2.3, "c2")
    # truck (parent empty), starts at x=0 under crane 1
    tk = S.empty((0, TRUCK_Y, QZ), "truck")
    for o in (S.box((1.5, 0.5, 0.12), (0.1, 0, 0.5), "dark", bevel=0.01),
              S.box((0.62, 0.56, 0.62), (1.18, 0, 0.55), "blue", bevel=0.05),
              S.box((0.1, 0.5, 0.24), (1.47, 0, 0.66), "glass", bevel=0.02)):
        o.parent = tk
    for wx in (-0.5, -0.2, 0.75, 1.2):
        for wy in (-0.24, 0.24):
            w = S.cyl(0.15, 0.1, (wx, wy, 0.15), rot=(math.radians(90), 0, 0), color="dark"); w.parent = tk
    blue = S.box((BL, BWd, BHt), (0.1, 0, 0.62 + BHt / 2), "blue", bevel=0.02); blue.parent = tk
    # train: loco + flatcars
    S.box((2.2, 0.6, 0.9), (13.0, TRAIN_Y, QZ + 0.75), "orange", bevel=0.06)
    S.box((0.7, 0.62, 0.4), (12.4, TRAIN_Y, QZ + 1.35), "orange", bevel=0.05)
    for fx in [X2 + 1.6 * k for k in range(-7, 3)]:
        S.box((1.45, 0.5, 0.1), (fx, TRAIN_Y, QZ + 0.45), "dark", bevel=0.01)
        for wx in (-0.5, 0.5):
            S.cyl(0.13, 0.5, (fx + wx, TRAIN_Y, QZ + 0.25), rot=(math.radians(90), 0, 0), color="dark")
        if abs(fx - X2) > 0.1:
            box20((fx, TRAIN_Y, TRAIN_Z), rnd.choice(BOXC))
    # ---- scene 4 choreography (frames)
    a0 = G(4, 0); a4 = max(a0 + 50, G(4, 1) + 2)
    up1, hz1 = 5.3, YB_SHIP[2] + BHt / 2 + 0.02
    drive_crane(tr1, sp1, cb1, 0.0, TOP1, [
        (0, (YB_SHIP[1], 5.3)), (a0, (YB_SHIP[1], 5.3)), (a0 + 7, (YB_SHIP[1], hz1)), (a0 + 10, (YB_SHIP[1], hz1)),
        (a0 + 22, (YB_SHIP[1], up1)), (a4 - 14, (TRUCK_Y, up1)), (a4, (TRUCK_Y, TRUCK_Z + BHt / 2 + 0.02)),
        (a4 + 4, (TRUCK_Y, TRUCK_Z + BHt / 2 + 0.02)), (a4 + 16, (TRUCK_Y, 5.0))])
    b0 = a4 + 5; b1 = max(b0 + 26, G(4, 2) + 4)
    S.key(tk, 0, loc=(0, TRUCK_Y, QZ)); S.key(tk, b0, loc=(0, TRUCK_Y, QZ)); S.key(tk, b1, loc=(X2 - 0.1, TRUCK_Y, QZ))
    S.key(blue, 0, scale=1.0); S.key(blue, G(4) - 2, scale=1.0); S.key(blue, G(4) - 1, scale=0.0001)
    c0 = b1 + 2; up2 = 2.6; hz2 = TRUCK_Z + BHt / 2 + 0.02
    c_end = max(c0 + 44, G(4, 3) + 4)
    drive_crane(tr2, sp2, cb2, X2, TOP2, [
        (0, (TRUCK_Y, up2)), (c0, (TRUCK_Y, up2)), (c0 + 7, (TRUCK_Y, hz2)), (c0 + 10, (TRUCK_Y, hz2)),
        (c0 + 20, (TRUCK_Y, up2)), (c_end - 12, (TRAIN_Y, up2)), (c_end, (TRAIN_Y, TRAIN_Z + BHt / 2 + 0.02)),
        (c_end + 4, (TRAIN_Y, TRAIN_Z + BHt / 2 + 0.02)), (c_end + 14, (TRAIN_Y, up2))])
    YP = [(0, YB_SHIP), (a0 + 10, YB_SHIP), (a0 + 22, (0, YB_SHIP[1], up1 - BHt / 2 - 0.02)),
          (a4 - 14, (0, TRUCK_Y, up1 - BHt / 2 - 0.02)), (a4, (0.1, TRUCK_Y, TRUCK_Z)), (b0, (0.1, TRUCK_Y, TRUCK_Z)),
          (b1, (X2, TRUCK_Y, TRUCK_Z)), (c0 + 10, (X2, TRUCK_Y, TRUCK_Z)), (c0 + 20, (X2, TRUCK_Y, up2 - BHt / 2 - 0.02)),
          (c_end - 12, (X2, TRAIN_Y, up2 - BHt / 2 - 0.02)), (c_end, (X2, TRAIN_Y, TRAIN_Z))]
    keys(yb, YP)
    B["YP"] = YP; B["F"] = {"a0": a0, "a4": a4, "b1": b1, "c_end": c_end, "g62": None}
    B.update({"yb": yb, "truck_lbl": (-0.4, TRUCK_Y - 0.3, 1.5), "train_lbl": (-3.0, TRAIN_Y - 0.3, 1.3),
              "ship_lbl": (-3.0, SHIP_Y - 1.4, 3.3), "yb_ship": (0.0, YB_SHIP[1] - 0.3, YB_SHIP[2] + 0.3),
              "yb_door": (-BL / 2, YB_SHIP[1], YB_SHIP[2]), "yb_train": (X2, TRAIN_Y - 0.2, TRAIN_Z + 0.35),
              "ship_mid": (2.0, SHIP_Y, 3.6)})
    # ================= break-bulk stage (scene 2)
    S.box((30, 6, 0.04), (XB, 3.2, 0.02), "navy", bevel=0.0)
    S.box((30, 6.5, QZ), (XB, -3.25, QZ / 2), "metal", bevel=0.03)
    hull(10.0, 1.9, 2.8, (XB, 1.6, 0.0), "dark", name="oldship")
    S.box((10.0, 2.82, 0.16), (XB - 0.1, 1.6, 0.25), "red", bevel=0.0)
    S.box((2.2, 1.6, 0.06), (XB - 0.3, 1.6, 1.92), "dark", bevel=0.0)                      # open hold
    S.box((1.4, 2.2, 1.6), (XB - 3.4, 1.6, 2.7), W_, bevel=0.04)
    S.cyl(0.25, 0.9, (XB - 3.4, 1.6, 3.9), color="orange")
    S.cyl(0.09, 4.2, (XB + 1.6, 1.6, 3.9), color="metal")                                 # mast
    S.cyl(0.06, 3.8, (XB + 0.6, 0.6, 4.0), rot=(math.radians(-25), math.radians(-30), 0), color="metal")  # boom
    for j, (px, kind) in enumerate([(XB + 1.0, "crate"), (XB + 1.8, "sack"), (XB + 2.6, "barrel"), (XB + 0.2, "crate")]):
        if kind == "crate": o = S.box((0.5, 0.5, 0.42), (0, 0, 0), "orange", bevel=0.03)
        elif kind == "sack": o = S.sphere(0.3, (0, 0, 0), W_, scale=(1.1, 0.8, 0.7))
        else: o = S.cyl(0.24, 0.5, (0, 0, 0), color="blue")
        f = G(2, 0, 0.2) + 20 * j
        path = [(px, -2.2, QZ + 0.3), (px, -1.6, 4.6), (XB - 0.3, 1.0, 4.3), (XB - 0.3, 1.6, 1.95)]
        S.key(o, 0, loc=path[0])
        for q, p in enumerate(path):
            S.key(o, f + 10 * q, loc=p)
        S.key(o, f + 30, scale=1.0); S.key(o, f + 33, scale=0.0001)
    for j in range(5):                                                                    # cargo pile on the quay
        S.box((0.5, 0.5, 0.42), (XB + 0.6 + 0.55 * (j % 3), -2.9 - 0.5 * (j // 3), QZ + 0.21), "orange", bevel=0.03)
    for j, wx in enumerate((XB - 1.6, XB - 0.4, XB + 3.6)):
        S.cyl(0.18, 0.9, (wx, -2.5 - 0.4 * j, QZ + 0.45), color="blue")
        S.sphere(0.16, (wx, -2.5 - 0.4 * j, QZ + 1.08), W_)
        S.box((0.44, 0.4, 0.34), (wx, -2.5 - 0.4 * j, QZ + 1.42), "orange", bevel=0.03)
    B.update({"hold": (XB - 0.3, 1.0, 2.2), "workers": (XB - 1.0, -2.7, 1.6), "pile": (XB + 1.4, -3.0, 1.0)})
    # ================= Ideal X stage (scene 3)
    S.box((30, 8, 0.04), (XC, 2.0, 0.02), "navy", bevel=0.0)
    hull(17.0, 1.3, 2.7, (XC, 0, 0.0), "dark", name="idealx")
    S.box((17.0, 2.72, 0.14), (XC - 0.2, 0, 0.2), "red", bevel=0.0)
    S.box((1.4, 2.4, 1.8), (XC - 7.4, 0, 1.3 + 0.9), W_, bevel=0.04)
    S.box((14.2, 2.5, 0.12), (XC + 0.2, 0, 1.36), "metal", bevel=0.0)                       # spar deck
    IXF = []
    t_a, t_b = G(3, 1, -0.1), G(3, 3, 0.3)
    for k in range(58):
        col, row = k // 4, k % 4
        o = S.box((0.86, 0.56, 0.6), (XC - 6.4 + 0.94 * col, -0.93 + 0.62 * row, 1.42 + 0.3), "metal", bevel=0.02)
        f = int(lerp(t_a, t_b, k / 57)); IXF.append(f)
        S.key(o, 0, scale=0.0001); S.key(o, f, scale=0.0001); S.key(o, f + 5, scale=1.0)
    B["IXF"] = IXF
    B.update({"idealx": (XC - 7.4, -1.2, 3.0), "ix_boxes": (XC + 3.0, -1.2, 2.2)})
    # ================= cost bars (scene 5): to scale, 1 unit per $1/ton
    S.box((6.0, 2.4, 0.2), (XD, 0, 0.1), "metal", bevel=0.04)
    bl = S.empty((XD - 1.3, 0, 0.2), "barL"); o = S.box((1.6, 1.1, 5.83), (0, 0, 5.83 / 2), "red", bevel=0.03); o.parent = bl
    br = S.empty((XD + 1.3, 0, 0.2), "barR"); o = S.box((1.6, 1.1, 0.16), (0, 0, 0.08), Y_, bevel=0.01); o.parent = br
    S.key(bl, 0, scale=(1, 1, 0.0001)); S.key(bl, G(5, 1, -0.1), scale=(1, 1, 0.0001)); S.key(bl, G(5, 2, 0.2), scale=(1, 1, 1))
    S.key(br, 0, scale=(1, 1, 0.0001)); S.key(br, G(5, 3, -0.1), scale=(1, 1, 0.0001)); S.key(br, G(5, 3, 0.3), scale=(1, 1, 1))
    for j in range(3):
        c = S.box((0.4, 0.4, 0.34), (XD - 1.7 + 0.42 * j, -1.6, 0.37), "orange", bevel=0.03)
    box20((XD + 1.3, -1.6, 0.2 + BHt / 2 + 0.05), Y_)
    B.update({"barL": (XD - 1.3, -0.6, 5.9), "barR": (XD + 1.3, -0.6, 0.45), "barL_mid": (XD - 2.1, -0.6, 3.0)})
    # ================= TEU stage (scene 6)
    S.box((8.0, 3.0, 0.16), (XE, 0, 0.08), "metal", bevel=0.04)
    t20 = S.box((2.4, 0.96, 1.04), (XE - 2.0, 0, 0.16 + 0.52), Y_, bevel=0.03)
    t40 = S.box((4.8, 0.96, 1.04), (XE + 1.6, 0.0, 0.16 + 0.52), "blue", bevel=0.03)
    for xx in (XE + 0.4, XE + 2.8):
        S.box((0.03, 0.98, 1.0), (xx, 0, 0.68), "navy", bevel=0.0).parent = t40
    vis(t20, G(6, 0, 0.1)); vis(t40, G(6, 1, 0.0))
    B.update({"t20": (XE - 2.0, -0.5, 1.3), "t40": (XE + 1.6, -0.5, 1.3)})
    # ================= end stage (scene 7): hollow yellow box with opening doors + yard
    eb = S.empty((XF, 0, 0.0), "endbox")
    Lx, Ly, Lz, th = 1.04, 2.4, 1.1, 0.05
    for size, loc in [((Lx, Ly, th), (0, 0, th / 2)), ((Lx, Ly, th), (0, 0, Lz - th / 2)),
                      ((th, Ly, Lz), (-Lx / 2 + th / 2, 0, Lz / 2)), ((th, Ly, Lz), (Lx / 2 - th / 2, 0, Lz / 2)),
                      ((Lx, th, Lz), (0, Ly / 2 - th / 2, Lz / 2))]:
        S.box(size, loc, Y_, bevel=0.01).parent = eb
    for j, (px, py, c_) in enumerate([(-0.22, -0.5, "white"), (0.22, -0.7, "orange"), (0.0, 0.2, "blue"), (-0.2, 0.6, "white")]):
        S.box((0.36, 0.36, 0.32), (XF + px, py, 0.05 + 0.16 + (0.33 if j == 3 else 0)), c_, bevel=0.03)
    for sgn in (-1, 1):
        hg = S.empty((XF + sgn * Lx / 2, -Ly / 2, 0), "hinge")
        d = S.box((Lx / 2, 0.04, Lz), (-sgn * Lx / 4, -0.02, Lz / 2), Y_, bevel=0.01); d.parent = hg
        S.box((0.03, 0.05, Lz * 0.9), (-sgn * Lx / 4 + sgn * 0.08, -0.05, Lz / 2), "dark", bevel=0.0).parent = hg
        S.key(hg, 0, rot=(0, 0, 0)); S.key(hg, G(7, 0, 0.1), rot=(0, 0, 0)); S.key(hg, G(7, 1, 0.3), rot=(0, 0, sgn * math.radians(-105)))
    YARD = []
    for gx in range(-5, 6):
        for gy in range(0, 6):
            if gy == 0 and abs(gx) < 2: continue
            h = rnd.randint(1, 4)
            par = S.empty((XF + 1.4 * gx, 2.4 + 0.7 * gy, 0), "stk")
            for tz in range(h):
                S.box((BL, BWd, BHt), (0, 0, BHt / 2 + BHt * tz), rnd.choice(BOXC), bevel=0.02).parent = par
            f = G(7, 3, -0.2) + rnd.randint(0, 40)
            S.key(par, 0, scale=(1, 1, 0.0001)); S.key(par, f, scale=(1, 1, 0.0001)); S.key(par, f + 8, scale=(1, 1, 1))
    B.update({"endbox": (XF, -1.3, 1.25), "inside": (XF + 0.2, -1.0, 0.5), "yard": (XF + 3.0, 4.0, 1.6)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 45
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), c1=None, lens=35, step=3, cf=None):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            cc = cf(f) if cf else (tuple(lerp(a, b, u) for a, b in zip(c, c1)) if c1 else c)
            S.cam_key(cam, tgt, f, S.orbit_point(cc, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), cc, lens=lens)
    orbit(0, G(1) - 1, -22, -16, 17.5, 16.5, 23, 26, c=(1.0, -2.0, 2.4))
    orbit(G(1), G(2) - 1, -16, -10, 5.6, 4.8, 27, 30, c=(0.15, YB_SHIP[1] - 0.2, YB_SHIP[2] - 0.2))
    orbit(G(2), G(3) - 1, 26, 16, 14.5, 13.5, 14, 17, c=(XB, -0.6, 2.2))
    orbit(G(3), G(4) - 1, -62, -52, 18.0, 17.0, 24, 28, c=(XC, 0, 1.2))
    def follow(f):
        x, y, z = interp(YP, f)
        return (x * 0.9 + 0.4, -2.4, 2.4 + 0.25 * (z - 1.2))
    orbit(G(4), G(5) - 1, -26, -16, 16.0, 15.0, 15, 19, cf=follow)
    orbit(G(5), G(6) - 1, -14, -6, 13.5, 13.0, 8, 11, c=(XD, 0, 3.0))
    g62 = G(6, 2, -0.1)
    orbit(G(6), g62 - 1, -22, -14, 9.5, 9.0, 18, 20, c=(XE, 0, 1.0))
    orbit(g62, G(7) - 1, -42, -36, 30.0, 32.0, 24, 26, c=(1.5, -1.5, 2.6))
    g73 = G(7, 3, -0.3)
    orbit(G(7), g73 - 1, -14, -2, 6.4, 5.8, 10, 12, c=(XF, -1.0, 0.8))
    orbit(g73, G(8) - 1, -4, -10, 9.0, 24.0, 18, 40, c=(XF, -0.5, 0.8), c1=(XF, 3.5, 0.8))
    orbit(G(8), NF, -24, -36, 9.0, 23.0, 12, 21, c=(X2 - 1.0, TRAIN_Y + 0.5, 1.4), c1=(2.0, -2.4, 2.4))
    CUTS[:] = [G(k) - 1 for k in range(1, 9)] + [g62 - 1, g73 - 1]
    for o in (cam, tgt, cam.data):
        for fc in fcurves_of(o):
            for kp in fc.keyframe_points:
                if int(kp.co[0]) in CUTS:
                    kp.interpolation = "CONSTANT"
                if int(kp.co[0]) - 1 in CUTS:
                    kp.handle_left_type = "VECTOR"; kp.handle_right_type = "VECTOR"
            fc.update()
    return B

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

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
anchors = {k_: v_ for k_, v_ in B.items() if k_ not in ("YP", "IXF", "F")}
AN = S.project(anchors, range(0, NF + 1))
FX = B_["F"]

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Why does the world use *one box*?")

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
        cover_labels(img, a, 99)
    elif k == 1:
        S.title(img, "The trick: *never unpacked*", t, 0)
        L(img, a, "yb_door", "NOT UNPACKED ON THE WAY", t, 0.35, dx=-40, dy=-300, hi=True, size=42)
    elif k == 2:
        S.title(img, "Before: *piece by piece*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "hold", "LOOSE CARGO", t, cue(2, 1), dx=-40, dy=-330, hi=True, size=40)
        L(img, a, "workers", "PACKED BY HAND", t, cue(2, 2) - 0.1, dx=-20, dy=220, size=40)
    elif k == 3:
        S.title(img, "1956: the *Ideal X*", t, 0)
        S.tag(img, 60, 470, "LAYOUT ILLUSTRATIVE")
        L(img, a, "idealx", "IDEAL X", t, 0.3, dx=60, dy=-230, size=40)
        n_up = sum(1 for f in B_["IXF"] if fi >= f + 3)
        if n_up:
            S.big_number(img, f"{n_up} BOXES", W / 2, 640, 99, 0, size=110)
        if t >= cue(3, 2) - 0.1:
            note(img, "NEWARK  →  HOUSTON  ·  APRIL 1956", y=1265, t=t, t_in=cue(3, 2) - 0.1, size=40)
    elif k == 4:
        S.title(img, "One box, *three rides*", t, 0)
        stage = "ON THE SHIP" if fi < FX["a0"] + 12 else ("ONTO THE TRUCK" if fi < FX["b1"] + 2 else "ONTO THE TRAIN")
        L(img, a, "yb", stage, t, 0.2, dx=-200, dy=-260, hi=True, size=38)
        if t >= cue(4, 3) - 0.1:
            S.big_number(img, "CARGO STAYS INSIDE", W / 2, 1265, t, cue(4, 3) - 0.1, size=70)
    elif k == 5:
        S.title(img, "Loading cost, *per ton*", t, 0)
        S.tag(img, 60, 470, "TO SCALE · McLEAN'S 1956 ESTIMATE", size=28)
        L(img, a, "barL_mid", "LOOSE CARGO: ALMOST $6", t, cue(5, 2), dx=-60, dy=-60, size=38)
        L(img, a, "barR", "BOXES: ABOUT 16¢", t, cue(5, 3) + 0.2, dx=60, dy=-260, hi=True, size=40)
    elif k == 6:
        g62 = (G(6, 2, -0.1) - G(6)) / FPS
        if t < g62:
            S.title(img, "Standard *sizes*", t, 0)
            L(img, a, "t20", "20 FT = 1 UNIT (TEU)", t, 0.3, dx=40, dy=-260, hi=True, size=36)
            L(img, a, "t40", "40 FT = 2 UNITS", t, cue(6, 1) + 0.1, dx=-40, dy=-170, size=36)
        else:
            S.title(img, "Biggest ships: *24,000+* units", t, g62)
            S.tag(img, 60, 470, "SHIP NOT TO SCALE")
            S.big_number(img, "24,000+", W / 2, 640, t, cue(6, 3) - 0.1, size=150)
            note(img, "MSC Irina (2023): 24,346 TEU · gCaptain", y=1265, t=t, t_in=cue(6, 3), size=30)
    elif k == 7:
        g73 = (G(7, 3, -0.3) - G(7)) / FPS
        S.title(img, "Cheap moves, *more trade*", t, 0)
        if t < g73:
            L(img, a, "endbox", "OPENED AT THE END", t, 0.4, dx=-60, dy=-330, hi=True, size=38)
            L(img, a, "inside", "THE THINGS YOU BUY", t, cue(7, 1), dx=40, dy=260, size=38)
        else:
            S.tag(img, 60, 470, "ILLUSTRATIVE")
            L(img, a, "yard", "WORLD TRADE BOOMED", t, cue(7, 4) - 0.3, dx=0, dy=-260, hi=True, size=40)
            note(img, "Bernhofen, El-Sahli & Kneller, J. Int. Econ. (2016)", y=1265, t=t, t_in=cue(7, 3) + 0.2, size=28)
    elif k == 8:
        S.title(img, "One box, *never unpacked*", t, 0, size=90)
        L(img, a, "yb", "SAME BOX", t, 0.3, dx=-120, dy=-220, hi=True, size=40)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_labels(img, a, t, video=True):
    L(img, a, "ship_lbl", "SHIP", t, 0, dx=-60, dy=-160, size=44)
    L(img, a, "truck_lbl", "TRUCK", t, 0, dx=160, dy=-120, size=44)
    L(img, a, "train_lbl", "TRAIN", t, 0, dx=-120, dy=-130, size=44)
    L(img, a, "yb_ship", "SAME BOX", t, 0, dx=160, dy=-170, hi=True, size=44)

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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 9)]
cues += [{"t": G(6, 2, -0.1) / FPS, "sound": "whoosh", "gain_db": -9}, {"t": G(7, 3, -0.3) / FPS, "sound": "whoosh", "gain_db": -10}]
cues += [{"t": START[0] + cue(0, 0), "sound": "pop", "gain_db": -10}, {"t": START[0] + cue(0, 1), "sound": "pop", "gain_db": -10},
         {"t": START[0] + cue(0, 2), "sound": "pop", "gain_db": -10},
         {"t": G(1, 0, 0.35) / FPS, "sound": "stamp", "gain_db": -10}]
cues += [{"t": (G(2, 0, 0.2) + 20 * j + 30) / FPS, "sound": "thump", "gain_db": -13} for j in range(4)]
cues += [{"t": (f + 3) / FPS, "sound": "tick", "gain_db": -17} for f in B_["IXF"][::5]]
cues += [{"t": (B_["IXF"][-1] + 5) / FPS, "sound": "register", "gain_db": -9},
         {"t": (FX["a0"] + 10) / FPS, "sound": "swoosh_up", "gain_db": -10}, {"t": FX["a4"] / FPS, "sound": "thump", "gain_db": -8},
         {"t": FX["c_end"] / FPS, "sound": "thump", "gain_db": -8}, {"t": G(4, 3) / FPS, "sound": "chime", "gain_db": -11},
         {"t": G(5, 1) / FPS, "sound": "riser", "gain_db": -11}, {"t": G(5, 3, 0.1) / FPS, "sound": "pop", "gain_db": -7},
         {"t": G(6, 0, 0.1) / FPS, "sound": "pop", "gain_db": -9}, {"t": G(6, 1) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(6, 3) / FPS, "sound": "stamp", "gain_db": -8},
         {"t": G(7, 0, 0.1) / FPS, "sound": "swoosh_up", "gain_db": -11}, {"t": G(7, 4) / FPS, "sound": "register", "gain_db": -9},
         {"t": G(8, 0, 0.4) / FPS, "sound": "chime", "gain_db": -9}]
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


