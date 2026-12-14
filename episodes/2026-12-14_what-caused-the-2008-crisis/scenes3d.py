#!/usr/bin/env python3
"""BB-20261214-040 What caused the 2008 financial crisis? (slot B, 2026-12-14). Built on templates/studio3d (plumbing via BB-20261214-039).
Hero 40:1 leverage tower (to scale) + bank; street of houses -> mortgage cards -> AAA bond crate; tower builds; what-if 2.5% loss; overnight loan ring; run + topple; BLS jobs bars; FCIC verdict.
Usage: python3 scenes3d.py spec.json OUT_DIR [--stills]"""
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
COVER_HOLD, LEAD, TAIL = 0.5, 0.15, 0.27
SPEED_K = 1.0
HOLD = {0: -0.064}                                 # extra beats after a scene's narration, e.g. {5: 0.6}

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
# ---------------------------------------------------------------- 3D BUILD (Blender)
import random
X0, XH, XT, XJ, XR = 0.0, 60.0, -60.0, 120.0, 180.0    # hero, street, build tower, jobs, verdict
CUTS = []
TH, SW, SD_ = 0.11, 2.4, 1.6                              # slab thickness, width, depth (40 + 1 slabs: to scale)
PED = 0.3

def hide_at(o, f, d=6, s1=1.0):
    o.keyframe_insert("scale", frame=f); o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f + d)

def bank(x0, y0):
    S.box((4.2, 2.6, 0.25), (x0, y0, 0.125), "metal", bevel=0.03)
    S.box((3.9, 2.3, 0.25), (x0, y0, 0.375), "metal", bevel=0.03)
    for k in range(4):
        S.cyl(0.24, 2.6, (x0 - 1.35 + 0.9 * k, y0 - 0.7, 1.8), (0, 0, 0), "white", verts=24)
    S.box((3.6, 1.8, 2.6), (x0, y0 + 0.35, 1.8), "white", bevel=0.03)
    S.box((4.0, 2.4, 0.3), (x0, y0, 3.25), "white", bevel=0.03)
    S.extrude_profile([(-2.0, 0.0), (2.0, 0.0), (0.0, 0.95)], 2.2, "white", loc=(x0, y0 + 1.1, 3.4), rot=(math.pi / 2, 0, 0))
    S.box((1.0, 0.08, 1.5), (x0, y0 - 0.86, 1.25), "dark", bevel=0.0)

def tower(x0, y0, build_from=None):
    """Pedestal + yellow capital slab + 40 sky asset slabs, parented to a stack empty. Returns (stack, yellow, slabs)."""
    S.box((SW + 0.5, SD_ + 0.5, PED), (x0, y0, PED / 2), "navy", bevel=0.04)
    yel = S.box((SW, SD_, TH), (x0, y0, PED + TH / 2), "yellow", bevel=0.012)
    st = S.empty((x0, y0, PED + TH), "stack")
    slabs = []
    for i in range(40):
        z = TH * i + TH / 2
        o = S.box((SW, SD_, TH * 0.96), (0, 0, 0), "sky" if i % 2 == 0 else "white", bevel=0.01)
        o.parent = st; o.location = (0, 0, z)
        if build_from is not None:
            f = build_from + i * 2
            move(o, [(f - 1, (0, 0, z + 6.0)), (f + 7, (0, 0, z))]); show(o, f - 1, d=3)
        slabs.append(o)
    return st, yel, slabs

def house(x, y, roof="red"):
    par = S.empty((x, y, 0), "house")
    ch = [S.box((1.4, 1.4, 1.1), (x, y, 0.55), "white", bevel=0.03),
          S.cone(1.15, 0.0, 0.8, (x, y, 1.5), (0, 0, math.pi / 4), roof, verts=4),
          S.box((0.35, 0.05, 0.6), (x, y - 0.71, 0.3), "dark", bevel=0.0),
          S.box((0.35, 0.05, 0.3), (x + 0.38, y - 0.71, 0.7), "sky", bevel=0.0)]
    for c in ch:
        c.parent = par; c.location = (c.location[0] - x, c.location[1] - y, c.location[2])
    return par

def build():
    S.reset()
    B = {}
    for x in (X0, XH, XT, XJ, XR):
        S.ground(26, 0, "ground").location = (x, 0, -0.02 if x else 0)
    # ================= stage 0: hero (scenes 0, 9)
    bank(X0 - 2.3, 1.8)
    st0, y0_, sl0 = tower(X0 + 1.3, 0.0)
    wob = [(0, 0), (G(0, 1) - 2, 0), (G(0, 1) + 6, 2.2), (G(0, 1) + 14, -1.8), (G(0, 1) + 22, 1.2), (G(0, 1) + 30, -0.6), (G(0, 1) + 38, 0)]
    for f, a in wob:
        st0.rotation_euler = (0, math.radians(a), 0); st0.keyframe_insert("rotation_euler", frame=max(0, f))
    B.update({"t0_top": (X0 + 1.3, 0, PED + TH * 41), "t0_yel": (X0 + 1.3 + SW / 2, -SD_ / 2, PED + TH / 2),
              "t0_mid": (X0 + 1.3 + SW / 2, -SD_ / 2, PED + TH * 30), "bank": (X0 - 2.3, 0.5, 3.6)})
    # ================= stage H: street, cards, bond crate (scenes 1, 2, 6a)
    hx = [XH - 4.4, XH - 2.2, XH, XH + 2.2, XH + 4.4]
    roofs = ["red", "navy", "orange", "navy", "red"]
    houses = [house(x, 1.6 + (0.5 if k % 2 else 0), roofs[k]) for k, x in enumerate(hx)]
    CR = (XH, -2.2, 0.65)
    crate = S.box((2.4, 1.6, 1.3), (0, 0, 0), "sky", bevel=0.05, name="crate"); crate.location = CR
    show(crate, G(2, 0) - 4, d=6)
    fc0 = G(2, 0, 0.1)
    for k, (x, hp) in enumerate(zip(hx, houses)):
        top = (x, 1.6 + (0.5 if k % 2 else 0), 3.0)
        card = S.box((0.75, 0.06, 0.95), (0, 0, 0), "white", bevel=0.01)
        for e in (0.5, -0.25, 0.0):
            pass
        line = S.box((0.5, 0.07, 0.05), (0, 0, 0), "dark", bevel=0.0); line.parent = card; line.location = (0, -0.01, 0.2)
        line2 = S.box((0.5, 0.07, 0.05), (0, 0, 0), "dark", bevel=0.0); line2.parent = card; line2.location = (0, -0.01, -0.05)
        f_in = G(1, 1, 0.0) + k * 4
        fa = fc0 + k * 3
        move(card, [(f_in, top), (fa, top), (fa + 16, (CR[0] + (k - 2) * 0.25, CR[1], CR[2] + 0.5))])
        show(card, f_in, fa + 16, d=5)
    fs = G(6, 0, 0.1)
    for hp in houses:
        p = tuple(hp.location); move(hp, [(fs, p), (fs + 24, (p[0], p[1], -0.75))])
    fq = G(6, 1, 0.0)
    crate.keyframe_insert("location", frame=fq); crate.location = (CR[0], CR[1], 0.32); crate.keyframe_insert("location", frame=fq + 10)
    crate.keyframe_insert("rotation_euler", frame=fq); crate.rotation_euler = (0, math.radians(-12), 0); crate.keyframe_insert("rotation_euler", frame=fq + 10)
    crate.keyframe_insert("scale", frame=fq); crate.scale = (1.08, 1.05, 0.48); crate.keyframe_insert("scale", frame=fq + 10)
    B.update({"house": (hx[1], 2.1 - 0.7, 1.4), "card": (hx[3], 2.1, 3.3), "crate": (CR[0] + 1.2, CR[1] - 0.8, CR[2] + 0.4),
              "street": (hx[2], 1.0, 0.6)})
    # ================= stage T: build tower, what-if, overnight ring, topple (scenes 3, 4, 5, 6b)
    st, yel, sl = tower(XT, 0.0, build_from=G(3, 1, -0.2))
    ftop = G(4, 1, 0.0)                     # top slab (1 of 40) flies off
    top = sl[-1]; zt = TH * 39 + TH / 2
    top.keyframe_insert("location", frame=ftop)
    top.location = (3.0, -0.8, zt + 0.2); top.keyframe_insert("location", frame=ftop + 14)
    top.keyframe_insert("rotation_euler", frame=ftop); top.rotation_euler = (0.4, 0.6, 0.3); top.keyframe_insert("rotation_euler", frame=ftop + 14)
    top.scale = (1, 1, 1); top.keyframe_insert("scale", frame=ftop + 14); top.scale = (0.0001,) * 3; top.keyframe_insert("scale", frame=ftop + 20)
    fy = G(4, 2, 0.0)                       # yellow capital flattens; stack drops by one slab
    yz = PED + TH / 2
    yel.scale = (1, 1, 1); yel.keyframe_insert("scale", frame=0); yel.keyframe_insert("scale", frame=fy)
    yel.location = (XT, 0, yz); yel.keyframe_insert("location", frame=0); yel.keyframe_insert("location", frame=fy)
    yel.scale = (1.0, 1.0, 0.0001); yel.keyframe_insert("scale", frame=fy + 12)
    yel.location = (XT, 0, PED); yel.keyframe_insert("location", frame=fy + 12)
    sz = PED + TH
    st.location = (XT, 0, sz); st.keyframe_insert("location", frame=0); st.keyframe_insert("location", frame=fy)
    st.location = (XT, 0, PED); st.keyframe_insert("location", frame=fy + 12)
    fr = G(5)                                # what-if ends: restore
    yel.keyframe_insert("scale", frame=fr); yel.keyframe_insert("location", frame=fr)
    yel.scale = (1, 1, 1); yel.location = (XT, 0, yz); yel.keyframe_insert("scale", frame=fr + 8); yel.keyframe_insert("location", frame=fr + 8)
    st.keyframe_insert("location", frame=fr); st.location = (XT, 0, sz); st.keyframe_insert("location", frame=fr + 8)
    top.keyframe_insert("location", frame=fr); top.location = (0, 0, zt); top.keyframe_insert("location", frame=fr + 8)
    top.keyframe_insert("rotation_euler", frame=fr); top.rotation_euler = (0, 0, 0); top.keyframe_insert("rotation_euler", frame=fr + 8)
    top.keyframe_insert("scale", frame=fr); top.scale = (1, 1, 1); top.keyframe_insert("scale", frame=fr + 6)
    # overnight ring of loan beads
    fb0, fb1 = G(5, 0, 0.2), G(6, 2, 0.1)
    R_, zc = 2.6, PED + TH * 22
    ringp = [(XT + R_ * math.cos(2 * math.pi * k / 36), 0.0 + R_ * 0.75 * math.sin(2 * math.pi * k / 36), zc + 0.35 * math.sin(2 * math.pi * k / 36)) for k in range(37)]
    ring = S.tube(ringp, 0.03, "metal", "ring"); S.grow(ring, fb0, fb0 + 18)
    cum = plen(ringp); Lr = cum[-1]; v = Lr / (2.4 * FPS)
    for j in range(10):
        o = S.sphere(0.17, (0, 0, 0), "white", seg_=12)
        o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=fb0 + 2 * j)
        o.scale = (1,) * 3; o.keyframe_insert("scale", frame=fb0 + 2 * j + 6); o.keyframe_insert("scale", frame=fb1 + j)
        o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=fb1 + j + 5)
        for f in range(max(0, fb0 - 2), fb1 + 20, 2):
            o.location = at(ringp, cum, Lr * j / 10 + v * (f - fb0)); o.keyframe_insert("location", frame=f)
        linear(o)
    ring.keyframe_insert("scale", frame=fb1 + 4); ring.scale = (0.0001,) * 3; ring.keyframe_insert("scale", frame=fb1 + 12)
    ftp = G(6, 3, -0.1)                      # topple
    rng = random.Random(7)
    for i, o in enumerate(sl):
        z = TH * i + TH / 2
        o.keyframe_insert("location", frame=ftp + i // 4); o.keyframe_insert("rotation_euler", frame=ftp + i // 4)
        side = 1 if i % 2 else -1
        o.location = (side * rng.uniform(1.6, 3.8), rng.uniform(-1.6, 1.4), -0.3 + rng.uniform(0, 0.5))
        o.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-1.2, 1.2), rng.uniform(-1.0, 1.0))
        o.keyframe_insert("location", frame=ftp + i // 4 + 18); o.keyframe_insert("rotation_euler", frame=ftp + i // 4 + 18)
    B.update({"tt_top": (XT, 0, PED + TH * 41), "tt_yel": (XT - SW / 2, -SD_ / 2, PED + TH / 2),
              "tt_mid": (XT + SW / 2, -SD_ / 2, PED + TH * 22), "tt_fly": (XT + 3.0, -0.8, zt + 0.2), "ring": (XT - R_, 0, zc)})
    # ================= stage J: jobs bars to scale (scene 7)
    K = 0.045                                 # units per million jobs
    h1, h2 = 138 * K, 129 * K
    fj = G(7, 0, 0.1)
    for (x, h, col, f0) in ((XJ - 1.5, h1, "white", fj), (XJ + 1.5, h2, "sky", fj + 8)):
        e = S.empty((x, 0, 0), "bar"); b = S.box((1.8, 1.4, 1.0), (0, 0, 0), col, bevel=0.03); b.parent = e; b.location = (0, 0, 0.5)
        e.scale = (1, 1, 0.0001); e.keyframe_insert("scale", frame=0); e.keyframe_insert("scale", frame=f0)
        e.scale = (1, 1, h); e.keyframe_insert("scale", frame=f0 + 20)
    ge = S.empty((XJ + 1.5, 0, h2), "gap"); gb = S.box((1.84, 1.44, 1.0), (0, 0, 0), "yellow", bevel=0.02); gb.parent = ge; gb.location = (0, 0, 0.5)
    fg = G(7, 1, 0.3)
    ge.scale = (1, 1, 0.0001); ge.keyframe_insert("scale", frame=0); ge.keyframe_insert("scale", frame=fj + 8)
    ge.scale = (1, 1, h1 - h2); ge.keyframe_insert("scale", frame=fj + 28); ge.keyframe_insert("scale", frame=fg + 20)
    ge.scale = (1, 1, 0.0001); ge.keyframe_insert("scale", frame=fg + 40)
    S.box((6.0, 1.8, 0.06), (XJ, 0, 0.03), "navy", bevel=0.0)
    B.update({"b1": (XJ - 1.5, -0.7, h1), "b2": (XJ + 1.5, -0.7, h2 * 0.7), "gap": (XJ + 1.5 + 0.9, -0.7, (h1 + h2) / 2)})
    # ================= stage R: verdict (scene 8)
    fbk = G(8, 0, 0.0)
    bk = S.empty((XR - 1.0, 0, 0), "book")
    ch = [S.box((3.0, 0.7, 4.0), (0, 0, 2.0), "navy", bevel=0.05), S.box((2.8, 0.6, 3.8), (0, 0.06, 2.0), "white", bevel=0.02),
          S.box((2.0, 0.05, 0.35), (0, -0.37, 3.1), "yellow", bevel=0.0), S.box((1.6, 0.05, 0.12), (0, -0.37, 2.6), "white", bevel=0.0),
          S.box((1.6, 0.05, 0.12), (0, -0.37, 2.35), "white", bevel=0.0)]
    for c in ch: c.parent = bk
    move(bk, [(fbk, (XR - 1.0, 0, 5.0)), (fbk + 12, (XR - 1.0, 0, 0))]); show(bk, fbk, d=4)
    for j in range(3):
        o = S.box((1.2, 0.22, 2.4), (0, 0, 0), "metal", bevel=0.03)
        f0 = G(8, 2, 0.0) + j * 4
        move(o, [(f0, (XR + 7.0, -0.2 + 0.3 * j, 1.2)), (f0 + 14, (XR + 1.6 + 0.35 * j, -0.2 + 0.3 * j, 1.2))]); show(o, f0, d=4)
    B.update({"book": (XR - 1.0, -0.4, 4.1), "diss": (XR + 2.0, -0.3, 2.5)})
    # ================= camera
    cam, tgt = S.camera(35); cam.data.clip_end = 45
    c0 = (X0 + 0.2, 0.4, 2.4)
    S.cam_key(cam, tgt, 0, orb(-16, 9, 11.5, c0), (X0 + 0.3, 0.4, 2.7), lens=35)
    S.cam_key(cam, tgt, G(1) - 1, orb(-9, 8, 10.5, c0), (X0 + 0.4, 0.4, 2.6), lens=35)
    cH = (XH, 0.6, 1.4)
    S.cam_key(cam, tgt, G(1), orb(-20, 14, 11.5, cH), (XH - 0.6, 0.6, 1.5), lens=35)
    S.cam_key(cam, tgt, G(2) - 1, orb(-8, 16, 11.0, cH), (XH, 0.6, 1.5), lens=35)
    cH2 = (XH, -0.6, 1.2)
    S.cam_key(cam, tgt, G(2), orb(6, 18, 11.5, cH2), (XH + 0.2, -0.6, 1.4), lens=35)
    S.cam_key(cam, tgt, G(3) - 1, orb(-4, 22, 10.5, cH2), (XH, -0.9, 1.1), lens=35)
    cT = (XT, 0, 2.6)
    S.cam_key(cam, tgt, G(3), orb(-20, 8, 10.0, cT), (XT, 0, 2.4), lens=35)
    S.cam_key(cam, tgt, G(4) - 1, orb(-12, 10, 10.5, cT), (XT, 0, 2.8), lens=35)
    S.cam_key(cam, tgt, G(4), orb(14, 6, 10.0, cT), (XT + 0.6, 0, 2.8), lens=35)
    S.cam_key(cam, tgt, G(5) - 1, orb(8, 8, 10.5, cT), (XT + 0.6, 0, 2.7), lens=35)
    S.cam_key(cam, tgt, G(5), orb(-6, 20, 11.5, cT), (XT, 0, 2.6), lens=35)
    S.cam_key(cam, tgt, G(6) - 1, orb(6, 18, 11.5, cT), (XT, 0, 2.6), lens=35)
    S.cam_key(cam, tgt, G(6), orb(-14, 18, 13.0, cH), (XH, 0.2, 1.2), lens=35)
    S.cam_key(cam, tgt, G(6, 2) - 1, orb(-6, 18, 12.5, cH), (XH, 0.0, 1.1), lens=35)
    S.cam_key(cam, tgt, G(6, 2), orb(-10, 14, 14.5, cT), (XT, 0, 2.4), lens=35)
    S.cam_key(cam, tgt, G(7) - 1, orb(-2, 18, 15.5, cT), (XT, 0, 2.0), lens=35)
    cJ = (XJ, 0, 2.8)
    S.cam_key(cam, tgt, G(7), orb(-10, 8, 17.0, cJ), (XJ, 0, 3.0), lens=35)
    S.cam_key(cam, tgt, G(8) - 1, orb(-2, 8, 16.5, cJ), (XJ, 0, 3.0), lens=35)
    cR = (XR + 0.6, 0, 2.2)
    S.cam_key(cam, tgt, G(8), orb(-12, 10, 12.5, cR), (XR + 0.4, 0, 2.2), lens=35)
    S.cam_key(cam, tgt, G(9) - 1, orb(-4, 10, 12.0, cR), (XR + 0.4, 0, 2.2), lens=35)
    S.cam_key(cam, tgt, G(9), orb(-8, 9, 11.0, c0), (X0 + 0.4, 0.4, 2.6), lens=35)
    S.cam_key(cam, tgt, NF, orb(-22, 12, 13.5, c0), (X0 + 0.3, 0.4, 2.8), lens=35)
    CUTS[:] = [G(k) - 1 for k in range(1, 10)] + [G(6, 2) - 1]
    for o in (cam, tgt, cam.data):
        for fc in fcurves_of(o):
            for kp in fc.keyframe_points:
                if int(kp.co[0]) in CUTS:
                    kp.interpolation = "CONSTANT"
                if int(kp.co[0]) - 1 in CUTS:
                    kp.handle_left_type = "VECTOR"; kp.handle_right_type = "VECTOR"
            fc.update()
    return B

def orb(az, el, R, c):
    return S.orbit_point(c, R, az, el)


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
COVER_TITLE = SPEC.get("cover_title", "What caused *the 2008 crash?*")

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
        S.title(img, "A *3%* dip could sink a big investment bank", t, 0.25, size=80)
        S.tag(img, 60, 520, "TO SCALE: 40 TO 1 · BANK ILLUSTRATIVE", size=30)
        L(img, a, "t0_yel", "THE BANK'S OWN $1", t, cue(0, 2), dx=90, dy=-110, hi=True)
        L(img, a, "t0_mid", "$40 OF ASSETS", t, cue(0, 2) + 0.4, dx=110, dy=-90)
    elif k == 1:
        S.title(img, "Step 1 · *Easy loans*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "card", "MORTGAGE", t, cue(1, 1) + 0.3, dx=40, dy=-170)
        if t >= cue(1, 2): note(img, "\"took eager borrowers' qualifications on faith\" · FCIC", y=1250, t=t, t_in=cue(1, 2), size=34)
    elif k == 2:
        S.title(img, "Step 2 · *Bundle & rate*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "crate", "MORTGAGE BOND", t, cue(2, 1), dx=60, dy=200)
        if t >= cue(2, 3): S.big_number(img, "AAA", W / 2, 640, t, cue(2, 3), size=170, sub="top rating")
    elif k == 3:
        S.title(img, "Step 3 · *Borrow & stack*", t, 0)
        S.tag(img, 60, 470, "TO SCALE: 40 TO 1 · AS HIGH AS, 2007, FCIC", size=28)
        L(img, a, "tt_mid", "$40 OF ASSETS", t, cue(3, 2), dx=170, dy=-40)
        L(img, a, "tt_yel", "$1 OWN MONEY", t, cue(3, 3), dx=-150, dy=-120, hi=True)
    elif k == 4:
        S.title(img, "The *math*", t, 0)
        S.tag(img, 60, 470, "WHAT-IF · ILLUSTRATIVE")
        L(img, a, "tt_fly", "LOSE $1 OF $40 (2.5%)", t, cue(4, 1) + 0.3, dx=-60, dy=-140)
        if t >= cue(4, 2) + 0.3: S.big_number(img, "OWN $1: GONE", W / 2, 1210, t, cue(4, 2) + 0.3, size=104)
    elif k == 5:
        S.title(img, "Step 4 · *Overnight money*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        L(img, a, "ring", "OVERNIGHT LOANS", t, cue(5, 1), dx=60, dy=-330, hi=True)
        if t >= cue(5, 2): note(img, "renewed every day · FCIC, 2011", y=1250, t=t, t_in=cue(5, 2), size=40)
    elif k == 6:
        S.title(img, "The *run*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t < cue(6, 2):
            L(img, a, "street", "HOME PRICES ≈ -30%", t, cue(6, 0) + 0.2, dx=0, dy=-330, hi=True)
            note(img, "mid-2006 to mid-2009 · Federal Reserve History", y=1250, t=t, t_in=cue(6, 0) + 0.4, size=32)
            L(img, a, "crate", "BONDS LOSE VALUE", t, cue(6, 1), dx=80, dy=190)
        else:
            L(img, a, "ring", "LOANS PULLED", t, cue(6, 2) + 0.1, dx=40, dy=-300)
            if t >= cue(6, 3) + 0.2: S.big_number(img, "LEHMAN: BANKRUPT", W / 2, 1150, t, cue(6, 3) + 0.2, size=84, sub="Sept. 15, 2008")
    elif k == 7:
        S.title(img, "*Jobs* followed", t, 0)
        S.tag(img, 60, 470, "BARS TO SCALE · BLS")
        L(img, a, "b1", "JAN 2008 · 138M", t, cue(7, 0) + 0.5, dx=70, dy=-50)
        L(img, a, "b2", "FEB 2010 · 129M", t, cue(7, 1), dx=90, dy=120)
        L(img, a, "gap", "≈ 9M FEWER", t, cue(7, 1) + 0.4, dx=110, dy=-150, hi=True)
        note(img, "U.S. total nonfarm payroll jobs, BLS", y=1250, t=t, t_in=0.4, size=34)
    elif k == 8:
        S.title(img, "The *verdict*", t, 0)
        note(img, "Financial Crisis Inquiry Commission, Jan. 2011", y=520, t=t, t_in=0.3, size=34)
        if t >= cue(8, 1): S.big_number(img, "AVOIDABLE", W / 2, 1180, t, cue(8, 1), size=120, sub="majority conclusion")
        L(img, a, "diss", "DISSENTS", t, cue(8, 2) + 0.4, dx=60, dy=-200)
    elif k == 9:
        S.title(img, "Remember *40 to 1*", t, 0)
        S.tag(img, 60, 470, "TO SCALE: 40 TO 1")
        if t >= cue(9, 1): S.big_number(img, "40 : 1", W / 2, 1200, t, cue(9, 1), size=150)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 10)]
cues += [{"t": G(6, 2) / FPS, "sound": "whoosh", "gain_db": -9},
         {"t": G(0, 1) / FPS + 0.2, "sound": "thump", "gain_db": -8},
         {"t": G(1, 1) / FPS, "sound": "pop", "gain_db": -9},
         {"t": G(2, 0, 0.6) / FPS, "sound": "swoosh_up", "gain_db": -9}, {"t": START[2] + cue(2, 3), "sound": "stamp", "gain_db": -7},
         {"t": G(3, 1) / FPS, "sound": "riser", "gain_db": -10}, {"t": START[3] + cue(3, 3), "sound": "pop", "gain_db": -8},
         {"t": G(4, 1) / FPS, "sound": "swoosh_up", "gain_db": -8}, {"t": G(4, 2, 0.3) / FPS, "sound": "crack", "gain_db": -6},
         {"t": G(5, 0, 0.2) / FPS, "sound": "tick", "gain_db": -10}, {"t": START[5] + cue(5, 2), "sound": "tick", "gain_db": -10},
         {"t": G(6, 0, 0.2) / FPS, "sound": "thump", "gain_db": -8}, {"t": G(6, 3) / FPS, "sound": "crack", "gain_db": -5},
         {"t": G(7, 0, 0.2) / FPS, "sound": "register", "gain_db": -9}, {"t": START[7] + cue(7, 1) + 0.4, "sound": "thump", "gain_db": -8},
         {"t": START[8] + cue(8, 1), "sound": "stamp", "gain_db": -6}, {"t": START[8] + cue(8, 2) + 0.4, "sound": "paper", "gain_db": -8},
         {"t": START[9] + cue(9, 1), "sound": "chime", "gain_db": -8}]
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

