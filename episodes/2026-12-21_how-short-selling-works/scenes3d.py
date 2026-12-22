#!/usr/bin/env python3
"""BB-20261221-053 How does short selling work? (slot B, 2026-12-21). Built on templates/studio3d (plumbing via BB-20261219-049).
Hero row broker / you / buyer: borrowed share sold for $60 in $10 coins, owed back; $40 vs $80 outcomes; to-scale price pillar (floor $0, no ceiling); interest drip; squeeze; FINRA report sheet.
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


XB, XC = 40.0, 80.0                      # pillar stage, report stage (hero row at 0)
Y_, W_, G_, R_ = "yellow", "white", "green", "red"
BX, YX, UX = -2.8, 0.0, 2.8              # broker, you, buyer x
PZ = 0.5                                 # pedestal top
CR, CHh = 0.3, 0.13                     # coin radius / height ($10 each)
PK = 0.06                                # pillar units per $1

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

def keys(o, ks, scale=False):
    """ks: [(frame, value)] location (or scale) keys; first also at frame 0."""
    f0, v0 = ks[0]
    if f0 > 0:
        ks = [(0, v0)] + ks
    for f, v in ks:
        if scale: S.key(o, f, scale=v)
        else: S.key(o, f, loc=v)

def person(x, color, name, h=1.1, r=0.38, ped=True, s=1.0):
    par = S.empty((x, 0, 0), name)
    parts = []
    if ped:
        parts.append(S.cyl(0.9 * s, PZ, (0, 0, PZ / 2), color="metal", bevel=0.03))
    z0 = PZ if ped else 0
    parts.append(S.cyl(r * s, h * s, (0, 0, z0 + h * s / 2), color=color, bevel=0.08))
    parts.append(S.sphere(0.32 * s, (0, 0, z0 + h * s + 0.36 * s), W_))
    for p_ in parts: p_.parent = par
    return par

def certificate(name="cert", s=1.0):
    par = S.empty((0, 0, 0), name)
    body = S.box((1.4 * s, 0.07, 0.95 * s), (0, 0, 0), Y_, bevel=0.02); body.parent = par
    for dz in (0.22, 0.02, -0.18):
        ln = S.box((0.85 * s, 0.05, 0.07 * s), (-0.12 * s, -0.04, dz * s), "navy", bevel=0.005); ln.parent = par
    sl = S.cyl(0.17 * s, 0.05, (0.43 * s, -0.05, -0.22 * s), rot=(math.radians(90), 0, 0), color="red", bevel=0.01); sl.parent = par
    return par

def coin(color, name="coin"):
    par = S.empty((0, 0, 0), name)
    c = S.cyl(CR, CHh * 0.9, (0, 0, CHh * 0.45), color=color, bevel=0.02); c.parent = par
    return par

def build():
    S.reset()
    B = {}
    for x in (0.0, XB, XC):
        S.ground(26, 0, "ground").location = (x, 0, 0)
    # ================= hero row
    bld = S.empty((BX, 0, 0), "broker")
    for o in (S.box((2.4, 1.9, 0.14), (0, 0, 0.07), "metal", bevel=0.02), S.box((2.0, 1.5, 1.45), (0, 0.1, 0.85), "navy", bevel=0.04),
              S.box((2.4, 1.9, 0.2), (0, 0, 1.68), W_, bevel=0.03), S.box((1.9, 1.5, 0.32), (0, 0, 1.94), "metal", bevel=0.05)):
        o.parent = bld
    for cx in (-0.75, -0.25, 0.25, 0.75):
        c = S.cyl(0.11, 1.45, (cx, -0.78, 0.86), color=W_, bevel=0.01); c.parent = bld
    you = person(YX, "blue", "you")
    buy = person(UX, "sky", "buyer")
    P_B, P_Y, P_U = (BX, -0.35, 2.95), (YX, -0.35, 3.15), (UX, -0.35, 3.15)
    def mid(a, b, up=1.0):
        return ((a[0] + b[0]) / 2, a[1] - 0.3, max(a[2], b[2]) + up)
    cert = certificate(s=1.2)
    cert.rotation_euler = (0, 0, 0)
    ck = [(0, P_Y), (G(1) - 1, P_Y), (G(1), P_B), (G(1, 0, 0.25), P_B), (G(1, 0, 0.6), mid(P_B, P_Y)), (G(1, 0, 0.95), P_Y),
          (G(2, 0, 0.2), P_Y), (G(2, 0, 0.55), mid(P_Y, P_U)), (G(2, 0, 0.9), P_U),
          (G(4, 1, 0.1), P_U), (G(4, 1, 0.45), mid(P_U, P_Y, 0.6)), (G(4, 1, 0.8), P_Y),
          (G(4, 2, 0.0), P_Y), (G(4, 2, 0.35), mid(P_Y, P_B)), (G(4, 2, 0.7), P_B),
          (G(5) - 1, P_B), (G(5), P_U), (G(5, 1, 0.3), P_U), (G(5, 1, 0.4), mid(P_U, P_Y, 0.6)), (G(5, 1, 0.7), P_Y),
          (G(6) - 1, P_Y), (G(6), P_U)]
    keys(cert, ck)
    # coins: 6 green ($60) on a stack beside the buyer, then beside you
    def cpos(x, j, dx=0.5):
        return (x + dx, -0.5, PZ + CHh * j)
    greens = []
    t_sell = G(2, 1, -0.05)
    for j in range(6):
        c = coin(G_, f"g{j}"); greens.append(c)
        ks = [(0, cpos(UX, j)), (t_sell + 2 * j, cpos(UX, j)), (t_sell + 2 * j + 12, (lerp(UX, YX, 0.5) + 0.5, -0.8, 2.0 + 0.1 * j)),
              (t_sell + 2 * j + 22, cpos(YX, j))]
        if j >= 2:   # scene 4: top four coins go to the market to buy back at $40
            fb = G(4, 1, -0.15) + 2 * (j - 2)
            ks += [(fb, cpos(YX, j)), (fb + 10, (lerp(YX, UX, 0.5) + 0.5, -0.8, 2.0 + 0.1 * j)), (fb + 20, cpos(UX, j - 2))]
        else:
            ks += [(G(4, 3, -0.1), cpos(YX, j))]
        ks += [(G(5) - 1, ks[-1][1]), (G(5), cpos(YX, j))]
        fb5 = G(5, 1, -0.1) + 2 * j
        ks += [(fb5, cpos(YX, j)), (fb5 + 10, (lerp(YX, UX, 0.5) + 0.5, -0.8, 2.2 + 0.1 * j)), (fb5 + 20, cpos(UX, j))]
        ks += [(G(7) - 1, cpos(UX, j)), (G(7), cpos(YX, j))]
        keys(c, ks)
        vis(c, t_sell - 4)
    # scene 4: the two kept coins turn yellow (+$20)
    for j in range(2):
        c = coin(Y_, f"y{j}"); S.key(c, 0, loc=(YX + 0.52, -0.5, PZ + CHh * j))
        c.scale = (1.06, 1.06, 1.02)
        vis(c, G(4, 3, -0.1), G(5) - 5, d=4)
    # scene 5: two red coins appear on top of the stack (extra $20) and go out with the rest
    for j in range(2):
        c = coin(R_, f"r{j}")
        p0 = cpos(YX, 6 + j); fb5 = G(5, 1, -0.1) + 2 * (6 + j)
        keys(c, [(0, p0), (fb5, p0), (fb5 + 10, (lerp(YX, UX, 0.5) + 0.5, -0.8, 2.8 + 0.1 * j)), (fb5 + 20, cpos(UX, 6 + j))])
        vis(c, G(5, 0, 0.6), G(6) - 4, d=4)
    # red debt line you -> broker (scene 3 until the share goes back in scene 4; again in scene 5 and 7)
    dpts = [(YX - 0.5, -0.55, 2.3 + 0.9 * math.sin(math.pi * j / 16)) if False else
            (lerp(YX - 0.4, BX + 1.0, j / 16), -0.6, 2.25 + 0.9 * math.sin(math.pi * j / 16)) for j in range(17)]
    debt = S.tube(dpts, r=0.06, color=R_, name="debt")
    S.grow(debt, G(3, 0, 0.0), G(3, 1, 0.2))
    S.key(debt, 0, scale=0.0001); S.key(debt, G(3) - 1, scale=0.0001); S.key(debt, G(3), scale=1.0)
    S.key(debt, G(4, 2, 0.5), scale=1.0); S.key(debt, G(4, 2, 0.6), scale=0.0001)
    S.key(debt, G(5) - 1, scale=0.0001); S.key(debt, G(5), scale=1.0); S.key(debt, G(5, 1, 0.6), scale=1.0); S.key(debt, G(5, 1, 0.7), scale=0.0001)
    S.key(debt, G(7) - 1, scale=0.0001); S.key(debt, G(7), scale=1.0); S.key(debt, G(8) - 1, scale=1.0); S.key(debt, G(8), scale=0.0001)
    # cover/scene 0: red down arrow beside the certificate
    da = S.arrow(1.8, 0.15, R_, (YX + 1.45, -0.4, 4.0), (math.radians(180), 0, 0), name="down")
    vis(da, 0, G(1) - 2, d=1)
    # scene 7: orange interest/dividend coins drip you -> broker
    def dpath(rng):
        a = (YX + 0.3 + rng.uniform(-0.2, 0.2), -0.7, 1.4)
        b = (lerp(YX, BX, 0.5), -0.9, 2.6 + rng.uniform(-0.2, 0.3))
        c = (BX + 0.6, -1.1, 1.2)
        return [a, b, c]
    stream(dpath, G(7, 0, 0.1), G(8) - 18, 5, 18, r=0.13, color="orange", seed=7)
    B.update({"cert": P_Y, "cert_b": P_B, "cert_u": P_U, "broker": (BX, -0.95, 2.2), "you": (YX, -0.4, 2.4), "buyer": (UX, -0.4, 2.4),
              "coins_y": (YX + 0.52, -0.5, PZ + 0.75), "coins_u": (UX + 0.52, -0.5, PZ + 0.75), "kept": (YX + 0.52, -0.5, PZ + 0.25),
              "red": (YX + 0.52, -0.5, PZ + 0.85), "debt": (lerp(YX, BX, 0.5), -0.6, 3.15), "drip": (lerp(YX, BX, 0.45), -0.9, 2.9),
              "down": (YX + 1.45, -0.4, 3.0)})
    # ================= pillar stage (scenes 6, 8, 10)
    S.box((3.6, 3.0, 0.12), (XB, 0, 0.06), "metal", bevel=0.03)
    S.box((3.8, 0.14, 0.05), (XB, -1.55, 0.13), Y_, bevel=0.01)               # $0 floor line
    pil = S.empty((XB, 0, 0.12), "pillar")
    pb = S.box((1.1, 1.1, 1.0), (0, 0, 0.5), Y_, bevel=0.02); pb.parent = pil
    h60, h80 = 60 * PK, 80 * PK
    pk = [(0, (1, 1, h60)), (G(6, 1, -0.1), (1, 1, h60)), (G(6, 1, 0.6), (1, 1, 0.003)), (G(6, 2, 0.0), (1, 1, 0.003)),
          (G(6, 3, 0.0), (1, 1, 8.0)), (G(6, 3, 1.2), (1, 1, 11.0)),
          (G(8) - 1, (1, 1, 11.0)), (G(8), (1, 1, h60)), (G(8, 1, 0.2), (1, 1, h60)), (G(8, 2, 0.3), (1, 1, 2.4 * h60 / PK * PK)),
          (G(10) - 1, (1, 1, 2.4 * h60)), (G(10), (1, 1, h60))]
    keys(pil, pk, scale=True)
    sold = S.box((1.5, 1.5, 0.05), (XB, 0, 0.12 + h60), W_, bevel=0.01)          # "$60 sold" ghost plate
    ua = S.arrow(1.4, 0.13, R_, (XB, 0, 0.12 + 11.0), name="up6")
    S.key(ua, 0, scale=0.0001); S.key(ua, G(6, 2, 0.2), scale=0.0001); S.key(ua, G(6, 2, 0.4), scale=1.0)
    S.key(ua, G(6, 2, 0.4), loc=(XB, 0, 0.12 + 0.2)); S.key(ua, G(6, 3, 0.0), loc=(XB, 0, 0.12 + 8.0)); S.key(ua, G(6, 3, 1.2), loc=(XB, 0, 0.12 + 11.0))
    S.key(ua, G(8) - 1, scale=1.0); S.key(ua, G(8), scale=0.0001)
    # squeeze: five short sellers fire green arrows into the pillar
    for j in range(5):
        a_ = math.radians(-150 + 30 * j)
        px, py = XB + 3.0 * math.cos(a_), 3.0 * math.sin(a_) * 0.8
        pp = person(px, "blue", f"sq{j}", h=0.7, r=0.25, ped=False, s=1.3)
        pp.location = (px, py, 0.12)
        vis(pp, G(8, 0, 0.1) + 2 * j, G(9) - 3, d=5)
        ang = math.atan2(-py, XB - px)
        ar = S.arrow(1.7, 0.14, G_, (px + 0.5 * math.cos(ang), py + 0.5 * math.sin(ang), 1.1),
                     (0, math.radians(90), ang), name=f"sqa{j}")
        vis(ar, G(8, 1, -0.1) + 2 * j, G(9) - 3, d=5)
    # recap arrows
    dn = S.arrow(h60 - 0.1, 0.13, Y_, (XB - 1.3, -0.4, 0.12 + h60), (math.radians(180), 0, 0), name="capd")
    vis(dn, G(10, 1, -0.1), None, d=6)
    up = S.arrow(2.4, 0.16, R_, (XB + 1.3, -0.4, 0.12 + h60), name="capu")
    vis(up, G(10, 2, -0.1), None, d=6)
    B.update({"pil_top60": (XB, -0.55, 0.12 + h60), "floor": (XB + 1.4, -1.55, 0.2), "pil_hi": (XB, -0.55, 0.12 + 6.0),
              "sold": (XB - 0.75, -0.75, 0.12 + h60), "squeeze": (XB, -0.55, 0.12 + 2.4 * h60), "sq0": (XB - 2.6, -1.5, 1.2),
              "capd": (XB - 1.3, -0.4, 0.12 + h60 / 2), "capu": (XB + 1.3, -0.4, 0.12 + h60 + 1.6)})
    # ================= report stage (scene 9)
    sh = S.empty((XC - 1.0, 0, 0), "sheet")
    for o in (S.box((3.0, 0.12, 4.0), (0, 0, 2.2), W_, bevel=0.03), S.box((3.0, 0.14, 0.55), (0, -0.01, 3.95), "navy", bevel=0.02)):
        o.parent = sh
    BARS = [0.9, 1.7, 0.6, 2.3, 1.2]
    for j, L_ in enumerate(BARS):
        bp = S.empty((XC - 2.3, -0.1, 3.2 - 0.6 * j), f"bar{j}")
        b_ = S.box((1.0, 0.1, 0.32), (0.5, 0, 0), Y_ if j == 3 else "blue", bevel=0.02); b_.parent = bp
        f_ = G(9, 2, -0.1) + 3 * j
        S.key(bp, 0, scale=(0.0001, 1, 1)); S.key(bp, f_, scale=(0.0001, 1, 1)); S.key(bp, f_ + 10, scale=(L_, 1, 1))
    cal = S.empty((XC + 1.9, -0.6, 0), "cal")
    for o in (S.box((2.0, 0.12, 1.9), (0, 0, 1.25), W_, bevel=0.03), S.box((2.0, 0.14, 0.35), (0, -0.01, 2.05), "red", bevel=0.02)):
        o.parent = cal
    for r_ in range(4):
        for c_ in range(5):
            sq = S.box((0.26, 0.06, 0.22), (-0.72 + 0.36 * c_, -0.08, 1.7 - 0.36 * r_), "metal", bevel=0.01); sq.parent = cal
    for (r_, c_, d_) in ((1, 4, 0), (3, 4, 0.3)):
        m_ = S.box((0.3, 0.1, 0.26), (XC + 1.9 - 0.72 + 0.36 * c_, -0.75, 1.7 - 0.36 * r_), Y_, bevel=0.01)
        vis(m_, G(9, 1, -0.1 + d_), None, d=5)
    B.update({"sheet": (XC - 1.0, -0.2, 4.4), "bar3": (XC - 2.3 + 2.3, -0.2, 3.2 - 1.8), "cal": (XC + 1.9, -0.7, 2.3),
              "m1": (XC + 1.9 + 0.72, -0.8, 1.34), "m2": (XC + 1.9 + 0.72, -0.8, 0.62)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 30
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), c1=None, lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            cc = c if c1 is None else tuple(lerp(a, b, u) for a, b in zip(c, c1))
            S.cam_key(cam, tgt, f, S.orbit_point(cc, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), cc, lens=lens)
    HC = (0.0, 0, 2.3)
    orbit(0, G(1) - 1, -4, 3, 10.0, 9.6, 5, 7, c=(0.2, 0, 2.55))
    orbit(G(1), G(2) - 1, -12, -5, 10.5, 10.0, 7, 9, c=(-1.4, 0, 2.45))
    orbit(G(2), G(3) - 1, 8, 2, 10.5, 10.0, 7, 9, c=(1.4, 0, 2.4))
    orbit(G(3), G(4) - 1, -4, -10, 11.0, 10.5, 8, 10, c=(-1.3, 0, 2.5))
    orbit(G(4), G(5) - 1, 4, -3, 13.0, 12.5, 7, 9, c=(0.0, 0, 2.6))
    orbit(G(5), G(6) - 1, -4, 4, 11.5, 11.0, 7, 9, c=(1.3, 0, 2.5))
    orbit(G(6), G(6, 2) - 1, -12, -9, 10.5, 10.5, 6, 6, c=(XB + 1.0, 0, 2.9))
    orbit(G(6, 2), G(7) - 1, -9, -5, 10.5, 16.0, 6, 6, c=(XB + 1.0, 0, 2.9), c1=(XB + 1.3, 0, 7.0))
    orbit(G(7), G(8) - 1, -10, -2, 10.5, 10.0, 7, 9, c=(-1.4, 0, 2.3))
    orbit(G(8), G(9) - 1, 12, 4, 13.0, 13.5, 9, 11, c=(XB, 0, 2.0), c1=(XB, 0, 3.4))
    orbit(G(9), G(10) - 1, -6, 2, 11.5, 11.0, 4, 6, c=(XC + 0.3, 0, 1.75))
    orbit(G(10), NF, 6, 14, 10.0, 10.8, 6, 9, c=(XB, 0, 3.1))
    CUTS[:] = [G(k) - 1 for k in range(1, 11)]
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
COVER_TITLE = SPEC.get("cover_title", "Why is a $60M jackpot only *$25.3M* cash?")

COVER_TITLE = SPEC.get("cover_title", "How do you profit when a stock *falls*?")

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

def price(img, a_, b_, t, t0, t1, y=600):
    """Price readout ticking from a_ to b_ between t0 and t1."""
    if t < t0 - 0.2: return
    u = ease(seg(t, t0, t1)); v = round(lerp(a_, b_, u))
    S.big_number(img, f"PRICE ${v}", W / 2, y, t, t0 - 0.2, size=104)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, COVER_TITLE, 99, 0, y=300, size=96, maxw=1000, max_lines=3)
        cover_labels(img, a, t)
    elif k == 1:
        S.title(img, "Step 1: *borrow* it", t, 0)
        L(img, a, "broker", "BROKER", t, 0.2, dx=-40, dy=-330, size=40)
        L(img, a, "you", "BORROWED", t, cue(1, 0) + 1.0, dx=120, dy=-330, hi=True, size=40)
    elif k == 2:
        S.title(img, "Step 2: *sell* it", t, 0)
        S.tag(img, 60, 470, "EXAMPLE NUMBERS")
        L(img, a, "buyer", "BUYER", t, 0.2, dx=60, dy=-330, size=40)
        if t >= cue(2, 1): L(img, a, "coins_y", "$60", t, cue(2, 1) + 0.6, dx=-150, dy=170, hi=True, size=52)
        note(img, "$10 PER COIN", y=1285, t=t, t_in=cue(2, 1) + 0.6, size=30)
    elif k == 3:
        S.title(img, "You owe *a share*, not dollars", t, 0)
        L(img, a, "debt", "OWE 1 SHARE", t, cue(3, 0) + 0.4, dx=0, dy=-170, hi=True, size=44)
        L(img, a, "coins_y", "$60", t, 0, dx=150, dy=170, size=40)
    elif k == 4:
        S.title(img, "Price falls: *+$20*", t, 0)
        S.tag(img, 60, 470, "INVESTOR.GOV EXAMPLE · PER SHARE · BEFORE COSTS", size=26)
        price(img, 60, 40, t, cue(4, 0) + 0.3, cue(4, 0) + 1.0, y=640)
        if t >= cue(4, 3) - 0.1: L(img, a, "kept", "+$20", t, cue(4, 3) - 0.1, dx=-230, dy=-60, hi=True, size=56)
    elif k == 5:
        S.title(img, "Price rises: *−$20*", t, 0)
        S.tag(img, 60, 470, "INVESTOR.GOV EXAMPLE · PER SHARE · PLUS COSTS", size=26)
        price(img, 60, 80, t, 0.25, cue(5, 1) - 0.1, y=640)
        if t >= cue(5, 1) - 0.2: L(img, a, "red", "−$20", t, cue(5, 1) - 0.2, dx=-190, dy=-120, hi=True, size=56)
    elif k == 6:
        S.title(img, "Gain stops at zero. *Loss doesn't.*", t, 0)
        S.tag(img, 60, 470, "OUR MATH · BEFORE COSTS", size=30)
        L(img, a, "sold", "SOLD AT $60", t, 0.2, dx=-150, dy=-120, size=36)
        if cue(6, 1) <= t < cue(6, 2) + 0.4: L(img, a, "floor", "$0 · MAX GAIN $60", t, cue(6, 1) + 0.5, dx=60, dy=-260, hi=True, size=38)
        if t >= cue(6, 3): S.big_number(img, "NO CEILING", W / 2, 640, t, cue(6, 3), size=110)
    elif k == 7:
        S.title(img, "Waiting *costs money*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "drip", "INTEREST", t, 0.4, dx=-120, dy=-170, hi=True, size=40)
        L(img, a, "drip", "+ DIVIDENDS", t, cue(7, 1), dx=170, dy=-100, size=40)
    elif k == 8:
        S.title(img, "The *short squeeze*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "sq0", "BUYING BACK", t, cue(8, 1), dx=40, dy=-330, size=38)
        if t >= cue(8, 3) - 0.1: S.big_number(img, "SHORT SQUEEZE", W / 2, 640, t, cue(8, 3) - 0.1, size=100)
    elif k == 9:
        S.title(img, "Short positions are *public*", t, 0)
        S.tag(img, 800, 470, "ILLUSTRATIVE")
        L(img, a, "sheet", "SHORT INTEREST", t, cue(9, 2), dx=0, dy=45, hi=True, size=38)
        L(img, a, "m1", "MID-MONTH", t, cue(9, 1), dx=60, dy=-330, size=34)
        L(img, a, "m2", "END OF MONTH", t, cue(9, 1) + 0.3, dx=-300, dy=-40, size=34)
        note(img, "FINRA: reported twice a month, exchange-listed and OTC stocks", y=1285, t=t, t_in=cue(9, 2), size=27)
    elif k == 10:
        S.title(img, "Gain *capped*. Loss *uncapped*.", t, 0, size=88)
        L(img, a, "capd", "CAPPED", t, cue(10, 1), dx=-190, dy=0, hi=True, size=42)
        L(img, a, "capu", "UNCAPPED", t, cue(10, 2), dx=170, dy=60, hi=True, size=42)
        note(img, "Educational only, not financial advice.", y=1300, t=t, t_in=0.3, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_labels(img, a, t):
    L(img, a, "cert", "1 SHARE", t, 0, dx=-250, dy=-90, hi=True, size=48)
    L(img, a, "buyer", "BUYER", t, 0, dx=-40, dy=-420, size=38)
    L(img, a, "you", "YOU", t, 0, dx=-210, dy=170, size=40)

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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 11)]
cues += [{"t": G(1, 0, 0.6) / FPS, "sound": "swoosh_up", "gain_db": -9},
         {"t": G(2, 0, 0.6) / FPS, "sound": "paper", "gain_db": -8}]
cues += [{"t": (G(2, 1, -0.05) + 2 * j + 22) / FPS, "sound": "clink", "gain_db": -12} for j in range(0, 6, 2)]
cues += [{"t": G(3, 0, 0.4) / FPS, "sound": "stamp", "gain_db": -9},
         {"t": G(4, 0, 0.5) / FPS, "sound": "tick", "gain_db": -12}, {"t": G(4, 2, 0.6) / FPS, "sound": "thump", "gain_db": -9},
         {"t": G(4, 3) / FPS, "sound": "register", "gain_db": -8},
         {"t": G(5, 0, 0.4) / FPS, "sound": "riser", "gain_db": -11}, {"t": G(5, 1) / FPS, "sound": "thump", "gain_db": -8},
         {"t": G(6, 1, 0.3) / FPS, "sound": "swoosh_up", "gain_db": -10}, {"t": G(6, 3) / FPS, "sound": "riser", "gain_db": -8},
         {"t": G(7, 0, 0.4) / FPS, "sound": "clink", "gain_db": -12}, {"t": G(7, 1) / FPS, "sound": "clink", "gain_db": -12},
         {"t": G(8, 1) / FPS, "sound": "pop", "gain_db": -9}, {"t": G(8, 3) / FPS, "sound": "stamp", "gain_db": -8},
         {"t": G(9, 1) / FPS, "sound": "pop", "gain_db": -9}, {"t": G(9, 2) / FPS, "sound": "paper", "gain_db": -9},
         {"t": G(10, 1) / FPS, "sound": "pop", "gain_db": -9}, {"t": G(10, 3) / FPS, "sound": "chime", "gain_db": -9}]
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


