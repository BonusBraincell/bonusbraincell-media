#!/usr/bin/env python3
"""BB-20261219-049 Why is a $60M jackpot only $25.3M in cash? (slot A, 2026-12-19). Built on templates/studio3d (plumbing via BB-20261217-045).
To-scale money stacks ($60M jackpot vs $25.3M cash), cash -> securities box -> 30 to-scale payment columns (+5%/yr), labeled 4% coin example, rates-up stretch, savings/bonds.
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

XB, XC, XD = 60.0, 120.0, 180.0          # timeline stage, coin stage, savings/bonds stage (hero at 0)
Y_, W_, O_, G_ = "yellow", "white", "orange", "green"
BW, BDp, BH = 1.9, 1.0, 0.10              # money bundle footprint and height ($1M each)
GAP = 0.012
JX, CX = -1.35, 1.35                      # hero stack x positions
KH = 1.15                                 # timeline: units per $1M
PAYS = [60.0 / sum(1.05 ** j for j in range(30)) * 1.05 ** j for j in range(30)]

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

def bundle(par, z, h, color):
    b = S.box((BW, BDp, h), (0, 0, z + h / 2), color, bevel=0.015); b.parent = par
    if h > 0.05:
        band = S.box((0.34, BDp + 0.02, h + 0.01), (0, 0, z + h / 2), W_, bevel=0.005); band.parent = par
    return b

def stack(x, y, amount, color, name):
    par = S.empty((x, y, 0), name)
    n = int(amount); z = 0.0
    for _ in range(n):
        bundle(par, z, BH, color); z += BH + GAP
    frac = amount - n
    if frac > 0.01:
        bundle(par, z, BH * frac, color); z += BH * frac
    return par, z

def build():
    S.reset()
    B = {}
    for x in (0.0, XB, XC, XD):
        S.ground(24, 0, "ground").location = (x, 0, 0)
    # ================= hero (scenes 0, 1, 2, 9)
    pl = S.box((6.4, 2.6, 0.25), (0, 0, 0.125), "metal", bevel=0.04)
    jp, jz = stack(JX, 0, 60, G_, "jack")
    cp, cz = stack(CX, 0, 25.3, Y_, "cash")
    for o in (jp, cp):
        for c in o.children: c.location.z += 0.25
    # scene 2: cash slides forward, jackpot moves back
    S.key(cp, 0, loc=(CX, 0, 0)); S.key(cp, G(2, 0), loc=(CX, 0, 0)); S.key(cp, G(2, 0, 0.6), loc=(CX + 0.2, -1.5, 0))
    S.key(cp, G(3) - 2, loc=(CX + 0.2, -1.5, 0)); S.key(cp, G(3) - 1, loc=(CX, 0, 0))
    S.key(jp, 0, loc=(JX, 0, 0)); S.key(jp, G(2, 0), loc=(JX, 0, 0)); S.key(jp, G(2, 0, 0.6), loc=(JX - 0.3, 1.8, 0))
    S.key(jp, G(3) - 2, loc=(JX - 0.3, 1.8, 0)); S.key(jp, G(3) - 1, loc=(JX, 0, 0))
    # scene 1: curved "time" path from cash top to jackpot top
    pts = [(CX, -0.6, cz + 0.45 + 0.3 * j / 10 + 2.6 * math.sin(math.pi * j / 20)) if False else
           (lerp(CX, JX, j / 20), -0.6, lerp(cz + 0.55, jz + 0.55, j / 20) + 1.2 * math.sin(math.pi * j / 20)) for j in range(21)]
    tp = S.tube(pts, r=0.07, color=Y_, name="timepath"); S.grow(tp, G(1, 1, -0.1), G(1, 2, 0.4))
    vis(tp, G(1) - 1, G(2) - 1, d=1)
    hd = S.cone(0.2, 0, 0.42, (JX + 0.05, -0.6, jz + 0.6), rot=(math.radians(180) - 0.5, 0, 0), color=Y_)
    hd.rotation_euler = (0, math.radians(-150), 0)
    vis(hd, G(1, 2, 0.35), G(2) - 1, d=3)
    # scene 9: equals sign between the stacks
    eq = S.empty((0, -0.7, 2.0), "eq")
    for dz in (0.22, -0.22):
        e_ = S.box((0.9, 0.25, 0.2), (0, 0, dz), Y_, bevel=0.04); e_.parent = eq
    vis(eq, G(9, 0, 0.3), None, d=6)
    B.update({"jack": (JX - BW / 2, -0.5, jz * 0.82 + 0.25), "cash": (CX + BW / 2, -0.5, cz * 0.75 + 0.25),
              "jack_top": (JX, -0.5, jz + 0.35), "cash_top": (CX, -0.5, cz + 0.35),
              "cash_fwd": (CX + 0.2 + BW / 2, -2.0, cz * 0.7 + 0.25), "eq": (0, -0.7, 2.6)})
    # ================= timeline stage (scenes 3, 4, 7)
    bx, bz = XB - 3.6, 1.1
    vault = S.box((2.6, 2.2, 2.2), (bx, 0, bz), "navy", bevel=0.08)
    S.box((1.6, 0.3, 0.1), (bx, -0.4, bz + 1.12), "dark", bevel=0.02)          # slot
    S.box((2.7, 2.3, 0.14), (bx, 0, bz + 1.05), "blue", bevel=0.03)             # lid band
    c2, c2z = stack(bx - 3.1, 0, 25.3, Y_, "cash2")
    f_in = G(3, 1, 0.0)
    S.key(c2, 0, loc=(bx - 3.1, 0, 0), scale=1.0); S.key(c2, f_in, loc=(bx - 3.1, 0, 0), scale=1.0)
    S.key(c2, f_in + 14, loc=(bx, 0, 2.3), scale=(0.7, 0.7, 0.7)); S.key(c2, f_in + 22, loc=(bx, 0, 0.6), scale=(0.6, 0.6, 0.02))
    S.key(c2, f_in + 23, scale=(0.0001,) * 3, loc=(bx, 0, 0.6))
    # same cash reappears for scene 7
    # interest coins dripping into the slot (scenes 3-4)
    def coinpath(rng):
        x0 = bx + rng.uniform(-0.5, 0.5)
        return [(x0 + rng.uniform(-1.5, 1.5), -0.4, bz + 4.2), (x0, -0.4, bz + 2.0), (bx, -0.4, bz + 1.0)]
    stream(coinpath, G(3, 2, -0.1), G(5) - 15, 6, 18, r=0.16, color=G_, seed=3)
    # 30 payment columns (to scale, KH per $1M)
    x0, sp, cw = XB - 1.7, 0.39, 0.30
    t_a, t_b = G(4, 0, 0.1), G(4, 3, -0.15)
    COLF = []
    for j, v in enumerate(PAYS):
        par = S.empty((x0 + sp * j, 0, 0), f"col{j}")
        col = S.box((cw, 0.7, v * KH), (0, 0, v * KH / 2), Y_ if j in (0, 29) else G_, bevel=0.02); col.parent = par
        f = int(lerp(t_a, t_b, j / 29)); COLF.append(f)
        S.key(par, 0, scale=(1, 1, 0.0001)); S.key(par, f, scale=(1, 1, 0.0001)); S.key(par, f + 8, scale=(1, 1, 1))
        S.key(par, G(7, 1, -0.1), scale=(1, 1, 1)); S.key(par, G(7, 2, 0.3), scale=(1, 1, 1.22))   # rates up (illustrative)
    B["COLF"] = COLF
    rail = S.box((sp * 29 + 0.8, 0.12, 0.06), (x0 + sp * 14.5, -0.55, 0.03), W_, bevel=0.01)
    vis(rail, t_a - 2, None, d=4)
    ra = S.arrow(3.0, 0.16, "red", (bx - 0.4, -0.2, 2.3), (0, 0, 0), name="rates")
    vis(ra, G(7, 0, 0.1), None, d=6)
    B.update({"vault": (bx - 1.3, -1.1, bz + 0.6), "cash2": (bx - 3.1 + BW / 2, -0.5, c2z * 0.6),
              "col0": (x0, -0.4, PAYS[0] * KH + 0.1), "col29": (x0 + sp * 29, -0.4, PAYS[29] * KH + 0.1),
              "coins": (bx + 0.6, -0.4, bz + 2.6), "rates": (bx - 0.4, -0.2, 5.0), "cash3": (bx - 0.6, -1.1, 1.0),
              "col29b": (x0 + sp * 29, -0.4, PAYS[29] * KH * 1.22 + 0.1)})
    # ================= coin stage (scenes 5, 6)
    CR, CH = 0.75, 0.16
    def coins(x, n, color, f_show=0, f_hide=None):
        par = S.empty((x, 0, 0), "coins")
        for j in range(n):
            c = S.cyl(CR, CH * 0.92, (0, 0, CH / 2 + CH * j), color=color, bevel=0.02); c.parent = par
        vis(par, f_show, f_hide, d=5)
        return par
    lx, rx = XC - 1.6, XC + 1.6
    coins(lx, 10, Y_)                                       # $100 (10 coins of $10)
    # scene 5: interest coins drop onto the TODAY stack, then go away
    for j in range(3):
        c = S.cyl(CR * 0.9, CH * 0.5, (lx, 0, 6), color=G_, bevel=0.01)
        f = G(5, 2, -0.2) + 7 * j; ztop = CH * 10 + CH * 0.25 + CH * 0.5 * j
        S.key(c, 0, loc=(lx, 0, 6), scale=0.0001); S.key(c, f - 1, loc=(lx, 0, 6), scale=0.0001)
        S.key(c, f, loc=(lx, 0, 4.5), scale=1.0); S.key(c, f + 8, loc=(lx, 0, ztop), scale=1.0)
        S.key(c, G(6) - 2, loc=(lx, 0, ztop), scale=1.0); S.key(c, G(6) - 1, scale=0.0001)
    # scene 6: NEXT YEAR stack = 10 yellow + 0.4 green ($104)
    r6 = coins(rx, 10, Y_, G(6, 1, -0.1))
    extra = S.cyl(CR, CH * 0.4, (rx, 0, CH * 10 + CH * 0.2), color=G_, bevel=0.01)
    vis(extra, G(6, 2, -0.1), None, d=5)
    fwd = S.tube([(lx + 0.4, -0.9, 2.3), (XC, -0.9, 2.9), (rx - 0.4, -0.9, 2.3)], r=0.06, color=G_, name="fwd")
    S.grow(fwd, G(6, 1, 0.0), G(6, 2, 0.0)); vis(fwd, G(6, 1, -0.1), None, d=1)
    back_ = S.tube([(rx - 0.4, -1.0, 0.9), (XC, -1.0, 0.45), (lx + 0.4, -1.0, 0.9)], r=0.07, color=Y_, name="back")
    S.grow(back_, G(6, 3, 0.0), G(6, 4, 0.2)); vis(back_, G(6, 3, -0.1), None, d=1)
    B.update({"today": (lx - CR, -0.4, CH * 7), "next": (rx + CR, -0.4, CH * 7), "today_top": (lx, -0.3, CH * 11 + 0.2),
              "fwd": (XC, -0.9, 3.0), "back": (XC, -1.0, 0.4), "next_top": (rx, -0.3, CH * 11 + 0.2)})
    # ================= savings + bonds stage (scene 8)
    pig = S.empty((XD - 2.4, 0, 1.1), "pig")
    body = S.sphere(1.0, (0, 0, 0), "orange", scale=(1.25, 0.95, 0.95)); body.parent = pig
    sn = S.cyl(0.32, 0.35, (0, -1.15, -0.05), rot=(math.radians(90), 0, 0), color="orange"); sn.parent = pig
    for sx in (-0.12, 0.12):
        nh = S.cyl(0.06, 0.05, (sx, -1.33, -0.05), rot=(math.radians(90), 0, 0), color="dark"); nh.parent = pig
        ey = S.sphere(0.08, (sx * 3.2, -0.88, 0.32), "dark"); ey.parent = pig
    for (lx_, ly_) in ((-0.6, -0.4), (0.6, -0.4), (-0.6, 0.4), (0.6, 0.4)):
        lg = S.cyl(0.2, 0.5, (lx_, ly_, -0.85), color="orange"); lg.parent = pig
    for sx in (-0.45, 0.45):
        ear = S.cone(0.25, 0, 0.4, (sx, -0.45, 0.85), color="orange"); ear.parent = pig
    slot = S.box((0.7, 0.12, 0.05), (0, 0, 0.95), "dark"); slot.parent = pig
    S.key(pig, 0, loc=(XD - 6, 0, 1.1)); S.key(pig, G(8, 0), loc=(XD - 6, 0, 1.1)); S.key(pig, G(8, 0, 0.5), loc=(XD - 2.4, 0, 1.1))
    bond = S.empty((XD + 2.0, 0, 1.5), "bond")
    pg = S.box((2.2, 0.08, 2.8), (0, 0, 0), W_, bevel=0.02); pg.parent = bond
    for dz in (1.05, -1.05):
        st_ = S.box((2.0, 0.1, 0.12), (0, -0.02, dz), "navy", bevel=0.01); st_.parent = bond
    for dz in (0.5, 0.2, -0.1, -0.4):
        ln = S.box((1.4, 0.1, 0.06), (0, -0.02, dz), "metal", bevel=0.01); ln.parent = bond
    seal = S.cyl(0.32, 0.1, (0.55, -0.06, -0.75), rot=(math.radians(90), 0, 0), color=Y_); seal.parent = bond
    bond.rotation_euler = (0, 0, math.radians(-12))
    S.key(bond, 0, loc=(XD + 6, 0, 1.5)); S.key(bond, G(8, 0, 0.3), loc=(XD + 6, 0, 1.5)); S.key(bond, G(8, 1), loc=(XD + 2.0, 0, 1.5))
    mid = coins(XD, 10, Y_)
    B.update({"pig": (XD - 2.4, -1.0, 2.2), "bond": (XD + 2.0, -0.2, 3.0)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 45
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            S.cam_key(cam, tgt, f, S.orbit_point(c, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), c, lens=lens)
    TLc = (XB + 2.6, 0, 1.6)
    orbit(0, G(1) - 1, -8, -2, 13.6, 13.0, 4, 6, c=(0.0, 0, 4.9))
    orbit(G(1), G(2) - 1, 4, -4, 16.5, 16.0, 10, 12, c=(0.0, 0, 4.6))
    orbit(G(2), G(3) - 1, -14, -6, 11.0, 10.0, 10, 12, c=(CX, -1.0, 2.2))
    orbit(G(3), G(4) - 1, -10, -2, 12.5, 12.0, 12, 14, c=(XB - 5.0, 0, 2.2))
    orbit(G(4), G(5) - 1, -62, -50, 12.5, 14.0, 14, 18, c=TLc)
    orbit(G(5), G(6) - 1, -10, -2, 9.0, 8.5, 12, 14, c=(XC - 1.6, 0, 1.4))
    orbit(G(6), G(7) - 1, -4, 4, 11.0, 11.6, 12, 14, c=(XC, 0, 1.5))
    orbit(G(7), G(8) - 1, -50, -58, 15.0, 15.5, 14, 16, c=(XB - 0.6, -0.8, 2.6))
    orbit(G(8), G(9) - 1, -4, 4, 13.5, 13.0, 12, 14, c=(XD, 0, 1.6))
    orbit(G(9), NF, 4, 16, 15.5, 18.0, 8, 14, c=(0.0, 0, 4.4))
    CUTS[:] = [G(k) - 1 for k in range(1, 10)]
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
anchors = {k_: v_ for k_, v_ in B.items() if k_ != "COLF"}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Why is a $60M jackpot only *$25.3M* cash?")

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
        S.title(img, COVER_TITLE, 99, 0, y=300, size=96, maxw=1000, max_lines=3)
        cover_labels(img, a, t, video=True)
    elif k == 1:
        S.title(img, "Same prize, *two clocks*", t, 0)
        L(img, a, "cash_top", "NOW", t, cue(1, 2) - 0.1, dx=120, dy=-60, hi=True, size=44)
        L(img, a, "jack_top", "LATER", t, cue(1, 2) + 0.2, dx=-60, dy=-110, size=44)
        S.tag(img, 60, 1300, "TO SCALE · $1M PER BUNDLE")
    elif k == 2:
        S.title(img, "The *cash* is what's in the pool", t, 0)
        L(img, a, "cash_fwd", "$25.3M ON HAND", t, 0.6, dx=-60, dy=-330, hi=True, size=40)
        note(img, "Powerball FAQ: cash value = money needed in the prize pool", y=1285, t=t, t_in=cue(2, 1), size=28)
    elif k == 3:
        S.title(img, "Cash buys *securities*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "vault", "SECURITIES", t, cue(3, 1), dx=-40, dy=170, size=40)
        if t < cue(3, 1) + 0.4: L(img, a, "cash2", "$25.3M CASH", t, 0.2, dx=60, dy=-260, hi=True, size=38)
        L(img, a, "coins", "INTEREST", t, cue(3, 2) + 0.2, dx=170, dy=-120, size=38)
    elif k == 4:
        S.title(img, "30 payments, *+5% a year*", t, 0)
        S.tag(img, 60, 470, "TO SCALE · OUR MATH FROM POWERBALL'S RULES", size=28)
        L(img, a, "col0", "YEAR 0  ~$0.90M", t, cue(4, 0) + 0.2, dx=-60, dy=-230, size=34)
        L(img, a, "col29", "YEAR 29  ~$3.72M", t, cue(4, 2), dx=-250, dy=300, hi=True, size=34)
        n_up = sum(1 for f in B_["COLF"] if fi >= f + 4)
        if n_up:
            tot = sum(PAYS[:n_up])
            S.big_number(img, f"TOTAL ${tot:.1f}M" if n_up < 30 else "TOTAL $60M", W / 2, 600, 99, 0, size=104)
    elif k == 5:
        S.title(img, "The *time value* of money", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "today", "TODAY", t, 0.3, dx=-120, dy=-60, hi=True, size=42)
        L(img, a, "today_top", "+ INTEREST", t, cue(5, 2), dx=170, dy=-150, size=38)
    elif k == 6:
        S.title(img, "Example: *4%* a year", t, 0)
        S.tag(img, 60, 470, "EXAMPLE NUMBERS")
        L(img, a, "today", "$100 TODAY", t, cue(6, 1) - 0.2, dx=-60, dy=-330, hi=True, size=38)
        if t >= cue(6, 2) - 0.1: L(img, a, "next", "$104 NEXT YEAR", t, cue(6, 2) - 0.1, dx=40, dy=-330, size=38)
        if t >= cue(6, 3): S.big_number(img, "$104 LATER = $100 NOW", W / 2, 1265, t, cue(6, 3) + 0.2, size=74)
    elif k == 7:
        S.title(img, "Rates up, *jackpot up*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "rates", "INTEREST RATES UP", t, 0.3, dx=60, dy=-120, size=36)
        if t >= cue(7, 1) - 0.1: L(img, a, "cash3", "SAME CASH INSIDE", t, cue(7, 1) - 0.1, dx=60, dy=-230, hi=True, size=36)
        if t >= cue(7, 2) - 0.2: L(img, a, "col29b", "BIGGER PAYMENTS", t, cue(7, 2) - 0.2, dx=-150, dy=-150, size=36)
        note(img, "Powerball FAQ: higher rates, higher advertised prize", y=1285, t=t, t_in=cue(7, 1), size=28)
    elif k == 8:
        S.title(img, "Same math: *savings, bonds*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "pig", "SAVINGS", t, 0.5, dx=-40, dy=-200, size=40)
        L(img, a, "bond", "BONDS", t, cue(8, 0) + 0.8, dx=60, dy=-170, size=40)
    elif k == 9:
        S.title(img, "60 later = *25.3 now*", t, 0, size=96)
        L(img, a, "jack_top", "$60M LATER", t, 0.2, dx=-120, dy=-50, size=40)
        L(img, a, "cash_top", "$25.3M NOW", t, 0.3, dx=140, dy=-60, hi=True, size=40)
        note(img, "Educational only, not financial advice.", y=1335, t=t, t_in=0.3, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_labels(img, a, t, video=False):
    L(img, a, "jack", "JACKPOT $60M", t, 0, dx=-90, dy=-120, size=44)
    L(img, a, "cash", "CASH $25.3M", t, 0, dx=40, dy=-260, hi=True, size=44)
    S.tag(img, 560 if video else 60, 640 if video else 1585, "TO SCALE · $1M PER BUNDLE", size=30)
    note(img, "Powerball.com estimate, Dec. 19, 2026 · before taxes", y=1335 if video else 1655, t=t, t_in=0, size=28)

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
cues += [{"t": START[0] + cue(0, 3), "sound": "stamp", "gain_db": -9},
         {"t": G(1, 1) / FPS, "sound": "swoosh_up", "gain_db": -9},
         {"t": G(2, 0, 0.2) / FPS, "sound": "thump", "gain_db": -9},
         {"t": G(3, 1, 0.4) / FPS, "sound": "paper", "gain_db": -8}, {"t": G(3, 1, 0.75) / FPS, "sound": "thump", "gain_db": -8}]
cues += [{"t": (f + 4) / FPS, "sound": "tick", "gain_db": -16} for f in B_["COLF"][::3]]
cues += [{"t": G(4, 3) / FPS, "sound": "register", "gain_db": -8},
         {"t": G(5, 2) / FPS, "sound": "clink", "gain_db": -9}, {"t": G(5, 2, 0.25) / FPS, "sound": "clink", "gain_db": -10},
         {"t": G(6, 2) / FPS, "sound": "pop", "gain_db": -8}, {"t": G(6, 3, 0.2) / FPS, "sound": "swoosh_up", "gain_db": -10},
         {"t": G(7, 1) / FPS, "sound": "riser", "gain_db": -10},
         {"t": G(8, 0, 0.4) / FPS, "sound": "pop", "gain_db": -8}, {"t": G(8, 1) / FPS, "sound": "paper", "gain_db": -9},
         {"t": G(9, 0, 0.4) / FPS, "sound": "chime", "gain_db": -9}]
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


