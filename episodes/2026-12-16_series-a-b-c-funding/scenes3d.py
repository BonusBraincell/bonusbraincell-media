#!/usr/bin/env python3
"""BB-20261216-043 How do startups raise money in Series A, B and C? (slot A, 2026-12-16). Built on templates/studio3d (plumbing via BB-20261215-042).
Company pie re-slices: slice for cash, dilution, Carta medians (56% -> 36% -> 16.1% vs 16.8% pool), price stairs + down round, DLA Piper up/down example.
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

XP, XW_, XD = 60.0, 120.0, 180.0        # price stairs, worth compare, down-round pies (hero pie at 0)
PR, PH_ = 2.0, 0.7                      # hero pie radius, height

def wedge(r, h, a0, a1, color, gap=0.06, name="wedge"):
    """Solid pie wedge from angle a0 to a1 (radians, ccw from +X), centered on the pie axis, nudged out by gap."""
    import bpy, bmesh
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new(); mid = (a0 + a1) / 2; ox, oy = gap * math.cos(mid), gap * math.sin(mid)
    n = max(3, int(abs(a1 - a0) / (2 * math.pi) * 96))
    cb = bm.verts.new((ox, oy, 0)); ct = bm.verts.new((ox, oy, h))
    rb = [bm.verts.new((ox + r * math.cos(a0 + (a1 - a0) * k / n), oy + r * math.sin(a0 + (a1 - a0) * k / n), 0)) for k in range(n + 1)]
    rt = [bm.verts.new((v.co.x, v.co.y, h)) for v in rb]
    bm.faces.new([cb] + rb[::-1]); bm.faces.new([ct] + rt)
    for k in range(n):
        bm.faces.new([rb[k], rb[k + 1], rt[k + 1], rt[k]])
    bm.faces.new([cb, ct, rt[0], rb[0]]); bm.faces.new([cb, rb[-1], rt[-1], ct])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    return S._finish(o, color, smooth=False)

def angles(fracs, center_deg=-90.0):
    """Consecutive wedge angles; the FIRST wedge is centered at center_deg (-90 = facing the camera)."""
    a = math.radians(center_deg) - math.pi * fracs[0]; out = []
    for f in fracs:
        out.append((a, a + 2 * math.pi * f)); a += 2 * math.pi * f
    return out

def pie(par, slices, r=PR, h=PH_, center_deg=-90.0, name="pie"):
    """slices: [(fraction, color)]; returns (state empty, [wedges], [(a0,a1)])."""
    st = S.empty((0, 0, 0), name); st.parent = par
    angs = angles([f for f, _ in slices], center_deg); ws = []
    for (f, c), (a0, a1) in zip(slices, angs):
        w = wedge(r, h, a0, a1, c, name=f"{name}_w"); w.parent = st; ws.append(w)
    return st, ws, angs

def cpt(par, r, ang, z, name="pt"):
    """Anchor on a wedge top at radius r and mid-angle ang (child of par)."""
    a0, a1 = ang; m = (a0 + a1) / 2
    e = S.empty((r * math.cos(m), r * math.sin(m), z), name); e.parent = par; return e

def vis(o, f_in, f_out=None, d=4):
    """Shown (scale 1) from f_in to f_out; hidden otherwise. Quick d-frame pop."""
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

Y_, W_, SKY_, O_ = "yellow", "white", "sky", "orange"

def build():
    S.reset()
    B = {}
    for x in (0.0, XP, XW_, XD):
        S.ground(24, 0, "ground").location = (x, 0, 0)
    # ================= hero pie (scenes 0-4, 9-11)
    P = S.empty((0, 0, 0), "PIE")
    S.key(P, 0, scale=1.0); S.key(P, G(2, 1), scale=1.0); S.key(P, G(3, 1), scale=1.22)
    S.key(P, G(10, 0), scale=1.22); S.key(P, G(10, 0, 0.7), scale=1.45)
    # cover / scene 0: 80% yellow, a white slice (centered at +X) lifted toward the cash
    st0, ws0, ang0 = pie(P, [(0.8, Y_)], center_deg=120.0, name="st0")
    lift = wedge(PR, PH_, math.radians(-96), math.radians(-24), W_, name="lift"); lift.parent = P
    S.key(lift, 0, loc=(0.35, -0.6, 0.6)); S.key(lift, G(0, 1), loc=(0.35, -0.6, 0.6)); S.key(lift, G(0, 2), loc=(0.55, -0.95, 0.9))
    S.key(lift, G(1, 0), loc=(0.55, -0.95, 0.9)); S.key(lift, G(1, 0) + 8, loc=(0, 0, 0))
    vis(st0, 0, G(1, 0) + 8, d=1); vis(lift, 0, G(1, 0) + 8, d=1)
    stF, _, angF = pie(P, [(1.0, Y_)], name="stF"); vis(stF, G(1, 0) + 9, G(2, 2), d=1)
    stN, _, angN = pie(P, [(0.8, Y_), (0.2, W_)], name="stN"); vis(stN, G(2, 2), G(3, 1))
    stM, _, angM = pie(P, [(0.6, Y_), (0.2, W_), (0.2, SKY_)], name="stM"); vis(stM, G(3, 1), G(4, 1))
    st56, _, ang56 = pie(P, [(0.56, Y_), (0.44, W_)], name="st56"); vis(st56, G(4, 1), G(4, 2))
    st36, _, ang36 = pie(P, [(0.36, Y_), (0.64, W_)], name="st36"); vis(st36, G(4, 2), G(5))
    stE, _, angE = pie(P, [(0.36, Y_), (0.15, O_), (0.49, W_)], name="stE"); vis(stE, G(9, 1), G(10, 0))
    st36b, _, _ = pie(P, [(0.36, Y_), (0.64, W_)], name="st36b"); vis(st36b, G(9) - 2, G(9, 1))
    stC, _, angC = pie(P, [(0.161, Y_), (0.168, O_), (0.671, W_)], name="stC"); vis(stC, G(10, 0))
    # cash stack (green bills)
    cash = S.empty((2.9, -2.6, 0), "cash")
    for k in range(7):
        b = S.box((1.5, 0.75, 0.13), (0, 0, 0.08 + 0.15 * k), "green", bevel=0.02, rot=(0, 0, 0.05 * ((k * 7) % 3 - 1))); b.parent = cash
        bd = S.box((0.32, 0.77, 0.135), (0, 0, 0.08 + 0.15 * k), "white", bevel=0.0); bd.parent = cash
    S.key(cash, 0, loc=(2.9, -2.6, 0)); S.key(cash, G(2, 1), loc=(2.9, -2.6, 0)); S.key(cash, G(2, 2), loc=(1.4, 0.0, 0.2))
    S.key(cash, 0, scale=1.0); S.key(cash, G(1) - 1, scale=1.0); S.key(cash, G(1), scale=0.0001); S.key(cash, G(2) - 1, scale=0.0001); S.key(cash, G(2), scale=1.0); S.key(cash, G(2, 2) - 3, scale=1.0); S.key(cash, G(2, 2) + 3, scale=0.0001)
    B.update({"cash": (2.9, -2.6, 1.2), "cash_in": S.empty((2.6, 0.0, 1.0), "ci"),
              "lift": cpt(P, 1.9, (math.radians(-90), math.radians(-30)), 1.4, "lt"),
              "yF": cpt(P, 0.9, angF[0], PH_, "yF"), "wN": cpt(P, 1.2, angN[1], PH_, "wN"),
              "yM": cpt(P, 1.1, angM[0], PH_, "yM"), "y56": cpt(P, 1.1, ang56[0], PH_, "y56"),
              "y36": cpt(P, 1.1, ang36[0], PH_, "y36"), "oE": cpt(P, 1.3, angE[1], PH_, "oE"),
              "yC": cpt(P, 1.3, angC[0], PH_, "yC"), "oC": cpt(P, 1.3, angC[1], PH_, "oC")})
    for nm in ("cash_in",):
        B[nm].parent = None
    # ================= stage P: price-per-share stairs (scenes 5, 7)
    hs = [0.9, 1.7, 2.6, 3.6]; xs = [-4.4, -2.2, 0.0, 2.2]
    for j, (x, h) in enumerate(zip(xs, hs)):
        c = S.empty((XP + x, 0, 0), f"col{j}")
        b = S.box((1.5, 1.5, h), (0, 0, h / 2), Y_, bevel=0.05); b.parent = c
        f0 = G(5, 0, 0.3 + 0.3 * j)
        S.key(c, 0, scale=(1, 1, 0.0001)); S.key(c, max(1, f0), scale=(1, 1, 0.0001)); S.key(c, f0 + 10, scale=(1, 1, 1))
        B[f"col{j}"] = (XP + x, 0, h + 0.05)
        B[f"base{j}"] = (XP + x, -0.8, 0.0)
    dn = S.empty((XP + 4.4, 0, 0), "coldown")
    b = S.box((1.5, 1.5, 1.6), (0, 0, 0.8), O_, bevel=0.05); b.parent = dn
    S.key(dn, 0, scale=(1, 1, 0.0001)); S.key(dn, G(7, 1, -0.1), scale=(1, 1, 0.0001)); S.key(dn, G(7, 1, 0.3), scale=(1, 1, 1))
    ar = S.arrow(1.6, 0.13, O_, (XP + 3.3, 0, 4.3), (0, math.radians(-150), 0)); S.pop(ar, G(7, 1, 0.2), dur=8)
    B.update({"coldown": (XP + 4.4, 0, 1.65), "basedown": (XP + 4.4, -0.8, 0.0)})
    # ================= stage W: small whole pie vs big thin-slice pie (scene 6)
    Ps = S.empty((XW_ - 2.9, 0, 0), "small"); pie(Ps, [(1.0, Y_)], r=1.0, h=0.5, name="sm")
    Pb = S.empty((XW_ + 1.5, 0.6, 0), "big"); _, _, angB = pie(Pb, [(0.36, Y_), (0.64, W_)], r=2.4, h=0.6, name="bg")
    S.key(Pb, 0, scale=0.4); S.key(Pb, G(6, 1, -0.1), scale=0.4); S.key(Pb, G(6, 1, 0.5), scale=1.0)
    B.update({"small": (XW_ - 2.9, 0, 0.55), "bigY": cpt(Pb, 1.3, angB[0], 0.6, "bY")})
    # ================= stage D: DLA Piper example, up vs down round (scene 8)
    Pu = S.empty((XD - 2.3, 0, 0), "up"); _, _, angU = pie(Pu, [(0.4, Y_), (0.4, W_), (0.2, SKY_)], r=1.75, h=0.55, name="pu")
    Pd = S.empty((XD + 2.3, 0, 0), "down"); stDa, _, angDa = pie(Pd, [(0.25, Y_), (0.25, W_), (0.5, SKY_)], r=1.75, h=0.55, name="pd")
    S.key(Pd, 0, scale=0.0001); S.key(Pd, G(8, 1, -0.2), scale=0.0001); S.key(Pd, G(8, 1, 0.2), scale=1.0)
    B.update({"uY": cpt(Pu, 0.9, angU[0], 0.55, "uY"), "dY": cpt(Pd, 0.9, angDa[0], 0.55, "dY"),
              "uTop": (XD - 2.3, 1.2, 0.6), "dTop": (XD + 2.3, 1.2, 0.6)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 40
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            S.cam_key(cam, tgt, f, S.orbit_point(c, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), c, lens=lens)
    orbit(0, G(1) - 1, 6, -2, 10.3, 9.9, 48, 48, c=(1.05, -1.0, 0.3))
    orbit(G(1), G(2) - 1, 0, -8, 9.5, 9.0, 40, 40, c=(0, 0, 0.3))
    orbit(G(2), G(3) - 1, 12, 6, 10.5, 11.5, 36, 38, c=(0.8, 0, 0.3))
    orbit(G(3), G(4) - 1, -6, 6, 11.5, 11.0, 42, 44, c=(0, 0, 0.3))
    orbit(G(4), G(5) - 1, 0, -10, 10.5, 10.0, 52, 52, c=(0, 0, 0.3))
    orbit(G(5), G(6) - 1, -10, -4, 18.0, 17.5, 16, 18, c=(XP - 1.1, 0, 2.6))
    orbit(G(6), G(7) - 1, 4, -2, 16.0, 15.5, 34, 36, c=(XW_ - 0.6, 0.3, 1.0))
    orbit(G(7), G(8) - 1, -6, -2, 19.5, 19.0, 16, 18, c=(XP + 0.1, 0, 2.6))
    orbit(G(8), G(9) - 1, 0, 0, 15.5, 15.0, 46, 48, c=(XD, 0.3, 0.9))
    orbit(G(9), G(10) - 1, 8, -2, 10.5, 10.0, 46, 46, c=(0, 0, 0.3))
    orbit(G(10), G(11) - 1, -4, 6, 12.5, 13.0, 50, 50, c=(0, 0, 0.8))
    orbit(G(11), NF, 6, 26, 13.0, 17.0, 50, 40, c=(0, 0, 0.3))
    CUTS[:] = [G(k) - 1 for k in range(1, 12)]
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
COVER_TITLE = SPEC.get("cover_title", "Series A isn't a loan. It's a *slice*.")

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
        S.title(img, COVER_TITLE, 99, 0, y=330, size=98, maxw=1000, max_lines=3)
        S.tag(img, 60, 560, "ILLUSTRATIVE", alpha=ease(seg(t, 0.4, 0.8)))
        L(img, a, "cash", "CASH", t, cue(0, 1), dx=60, dy=-190)
    elif k == 1:
        S.title(img, "Day one: *100%*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "yF", "FOUNDERS 100%", t, cue(1, 1), dx=0, dy=260, hi=True, size=40)
    elif k == 2:
        S.title(img, "New shares, *new slice*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE · NOT TO SCALE")
        L(img, a, "cash", "CASH IN", t, cue(2, 1) - 0.2, dx=-60, dy=-200)
        if t >= cue(2, 2): L(img, a, "wN", "NEW SHARES", t, cue(2, 2) + 0.2, dx=120, dy=-230, hi=False, size=40)
    elif k == 3:
        S.title(img, "*Dilution*", t, 0, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE · NOT TO SCALE")
        if t < cue(3, 2): L(img, a, "yM", "FOUNDERS", t, cue(3, 0) + 0.3, dx=-60, dy=240, hi=True, size=40)
        if t >= cue(3, 2): S.big_number(img, "DILUTION", W / 2, 1250, t, cue(3, 2), size=110)
    elif k == 4:
        S.title(img, "Founders' *share*", t, 0)
        if t < cue(4, 2):
            if t >= cue(4, 1): S.big_number(img, "56%", W / 2, 1180, t, cue(4, 1), size=150, sub="AFTER SEED")
        else:
            S.big_number(img, "36%", W / 2, 1180, t, cue(4, 2), size=150, sub="AFTER SERIES A")
        note(img, "Carta, Founder Ownership Report 2026 · median founding team", y=480, t=t, t_in=cue(4, 0) + 0.2)
    elif k == 5:
        S.title(img, "Price per share *rises*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        for j, nm in enumerate(("SEED", "A", "B", "C")):
            L(img, a, f"col{j}", nm, t, cue(5, 0) + 0.5 + 0.3 * j, dx=0, dy=-90, size=40)
    elif k == 6:
        S.title(img, "Thinner slice, *bigger pie*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE · NOT TO SCALE")
        L(img, a, "small", "100% OF A SMALL PIE", t, 0.3, dx=0, dy=-240, size=34)
        L(img, a, "bigY", "36% OF A BIG PIE", t, cue(6, 1) + 0.3, dx=0, dy=230, hi=True, size=36)
    elif k == 7:
        S.title(img, "The *down round*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        for j, nm in enumerate(("SEED", "A", "B", "C")):
            L(img, a, f"col{j}", nm, t, 0.0, dx=0, dy=-90, size=40)
        L(img, a, "coldown", "PRICE DROPS", t, cue(7, 1) + 0.3, dx=-40, dy=-330, size=38)
        if t >= cue(7, 2): S.big_number(img, "DOWN ROUND", W / 2, 1250, t, cue(7, 2), size=104)
    elif k == 8:
        S.title(img, "Same cash, *smaller founder slice*", t, 0)
        L(img, a, "uTop", "$2.00 A SHARE", t, cue(8, 0) + 0.3, dx=-40, dy=-250, size=36)
        L(img, a, "uY", "FOUNDERS 40%", t, cue(8, 1), dx=-40, dy=220, hi=True, size=36)
        if t >= cue(8, 1):
            L(img, a, "dTop", "$0.50 A SHARE", t, cue(8, 1) + 0.2, dx=40, dy=-250, size=36)
            L(img, a, "dY", "FOUNDERS 25%", t, cue(8, 2), dx=40, dy=220, hi=True, size=36)
        note(img, "DLA Piper hypothetical: $5M Series B, up vs down round", y=480, t=t, t_in=cue(8, 0) + 0.3)
    elif k == 9:
        S.title(img, "Your *slice*", t, 0, size=96)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "oE", "EMPLOYEE STOCK POOL", t, cue(9, 1) + 0.2, dx=100, dy=-250, size=36)
        L(img, a, "y36", "FOUNDERS", t, cue(9, 1) + 0.5, dx=-60, dy=250, hi=True, size=36)
    elif k == 10:
        S.title(img, "By *Series C*", t, 0, size=96)
        L(img, a, "oC", "EMPLOYEE POOL 16.8%", t, cue(10, 1), dx=120, dy=-260, size=36)
        L(img, a, "yC", "FOUNDERS 16.1%", t, cue(10, 2), dx=-330, dy=60, hi=True, size=36)
        note(img, "Carta, Founder Ownership Report 2026 · medians at Series C", y=480, t=t, t_in=cue(10, 0) + 0.3)
    elif k == 11:
        S.title(img, "Thinner slice, *bigger pie*", t, 0)
        note(img, "Educational only, not financial advice.", y=1300, t=t, t_in=0.3, size=34)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 12)]
cues += [{"t": START[0] + cue(0, 1), "sound": "swoosh_up", "gain_db": -9},
         {"t": G(1, 0) / FPS + 0.25, "sound": "thump", "gain_db": -8},
         {"t": START[2] + cue(2, 1), "sound": "register", "gain_db": -8}, {"t": G(2, 2) / FPS, "sound": "pop", "gain_db": -8},
         {"t": G(3, 1) / FPS, "sound": "pop", "gain_db": -8}, {"t": START[3] + cue(3, 2), "sound": "stamp", "gain_db": -8},
         {"t": START[4] + cue(4, 1), "sound": "tick", "gain_db": -7}, {"t": START[4] + cue(4, 2), "sound": "tick", "gain_db": -7},
         {"t": START[5] + cue(5, 1), "sound": "riser", "gain_db": -10},
         {"t": G(6, 1) / FPS, "sound": "swoosh_up", "gain_db": -9},
         {"t": G(7, 1) / FPS, "sound": "thump", "gain_db": -6}, {"t": START[7] + cue(7, 2), "sound": "stamp", "gain_db": -8},
         {"t": G(8, 1) / FPS, "sound": "pop", "gain_db": -8}, {"t": START[8] + cue(8, 2), "sound": "register", "gain_db": -8},
         {"t": G(9, 1) / FPS, "sound": "pop", "gain_db": -8},
         {"t": G(10, 0) / FPS, "sound": "clink", "gain_db": -8}, {"t": START[10] + cue(10, 2), "sound": "chime", "gain_db": -9},
         {"t": START[11] + cue(11, 0), "sound": "chime", "gain_db": -9}]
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

