#!/usr/bin/env python3
"""BB-20261217-045 What does a leveraged buyout actually do? (slot A, 2026-12-17). Built on templates/studio3d (plumbing via BB-20261216-043).
Company building + $10M loan bricks: loan lands on the company, company cash pays it down, same-price exit ($30M -> $70M), fixed payments vs falling sales, EA $55B/$20B.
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

XT, XE = 60.0, 120.0                     # brick tower stage, EA stage (hero building at 0)
BX, BZ = -0.7, 2.8                       # building center x, roof height
TX = 2.3                                 # hero tower x
BS, BH = 1.3, 0.40                       # hero brick size / height
Y_, BL_, W_, O_, G_ = "yellow", "blue", "white", "orange", "green"

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

def building(x, y=0.0):
    par = S.empty((x, y, 0), "bldg")
    body = S.box((3.0, 2.4, BZ), (0, 0, BZ / 2), W_, bevel=0.05); body.parent = par
    cap = S.box((3.15, 2.55, 0.12), (0, 0, BZ - 0.02), "metal", bevel=0.02); cap.parent = par
    for r_ in range(3):
        for c_ in range(4):
            if r_ == 0 and c_ in (1, 2):
                continue
            w = S.box((0.42, 0.06, 0.42), (-1.05 + 0.7 * c_, -1.21, 0.55 + 0.75 * r_), "navy", bevel=0.01); w.parent = par
    dr = S.box((0.8, 0.07, 0.9), (0, -1.21, 0.45), "dark", bevel=0.01); dr.parent = par
    return par

def build():
    S.reset()
    B = {}
    for x in (0.0, XT, XE):
        S.ground(24, 0, "ground").location = (x, 0, 0)
    # ================= hero: building + price tower (scenes 0, 1, 4, 5, 7, 9)
    building(BX)
    zt = lambda k: BH / 2 + (BH + 0.03) * k
    f_mv = G(1, 0, 0.15)
    roof = []
    for k in range(10):
        col = BL_ if k < 7 else Y_
        b = S.box((BS, BS, BH), (0, 0, 0), col, bevel=0.03)
        if k < 7:   # loan brick: tower -> roof (arc), later paid down
            p0 = (TX, 0, zt(k)); p2 = (BX, 0, BZ + 0.06 + zt(k)); p1 = ((TX + BX) / 2, 0, max(p0[2], p2[2]) + 1.3)
            fa = f_mv + 2 * k; fb = fa + 16
            S.key(b, 0, loc=p0); S.key(b, fa, loc=p0); S.key(b, (fa + fb) // 2, loc=p1); S.key(b, fb, loc=p2)
            roof.append(b)
        else:       # fund brick: drops beside the building after the loan bricks leave
            p0 = (TX, 0, zt(k)); p2 = (TX + 0.1, -0.3, zt(k - 7))
            fa = f_mv + 18 + 2 * (k - 7); fb = fa + 12
            S.key(b, 0, loc=p0); S.key(b, fa, loc=p0); S.key(b, fb, loc=p2)
    # pay-down: top roof bricks vanish one by one (7 -> 3) across scenes 4-5
    t0, t1 = G(4, 0, 0.6), G(5, 2, 0.3)
    PAY = [int(lerp(t0, t1, j / 3)) for j in range(4)]
    for j, f in enumerate(PAY):
        b = roof[6 - j]
        S.key(b, 0, scale=1.0); S.key(b, f - 3, scale=1.0); S.key(b, f + 1, scale=1.18); S.key(b, f + 6, scale=0.0001)
    B["PAY"] = PAY
    # coins: building door -> roof loan stack (scenes 4-5)
    def cpath(rng):
        x0 = BX + rng.uniform(-0.25, 0.25)
        return [(x0, -1.45, 0.4), (x0 + 0.1, -1.6, 1.6), (BX + rng.uniform(-0.2, 0.2), -0.95, BZ + 1.0)]
    stream(cpath, G(4, 0, 0.1), G(5, 2, 0.5), 5, 22, r=0.16, color=G_, seed=4)
    # catch (scene 7): green sales arrow in (shrinks), orange loan-payment arrow out (fixed)
    ga = S.arrow(1.4, 0.22, G_, (BX - 2.95, -0.6, 1.3), (0, math.radians(90), 0), name="sales")
    S.key(ga, 0, scale=0.0001); S.key(ga, G(7) - 1, scale=0.0001); S.key(ga, G(7, 0, 0.2), scale=1.0)
    S.key(ga, G(7, 1, 0.1), scale=1.0); S.key(ga, G(7, 2, 0.4), scale=(0.4, 0.4, 0.4)); S.key(ga, G(8) - 2, scale=(0.4, 0.4, 0.4)); S.key(ga, G(8), scale=0.0001)
    oa = S.arrow(1.4, 0.22, O_, (BX + 1.65, -0.6, 2.25), (0, math.radians(90), 0), name="pay")
    S.key(oa, 0, scale=0.0001); S.key(oa, G(7) - 1, scale=0.0001); S.key(oa, G(7, 1, 0.2), scale=1.0); S.key(oa, G(8) - 2, scale=1.0); S.key(oa, G(8), scale=0.0001)
    B.update({"tower_blue": (TX, -0.7, zt(3)), "tower_yel": (TX, -0.7, zt(8.5)), "roof": (BX, -0.7, BZ + 0.9),
              "roof_top": (BX, 0, BZ + 3.2), "fund": (TX + 0.1, -1.0, zt(1)), "door": (BX, -1.3, 0.5),
              "sales": (BX - 2.4, -0.6, 1.3), "pay": (BX + 2.4, -0.6, 2.25)})
    # ================= tower stage: 10 bricks, $10M each (scenes 2, 3, 6)
    TB, TH = 2.0, 0.52
    zz = lambda k: TH / 2 + (TH + 0.04) * k
    for k in range(10):
        gb = S.box((TB * 0.99, TB * 0.99, TH * 0.99), (XT, 0, zz(k)), "metal", bevel=0.04)
        fg = G(2, 0, 0.25 + 0.05 * k)
        fo = G(2, 3, -0.1 + 0.09 * k) if k < 7 else G(2, 2, -0.1 + 0.12 * (k - 7))
        S.key(gb, 0, scale=0.0001); S.key(gb, fg, scale=0.0001); S.key(gb, fg + 4, scale=1.0); S.key(gb, fo + 2, scale=1.0); S.key(gb, fo + 3, scale=0.0001)
        # order: scene 2 fund (yellow) bricks are the top 3; lenders' 7 at the bottom
        if k < 7:
            b = S.box((TB, TB, TH), (XT, 0, zz(k)), BL_, bevel=0.04)
            f_in = G(2, 3, -0.1 + 0.09 * k)
            S.key(b, 0, scale=0.0001); S.key(b, f_in, scale=0.0001); S.key(b, f_in + 5, scale=1.0)
            if 3 <= k:  # scene 6: bricks 3..6 turn yellow (loan paid down 70 -> 30)
                S.key(b, G(6, 0, 0.6) + 6 * (k - 3), scale=1.0); S.key(b, G(6, 0, 0.6) + 6 * (k - 3) + 4, scale=0.0001)
                y2 = S.box((TB, TB, TH), (XT, 0, zz(k)), Y_, bevel=0.04)
                fy = G(6, 0, 0.6) + 6 * (k - 3) + 2
                S.key(y2, 0, scale=0.0001); S.key(y2, fy, scale=0.0001); S.key(y2, fy + 5, scale=1.0)
        else:
            b = S.box((TB, TB, TH), (XT, 0, zz(k)), Y_, bevel=0.04)
            f_in = G(2, 2, -0.1 + 0.12 * (k - 7))
            S.key(b, 0, scale=0.0001); S.key(b, f_in, scale=0.0001); S.key(b, f_in + 5, scale=1.0)
    # bracket 60-90% (scene 3): yellow tube on the left of the tower
    x_b = XT - TB / 2 - 0.45; z60, z90 = (TH + 0.04) * 6, (TH + 0.04) * 9
    br = S.tube([(x_b + 0.3, -0.2, z60), (x_b, -0.2, z60), (x_b, -0.2, z90), (x_b + 0.3, -0.2, z90)], r=0.07, color=Y_, name="br")
    S.grow(br, G(3, 2, -0.2), G(3, 2, 0.5))
    vis(br, 0, G(4) - 1, d=1)
    B.update({"t_fund": (XT + TB / 2, -TB / 2, zz(8)), "t_lend": (XT + TB / 2, -TB / 2, zz(3)),
              "t_top": (XT, 0, zz(9) + TH / 2), "t_br": (x_b, -0.2, (z60 + z90) / 2),
              "t_left": (XT - TB / 2, -TB / 2, zz(1)), "t_newy": (XT + TB / 2, -TB / 2, zz(5))})
    # ================= EA stage (scene 8): generic controller + to-scale columns ($55B vs $20B)
    ctl = S.empty((XE - 2.3, 0, 1.2), "ctl")
    body = S.box((2.4, 1.0, 0.45), (0, 0, 0), "dark", bevel=0.18); body.parent = ctl
    for sx in (-1, 1):
        g = S.cyl(0.5, 0.45, (sx * 1.05, 0.25, 0), color="dark", bevel=0.05); g.parent = ctl
        st_ = S.cyl(0.16, 0.25, (sx * 0.45, -0.05, 0.3), color="metal", bevel=0.02); st_.parent = ctl
    for (bx_, by_, c_) in ((0.95, -0.2, Y_), (1.2, 0.0, "blue"), (0.7, 0.0, "red"), (0.95, 0.2, G_)):
        bt = S.cyl(0.1, 0.12, (bx_ - 0.2, by_ - 0.1, 0.25), color=c_, bevel=0.01); bt.parent = ctl
    ctl.rotation_euler = (math.radians(55), 0, 0)
    S.key(ctl, 0, loc=(XE - 2.3, 0, 1.2)); S.key(ctl, G(8, 0), loc=(XE - 2.3, 0, 1.2)); S.key(ctl, G(9), loc=(XE - 2.3, 0, 1.45))
    pl = S.cyl(1.4, 0.3, (XE - 2.3, 0, 0.15), color="metal", bevel=0.03)
    k_ = 0.075  # units per $1B
    for j, (x_, v_, c_) in enumerate(((XE + 0.5, 55, W_), (XE + 2.1, 20, BL_))):
        c = S.empty((x_, 0, 0), f"ea{j}")
        bb = S.box((1.3, 1.3, v_ * k_), (0, 0, v_ * k_ / 2), c_, bevel=0.04); bb.parent = c
        f0 = G(8, 1, 0.0) if j == 0 else G(8, 3, -0.2)
        S.key(c, 0, scale=(1, 1, 0.0001)); S.key(c, max(1, f0), scale=(1, 1, 0.0001)); S.key(c, f0 + 14, scale=(1, 1, 1))
        B[f"ea{j}"] = (x_, -0.65, v_ * k_ + 0.05)
    B["ctl"] = (XE - 2.3, -0.4, 1.6)
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 40
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            S.cam_key(cam, tgt, f, S.orbit_point(c, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), c, lens=lens)
    HC = (0.6, 0, 1.9)
    orbit(0, G(1) - 1, 6, 0, 11.4, 11.0, 12, 14, c=(0.35, 0, 3.05))
    orbit(G(1), G(2) - 1, -4, -12, 14.5, 14.0, 16, 18, c=(0.2, 0, 3.2))
    orbit(G(2), G(3) - 1, -14, -8, 13.5, 13.0, 14, 16, c=(XT, 0, 2.7))
    orbit(G(3), G(4) - 1, -6, 2, 13.0, 12.6, 16, 18, c=(XT - 0.4, 0, 2.7))
    orbit(G(4), G(5) - 1, 18, 10, 13.5, 13.0, 14, 16, c=(BX + 0.6, 0, 3.3))
    orbit(G(5), G(6) - 1, 10, 2, 12.0, 12.4, 16, 18, c=(BX + 0.6, 0, 2.8))
    orbit(G(6), G(7) - 1, 8, -2, 13.2, 12.6, 16, 18, c=(XT, 0, 2.7))
    orbit(G(7), G(8) - 1, 2, -3, 14.2, 13.8, 10, 12, c=(BX + 0.3, 0, 2.1))
    orbit(G(8), G(9) - 1, -6, 2, 12.0, 11.5, 14, 16, c=(XE, 0, 2.5))
    orbit(G(9), NF, 4, 20, 12.0, 15.5, 22, 30, c=(BX + 0.6, 0, 1.9))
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
anchors = {k_: v_ for k_, v_ in B.items() if k_ != "PAY"}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Who pays off the *loan*?")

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
        S.tag(img, 60, 640, "ILLUSTRATIVE", alpha=ease(seg(t, 0.4, 0.8)))
        L(img, a, "tower_blue", "LOAN", t, 0, dx=-60, dy=330, size=46)
        L(img, a, "tower_yel", "FUND", t, 0, dx=-330, dy=-30, hi=True, size=46)
    elif k == 1:
        S.title(img, "The *company* repays it", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "roof", "LOAN", t, 0.7, dx=-250, dy=-60, size=38)
        L(img, a, "fund", "FUND", t, 0.9, dx=150, dy=110, hi=True, size=38)
        if t >= cue(1, 1): S.big_number(img, "LEVERAGE = DEBT", W / 2, 1250, t, cue(1, 1), size=100)
    elif k == 2:
        S.title(img, "Example: a *$100M* buyout", t, 0)
        S.tag(img, 60, 470, "EXAMPLE NUMBERS · $10M PER BRICK")
        L(img, a, "t_fund", "FUND $30M", t, cue(2, 2), dx=170, dy=-60, hi=True, size=38)
        L(img, a, "t_lend", "LENDERS $70M", t, cue(2, 3), dx=150, dy=90, size=38)
    elif k == 3:
        S.title(img, "Typically *60-90% debt*", t, 0)
        L(img, a, "t_fund", "FUND $30M", t, 0, dx=170, dy=-60, hi=True, size=38)
        if t < cue(3, 2): L(img, a, "t_lend", "LENDERS $70M", t, 0, dx=150, dy=90, size=38)
        if t >= cue(3, 2): S.big_number(img, "60-90% DEBT", W / 2, 1270, t, cue(3, 2), size=120)
        note(img, "Kaplan & Strömberg, J. Econ. Perspectives, 2009", y=470, t=t, t_in=0.3)
    elif k in (4, 5):
        if k == 4: S.title(img, "The company *pays it down*", t, 0)
        else: S.title(img, "About *six years*", t, 0, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if fi < B_["PAY"][0] - 12: L(img, a, "door", "COMPANY CASH", t, 0.3 if k == 4 else 0, dx=-200, dy=-150, size=36)
        L(img, a, "roof", "LOAN", t, 0.6 if k == 4 else 0, dx=-250, dy=-70, size=38)
        fs = [p for p in B_["PAY"]]
        n_paid = sum(1 for f in fs if fi >= f)
        yr = 0 if fi < fs[0] - 12 else min(6, 1 + int((fi - (fs[0] - 12)) / max(1, (fs[-1] - fs[0] + 12) / 5.0)))
        if k == 5 and t >= cue(5, 2): yr = 6
        if yr >= 1:
            S.big_number(img, f"YEAR {yr}" if k == 4 or t < cue(5, 2) else "~6 YEARS", W / 2, 1270, 99, 0, size=110,
                         sub=None)
        if k == 5: note(img, "Median hold · Kaplan & Strömberg, J. Econ. Perspectives, 2009", y=545, t=t, t_in=0.3, size=28)
    elif k == 6:
        S.title(img, "Same price, *bigger stake*", t, 0)
        S.tag(img, 60, 470, "SAME $100M PRICE · EXAMPLE NUMBERS")
        if cue(6, 1) <= t < cue(6, 3): L(img, a, "t_left", "LOAN LEFT $30M", t, cue(6, 1), dx=-300, dy=-90, size=36)
        if t >= cue(6, 2): L(img, a, "t_fund", "FUND'S STAKE $70M", t, cue(6, 2), dx=130, dy=-90, hi=True, size=36)
        if t >= cue(6, 3): S.big_number(img, "$30M → $70M", W / 2, 1240, t, cue(6, 3), size=118)
    elif k == 7:
        S.title(img, "The *catch*", t, 0, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "sales", "SALES", t, 0.3, dx=0, dy=-170, size=38)
        L(img, a, "pay", "LOAN PAYMENTS", t, cue(7, 1) + 0.2, dx=-40, dy=-200, size=36)
        if t >= cue(7, 2): S.big_number(img, "SALES DROP. PAYMENTS DON'T.", W / 2, 1275, t, cue(7, 2) + 0.2, size=58)
    elif k == 8:
        S.title(img, "EA went *private*", t, 0, size=96)
        L(img, a, "ea0", "$55B DEAL", t, cue(8, 2), dx=-10, dy=-110, size=38)
        L(img, a, "ea1", "$20B DEBT FINANCING", t, cue(8, 3), dx=-40, dy=-110, hi=True, size=36)
        note(img, "Aug. 2026 · biggest PE-funded buyout ever (AP)", y=1285, t=t, t_in=cue(8, 1))
        note(img, "Sources: EA (Sept. 29, 2025; Aug. 4, 2026), AP · generic controller", y=470, t=t, t_in=0.3, size=26)
    elif k == 9:
        S.title(img, "Their money. *The company's loan.*", t, 0)
        L(img, a, "roof", "LOAN", t, 0.2, dx=-250, dy=-60, size=38)
        L(img, a, "fund", "FUND", t, 0.3, dx=150, dy=110, hi=True, size=38)
        note(img, "Educational only, not financial advice.", y=470, t=t, t_in=0.3, size=34)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img


def cover_from(png):
    img = S.composite(BG, png)
    S.title(img, COVER_TITLE, 99, 0, y=300, size=96, maxw=1000, max_lines=3)
    L(img, AN[0], "tower_blue", "LOAN", 99, 0, dx=-60, dy=330, size=46)
    L(img, AN[0], "tower_yel", "FUND", 99, 0, dx=-330, dy=-30, hi=True, size=46)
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
cues += [{"t": G(1, 0, 0.15) / FPS + 0.3, "sound": "swoosh_up", "gain_db": -9}, {"t": G(1, 0, 0.15) / FPS + 0.6, "sound": "thump", "gain_db": -8},
         {"t": START[1] + cue(1, 1), "sound": "stamp", "gain_db": -9},
         {"t": G(2, 2) / FPS, "sound": "pop", "gain_db": -8}, {"t": G(2, 3) / FPS, "sound": "pop", "gain_db": -8},
         {"t": G(3, 2) / FPS, "sound": "riser", "gain_db": -10}, {"t": START[3] + cue(3, 2) + 0.4, "sound": "stamp", "gain_db": -8}]
cues += [{"t": f / FPS, "sound": "clink", "gain_db": -9} for f in B_["PAY"]]
cues += [{"t": G(6, 0, 0.6) / FPS, "sound": "swoosh_up", "gain_db": -9}, {"t": START[6] + cue(6, 3), "sound": "register", "gain_db": -8},
         {"t": G(7, 2) / FPS, "sound": "thump", "gain_db": -7},
         {"t": G(8, 1) / FPS, "sound": "pop", "gain_db": -8}, {"t": G(8, 3) / FPS, "sound": "stamp", "gain_db": -8},
         {"t": START[9] + cue(9, 0), "sound": "chime", "gain_db": -9}]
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


