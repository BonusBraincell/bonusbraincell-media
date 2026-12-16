#!/usr/bin/env python3
"""BB-20261216-044 Prices fell in November. So why is inflation still 3.7%? (slot B, 2026-12-16). Built on templates/studio3d (plumbing via BB-20261216-043 <- planes.py).
Price-level staircase with a cart on the November dip step, same-basket carts a year apart ($100 -> $103.70 from the BLS index), gas pump with to-scale -8.6% / +22.2% arrows, slower-inflation vs deflation steps.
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


Y_, W_, SKY_, O_ = "yellow", "white", "sky", "orange"
XT, XG = 60.0, 120.0                   # stage T (two carts), stage G (gas pump); staircase at 0
NST = 12
SW = 0.75
SX = [-4.125 + SW * i for i in range(NST)]
SH = [0.4 + 0.3 * i for i in range(NST - 1)] + [0.4 + 0.3 * (NST - 2) - 0.14]   # last step dips (illustrative)

def cart(loc, s=1.0, name="cart"):
    """Toy shopping cart: yellow basket with goods, dark wheels, handle. Origin at wheel bottom."""
    par = S.empty(loc, name)
    parts = []
    parts.append(S.box((0.86 * s, 0.56 * s, 0.42 * s), (0, 0, 0.42 * s), Y_, bevel=0.03 * s))
    parts.append(S.box((0.74 * s, 0.44 * s, 0.05 * s), (0, 0, 0.64 * s), "dark", bevel=0.0))
    for gx, gy, col, kind in ((-0.2, -0.08, "green", "b"), (0.12, 0.08, "red", "s"), (0.25, -0.1, "sky", "b"), (-0.05, 0.12, "orange", "s")):
        if kind == "b":
            parts.append(S.box((0.22 * s, 0.18 * s, 0.3 * s), (gx * s, gy * s, 0.72 * s), col, bevel=0.02 * s))
        else:
            parts.append(S.sphere(0.13 * s, (gx * s, gy * s, 0.72 * s), col, seg_=16))
    parts.append(S.box((0.9 * s, 0.06 * s, 0.06 * s), (0, 0, 0.17 * s), "metal", bevel=0.0))
    for wx in (-0.32, 0.32):
        for wy in (-0.24, 0.24):
            parts.append(S.cyl(0.09 * s, 0.06 * s, (wx * s, wy * s, 0.09 * s), (math.pi / 2, 0, 0), "dark", verts=16, bevel=0.0))
    parts.append(S.cyl(0.035 * s, 0.6 * s, (-0.56 * s, 0, 0.78 * s), (math.pi / 2, 0, 0), "metal", verts=12, bevel=0.0))
    for hy in (-0.26, 0.26):
        parts.append(S.box((0.18 * s, 0.035 * s, 0.035 * s), (-0.48 * s, hy * s, 0.72 * s), "metal", bevel=0.0, rot=(0, -0.6, 0)))
    S.parent(parts, par)
    return par

def rise(o, f0, f1):
    """Hidden (uniform tiny) until f0, then grows along its own Z from a sliver to full by f1."""
    S.key(o, 0, scale=0.0001); S.key(o, f0, scale=0.0001); S.key(o, f0 + 1, scale=(1, 1, 0.02)); S.key(o, f1, scale=(1, 1, 1))

def build():
    S.reset()
    B = {}
    for x in (0.0, XT, XG):
        S.ground(26, 0, "ground").location = (x, 0, 0)
    # ================= stage S: price-level staircase (scenes 0-2, 5, 7-9)
    for i in range(NST):
        col = O_ if i == NST - 1 else W_
        S.box((SW - 0.02, 1.8, SH[i]), (SX[i], 0, SH[i] / 2), col, bevel=0.03)
    B.update({"orange": (SX[-1], -0.9, SH[-1]), "s0": (SX[0], -0.9, SH[0]), "s10": (SX[-2], 0, SH[-2] + 0.05)})
    ct = cart((SX[-2], 0, SH[-2]), 0.72, "cartS")
    f_drop = G(1, 2, -0.1)
    S.key(ct, 0, loc=(SX[-3], 0, SH[-3])); S.key(ct, G(0, 1), loc=(SX[-3], 0, SH[-3])); S.key(ct, G(0, 2), loc=(SX[-2], 0, SH[-2]))
    S.key(ct, f_drop, loc=(SX[-2], 0, SH[-2])); S.key(ct, f_drop + 6, loc=(SX[-1] - 0.03, 0, SH[-1] + 0.1)); S.key(ct, f_drop + 9, loc=(SX[-1], 0, SH[-1]))
    S.key(ct, 0, rot=(0, 0, 0)); S.key(ct, f_drop, rot=(0, 0, 0)); S.key(ct, f_drop + 5, rot=(0, 0.25, 0)); S.key(ct, f_drop + 10, rot=(0, 0, 0))
    B["cart"] = S.empty((0, 0, 0.8), "cartA"); B["cart"].parent = ct
    # 12-month bracket (scene 5): tube over the step tops, in front
    pts = [(SX[0] - 0.3, -1.05, SH[0] + 0.5)] + [(SX[i], -1.05, max(SH[i], SH[i - 1] if i else 0) + 0.5) for i in range(NST)] + [(SX[-1] + 0.35, -1.05, SH[-2] + 0.5)]
    br = S.tube(pts, 0.07, Y_, "bracket"); S.grow(br, G(5, 2, -0.2), G(5, 2, 0.9))
    S.key(br, 0, scale=1.0); S.key(br, G(6) - 1, scale=1.0); S.key(br, G(6), scale=0.0001)
    B["brk"] = (SX[3], -1.05, SH[3] + 0.55)
    # scene 7: slower inflation (two shallow sky steps) then deflation (a red step down)
    def col_(x, h, color, nm):
        e = S.empty((x, 0, 0), nm); b_ = S.box((SW - 0.02, 1.8, h), (0, 0, h / 2), color, bevel=0.03); b_.parent = e; return e
    g1 = col_(SX[-1] + SW, SH[-1] + 0.1, "sky", "g1"); g2 = col_(SX[-1] + 2 * SW, SH[-1] + 0.2, "sky", "g2")
    rise(g1, G(7, 1, -0.1), G(7, 1, 0.25)); rise(g2, G(7, 1, 0.2), G(7, 1, 0.55))
    dh = SH[-1] - 0.6
    dfl = col_(SX[-1] + 3 * SW + 0.5, dh, "red", "dfl")
    rise(dfl, G(7, 2, -0.1), G(7, 2, 0.3))
    for o in (g1, g2, dfl):
        S.key(o, G(8) - 1, scale=(1, 1, 1)); S.key(o, G(8), scale=0.0001)
    B.update({"ghost": (SX[-1] + 1.5 * SW, -0.8, SH[-1] + 0.2), "defl": (SX[-1] + 3 * SW + 0.5, -0.8, dh)})
    # ================= stage T: same basket, a year apart (scenes 3-4)
    cl = cart((XT - 1.7, 0, 0), 2.0, "cartL"); cr = cart((XT + 1.7, 0, 0), 2.0, "cartR")
    S.key(cr, 0, loc=(XT + 7, 0, 0)); S.key(cr, G(3, 1, -0.2), loc=(XT + 7, 0, 0)); S.key(cr, G(3, 1, 0.4), loc=(XT + 1.7, 0, 0))
    B.update({"cL": (XT - 1.7, 0, 1.75), "cR": (XT + 1.7, 0, 1.75)})
    # ================= stage G: gas pump + to-scale arrows (scene 6)
    k_ = 0.16
    pp = [S.box((1.3, 0.9, 2.6), (XG - 1.6, 0, 1.3), W_, bevel=0.06),
          S.box((1.36, 0.96, 0.35), (XG - 1.6, 0, 2.55), "navy", bevel=0.04),
          S.box((0.8, 0.05, 0.5), (XG - 1.6, -0.47, 1.85), "dark", bevel=0.0),
          S.box((1.6, 1.1, 0.12), (XG - 1.6, 0, 0.06), "metal", bevel=0.0),
          S.box((0.18, 0.3, 0.5), (XG - 0.88, 0, 1.25), "dark", bevel=0.02)]
    hose = S.tube([(XG - 0.95, 0, 2.2), (XG - 0.7, 0, 2.0), (XG - 0.6, 0, 1.2), (XG - 0.8, 0, 0.6), (XG - 0.88, 0, 1.0)], 0.05, "dark", "hose")
    dn = S.arrow(8.6 * k_, 0.2, O_, (XG + 0.4, 0, 0.35 + 8.6 * k_), (math.pi, 0, 0), "dn")
    up = S.arrow(22.2 * k_, 0.2, Y_, (XG + 2.0, 0, 0.35), (0, 0, 0), "up")
    rise(dn, G(6, 1, -0.1), G(6, 1, 0.45)); rise(up, G(6, 2, -0.1), G(6, 2, 0.6))
    B.update({"pump": (XG - 1.6, 0, 2.75), "dn": (XG + 0.4, 0, 0.35 + 8.6 * k_), "dnb": (XG + 0.4, 0, 0.35),
              "up": (XG + 2.0, 0, 0.35 + 22.2 * k_), "upm": (XG + 2.0, 0, 0.35 + 11 * k_)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 45
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), c1=None, lens=35, step=3):
        c1 = c1 or c
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0)); cc = tuple(lerp(p, q, u) for p, q in zip(c, c1))
            S.cam_key(cam, tgt, f, S.orbit_point(cc, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), cc, lens=lens)
    TOP = (SX[-2], 0, SH[-2])
    orbit(0, G(1) - 1, 22, 16, 11.0, 10.6, 14, 16, c=(1.5, 0, 2.2))
    orbit(G(1), G(2) - 1, 20, 12, 5.6, 5.0, 14, 16, c=(SX[-2] + 0.2, 0, SH[-2] + 0.35))
    orbit(G(2), G(3) - 1, 14, 14, 6.0, 15.0, 16, 15, c=(SX[-2] + 0.2, 0, SH[-2] + 0.35), c1=(1.1, 0, 2.3))
    orbit(G(3), G(4) - 1, -6, 2, 13.0, 12.5, 14, 14, c=(XT, 0, 1.3))
    orbit(G(4), G(5) - 1, 4, -2, 12.8, 12.2, 12, 14, c=(XT, 0, 1.5))
    orbit(G(5), G(6) - 1, 8, 2, 15.5, 15.0, 12, 14, c=(1.0, 0, 2.3))
    orbit(G(6), G(7) - 1, -4, 6, 10.5, 10.0, 8, 10, c=(XG + 0.2, 0, 1.75))
    orbit(G(7), G(8) - 1, 22, 14, 11.5, 11.0, 16, 18, c=(SX[-1] + 1.3, 0, 2.3))
    orbit(G(8), NF, 16, 6, 14.0, 18.5, 14, 18, c=(1.2, 0, 2.3))
    CUTS[:] = [G(k) - 1 for k in range(1, 9) if k not in (2,)]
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
COVER_TITLE = SPEC["cover_title"]

def L(img, a, key, text, t, t_in, dx=0, dy=-140, hi=False, size=34):
    x, y, ok = a[key]
    if ok:
        S.label(img, x, y, text, t, t_in, dx=dx, dy=dy, hi=hi, size=size)

def note(img, text, y=1265, t=99, t_in=0, size=30):
    """Small source line."""
    u = ease_out(seg(t, t_in, t_in + 0.3))
    if u <= 0: return
    d = ImageDraw.Draw(img, "RGBA")
    d.text((W / 2, y), text, font=S.font("SemiBold", size), fill=(222, 230, 245, int(235 * u)), anchor="mm",
           stroke_width=4, stroke_fill=(5, 16, 36, int(220 * u)))

SRC = "BLS CPI release, Dec. 10, 2026"
def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, COVER_TITLE, 99, 0, y=330, size=98, maxw=1000, max_lines=3)
        S.tag(img, 60, 560, "ILLUSTRATIVE", alpha=ease(seg(t, 0.4, 0.8)))
    elif k == 1:
        S.title(img, "November: prices *dipped*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t >= cue(1, 2): S.big_number(img, "-0.1%", W / 2, 1170, t, cue(1, 2), size=150, sub="ONE MONTH")
        note(img, SRC + " · seasonally adjusted", y=560, t=t, t_in=0.3)
    elif k == 2:
        S.title(img, "Inflation rate: *3.7%*", t, 0)
        if t >= cue(2, 1): S.big_number(img, "3.7%", W / 2, 1170, t, cue(2, 1), size=150, sub="OVER 12 MONTHS")
        note(img, "BLS, Dec. 10, 2026 · 12-month change, not seasonally adjusted", y=480, t=t, t_in=0.3, size=27)
        note(img, "As of Dec. 16, 2026 · next CPI Jan. 13, 2027", y=528, t=t, t_in=0.6, size=28)
    elif k == 3:
        S.title(img, "One basket, *a year apart*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "cL", "NOV 2025", t, 0.3, dx=0, dy=-200, size=44)
        L(img, a, "cR", "NOV 2026", t, cue(3, 1) + 0.3, dx=0, dy=-200, hi=True, size=44)
    elif k == 4:
        S.title(img, "Same cart, *higher price*", t, 0)
        L(img, a, "cL", "NOV 2025: $100.00", t, 0.2, dx=0, dy=-200, size=40)
        L(img, a, "cR", "NOV 2026: ≈$103.70", t, cue(4, 1), dx=0, dy=-330, hi=True, size=40)
        note(img, "Example scaled from the BLS index: 324.122 → 336.040", y=480, t=t, t_in=0.3)
    elif k == 5:
        S.title(img, "One step vs *the whole climb*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE · NOT TO SCALE")
        L(img, a, "orange", "ONE MONTH", t, cue(5, 1), dx=-40, dy=200, size=38)
        L(img, a, "brk", "12 MONTHS", t, cue(5, 2) + 0.3, dx=0, dy=-220, hi=True, size=40)
    elif k == 6:
        S.title(img, "Gas: *down a month, up a year*", t, 0)
        L(img, a, "dn", "-8.6% · 1 MONTH", t, cue(6, 1) + 0.3, dx=-120, dy=-170, size=36)
        L(img, a, "up", "+22.2% · 12 MONTHS", t, cue(6, 2) + 0.4, dx=-280, dy=50, hi=True, size=36)
        note(img, SRC + " · gasoline · arrows to scale", y=490, t=t, t_in=0.3)
    elif k == 7:
        S.title(img, "Slower is still *up*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "ghost", "SLOWER INFLATION", t, cue(7, 1) + 0.3, dx=-80, dy=-230, size=36)
        L(img, a, "defl", "DEFLATION", t, cue(7, 2) + 0.3, dx=0, dy=200, size=38)
    elif k == 8:
        S.title(img, "One month is a step. Inflation is *the staircase*.", t, 0, size=78)
        note(img, "Educational only, not financial advice.", y=1265, t=t, t_in=0.3, size=34)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 9) if i != 2]
cues += [{"t": G(0, 2) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(1, 2, -0.1) / FPS + 0.2, "sound": "thump", "gain_db": -7},
         {"t": START[2] + cue(2, 1), "sound": "stamp", "gain_db": -8},
         {"t": G(3, 1, -0.2) / FPS, "sound": "swoosh_up", "gain_db": -9},
         {"t": START[4] + cue(4, 2), "sound": "register", "gain_db": -8},
         {"t": G(5, 2, -0.2) / FPS, "sound": "riser", "gain_db": -10},
         {"t": G(6, 1, -0.1) / FPS, "sound": "thump", "gain_db": -8}, {"t": G(6, 2, -0.1) / FPS, "sound": "swoosh_up", "gain_db": -8},
         {"t": G(7, 1, -0.1) / FPS, "sound": "pop", "gain_db": -9}, {"t": G(7, 2, -0.1) / FPS, "sound": "thump", "gain_db": -8},
         {"t": START[8] + cue(8, 1), "sound": "chime", "gain_db": -9}]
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

