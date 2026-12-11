#!/usr/bin/env python3
"""BB-20261211-034 Why do hybrids get better mileage in city traffic? (slot B, 2026-12-11). Built on templates/studio3d (plumbing from examples/planes.py).
SUV at a red light -> to-scale EPA mpg columns -> brake disc heat -> hybrid chassis cutaway (regen beads in, assist beads out, engine off)
-> city street with three stops -> highway cruise (+14 vs +4) -> hero.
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
COVER_HOLD, LEAD, TAIL = 0.5, 0.15, 0.38
SPEED_K = 1.0
HOLD = {}                                      # extra beats after a scene's narration, e.g. {5: 0.6}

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

def kf(o, f, loc=None, scale=None, rot=None):
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        o.keyframe_insert("scale", frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)

def set_interp(o, it="LINEAR"):
    for fc in fcurves_of(o):
        for kp in fc.keyframe_points:
            kp.interpolation = it
HX = 0.0        # hero street stage (S0, S7)
CHX = -300.0    # to-scale mpg chart (S1)
BKX = 150.0     # brake wheel cutaway (S2)
CSX = 300.0     # hybrid chassis cutaway (S3, S4)
CTX = 450.0     # city street (S5)
HWX = 750.0     # highway (S6)
MPG = 0.12      # chart units per mpg
CUTS = []
STOP_X = 0.4    # hero car stop position (front bumper just before the crosswalk)

def car(x, y=0.0, s=1.0, name="car", body="white"):
    """Generic toy SUV facing +X (no brand likeness). Returns (parent, [wheel empties])."""
    par = S.empty((x, y, 0), name)
    r = 0.42 * s
    p = [S.box((4.6 * s, 1.9 * s, 0.95 * s), (0, 0, r + 0.47 * s), body, bevel=0.16 * s),
         S.box((4.64 * s, 1.94 * s, 0.26 * s), (0, 0, r + 0.02 * s), "dark", bevel=0.08 * s),
         S.box((2.9 * s, 1.74 * s, 0.78 * s), (-0.35 * s, 0, r + 0.95 * s + 0.36 * s), body, bevel=0.14 * s),
         S.box((2.96 * s, 1.78 * s, 0.46 * s), (-0.35 * s, 0, r + 0.95 * s + 0.36 * s), "glass", bevel=0.1 * s),
         S.box((0.12 * s, 0.5 * s, 0.18 * s), (2.3 * s, 0.6 * s, r + 0.72 * s), "glass", bevel=0.03 * s),
         S.box((0.12 * s, 0.5 * s, 0.18 * s), (2.3 * s, -0.6 * s, r + 0.72 * s), "glass", bevel=0.03 * s),
         S.box((0.1 * s, 0.4 * s, 0.16 * s), (-2.3 * s, 0.65 * s, r + 0.75 * s), "red", bevel=0.03 * s),
         S.box((0.1 * s, 0.4 * s, 0.16 * s), (-2.3 * s, -0.65 * s, r + 0.75 * s), "red", bevel=0.03 * s),
         S.box((2.4 * s, 0.07 * s, 0.07 * s), (-0.35 * s, 0.75 * s, r + 1.75 * s), "metal", bevel=0.02 * s),
         S.box((2.4 * s, 0.07 * s, 0.07 * s), (-0.35 * s, -0.75 * s, r + 1.75 * s), "metal", bevel=0.02 * s)]
    S.parent(p, par)
    wheels = []
    for wx in (1.45, -1.45):
        for wy in (0.9, -0.9):
            we = S.empty((wx * s, wy * s, r), f"{name}_w"); we.parent = par
            t = S.cyl(r, 0.34 * s, (0, 0, 0), (math.pi / 2, 0, 0), "dark", verts=36, bevel=0.04 * s)
            h = S.cyl(r * 0.55, 0.36 * s, (0, 0, 0), (math.pi / 2, 0, 0), "metal", verts=24, bevel=0.02 * s)
            sp = S.box((r * 1.0, 0.37 * s, r * 0.16), (0, 0, 0), "white", bevel=0.01)
            S.parent([t, h, sp], we)
            wheels.append(we)
    return par, wheels

def traffic_light(x, y, h=4.2, s=1.0, name="tl"):
    par = S.empty((x, y, 0), name)
    p = [S.cyl(0.09 * s, h * s, (0, 0, h * s / 2), (0, 0, 0), "metal", verts=16),
         S.box((0.5 * s, 0.45 * s, 1.3 * s), (0, 0, h * s + 0.4 * s), "dark", bevel=0.06 * s),
         S.sphere(0.17 * s, (0, -0.24 * s, h * s + 0.82 * s), "red"),
         S.sphere(0.15 * s, (0, -0.22 * s, h * s + 0.4 * s), "#4A4A3A"),
         S.sphere(0.15 * s, (0, -0.22 * s, h * s - 0.02 * s), "#2F4A3A")]
    S.parent(p, par)
    return par

def road(x0, x1, y=0.0, w=5.0, dashes=True):
    L = x1 - x0; cx = (x0 + x1) / 2
    S.box((L, w, 0.1), (cx, y, 0.0), "dark", bevel=0.02)
    S.box((L, 2.0, 0.16), (cx, y + w / 2 + 1.0, 0.03), "metal", bevel=0.03)
    S.box((L, 2.0, 0.16), (cx, y - w / 2 - 1.0, 0.03), "metal", bevel=0.03)
    if dashes:
        xx = x0 + 0.6
        while xx < x1 - 1.2:
            S.box((1.2, 0.12, 0.02), (xx + 0.6, y, 0.06), "white", bevel=0.0); xx += 2.6

def path_at(pts, u):
    """Point at fraction u along a polyline."""
    seglen = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(seglen); d = max(0.0, min(1.0, u)) * tot
    for i, L in enumerate(seglen):
        if d <= L or i == len(seglen) - 1:
            v = d / L if L else 0
            return tuple(lerp(pts[i][j], pts[i + 1][j], v) for j in range(3))
        d -= L

def beads(n, pts, f0, f1, travel=18, gap=5, r=0.13, name="bead"):
    """n yellow beads stream along pts, a new one every `gap` frames from f0 to f1; each takes `travel` frames."""
    objs = []
    for i in range(n):
        o = S.sphere(r, (0, 0, 0), "yellow", seg_=16, name=f"{name}{i}"); objs.append(o)
    for f in range(f0 - 2, f1 + travel + 3):
        for i, o in enumerate(objs):
            # bead i launches at f0 + i*gap + k*n*gap
            per = n * gap
            if f < f0 + i * gap:
                kf(o, f, loc=pts[0], scale=0.0001); continue
            ph = (f - f0 - i * gap) % per
            launch = f - ph
            if launch > f1 or ph > travel:
                kf(o, f, loc=pts[-1], scale=0.0001); continue
            u = ph / travel
            sc = min(1.0, ph / 3.0, (travel - ph) / 3.0 + 0.0001)
            kf(o, f, loc=path_at(pts, ease(u)), scale=max(sc, 0.0001))
    for o in objs:
        set_interp(o, "CONSTANT")
    return objs

def spin(wheels, f0, f1, speed_fn):
    """Rotate wheel empties about their local axle; speed_fn(f) gives radians per frame."""
    ang = 0.0
    for f in range(f0, f1 + 1):
        ang -= speed_fn(f)
        if f % 2 == 0 or f in (f0, f1):
            for w_ in wheels:
                kf(w_, f, rot=(0, ang, 0))
    for w_ in wheels:
        set_interp(w_)

def drive(par, wheels, f0, f1, xs_fn, y=0.0, r=0.42):
    prev = xs_fn(f0); ang = 0.0
    for f in range(f0, f1 + 1):
        x = xs_fn(f); ang -= (x - prev) / r; prev = x
        if f % 2 == 0 or f in (f0, f1):
            kf(par, f, loc=(x, y, 0))
            for w_ in wheels:
                kf(w_, f, rot=(0, ang, 0))
    set_interp(par)
    for w_ in wheels:
        set_interp(w_)

def build():
    S.reset()
    B = {}
    # ================= HERO street (S0, S7)
    road(HX - 16, HX + 16)
    for j in range(7):   # crosswalk stripes across the road (x = 3.0 .. 4.4)
        S.box((1.4, 0.42, 0.02), (HX + 3.7, -2.1 + j * 0.7, 0.07), "white", bevel=0.0)
    traffic_light(HX + 5.0, -3.4, name="tl_hero")
    for (bx, by, w_, d_, h_, col) in ((-9, 7.5, 4.0, 3.5, 7.0, "navy"), (-4.2, 8.2, 4.4, 3.5, 10.0, "blue"),
                                      (1.0, 7.6, 4.0, 3.2, 6.0, "white"), (5.8, 8.4, 4.6, 3.6, 9.0, "navy"),
                                      (10.6, 7.6, 4.0, 3.2, 5.5, "blue")):
        S.box((w_, d_, h_), (HX + bx, by, h_ / 2), col, bevel=0.06)
        for zz in np.arange(1.2, h_ - 0.6, 1.3):
            S.box((w_ * 0.8, 0.05, 0.5), (HX + bx, by - d_ / 2 - 0.02, zz), "glass", bevel=0.01)
    hero, hw = car(STOP_X - 2.4, 0.0, 1.0, "hero")
    fstop = G(0, 1, -0.1)
    def hx(f):
        return lerp(STOP_X - 2.4, STOP_X, ease_out(seg(f, G(0) + 2, fstop)))
    drive(hero, hw, 0, G(1) + 1, hx)
    kf(hero, G(7) - 2, loc=(STOP_X, 0, 0))
    # S7 beads rise from the front wheels into the car (recycled braking energy)
    hb = beads(6, [(STOP_X + 1.45, -1.0, 0.42), (STOP_X + 1.0, -0.6, 1.0), (STOP_X - 0.6, -0.3, 1.0)],
               G(7, 2, -0.2), G(7, 4), travel=16, gap=5, r=0.14, name="hb")
    B["roof"] = (STOP_X - 0.35, 0.0, 2.3); B["hwheel"] = (STOP_X + 1.45, -1.1, 0.42)

    # ================= CHART (S1): to-scale EPA mpg columns
    S.box((7.6, 3.2, 0.25), (CHX, 0.4, -0.125), "ground", bevel=0.06)
    cols = [("hyb_city", -2.7, 41, "yellow", G(1, 1, 0.0)), ("hyb_hwy", -1.3, 38, "blue", G(1, 1, 0.5)),
            ("gas_city", 1.3, 27, "white", G(1, 3, 0.0)), ("gas_hwy", 2.7, 34, "white", G(1, 3, 0.5))]
    for nm, dx, v, col, fg in cols:
        o = S.box((1.1, 1.1, 1.0), (0, 0, 0), col, bevel=0.03, name=nm)
        h_ = v * MPG
        for f in range(G(1) - 2, G(2) + 2, 2):
            u = max(ease(seg(f, fg, fg + 14)), 0.0005)
            kf(o, f, loc=(CHX + dx, 0.4, h_ * u / 2), scale=(1, 1, h_ * u))
        set_interp(o)
        B[nm] = (CHX + dx, -0.2, h_)
    B["hyb_base"] = (CHX - 2.0, -0.8, 0.0); B["gas_base"] = (CHX + 2.0, -0.8, 0.0)

    # ================= BRAKE wheel (S2)
    S.box((6, 4, 0.3), (BKX, 1.0, -1.95), "ground", bevel=0.05)
    bw = S.empty((BKX, 0.4, 0), "bw")
    tire = S.cyl(1.7, 0.9, (0, 0, 0), (math.pi / 2, 0, 0), "dark", verts=64, bevel=0.12)
    rim = S.cyl(1.05, 0.95, (0, 0, 0), (math.pi / 2, 0, 0), "metal", verts=48, bevel=0.03)
    spokes = [S.box((1.9, 0.12, 0.22), (0, -0.52, 0), "white", bevel=0.02, rot=(0, a_, 0)) for a_ in (0, math.pi / 3, 2 * math.pi / 3)]
    S.parent([tire, rim] + spokes, bw)
    disc = S.cyl(0.95, 0.08, (BKX, -0.25, 0), (math.pi / 2, 0, 0), "metal", verts=48)
    glow = S.cyl(0.97, 0.1, (BKX, -0.28, 0), (math.pi / 2, 0, 0), "#E8501A", verts=48, name="glow")
    S.box((0.55, 0.5, 0.9), (BKX + 0.85, -0.3, 0.45), "navy", bevel=0.08, rot=(0, -0.5, 0))   # caliper
    fb = G(2, 0, 0.3); fh = G(2, 1)
    spd = lambda f: 0.32 * (1 - ease(seg(f, fb, fh + 12)))
    ang = 0.0
    for f in range(G(2) - 2, G(3) + 2):
        ang -= spd(f)
        if f % 2 == 0:
            kf(bw, f, rot=(0, ang, 0))
            g = max(ease(seg(f, fb, fh)), 0.0001)
            kf(glow, f, scale=(g, 1, g))
    set_interp(bw); set_interp(glow)
    heat = []
    for j, hx_ in enumerate((-0.5, 0.0, 0.5)):
        pts = [(BKX + hx_ + 0.18 * math.sin(k * 1.3 + j), -0.4, 1.0 + k * 0.35) for k in range(8)]
        tb = S.tube(pts, 0.06, "#E8501A", f"heat{j}"); S.grow(tb, fh + j * 3, fh + 18 + j * 3); heat.append(tb)
    B["disc"] = (BKX + 0.6, -0.4, -0.3); B["heat"] = (BKX, -0.4, 3.4)

    # ================= HYBRID CHASSIS cutaway (S3, S4)
    S.box((8.0, 5.0, 0.3), (CSX, 0.2, -0.15), "ground", bevel=0.06)
    sc_ = 1.0
    S.box((5.4, 2.2, 0.14), (CSX, 0, 0.62), "metal", bevel=0.03)
    cw = []
    for wx in (1.85, -1.85):
        for wy in (1.2, -1.2):
            we = S.empty((CSX + wx, wy, 0.62), "cw")
            t = S.cyl(0.62, 0.38, (0, 0, 0), (math.pi / 2, 0, 0), "dark", verts=40, bevel=0.05)
            h = S.cyl(0.34, 0.4, (0, 0, 0), (math.pi / 2, 0, 0), "metal", verts=24)
            sp = S.box((0.62, 0.41, 0.1), (0, 0, 0), "white", bevel=0.01)
            S.parent([t, h, sp], we); cw.append(we)
    S.cyl(0.07, 2.4, (CSX + 1.85, 0, 0.62), (math.pi / 2, 0, 0), "metal", verts=12)   # front axle
    S.cyl(0.07, 2.4, (CSX - 1.85, 0, 0.62), (math.pi / 2, 0, 0), "metal", verts=12)
    eng = S.box((1.1, 1.3, 0.9), (CSX + 1.55, 0, 1.2), "metal", bevel=0.08)
    for j in range(3):
        S.cyl(0.16, 0.3, (CSX + 1.25 + j * 0.3, 0, 1.75), (0, 0, 0), "metal", verts=16)
    engon = [S.cyl(0.13, 0.16, (CSX + 1.25 + j * 0.3, 0, 1.92), (0, 0, 0), "orange", verts=16, name=f"engon{j}") for j in range(3)]
    mot = S.cyl(0.42, 0.85, (CSX + 0.55, 0, 1.05), (math.pi / 2, 0, 0), "white", verts=40, bevel=0.04)
    S.torus(0.43, 0.05, (CSX + 0.55, -0.43, 1.05), (math.pi / 2, 0, 0), "navy")
    cells = []
    for j in range(5):
        S.box((0.34, 1.5, 0.42), (CSX - 1.95 + j * 0.4, 0, 0.92), "navy", bevel=0.03)
        c = S.box((0.36, 1.52, 0.44), (CSX - 1.95 + j * 0.4, 0, 0.92), "yellow", bevel=0.03, name=f"cell{j}"); cells.append(c)
    S.tube([(CSX + 1.85, -0.2, 0.75), (CSX + 0.9, -0.2, 1.0), (CSX + 0.1, -0.2, 1.0), (CSX - 1.0, -0.2, 1.2)], 0.035, "sky", "cable")
    prof = [(-2.75, 0.85), (-2.75, 2.0), (-2.15, 2.85), (1.0, 2.85), (1.85, 2.05), (2.75, 1.85), (2.75, 0.85)]
    for yy in (1.15, -1.15):
        S.tube([(CSX + x_, yy, z_) for x_, z_ in prof], 0.04, "sky", "outline")
    for x_, z_ in prof[1:-1]:
        S.tube([(CSX + x_, 1.15, z_), (CSX + x_, -1.15, z_)], 0.03, "sky", "rung")
    traffic_light(CSX + 4.3, -1.6, h=3.0, s=0.8, name="tl_cs")
    # cells fill during S3 phrase 3-4 (regen), drain a little in S4 phrase 0-1 (assist)
    f3a, f3b = G(3, 1, 0.2), G(4) - 4
    f4a, f4b = G(4, 0, 0.1), G(4, 1, 0.8)
    def lvl(f):
        return 1.0 + 3.6 * ease(seg(f, f3a, f3b)) - 1.6 * ease(seg(f, f4a, f4b))
    for f in range(G(3) - 2, G(5) + 2, 2):
        L = lvl(f)
        for j, c in enumerate(cells):
            v = max(min(L - j, 1.0), 0.0)
            kf(c, f, scale=(max(v, 0.0001), 1, 1) if v < 1 else (1, 1, 1))
    for c in cells:
        set_interp(c, "CONSTANT")
    regen = [(CSX + 1.85, -1.5, 0.62), (CSX + 1.85, -0.5, 0.95), (CSX + 0.55, -0.5, 1.05), (CSX - 0.6, -0.5, 1.2), (CSX - 1.2, -0.5, 1.2)]
    beads(6, regen, G(3, 1, 0.1), G(4) - 22, travel=20, gap=5, name="rb")
    beads(6, regen[::-1], G(4, 0, 0.1), G(4, 1, 0.6), travel=18, gap=5, name="ab")
    # wheels: rolling (slowing) in S3, spin up in S4 phrase 0-1, stop at red (phrase 2)
    def wspd(f):
        if f < G(4):
            return 0.25 * (1 - ease(seg(f, G(3, 0), G(3, 3))))
        return 0.28 * ease(seg(f, G(4, 0), G(4, 0, 0.6))) * (1 - ease(seg(f, G(4, 2, -0.6), G(4, 2))))
    spin(cw, G(3) - 2, G(5) + 2, wspd)
    foff = G(4, 3, -0.2)
    for o in engon:
        kf(o, G(3) - 2, scale=1.0); kf(o, foff, scale=1.0); kf(o, foff + 6, scale=0.0001)
        set_interp(o)
    B["motor"] = (CSX + 0.55, -0.45, 1.5); B["battery"] = (CSX - 1.15, -0.8, 1.15); B["engine"] = (CSX + 1.55, -0.65, 2.0)
    B["cwheel"] = (CSX + 1.85, -1.4, 0.3)

    # ================= CITY street (S5): three stops, a bead jumps into the floating battery each time
    road(CTX - 10, CTX + 34)
    LX = [CTX + 4.0, CTX + 13.0, CTX + 22.0]
    for j, lx in enumerate(LX):
        traffic_light(lx + 1.0, 3.4, h=3.6, name=f"tl_c{j}")
        for k in range(5):
            S.box((1.0, 0.42, 0.02), (lx + 0.5, -1.8 + k * 0.9, 0.07), "white", bevel=0.0)
    for (bx, h_) in ((-6, 6), (0, 8.5), (6, 5), (12, 9), (18, 6.5), (24, 8), (30, 5.5)):
        S.box((4.4, 3.2, h_ * 0.6), (CTX + bx, 10.5, h_ * 0.3), "navy" if bx % 12 else "blue", bevel=0.06)
    cc, ccw = car(CTX - 6.0, 0.0, 1.0, "citycar")
    stops = [lx - 2.4 for lx in LX]
    t5 = [G(5, 0, 0.2), G(5, 1, 0.1), G(5, 2, 0.1), G(5, 3, 0.1)]   # arrive at stop k by t5[k+1]
    def cxf(f):
        x = CTX - 6.0
        for k in range(3):
            a_, b_ = (G(5) - 2 if k == 0 else t5[k] + 6), t5[k + 1]
            x0 = CTX - 6.0 if k == 0 else stops[k - 1]
            if f >= a_:
                x = lerp(x0, stops[k], ease(seg(f, a_, b_)))
        return x
    drive(cc, ccw, G(5) - 2, G(6) + 1, cxf)
    cbat = []
    bat = S.empty((0, 0, 0), "cbat")
    for j in range(3):
        S.box((0.5, 0.5, 0.7), (j * 0.6 - 0.6, 0, 0), "navy", bevel=0.04).parent = bat
        c = S.box((0.52, 0.52, 0.72), (j * 0.6 - 0.6, 0, 0), "yellow", bevel=0.04, name=f"cb{j}"); c.parent = bat; cbat.append(c)
    jb = S.sphere(0.18, (0, 0, 0), "yellow", name="jb")
    for f in range(G(5) - 2, G(6) + 2, 1):
        x = cxf(f)
        kf(bat, f, loc=(x - 0.3, 0, 4.2), scale=1.5)
        for j, c in enumerate(cbat):
            filled = f >= t5[j + 1] + 8
            kf(c, f, scale=1.0 if filled else 0.0001)
        js = None
        for j in range(3):
            if t5[j + 1] - 2 <= f < t5[j + 1] + 8:
                js = (f - (t5[j + 1] - 2)) / 10.0; jj = j
        if js is None:
            kf(jb, f, loc=(x, 0, 1.0), scale=0.0001)
        else:
            kf(jb, f, loc=(lerp(x + 1.45, x - 0.9 + jj * 0.6, js), lerp(-1.0, 0, js), lerp(0.5, 4.2, js) + 0.8 * math.sin(math.pi * js)), scale=1.0)
    for o in [bat, jb] + cbat:
        set_interp(o, "CONSTANT")
    B["cbat"] = bat; B["stop0"] = (LX[0] + 1.0, 3.4, 5.1); B["stop1"] = (LX[1] + 1.0, 3.4, 5.1); B["stop2"] = (LX[2] + 1.0, 3.4, 5.1)
    B["citycar"] = cc

    # ================= HIGHWAY (S6): long cruise, battery stays put
    road(HWX - 12, HWX + 60)
    for k in range(0, 72, 6):
        S.cyl(0.08, 1.2, (HWX - 12 + k, -3.6, 0.6), (0, 0, 0), "metal", verts=10)   # guardrail posts
    S.box((72, 0.1, 0.25), (HWX + 24, -3.6, 1.1), "metal", bevel=0.02)
    hcar, hcw = car(HWX - 4.0, 0.0, 1.0, "hwcar")
    v = 0.26
    drive(hcar, hcw, G(6) - 2, G(7) + 1, lambda f: HWX - 4.0 + v * (f - G(6)))
    hbat = S.empty((0, 0, 0), "hbat")
    for j in range(3):
        S.box((0.5, 0.5, 0.7), (j * 0.6 - 0.6, 0, 0), "navy", bevel=0.04).parent = hbat
    S.box((0.52, 0.52, 0.72), (-0.6, 0, 0), "yellow", bevel=0.04).parent = hbat
    for f in range(G(6) - 2, G(7) + 2, 2):
        kf(hbat, f, loc=(HWX - 4.3 + v * (f - G(6)), 0, 3.2))
    set_interp(hbat)
    B["hwcar"] = hcar

    # ================= camera
    cam, tgt = S.camera(35)
    cam.data.clip_end = 70
    def track(k, obj_x_fn, dy=-11.5, z=4.2, tz=1.6, lens=33, lead=0.6, step=3, f0=None, f1=None):
        f0 = G(k) if f0 is None else f0; f1 = (G(k + 1) - 1 if k + 1 < len(START) else NF) if f1 is None else f1
        for f in list(range(f0, f1, step)) + [f1]:
            x = obj_x_fn(f)
            S.cam_key(cam, tgt, f, (x + lead, dy, z), (x + lead, 0, tz), lens=lens)
    # S0 hero: low three-quarter, slow push
    S.cam_key(cam, tgt, 0, (STOP_X + 1.8, -8.6, 2.5), (STOP_X - 2.0, 0.6, 2.1), lens=27)
    S.cam_key(cam, tgt, G(1) - 1, (STOP_X + 4.0, -7.4, 2.3), (STOP_X - 0.6, 0.6, 1.7), lens=27)
    # S1 chart
    S.cam_key(cam, tgt, G(1), (CHX + 0.8, -15.5, 4.2), (CHX, 0.4, 2.9), lens=33)
    S.cam_key(cam, tgt, G(2) - 1, (CHX - 0.6, -15.0, 4.0), (CHX, 0.4, 2.9), lens=33)
    # S2 brake wheel (front, slightly low)
    S.cam_key(cam, tgt, G(2), (BKX + 3.6, -8.6, 2.0), (BKX, 0, 1.6), lens=32)
    S.cam_key(cam, tgt, G(3) - 1, (BKX + 2.6, -8.2, 2.1), (BKX, 0, 1.6), lens=32)
    # S3 chassis three-quarter from above-front
    S.cam_key(cam, tgt, G(3), (CSX + 5.5, -8.2, 5.4), (CSX + 0.1, 0, 1.0), lens=33)
    S.cam_key(cam, tgt, G(4) - 1, (CSX + 3.0, -8.8, 5.0), (CSX + 0.1, 0, 1.0), lens=33)
    # S4 chassis from the other side of front, drifting
    S.cam_key(cam, tgt, G(4), (CSX + 2.2, -10.2, 4.8), (CSX + 0.3, 0, 1.0), lens=30)
    S.cam_key(cam, tgt, G(5) - 1, (CSX + 4.4, -9.6, 4.4), (CSX + 0.5, 0, 1.1), lens=30)
    # S5 city: track the car from the side
    track(5, lambda f: cxf(f), dy=-12.5, z=4.6, tz=2.0, lens=30, lead=0.8)
    # S6 highway: track, a bit lower and closer
    track(6, lambda f: HWX - 4.0 + v * (f - G(6)), dy=-11.0, z=3.0, tz=1.0, lens=30, lead=0.3)
    # S7 hero again, pull back
    S.cam_key(cam, tgt, G(7), (STOP_X + 4.8, -8.6, 2.6), (STOP_X - 0.4, 0.5, 1.6), lens=30)
    S.cam_key(cam, tgt, NF, (STOP_X + 7.6, -12.6, 3.8), (STOP_X - 0.6, 1.5, 2.3), lens=30)
    CUTS[:] = [G(k) - 1 for k in range(1, len(START))]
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
ANCH = ("roof", "hwheel", "hyb_city", "hyb_hwy", "gas_city", "gas_hwy", "hyb_base", "gas_base", "disc", "heat",
        "motor", "battery", "engine", "cwheel", "cbat", "stop0", "stop1", "stop2", "citycar", "hwcar")
anchors = {k_: B[k_] for k_ in ANCH}
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Better mileage *in traffic?*")

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        if t < cue(0, 2):
            S.title(img, "Better mileage *in traffic?*", t, 0)
        else:
            S.title(img, "Than on the *highway?*", t, cue(0, 2))
        x, y, _ = a["roof"]; S.label(img, x, y, "HYBRID SUV", t, cue(0, 1), dx=-40, dy=-150, hi=True, size=36)
    elif k == 1:
        S.title(img, "Same SUV, *two engines*", t, 0)
        S.tag(img, 60, 470, "TO SCALE", hi=False)
        S.tag(img, 60, 535, "EPA MPG · 2024 RAV4 LE AWD", hi=False, size=28)
        x, y, _ = a["hyb_city"]; S.label(img, x, y, "HYBRID · 41 CITY", t, cue(1, 1) + 0.2, dx=-10, dy=-90, hi=True, size=32)
        x, y, _ = a["hyb_hwy"]; S.label(img, x, y, "HYBRID · 38 HWY", t, cue(1, 1) + 0.8, dx=150, dy=-120, size=30)
        x, y, _ = a["gas_city"]; S.label(img, x, y, "GAS · 27 CITY", t, cue(1, 3) + 0.2, dx=-30, dy=-150, size=30)
        x, y, _ = a["gas_hwy"]; S.label(img, x, y, "GAS · 34 HWY", t, cue(1, 3) + 0.8, dx=40, dy=-90, size=30)
    elif k == 2:
        S.title(img, "A normal car *brakes*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["disc"]; S.label(img, x, y, "BRAKE", t, cue(2, 0) + 0.6, dx=250, dy=20, size=36)
        if t < cue(2, 2):
            S.big_number(img, "HEAT", W / 2, 620, t, cue(2, 1) + 0.3, size=130)
        else:
            S.big_number(img, "WASTED", W / 2, 620, t, cue(2, 2), size=130)
    elif k in (3, 4):
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if k == 3:
            S.title(img, "A hybrid *recycles* it", t, 0)
            x, y, _ = a["engine"]; S.label(img, x, y, "ENGINE", t, 0.3, dx=150, dy=-150, size=32)
            x, y, _ = a["motor"]; S.label(img, x, y, "MOTOR = GENERATOR", t, cue(3, 1), dx=-40, dy=-260, hi=True, size=34)
            x, y, _ = a["battery"]; S.label(img, x, y, "BATTERY", t, cue(3, 3), dx=-60, dy=210, size=36)
        else:
            S.title(img, "Then it *spends* it", t, 0)
            x, y, _ = a["battery"]; S.label(img, x, y, "BATTERY", t, 0.0, dx=-60, dy=210, size=36)
            if t < cue(4, 2):
                x, y, _ = a["cwheel"]; S.label(img, x, y, "ASSIST", t, cue(4, 1), dx=60, dy=220, hi=True, size=36)
            x, y, _ = a["engine"]; S.label(img, x, y, "ENGINE OFF", t, cue(4, 3), dx=120, dy=-170, hi=True, size=36)
    elif k == 5:
        S.title(img, "The city: *stop, go, stop*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        for j in range(3):
            tj = [cue(5, 1), cue(5, 2), cue(5, 3)][j]
            x, y, vis = a[f"stop{j}"]
            if vis and 400 < x < W + 100:   # keep clear of the ILLUSTRATIVE tag (top-left)
                S.label(img, x, y, f"STOP {j + 1}", t, tj, dx=0, dy=-90, size=32)
    elif k == 6:
        S.title(img, "The highway: *little braking*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t >= cue(6, 2) - 0.2:
            S.tag(img, 60, 535, "hybrid vs gas · EPA 2024 RAV4 LE AWD", hi=False, size=28)
        S.big_number(img, "+14 vs +4", W / 2, 1200, t, cue(6, 2), size=140, sub="MPG GAINED: CITY vs HIGHWAY")
    elif k == 7:
        if t < cue(7, 2):
            S.title(img, "It depends on *how often you stop*", t, 0.1)
        else:
            S.title(img, "Gas cars waste their stops. *Hybrids recycle them.*", t, cue(7, 2))
        S.tag(img, 60, 560 if t >= cue(7, 2) else 470, "EPA estimates · 2024 RAV4 LE AWD", hi=False, size=28)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
    S.title(img, COVER_TITLE, 99, 0, y=330, size=112, max_lines=3)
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
_have = all(os.path.exists(os.path.join(FR, f"f_{fi:04d}.png")) for fi in range(NF))   # overlay-only re-run reuses frames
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, len(START))]
cues += [{"t": START[0] + cue(0, 1) - 0.1, "sound": "thump", "gain_db": -9},
         {"t": START[1] + cue(1, 1), "sound": "pop", "gain_db": -8}, {"t": START[1] + cue(1, 1) + 0.5, "sound": "pop", "gain_db": -9},
         {"t": START[1] + cue(1, 3), "sound": "pop", "gain_db": -8}, {"t": START[1] + cue(1, 3) + 0.5, "sound": "pop", "gain_db": -9},
         {"t": START[1] + cue(1, 2), "sound": "stamp", "gain_db": -8},
         {"t": START[2] + cue(2, 1) - 0.3, "sound": "riser", "gain_db": -10}, {"t": START[2] + cue(2, 2), "sound": "stamp", "gain_db": -7},
         {"t": START[3] + cue(3, 1), "sound": "pop", "gain_db": -9}, {"t": START[3] + cue(3, 3), "sound": "chime", "gain_db": -9},
         {"t": START[4] + cue(4, 1), "sound": "pop", "gain_db": -9}, {"t": START[4] + cue(4, 3), "sound": "tock", "gain_db": -6},
         {"t": START[5] + cue(5, 1), "sound": "chime", "gain_db": -10}, {"t": START[5] + cue(5, 2), "sound": "chime", "gain_db": -10},
         {"t": START[5] + cue(5, 3), "sound": "chime", "gain_db": -10},
         {"t": START[6] + cue(6, 2), "sound": "stamp", "gain_db": -6},
         {"t": START[7] + cue(7, 2), "sound": "chime", "gain_db": -9}, {"t": START[7] + cue(7, 3), "sound": "pop", "gain_db": -8}]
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
