#!/usr/bin/env python3
"""BB-20261217-046 How does the power grid keep your lights on? (slot B, 2026-12-17). Built on templates/studio3d (plumbing via BB-20261217-045).
Balance-scale grid: power plants vs lit homes, a yellow generator wheel whose spin tracks the imbalance (60 Hz gauge),
operators rebalance; Texas Feb 2021: half the supply freezes off, wheel slows, 20,000 MW of homes go dark to save the 60.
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

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

# ======================= EPISODE BUILD (power grid) =======================
PIV = (0.0, 0.0, 3.8)        # beam pivot
LB, HANG, PR = 3.6, 1.4, 1.75 # half beam, pan hang, pan radius
WC = (0.0, 1.6, 7.5)         # generator wheel center
WR = 1.7
SLOTS = [(-1.05, -0.55), (0.0, -0.78), (1.05, -0.55), (-0.58, 0.6), (0.58, 0.6)]
OBJ = 1.3
RAMP = 8

def ev_frames():
    """Event frames, computed from narration cues."""
    E = {}
    E["h3_add"] = G(0, 0, 0.3)
    E["p3_add"] = G(0, 2, 0.1)
    E["h4_add"] = G(2, 0, 0.2)
    E["p4_add"] = G(3, 1, 0.0)
    E["freeze"] = G(4, 2, -0.2)
    E["fall"] = E["freeze"] + 14
    E["dark"] = G(6, 0, 0.6)
    E["leave"] = E["dark"] + 16
    E["restore"] = G(8, 0, 0.1)
    return E

def imb_events(E):
    return [(E["h3_add"] + 10, +1), (E["p3_add"] + 10, -1), (E["h4_add"] + 10, +1), (E["p4_add"] + 10, -1),
            (E["fall"], +1), (E["fall"] + 4, +1), (E["leave"], -1), (E["leave"] + 4, -1),
            (E["restore"] + 10, -2), (E["restore"] + 14, +2)]

def profiles():
    E = ev_frames(); evs = imb_events(E)
    imb = np.zeros(NF + 2)
    for f in range(NF + 2):
        imb[f] = sum(d * ease((f - fr) / RAMP) for fr, d in evs)
    extra = np.zeros(NF + 2)
    a5, b5, c6 = G(5, 0), G(6, 0), G(6, 2)
    for f in range(NF + 2):
        extra[f] = 0.16 * ease((f - a5) / max(1, b5 - a5)) * (1 - ease((f - E["leave"]) / max(1, c6 - E["leave"])))
    tgt = 1 - 0.12 * imb - extra
    fr = np.zeros(NF + 2); fr[0] = tgt[0]; k = 1 - math.exp(-1 / (0.45 * FPS))
    for f in range(1, NF + 2):
        fr[f] = fr[f - 1] + (tgt[f] - fr[f - 1]) * k
    return E, imb, fr

def pan_pos(theta, side):
    x = side * LB * math.cos(theta); z = PIV[2] - side * LB * math.sin(theta)
    return (PIV[0] + x, PIV[1], z - HANG)

def plant(color="white"):
    par = S.empty((0, 0, 0), "plant")
    hall = S.box((0.78, 0.6, 0.5), (-0.12, 0, 0.25), color, bevel=0.03); hall.parent = par
    roof = S.box((0.82, 0.64, 0.06), (-0.12, 0, 0.52), "metal" if color == "white" else color, bevel=0.01); roof.parent = par
    st = S.cyl(0.07, 1.25, (-0.36, 0.12, 0.62), color="metal" if color == "white" else color, bevel=0.0); st.parent = par
    prof = [(0.36, 0.0), (0.30, 0.25), (0.24, 0.5), (0.23, 0.62), (0.26, 0.85)]
    ct = lathe(prof, (0.3, 0.05, 0.0), color, segs=32, name="tower"); ct.parent = par
    for w_ in range(3):
        wn = S.box((0.12, 0.03, 0.12), (-0.38 + 0.2 * w_, -0.31, 0.28), "navy", bevel=0.0); wn.parent = par
    return par

def house(lit=True, color="white"):
    par = S.empty((0, 0, 0), "house")
    body = S.box((0.7, 0.58, 0.5), (0, 0, 0.25), color, bevel=0.03); body.parent = par
    rf = S.extrude_profile([(-0.42, 0.0), (0.42, 0.0), (0.0, 0.34)], 0.66, "navy", loc=(0, 0, 0.5), name="roof"); rf.parent = par
    for wx in (-0.17, 0.17):
        wn = S.box((0.17, 0.04, 0.15), (wx, -0.3, 0.33), "yellow" if lit else "dark", bevel=0.0); wn.parent = par
    dr = S.box((0.13, 0.04, 0.22), (0.0, -0.3, 0.11), "dark", bevel=0.0); dr.parent = par
    return par

def keyseq(o, seq):
    """seq: list of (frame, loc, scale) applied in order; constant before first."""
    f0, l0, s0 = seq[0]
    o.location = l0; o.scale = (max(s0 * OBJ, 0.0001),) * 3
    o.keyframe_insert("location", frame=0); o.keyframe_insert("scale", frame=0)
    for f, l, s in seq:
        o.location = l; o.scale = (max(s * OBJ, 0.0001),) * 3
        o.keyframe_insert("location", frame=max(0, f)); o.keyframe_insert("scale", frame=max(0, f))

def build():
    S.reset()
    B = {}
    E, IMB, FRQ = profiles()
    B["E"], B["IMB"], B["FRQ"] = E, IMB, FRQ
    S.ground(30, 0, "ground")
    # pylon + base
    S.box((2.0, 1.4, 0.3), (0, 0, 0.15), "metal", bevel=0.05)
    S.cyl(0.22, PIV[2], (0, 0, PIV[2] / 2), color="metal", bevel=0.02)
    S.sphere(0.34, PIV, "metal")
    beam = S.empty(PIV, "beam")
    bb = S.box((2 * LB + 0.5, 0.3, 0.26), (0, 0, 0), "navy", bevel=0.05); bb.parent = beam
    for sd in (-1, 1):
        cap = S.sphere(0.18, (sd * LB, 0, 0), "metal"); cap.parent = beam
    pans = {}
    for sd, nm in ((-1, "panL"), (1, "panR")):
        pe = S.empty(pan_pos(0, sd), nm)
        disc = S.cyl(PR, 0.14, (0, 0, -0.07), color="metal", bevel=0.03); disc.parent = pe
        for a_ in (0, 2 * math.pi / 3, 4 * math.pi / 3):
            px, py = (PR - 0.12) * math.cos(a_ + 0.5), (PR - 0.12) * math.sin(a_ + 0.5)
            rod = S.tube([(px, py, 0.0), (0, 0, HANG)], r=0.025, color="dark", name="rod"); rod.parent = pe
        pans[nm] = pe
    # tilt keys (beam rotation + pans), every 2 frames, linear
    for f in list(range(0, NF + 1, 2)) + [NF]:
        th = 0.13 * IMB[f]
        beam.rotation_euler = (0, th, 0); beam.keyframe_insert("rotation_euler", frame=f)
        for sd, nm in ((-1, "panL"), (1, "panR")):
            pans[nm].location = pan_pos(th, sd); pans[nm].keyframe_insert("location", frame=f)
    for o in [beam] + list(pans.values()):
        linear(o)
    B["panL"], B["panR"] = pans["panL"], pans["panR"]
    Z0 = 0.0
    def slot(i, dz=0.0):
        return (SLOTS[i][0], SLOTS[i][1], Z0 + dz)
    def drop_in(o, i, f, until=None, color_par=None):
        seq = [(0, slot(i, 3.0), 0.0), (f - 1, slot(i, 3.0), 0.0), (f, slot(i, 2.2), 1.0), (f + 10, slot(i), 1.0)]
        return seq
    # ---- plants (left pan)
    PL = {}
    for nm, i in (("p0", 3), ("p1", 4), ("p2", 1)):
        o = plant(); o.parent = pans["panL"]; keyseq(o, [(0, slot(i), 1.0)]); PL[nm] = o
    # p3, p4: added; freeze; fall off (outward = -x); restored in S8
    for nm, i, fa in (("p3", 0, E["p3_add"]), ("p4", 2, E["p4_add"])):
        o = plant(); o.parent = pans["panL"]
        keyseq(o, [(0, slot(i, 3.0), 0.0), (fa - 1, slot(i, 3.0), 0.0), (fa, slot(i, 2.2), 1.0), (fa + 10, slot(i), 1.0),
                   (E["freeze"], slot(i), 1.0), (E["freeze"] + 1, slot(i), 0.0),
                   (E["restore"] - 1, slot(i, 3.0), 0.0), (E["restore"], slot(i, 2.2), 1.0), (E["restore"] + 10, slot(i), 1.0)])
        ice = plant("sky"); ice.parent = pans["panL"]
        off = 0.25 if i == 0 else -0.25
        fall0 = E["fall"] + (0 if i == 0 else 4)
        keyseq(ice, [(0, slot(i), 0.0), (E["freeze"], slot(i), 0.0), (E["freeze"] + 1, slot(i), 1.0),
                     (fall0, slot(i), 1.0), (fall0 + 8, (SLOTS[i][0] - 1.6, SLOTS[i][1] - 0.6 + off, 0.4), 1.0),
                     (fall0 + 20, (SLOTS[i][0] - 2.4, SLOTS[i][1] - 0.9 + off, -2.6), 0.6), (fall0 + 22, (SLOTS[i][0] - 2.4, SLOTS[i][1] - 0.9, -2.6), 0.0)])
        PL[nm] = o; PL[nm + "_ice"] = ice
    # ---- houses (right pan)
    HO = {}
    for nm, i in (("h0", 3), ("h1", 4), ("h2", 1)):
        o = house(); o.parent = pans["panR"]; keyseq(o, [(0, slot(i), 1.0)]); HO[nm] = o
    for nm, i, fa, j in (("h3", 0, E["h3_add"], 0), ("h4", 2, E["h4_add"], 1)):
        lit = house(True); lit.parent = pans["panR"]
        keyseq(lit, [(0, slot(i, 3.0), 0.0), (fa - 1, slot(i, 3.0), 0.0), (fa, slot(i, 2.2), 1.0), (fa + 10, slot(i), 1.0),
                     (E["dark"] + 3 * j, slot(i), 1.0), (E["dark"] + 3 * j + 1, slot(i), 0.0),
                     (E["restore"] + 3, slot(i, 3.0), 0.0), (E["restore"] + 4, slot(i, 2.2), 1.0), (E["restore"] + 14, slot(i), 1.0)])
        dk = house(False); dk.parent = pans["panR"]
        lv = E["leave"] + 4 * j
        keyseq(dk, [(0, slot(i), 0.0), (E["dark"] + 3 * j, slot(i), 0.0), (E["dark"] + 3 * j + 1, slot(i), 1.0),
                    (lv, slot(i), 1.0), (lv + 12, slot(i, 2.4), 1.0), (lv + 16, slot(i, 2.8), 0.0)])
        # dark copy lands on the ground (right front) and stays until the restore
        gx = (1.45 + 1.15 * j, -1.25 + 0.3 * j, 0.0)
        gd = house(False)
        keyseq(gd, [(0, (gx[0], gx[1], 3.0), 0.0), (lv + 10, (gx[0], gx[1], 3.0), 0.0), (lv + 11, (gx[0], gx[1], 2.0), 1.0),
                    (lv + 22, gx, 1.0), (E["restore"], gx, 1.0), (E["restore"] + 6, gx, 0.0)])
        HO[nm] = lit; HO[nm + "_dark"] = dk; HO[nm + "_g"] = gd
    # ---- generator wheel (yellow = the thing to track)
    stand = S.box((0.35, 0.35, WC[2]), (0, WC[1] + 0.45, WC[2] / 2), "metal", bevel=0.03)
    S.box((1.6, 1.2, 0.25), (0, WC[1] + 0.45, 0.12), "metal", bevel=0.04)
    wh = S.empty(WC, "wheel")
    rim = S.torus(WR, 0.16, (0, 0, 0), (math.radians(90), 0, 0), "yellow"); rim.parent = wh
    hub = S.cyl(0.36, 0.5, (0, 0, 0), (math.radians(90), 0, 0), "yellow", bevel=0.04); hub.parent = wh
    for s_ in range(6):
        a_ = s_ * math.pi / 3
        sp = S.box((WR * 2 - 0.2, 0.16, 0.2), (0, 0, 0), "yellow", rot=(0, a_, 0), bevel=0.02); sp.parent = wh
    for s_ in range(12):
        a_ = s_ * math.pi / 6
        mg = S.box((0.32, 0.34, 0.2), (WR * 1.0 * math.cos(a_), 0, WR * 1.0 * math.sin(a_)), "navy" if s_ % 2 else "red",
                   rot=(0, -a_, 0), bevel=0.02); mg.parent = wh
    ang = 0.0; w0 = 2 * math.pi * 0.42 / FPS
    for f in range(0, NF + 2):
        if f % 2 == 0 or f == NF + 1:
            wh.rotation_euler = (0, ang, 0); wh.keyframe_insert("rotation_euler", frame=f)
        ang += w0 * FRQ[f]
    linear(wh)
    B["wheel"] = (WC[0], WC[1] - 0.3, WC[2])
    B["wheel_l"] = (WC[0] - WR, WC[1], WC[2])
    # ---- snow during the storm (scenes 4-7), illustrative
    rng = random.Random(9)
    s0, s1 = G(4, 0), G(8, 0)
    for j in range(46):
        fl = S.sphere(0.07, (0, 0, 0), "white", seg_=8)
        x, y = rng.uniform(-7, 7), rng.uniform(-4.5, 3.5); per = int(rng.uniform(2.4, 3.6) * FPS)
        ph = int(rng.uniform(0, per))
        fl.scale = (0.0001,) * 3; fl.keyframe_insert("scale", frame=0); fl.keyframe_insert("scale", frame=s0)
        fl.scale = (1,) * 3; fl.keyframe_insert("scale", frame=s0 + 4); fl.keyframe_insert("scale", frame=s1 - 4)
        fl.scale = (0.0001,) * 3; fl.keyframe_insert("scale", frame=s1)
        f = s0 - ph
        while f < s1 + per:
            fl.location = (x, y, 12.0); fl.keyframe_insert("location", frame=f)
            fl.location = (x + rng.uniform(-0.6, 0.6), y, 0.0); fl.keyframe_insert("location", frame=f + per - 1)
            f += per
        linear(fl)
    B.update({"panL_a": pans["panL"], "panR_a": pans["panR"]})
    B["ground_dark"] = (2.0, -1.4, 1.1)
    # ---- camera
    cam, tgt = S.camera(35); cam.data.clip_end = 120
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), c1=None, lens=35, step=3):
        c1 = c1 or c
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            cc = tuple(lerp(c[i], c1[i], u) for i in range(3))
            S.cam_key(cam, tgt, f, S.orbit_point(cc, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), cc, lens=lens)
    HC = (0.0, 0.0, 5.4)
    orbit(0, G(1) - 1, -6, 4, 19.0, 18.2, 10, 11, c=HC)
    orbit(G(1), G(2) - 1, 8, -6, 10.5, 9.6, 4, 6, c=(0, WC[1], WC[2] - 0.4))
    orbit(G(2), G(3) - 1, 6, -2, 18.2, 17.6, 11, 10, c=HC)
    orbit(G(3), G(4) - 1, -4, 2, 17.6, 18.4, 10, 11, c=HC)
    orbit(G(4), G(5) - 1, -12, -6, 18.6, 17.8, 14, 12, c=HC)
    orbit(G(5), G(6) - 1, -4, 4, 17.4, 16.6, 9, 9, c=(0, 0.4, 5.8))
    orbit(G(6), G(7) - 1, 4, -2, 18.2, 18.6, 11, 11, c=HC)
    orbit(G(7), G(8) - 1, 22, 16, 11.0, 11.8, 8, 9, c=(2.4, -1.0, 1.9))
    orbit(G(8), NF, -2, 6, 18.2, 21.0, 10, 12, c=HC)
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
B_ = B
E_, IMB_, FRQ_ = B["E"], B["IMB"], B["FRQ"]
anchors = {k_: v_ for k_, v_ in B.items() if k_ not in ("E", "IMB", "FRQ")}
anchors["plants"] = (-LB, -0.3, PIV[2] - HANG + 1.3)
anchors["homes"] = (LB, -0.3, PIV[2] - HANG + 1.1)
AN = S.project(anchors, range(0, NF + 1))
# pan anchors follow the tilt: use pan empties + offset in pixel space
def panpt(a, key, up=0):
    x, y, ok = a[key]; return x, y - up, ok

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does the grid keep your lights *on*?")

def L(img, a, key, text, t, t_in, dx=0, dy=-140, hi=False, size=34, up=0):
    x, y, ok = a[key]
    if ok:
        S.label(img, x, y - up, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def note(img, text, y=1265, t=99, t_in=0, size=30):
    u = ease_out(seg(t, t_in, t_in + 0.3))
    if u <= 0: return
    d = ImageDraw.Draw(img, "RGBA")
    d.text((W / 2, y), text, font=S.font("SemiBold", size), fill=(222, 230, 245, int(235 * u)), anchor="mm",
           stroke_width=4, stroke_fill=(5, 16, 36, int(220 * u)))

GX, GY, GR = W - 170, 715, 108
def gauge(img, fi, alpha=1.0, x=None, y=None, r=None):
    """Grid-frequency gauge (illustrative): needle at 12 o'clock = 60; deflects left as frequency falls."""
    x = x or GX; y = y or GY; r = r or GR
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = int(255 * alpha)
    d.ellipse([x - r - 18, y - r - 18, x + r + 18, y + r + 18], fill=(5, 16, 36, int(215 * alpha)))
    d.arc([x - r, y - r, x + r, y + r], 180, 360, fill=(154, 168, 204, a), width=12)
    d.arc([x - r, y - r, x + r, y + r], 180, 225, fill=(245, 154, 35, a), width=12)
    for deg in (180, 225, 270, 315, 360):
        rr = math.radians(deg); d.line([(x + (r - 20) * math.cos(rr), y + (r - 20) * math.sin(rr)), (x + (r + 6) * math.cos(rr), y + (r + 6) * math.sin(rr))], fill=(244, 246, 251, a), width=4)
    fr = float(FRQ_[min(fi, len(FRQ_) - 1)])
    dev = max(-1.0, min(0.35, (1 - fr) / 0.45))          # 0 = on 60; 1 = deep orange
    ang = math.radians(270 - 85 * dev)
    col = (245, 154, 35) if dev > 0.5 else (248, 214, 7)
    d.line([(x, y), (x + (r - 14) * math.cos(ang), y + (r - 14) * math.sin(ang))], fill=col + (a,), width=10)
    d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=col + (a,))
    d.text((x, y - r - 2 - 30), "60", font=S.font("Black", 44), fill=(248, 214, 7, a), anchor="mm",
           stroke_width=5, stroke_fill=(5, 16, 36, a))
    d.text((x, y + 48), "FREQUENCY", font=S.font("ExtraBold", 24), fill=(244, 246, 251, a), anchor="mm")
    img.paste(lay, (0, 0), lay)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k not in (1, 7):
        gauge(img, fi)
    NY = 488
    if k == 0:
        S.title(img, COVER_TITLE, 99, 0, y=300, size=92, maxw=980, max_lines=3)
        S.tag(img, 60, 520, "ILLUSTRATIVE", alpha=ease(seg(t, 0.4, 0.8)))
        L(img, a, "plants", "POWER PLANTS", t, 0, dx=60, dy=-230, size=40)
        L(img, a, "homes", "HOMES", t, 0, dx=-40, dy=-170, size=40, hi=True)
    elif k == 1:
        S.title(img, "It watches *one number*", t, 0)
        L(img, a, "wheel_l", "GENERATORS SPIN IN SYNC", t, 0.5, dx=200, dy=-260, size=34)
        if t >= cue(1, 1):
            S.big_number(img, "60", W / 2, 1180, t, cue(1, 1), size=220)
        if t >= cue(1, 1) + 0.3:
            note(img, "CYCLES A SECOND · 60 Hz", y=1305, t=t, t_in=cue(1, 1) + 0.3, size=44)
        note(img, "U.S. grid frequency · NREL, 2020", y=NY, t=t, t_in=0.3, size=28)
    elif k == 2:
        S.title(img, "Use more, the *60 dips*", t, 0)
        S.tag(img, 60, 520, "ILLUSTRATIVE")
        L(img, a, "homes", "MORE DEMAND", t, 0.3, dx=-60, dy=-170, size=38, hi=True)
        if t >= cue(2, 3):
            L(img, a, "wheel_l", "SLOWING", t, cue(2, 3), dx=-40, dy=-150, size=36)
    elif k == 3:
        S.title(img, "Operators *rebalance*", t, 0)
        L(img, a, "plants", "+ POWER", t, cue(3, 1), dx=60, dy=-230, size=40, hi=True)
        if t >= cue(3, 2): L(img, a, "homes", "OR − DEMAND", t, cue(3, 2), dx=-60, dy=-170, size=38)
        note(img, "60+ grid operators (balancing authorities) in the U.S. · DOE", y=NY, t=t, t_in=0.4, size=28)
    elif k == 4:
        S.title(img, "Feb. 2021: *Texas freezes*", t, 0)
        S.tag(img, 60, 560, "ILLUSTRATIVE")
        if t >= cue(4, 2): L(img, a, "plants", "ALMOST HALF OF SUPPLY OFFLINE", t, cue(4, 2), dx=230, dy=-250, size=32, hi=True)
        note(img, "Texas grid (ERCOT) · Utility Dive; S&P Global, Feb. 2021", y=NY, t=t, t_in=0.4, size=27)
    elif k == 5:
        S.title(img, "Minutes from *collapse*", t, 0)
        S.tag(img, 60, 520, "ILLUSTRATIVE")
        if t >= cue(5, 1): S.big_number(img, "MINUTES", W / 2, 1010, t, cue(5, 1), size=130)
        if t >= cue(5, 2): note(img, "Too-low frequency makes plants trip off · then-ERCOT CEO, 2021", y=NY, t=t, t_in=cue(5, 2), size=27)
    elif k == 6:
        S.title(img, "Cut power *on purpose*", t, 0)
        if t < cue(6, 2): L(img, a, "homes", "ROLLING BLACKOUTS", t, cue(6, 1), dx=-160, dy=-170, size=36, hi=True)
        if t >= cue(6, 2): S.big_number(img, "20,000 MW", W / 2, 1010, t, cue(6, 2), size=120)
        if t >= cue(6, 2): note(img, "Largest controlled load shed in U.S. history · FERC", y=NY, t=t, t_in=cue(6, 2), size=28)
    elif k == 7:
        S.title(img, "Millions in the *dark*", t, 0)
        L(img, a, "ground_dark", "4.5 MILLION+ LOST POWER", t, 0.3, dx=-200, dy=-230, size=36, hi=True)
        note(img, "Some for days · FERC, Nov. 2021", y=NY, t=t, t_in=0.4, size=28)
        if t >= cue(7, 2): note(img, "Full blackout: \u201cextraordinarily difficult to bring back\u201d · then-ERCOT CEO", y=NY + 42, t=t, t_in=cue(7, 2), size=25)
    elif k == 8:
        S.title(img, "Rolling blackouts *protect the 60*", t, 0)
        L(img, a, "wheel_l", "BACK TO 60", t, 0.5, dx=-40, dy=-150, size=34, hi=True)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img


def cover_from(png):
    img = S.composite(BG, png)
    S.title(img, COVER_TITLE, 99, 0, y=300, size=92, maxw=980, max_lines=3)
    gauge(img, 0)
    L(img, AN[0], "plants", "POWER PLANTS", 99, 0, dx=60, dy=-230, size=40)
    L(img, AN[0], "homes", "HOMES", 99, 0, dx=-40, dy=-170, size=40, hi=True)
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
E_ = B_["E"]
pf = lambda f: f / FPS
cues += [{"t": pf(E_["h3_add"] + 9), "sound": "pop", "gain_db": -8}, {"t": pf(E_["p3_add"] + 9), "sound": "pop", "gain_db": -8},
         {"t": START[1] + cue(1, 1), "sound": "stamp", "gain_db": -9},
         {"t": pf(E_["h4_add"] + 9), "sound": "pop", "gain_db": -8}, {"t": START[2] + cue(2, 3), "sound": "riser", "gain_db": -12},
         {"t": pf(E_["p4_add"] + 9), "sound": "pop", "gain_db": -8}, {"t": START[3] + cue(3, 3), "sound": "chime", "gain_db": -12},
         {"t": pf(E_["freeze"]), "sound": "crack", "gain_db": -8}, {"t": pf(E_["fall"] + 18), "sound": "thump", "gain_db": -7},
         {"t": START[5] + cue(5, 1), "sound": "tick", "gain_db": -9}, {"t": START[5] + cue(5, 1) + 0.5, "sound": "tick", "gain_db": -9},
         {"t": START[5] + cue(5, 2), "sound": "riser", "gain_db": -10},
         {"t": pf(E_["dark"]), "sound": "beep", "gain_db": -12}, {"t": START[6] + cue(6, 2), "sound": "stamp", "gain_db": -8},
         {"t": START[7] + 0.2, "sound": "thump", "gain_db": -10},
         {"t": pf(E_["restore"] + 10), "sound": "pop", "gain_db": -8}, {"t": START[8] + cue(8, 1), "sound": "chime", "gain_db": -9}]
fx = SFX.build_track(cues, TOTAL + 1); mix[: len(fx)] += fx[: n]
mus = SPEC.get("music")
if mus:
    bed = SFX.music_bed(TOTAL + 1, seed=17, peak_db=mus.get("peak_db", -30), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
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


