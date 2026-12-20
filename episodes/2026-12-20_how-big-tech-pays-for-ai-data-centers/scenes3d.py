#!/usr/bin/env python3
"""BB-20261220-051 How does Big Tech pay for AI data centers? (slot A, 2026-12-20). Built on templates/studio3d (plumbing via BB-20261219-049).
AI data-center campus on an 80/20 joint-venture pedestal (Meta Hyperion deal), $27B bundles, bond certificates, rent flow, 4-yr lease vs 16-yr guarantee,
Fed $130B vs $680B+ bars, data-center bond spreads, who holds the debt.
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
COVER_HOLD, LEAD, TAIL = 0.5, 0.06, 0.08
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


XB, XC, XD = 60.0, 120.0, 180.0          # timeline stage, data stage, network stage (hero at 0)
Y_, W_, G_ = "yellow", "white", "green"
PW, PD, PZ0, PZ1 = 6.0, 2.6, 0.25, 1.15   # ownership pedestal: width, depth, bottom, top
SPLIT = -PW / 2 + PW * 0.8                # 80/20 seam x
YU = 0.32                                 # timeline: units per year
BU = 0.0078                               # data bars: units per $1B

def vis(o, f_in, f_out=None, d=4):
    if f_in <= 0:
        S.key(o, 0, scale=1.0)
    else:
        S.key(o, 0, scale=0.0001); S.key(o, f_in, scale=0.0001); S.key(o, f_in + d, scale=1.0)
    if f_out is not None:
        S.key(o, f_out, scale=1.0); S.key(o, f_out + d, scale=0.0001)

def hall(par, y, L_=5.0, D_=0.95, H_=0.85):
    h = S.box((L_, D_, H_), (0, y, H_ / 2), W_, bevel=0.03); h.parent = par
    for j in range(11):                       # vent stripes on the long faces
        for s_ in (-1, 1):
            v = S.box((0.16, 0.04, 0.5), (-L_ / 2 + 0.4 + j * (L_ - 0.8) / 10, y + s_ * (D_ / 2 + 0.01), 0.42), "dark", bevel=0.0)
            v.parent = par
    for j in range(6):                        # rooftop cooling fans
        for k_ in (-1, 1):
            fb = S.box((0.5, 0.36, 0.12), (-L_ / 2 + 0.6 + j * (L_ - 1.2) / 5, y + k_ * 0.2, H_ + 0.06), "metal", bevel=0.01); fb.parent = par
            fn = S.cyl(0.13, 0.05, (-L_ / 2 + 0.6 + j * (L_ - 1.2) / 5, y + k_ * 0.2, H_ + 0.14), color="dark", verts=24); fn.parent = par

def certificate(loc, color=W_):
    o = S.empty(loc, "cert")
    pg = S.box((1.1, 0.7, 0.05), (0, 0, 0), color, bevel=0.01); pg.parent = o
    st = S.box((0.9, 0.08, 0.02), (0, 0.22, 0.03), "navy", bevel=0.0); st.parent = o
    for dy in (0.05, -0.08, -0.2):
        ln = S.box((0.7, 0.04, 0.02), (-0.05, dy, 0.03), "metal", bevel=0.0); ln.parent = o
    sl = S.cyl(0.09, 0.02, (0.38, -0.2, 0.035), color=Y_, verts=20); sl.parent = o
    return o

def build():
    S.reset()
    B = {}
    for x in (0.0, XB, XC, XD):
        S.ground(26, 0, "ground").location = (x, 0, 0)
    # ================= hero (scenes 0-5, 10)
    S.box((PW + 1.2, PD + 1.0, PZ0), (0, 0, PZ0 / 2), "metal", bevel=0.04)          # plinth
    ped80 = S.empty((0, 0, 0), "ped80"); ped20 = S.empty((0, 0, 0), "ped20")
    b80 = S.box((SPLIT + PW / 2 - 0.03, PD, PZ1 - PZ0), ((-PW / 2 + SPLIT) / 2 - 0.015, 0, (PZ0 + PZ1) / 2), "navy", bevel=0.04); b80.parent = ped80
    b20 = S.box((PW / 2 - SPLIT - 0.03, PD, PZ1 - PZ0), ((SPLIT + PW / 2) / 2 + 0.015, 0, (PZ0 + PZ1) / 2), W_, bevel=0.04); b20.parent = ped20
    debt_par = S.empty((0, 0, 0), "debtpar")
    debt = S.box((SPLIT + PW / 2 + 0.04, PD + 0.08, 0.34), ((-PW / 2 + SPLIT) / 2 - 0.015, 0, 0.17), Y_, bevel=0.02); debt.parent = debt_par
    for j in range(7):                                                                  # borrowed layer stripes
        sx = -PW / 2 + 0.35 + j * (SPLIT + PW / 2 - 0.7) / 6
        st = S.box((0.06, PD + 0.1, 0.36), (sx, 0, 0.17), "orange", bevel=0.0); st.parent = debt_par
    # the borrowed layer is hidden until scene 4, then stays (grows up from the plinth)
    S.key(debt_par, 0, scale=(1, 1, 0.0001), loc=(0, 0, PZ0)); S.key(debt_par, G(4, 1, -0.1), scale=(1, 1, 0.0001), loc=(0, 0, PZ0))
    S.key(debt_par, G(4, 1, 0.7), scale=(1, 1, 1), loc=(0, 0, PZ0))
    debt_par.parent = ped80
    camp = S.empty((0, 0, PZ1), "campus")
    hall(camp, -0.62); hall(camp, 0.62)
    for k_ in range(3):                                                                 # substation on the 20% end
        tr = S.box((0.32, 0.32, 0.42), (2.75, -0.9 + k_ * 0.9, 0.21), "metal", bevel=0.02); tr.parent = camp
    # scene 3: campus lifts, blocks part (to scale), back in scene 5
    S.key(camp, 0, loc=(0, 0, PZ1)); S.key(camp, G(3, 0), loc=(0, 0, PZ1)); S.key(camp, G(3, 0, 0.6), loc=(0, 0, PZ1 + 1.3))
    S.key(camp, G(5) - 1, loc=(0, 0, PZ1 + 1.3)); S.key(camp, G(5, 0, 0.5), loc=(0, 0, PZ1))
    S.key(ped20, 0, loc=(0, 0, 0)); S.key(ped20, G(3, 1, -0.2), loc=(0, 0, 0)); S.key(ped20, G(3, 2, -0.2), loc=(0.45, 0, 0))
    S.key(ped20, G(5) - 1, loc=(0.45, 0, 0)); S.key(ped20, G(5, 0, 0.5), loc=(0, 0, 0))
    S.key(ped80, 0, loc=(0, 0, 0)); S.key(ped80, G(3, 1, -0.2), loc=(0, 0, 0)); S.key(ped80, G(3, 2, -0.2), loc=(-0.15, 0, 0))
    S.key(ped80, G(5) - 1, loc=(-0.15, 0, 0)); S.key(ped80, G(5, 0, 0.5), loc=(0, 0, 0))
    # scene 1: 27 green bundles ($1B each) in 3 stacks of 9 beside the campus; scene 2 they slide into the pedestal
    BF = []
    t_a, t_b = G(1, 1, -0.1), G(1, 2, 0.1)
    for j in range(27):
        sx, lv = 4.6 + (j % 3) * 1.05, j // 3
        b = S.box((0.92, 0.55, 0.15), (0, 0, 0), G_, bevel=0.012)
        band = S.box((0.18, 0.57, 0.16), (0, 0, 0), W_, bevel=0.004); band.parent = b
        z = 0.08 + lv * 0.17; f = int(lerp(t_a, t_b, j / 26)); BF.append(f)
        S.key(b, 0, loc=(sx, 0, z + 3.0), scale=0.0001); S.key(b, f, loc=(sx, 0, z + 3.0), scale=0.0001)
        S.key(b, f + 1, scale=1.0); S.key(b, f + 7, loc=(sx, 0, z))
        f2 = G(2, 1, -0.3) + (j % 9)
        S.key(b, f2, loc=(sx, 0, z), scale=1.0); S.key(b, f2 + 10, loc=(-0.6, -0.3, 0.7), scale=0.3); S.key(b, f2 + 11, scale=0.0001)
    B["BF"] = BF
    # scene 4: bond investors stack + certificates flying into the 80% block
    inv = S.empty((-6.4, 0, 0), "investors")
    ib = S.box((1.6, 1.2, 0.25), (0, 0, 0.125), "metal", bevel=0.03); ib.parent = inv
    for j in range(16):
        c_ = S.box((1.3, 0.85, 0.06), (0.02 * ((j * 7) % 3 - 1), 0, 0.28 + j * 0.075), W_, bevel=0.008); c_.parent = inv
    vis(inv, G(4) - 1, None, d=6)
    for j in range(6):
        f = G(4, 0, 0.4) + 6 * j
        c = certificate((-6.4, 0, 1.6))
        S.key(c, 0, loc=(-6.4, 0, 1.6), scale=0.0001); S.key(c, f - 1, loc=(-6.4, 0, 1.6), scale=0.0001)
        S.key(c, f, scale=1.0, loc=(-6.4, 0, 1.6)); S.key(c, f + 7, loc=(-4.4, -0.6, 3.0)); S.key(c, f + 14, loc=(-1.6, -0.9, 0.6), scale=1.0)
        S.key(c, f + 15, scale=0.0001)
    # scene 5: META tower (tenant) and rent coins: META -> venture -> investors
    mt = S.empty((1.2, -3.6, 0), "meta")
    tw = S.box((1.1, 1.1, 2.4), (0, 0, 1.2), W_, bevel=0.04); tw.parent = mt
    for j in range(5):
        wv = S.box((0.8, 0.04, 0.16), (0, -0.56, 0.5 + j * 0.38), "sky", bevel=0.0); wv.parent = mt
    vis(mt, G(5) - 1, G(6) - 2, d=6)
    def rentpath(rng):
        return [(1.2 + rng.uniform(-0.2, 0.2), -3.6, 2.6), (0.6, -1.8, 2.0), (-1.2, -1.7, 1.9), (-3.8, -1.2, 1.9), (-6.2, -0.4, 1.7)]
    stream(rentpath, G(5, 1, -0.1), G(6) - 30, 5, 34, r=0.15, color=G_, seed=5)
    B.update({"campus": (1.6, -0.7, PZ1 + 0.9), "campus_up": (1.6, -0.7, PZ1 + 2.2), "p20": (SPLIT + 0.6, -PD / 2, (PZ0 + PZ1) / 2),
              "p80": (-1.6, -PD / 2, (PZ0 + PZ1) / 2), "p20b": (SPLIT + 1.05, -PD / 2, 0.9), "p80b": (-1.75, -PD / 2, 0.9),
              "debt": (-2.4, -PD / 2 - 0.05, PZ0 + 0.17), "money": (5.65, -0.3, 1.7), "inv": (-6.4, -0.4, 1.6),
              "meta": (1.2, -4.15, 2.0), "rent": (-1.2, -1.7, 1.9), "ped": (-1.0, -PD / 2, 0.8)})
    # ================= timeline stage (scene 6)
    x0 = XB - 8 * YU
    rail = S.box((16 * YU + 0.6, 0.12, 0.06), (XB, -1.1, 0.03), W_, bevel=0.01)
    for yr in (0, 4, 8, 12, 16):
        S.box((0.06, 0.4, 0.06), (x0 + yr * YU, -1.1, 0.05), W_, bevel=0.0)
    lease = S.box((4 * YU, 0.7, 0.4), (x0 + 2 * YU, 0.5, 0.2), W_, bevel=0.03)
    gp = S.empty((x0, -0.3, 0), "guar")
    gb = S.box((16 * YU, 0.7, 0.4), (8 * YU, 0, 0.2), Y_, bevel=0.03); gb.parent = gp
    S.key(gp, 0, scale=(0.0001, 1, 1)); S.key(gp, G(6, 1, -0.2), scale=(0.0001, 1, 1)); S.key(gp, G(6, 1, 0.9), scale=(1, 1, 1))
    cap = S.empty((XB + 3.3, 0.4, 0), "capstack")
    for j in range(7):
        cc = S.cyl(0.42, 0.12, (0, 0, 0.07 + j * 0.13), color=G_, bevel=0.01, verts=32); cc.parent = cap
    lid = S.box((1.1, 1.1, 0.12), (0, 0, 0.07 + 7 * 0.13 + 0.05), "navy", bevel=0.02); lid.parent = cap
    vis(cap, G(6, 3, -0.3), None, d=7)
    B.update({"lease": (x0 + 2 * YU, 0.5, 0.45), "guar": (x0 + 14 * YU, -0.3, 0.45), "cap": (XB + 3.3, 0.0, 1.1),
              "y0": (x0, -1.1, 0.0), "y16": (x0 + 16 * YU, -1.1, 0.0)})
    # ================= data stage (scenes 7, 8)
    def bar(x, v, color, f_in):
        par = S.empty((x, 0, 0), "bar")
        b = S.box((1.5, 1.2, v * BU), (0, 0, v * BU / 2), color, bevel=0.03); b.parent = par
        S.key(par, 0, scale=(1, 1, 0.0001)); S.key(par, f_in, scale=(1, 1, 0.0001)); S.key(par, f_in + 18, scale=(1, 1, 1))
        S.key(par, G(8) - 2, scale=(1, 1, 1)); S.key(par, G(8) - 1, scale=(1, 1, 0.0001))
        return par
    bar(XC - 1.2, 130, "navy", G(7, 0, 0.2)); bar(XC + 1.2, 680, Y_, G(7, 1, -0.2))
    S.box((4.6, 1.8, 0.08), (XC, 0, 0.04), "metal", bevel=0.02)
    ra = S.arrow(2.6, 0.15, "red", (XC + 3.4, -0.2, 0.3), (0, 0, 0), name="spread")
    vis(ra, G(8, 1, -0.2), None, d=8)
    bc = certificate((XC + 3.4, -0.6, 0.6)); bc.rotation_euler = (math.radians(70), 0, 0)
    vis(bc, G(8, 0, 0.1), None, d=6)
    B.update({"b130": (XC - 1.2, -0.6, 130 * BU + 0.15), "b680": (XC + 1.2, -0.6, 680 * BU + 0.15),
              "arrow": (XC + 3.4, -0.2, 3.0), "cert": (XC + 3.4, -0.7, 0.9)})
    # ================= network stage (scene 9)
    hub = S.empty((XD, -0.6, 0), "hub")
    for j in range(6):
        hs = S.box((1.4, 1.0, 0.16), (0, 0, 0.09 + j * 0.18), Y_ if j % 2 == 0 else "orange", bevel=0.01); hs.parent = hub
    vis(hub, G(9) - 1, None, d=6)
    holders = {"ins": (XD - 3.4, 1.6), "fund": (XD, 2.6), "bank": (XD + 3.4, 1.6)}
    # insurers: house-like block with roof
    ins = S.empty((XD - 3.4, 1.6, 0), "ins")
    a_ = S.box((1.6, 1.3, 1.3), (0, 0, 0.65), W_, bevel=0.03); a_.parent = ins
    r_ = S.cone(1.25, 0, 0.8, (0, 0, 1.7), color="navy", verts=4); r_.rotation_euler = (0, 0, math.radians(45)); r_.parent = ins
    # bond funds: tall tower
    fd = S.empty((XD, 2.6, 0), "fund")
    t_ = S.box((1.2, 1.2, 3.0), (0, 0, 1.5), W_, bevel=0.03); t_.parent = fd
    for j in range(6):
        wv = S.box((0.9, 0.04, 0.16), (0, -0.61, 0.5 + j * 0.42), "sky", bevel=0.0); wv.parent = fd
    # banks: columns + pediment
    bk = S.empty((XD + 3.4, 1.6, 0), "bank")
    S.box((2.0, 1.4, 0.2), (0, 0, 0.1), W_, bevel=0.02).parent = bk
    for j in range(4):
        S.cyl(0.11, 1.2, (-0.7 + j * 0.47, -0.45, 0.8), color=W_, verts=20).parent = bk
    S.box((2.1, 1.5, 0.22), (0, 0, 1.5), W_, bevel=0.02).parent = bk
    pd_ = S.cone(1.3, 0, 0.55, (0, 0, 1.88), color="navy", verts=4); pd_.rotation_euler = (0, 0, math.radians(45)); pd_.scale = (1, 0.7, 1); pd_.parent = bk
    for o_, k_ in ((ins, 0), (fd, 1), (bk, 2)):
        vis(o_, G(9, 1, -0.3) + 6 * k_, None, d=6)
    for k_, (nm, (hx, hy)) in enumerate(holders.items()):
        tb = S.tube([(XD, -0.6, 1.2), (lerp(XD, hx, 0.5), lerp(-0.6, hy, 0.5), 1.8), (hx, hy - 0.5, 1.0)], r=0.06, color=Y_, name="t" + nm)
        S.grow(tb, G(9, 1, -0.1) + 6 * k_, G(9, 1, 0.6) + 6 * k_); vis(tb, G(9, 1, -0.2) + 6 * k_, None, d=1)
    B.update({"hub": (XD, -1.1, 1.2), "ins": (XD - 3.4, 1.0, 2.0), "fund": (XD, 2.0, 3.0), "bank": (XD + 3.4, 1.0, 2.0)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 45
    def orbit(f0, f1, az0, az1, d0, d1, el0, el1, c=(0, 0, 0.3), lens=35, step=3):
        for f in list(range(f0, f1, step)) + [f1]:
            u = ease((f - f0) / max(1, f1 - f0))
            S.cam_key(cam, tgt, f, S.orbit_point(c, lerp(d0, d1, u), lerp(az0, az1, u), lerp(el0, el1, u)), c, lens=lens)
    orbit(0, G(1) - 1, -26, -20, 11.0, 10.4, 18, 20, c=(0.2, 0, 1.9))
    orbit(G(1), G(2) - 1, -10, -16, 14.0, 13.5, 16, 18, c=(2.4, 0, 1.6))
    orbit(G(2), G(3) - 1, -30, -22, 10.5, 9.8, 14, 16, c=(0.0, 0, 1.6))
    orbit(G(3), G(4) - 1, -8, 0, 11.0, 10.4, 12, 14, c=(0.0, 0, 2.0))
    orbit(G(4), G(5) - 1, -22, -30, 13.5, 12.8, 14, 16, c=(-2.9, 0, 1.6))
    orbit(G(5), G(6) - 1, -6, 2, 14.5, 15.0, 20, 22, c=(-2.4, -1.4, 1.6))
    orbit(G(6), G(7) - 1, -6, 2, 11.0, 10.6, 24, 26, c=(XB + 0.8, 0, 0.9))
    orbit(G(7), G(8) - 1, -14, -6, 14.0, 13.5, 10, 12, c=(XC + 0.2, 0, 2.1))
    orbit(G(8), G(9) - 1, -10, -2, 8.0, 7.5, 10, 12, c=(XC + 3.4, -0.3, 1.6))
    orbit(G(9), G(10) - 1, -8, 2, 17.0, 16.2, 18, 22, c=(XD, 0.6, 1.6))
    orbit(G(10), NF, 18, 30, 12.0, 14.5, 16, 20, c=(0.0, 0, 1.9))
    CUTS[:] = [G(k) - 1 for k in range(1, 11)]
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
anchors = {k_: v_ for k_, v_ in B.items() if k_ != "BF"}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS


# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How does Big Tech pay for *AI data centers*?")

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
        S.title(img, "*$27 billion* to build", t, 0)
        L(img, a, "campus", "HYPERION · LOUISIANA", t, 0.2, dx=-120, dy=-170, size=36)
        n_up = sum(1 for f in B_["BF"] if fi >= f + 4)
        if n_up:
            S.big_number(img, f"ABOUT ${n_up}B" if n_up < 27 else "ABOUT $27B", W / 2, 640, 99, 0, size=104)
            L(img, a, "money", "1 BUNDLE = $1B", t, cue(1, 1), dx=-40, dy=330, size=34)
        S.tag(img, 60, 1290, "CAMPUS MODEL ILLUSTRATIVE", size=28)
    elif k == 2:
        S.title(img, "A *separate company* owns it", t, 0)
        L(img, a, "ped", "JOINT VENTURE", t, cue(2, 0) + 0.3, dx=-40, dy=110, hi=True, size=42)
        L(img, a, "campus", "OWNS THE CAMPUS", t, cue(2, 2), dx=60, dy=-230, size=36)
    elif k == 3:
        S.title(img, "Who owns it: *80 / 20*", t, 0)
        L(img, a, "p80b", "BLUE OWL FUNDS 80%", t, cue(3, 0) + 0.2, dx=-40, dy=-80, size=36)
        L(img, a, "p20b", "META 20%", t, cue(3, 2) - 0.1, dx=40, dy=-330, hi=True, size=40)
        S.tag(img, 60, 470, "TO SCALE (SHARES)", size=28)
    elif k == 4:
        S.title(img, "Part of it is *borrowed*", t, 0)
        L(img, a, "inv", "BOND INVESTORS", t, 0.3, dx=60, dy=-230, size=36)
        L(img, a, "debt", "BORROWED", t, cue(4, 1) + 0.4, dx=60, dy=170, hi=True, size=40)
        S.tag(img, 60, 470, "DEBT SHARE ILLUSTRATIVE", size=28)
        note(img, "Meta release, Oct. 21, 2025: debt sold to PIMCO and other bond investors", y=560, t=t, t_in=cue(4, 2), size=26)
    elif k == 5:
        S.title(img, "Meta pays *rent*", t, 0)
        L(img, a, "meta", "META = TENANT", t, 0.3, dx=-60, dy=-260, hi=True, size=38)
        L(img, a, "rent", "RENT", t, cue(5, 1) + 0.5, dx=-80, dy=-190, size=36)
        L(img, a, "inv", "LENDERS PAID", t, cue(5, 2) + 0.4, dx=60, dy=-200, size=34)
        if t >= cue(5, 3) - 0.1:
            S.big_number(img, "4-YR FIRST TERM", W / 2, 1200, t, cue(5, 3) - 0.1, size=86, sub="options to extend")
        S.tag(img, 60, 470, "FLOWS ILLUSTRATIVE", size=28)
    elif k == 6:
        S.title(img, "The *16-year* safety net", t, 0)
        L(img, a, "lease", "FIRST LEASE: 4 YRS", t, 0.2, dx=-40, dy=-240, size=36)
        L(img, a, "guar", "GUARANTEE: FIRST 16 YRS", t, cue(6, 1) + 0.3, dx=-60, dy=190, hi=True, size=34)
        L(img, a, "cap", "CAPPED PAYMENT", t, cue(6, 3), dx=-60, dy=-260, size=36)
        S.tag(img, 60, 470, "TO SCALE (YEARS)", size=28)
        note(img, "Meta release: if a lease isn't renewed or is ended (conditions apply)", y=560, t=t, t_in=cue(6, 2), size=26)
    elif k == 7:
        S.title(img, "AI borrowing: *about 5x*", t, 0)
        L(img, a, "b130", "2023: $130B", t, 0.3, dx=-90, dy=-140, size=38)
        L(img, a, "b680", "BY OCT. 2026: $680B+", t, cue(7, 1) + 0.3, dx=-300, dy=60, hi=True, size=36)
        S.tag(img, 60, 470, "TO SCALE", size=28)
        note(img, "Federal Reserve, Financial Stability Report, Nov. 2026", y=1290, t=t, t_in=0.3, size=28)
    elif k == 8:
        S.title(img, "Lenders get *pickier*", t, 0)
        L(img, a, "arrow", "BORROWING COSTS UP", t, cue(8, 1), dx=-250, dy=210, hi=True, size=36)
        if t >= cue(8, 2) - 0.1:
            S.big_number(img, "1.95 → 2.57 PTS", W / 2, 570, t, cue(8, 2), size=86, sub="data-center bond (ABS) spreads")
        note(img, "TokenPost/CNBC, Dec. 17, 2026 · spread over Treasurys, Q1 vs 3 mos. to early Dec.", y=1300, t=t, t_in=0.3, size=25)
    elif k == 9:
        S.title(img, "Who holds the *debt*", t, 0)
        L(img, a, "hub", "AI DEBT", t, 0.2, dx=-280, dy=60, hi=True, size=38)
        L(img, a, "ins", "INSURERS", t, cue(9, 1) + 0.1, dx=-20, dy=-180, size=34)
        L(img, a, "fund", "BOND FUNDS", t, cue(9, 1) + 0.3, dx=0, dy=-150, size=34)
        L(img, a, "bank", "BANKS", t, cue(9, 1) + 0.5, dx=20, dy=-180, size=34)
        note(img, "Federal Reserve, Financial Stability Report, Nov. 2026", y=560, t=t, t_in=0.3, size=28)
    elif k == 10:
        S.title(img, "More *borrowed money*", t, 0, size=92)
        L(img, a, "debt", "BORROWED", t, 0.3, dx=60, dy=100, hi=True, size=40)
        note(img, "Educational only, not financial advice.", y=560, t=t, t_in=0.3, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_labels(img, a, t, video=False):
    L(img, a, "p20", "META OWNS 20%", t, 0, dx=-60, dy=(100 if video else 190), hi=True, size=44)
    L(img, a, "campus", "AI DATA CENTER", t, 0, dx=-80, dy=-150, size=40)
    if not video:
        note(img, "Meta's Hyperion campus, Louisiana · model illustrative", y=1655, t=t, t_in=0, size=28)
    else:
        note(img, "Meta's Hyperion campus, Louisiana · model illustrative", y=1560, t=t, t_in=0, size=28)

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
cues += [{"t": START[0] + cue(0, 1), "sound": "stamp", "gain_db": -9}]
cues += [{"t": (f + 4) / FPS, "sound": "tick", "gain_db": -16} for f in B_["BF"][::3]]
cues += [{"t": G(1, 2, 0.2) / FPS, "sound": "register", "gain_db": -8},
         {"t": G(2, 1, 0.1) / FPS, "sound": "swoosh_up", "gain_db": -9}, {"t": G(2, 2) / FPS, "sound": "thump", "gain_db": -9},
         {"t": G(3, 0, 0.3) / FPS, "sound": "swoosh_up", "gain_db": -10}, {"t": G(3, 2, -0.1) / FPS, "sound": "pop", "gain_db": -8},
         {"t": G(4, 0, 0.5) / FPS, "sound": "paper", "gain_db": -8}, {"t": G(4, 1, 0.6) / FPS, "sound": "thump", "gain_db": -8},
         {"t": G(5, 1, 0.3) / FPS, "sound": "clink", "gain_db": -10}, {"t": G(5, 2, 0.6) / FPS, "sound": "clink", "gain_db": -11},
         {"t": G(5, 3) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(6, 1, -0.1) / FPS, "sound": "riser", "gain_db": -11}, {"t": G(6, 3, -0.2) / FPS, "sound": "stamp", "gain_db": -9},
         {"t": G(7, 1, -0.1) / FPS, "sound": "swoosh_up", "gain_db": -9}, {"t": G(7, 1, 0.6) / FPS, "sound": "register", "gain_db": -9},
         {"t": G(8, 1, -0.1) / FPS, "sound": "riser", "gain_db": -10}, {"t": G(8, 2) / FPS, "sound": "pop", "gain_db": -8},
         {"t": G(9, 1, 0.0) / FPS, "sound": "pop", "gain_db": -10}, {"t": G(9, 1, 0.2) / FPS, "sound": "pop", "gain_db": -11},
         {"t": G(9, 1, 0.4) / FPS, "sound": "pop", "gain_db": -11},
         {"t": G(10, 1) / FPS, "sound": "chime", "gain_db": -9}]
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


