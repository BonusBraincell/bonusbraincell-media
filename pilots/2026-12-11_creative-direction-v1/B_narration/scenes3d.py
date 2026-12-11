#!/usr/bin/env python3
"""BB-20261210-031 Why do gas prices rise fast but fall slowly? (slot A, 2026-12-10). Built on templates/studio3d (plumbing from examples/planes.py).
Price sign + rocket/feather metaphor, illustrative pass-through chart, barrel, cost/margin columns, drivers comparing stations.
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
S.use_spec(SPEC, SPEC_PATH)                # art direction v1: theme.json from the creative brief (if any)
import render_episode as RE
VOICE = RE.narrator_for(SPEC)[0]          # approved-roster rotation (templates/voices.json); never hardcode
V3 = SPEC.get("narration_engine") == "v3"
COVER_HOLD, LEAD, TAIL = (0.5, 0.0, 0.0) if V3 else (0.5, 0.15, 0.38)   # v3: pauses live inside the vo wavs
SPEED_K = 1.0
HOLD = {}                                 # extra beats after a scene's narration, e.g. {5: 0.6}

# ---------------------------------------------------------------- narration + timing (same as Vox kit)
sys.path.insert(0, os.path.join(TPL, "narration"))
import narrate as NV3        # narration v3: passage synthesis + normalization (templates/narration)
NMETA = None
def narrate():
    global NMETA
    if V3:
        NMETA = NV3.narrate(SPEC, OUT, VOICE)
        return NMETA["durations"]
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
    if V3 and NMETA and len(NMETA["chunk_times"][i]) == len(parts):
        PH.append(list(zip(NMETA["chunk_times"][i], parts))); continue   # measured phrase onsets
    wts = [len(p) + 6 for p in parts]; tot = sum(wts); t = LEAD; out = []
    for p, w_ in zip(parts, wts):
        out.append((t, p)); t += VO[i] * w_ / tot
    PH.append(out)
def cue(i, k):
    """Phrase onset inside scene i: k = index, or a word/phrase that appears in the caption chunk."""
    if isinstance(k, str):
        k = next((j for j, (_, p) in enumerate(PH[i]) if k.lower() in p.lower()), 0)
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
CX = 300.0      # chart stage (S1)
BX = 600.0      # barrel stage (S2)
MX = 900.0      # cost/margin columns stage (S3-S4)
DX = 1200.0     # drivers stage (S5)
RNG = np.random.default_rng(42)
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

def toy_rocket(name):
    par = S.empty((0, 0, 0), name)
    body = S.cyl(0.42, 2.2, (0, 0, 1.1), (0, 0, 0), "white")
    nose = S.cone(0.42, 0.0, 1.0, (0, 0, 2.7), (0, 0, 0), "red")
    band = S.cyl(0.44, 0.18, (0, 0, 1.75), (0, 0, 0), "navy")
    fins = [S.box((0.55, 0.08, 0.7), (0.55 * math.cos(a), 0.55 * math.sin(a), 0.35), "red", rot=(0, 0, a))
            for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]
    plume = S.cone(0.08, 0.36, 1.6, (0, 0, -0.8), (0, 0, 0), "orange")
    core = S.cone(0.03, 0.2, 1.0, (0, 0, -0.5), (0, 0, 0), "yellow")
    S.parent([body, nose, band, plume, core] + fins, par)
    return par, plume

def feather(name):
    par = S.empty((0, 0, 0), name)
    vane = S.sphere(0.5, (0, 0, 0), "white", seg_=24, scale=(0.55, 0.06, 1.6))
    vane2 = S.sphere(0.5, (0.04, -0.01, -0.15), "sky", seg_=24, scale=(0.35, 0.065, 1.2))
    shaft = S.cyl(0.035, 2.3, (0, -0.05, -0.1), (0, 0, 0), "white")
    S.parent([vane, vane2, shaft], par)
    return par

def sign(x0, y0, s=1.0, name="sign"):
    """Gas-station price sign; returns (root, panel_center_local_top_row, panel_size)."""
    par = S.empty((x0, y0, 0), name)
    parts = [S.box((0.45 * s, 0.45 * s, 6.2 * s), (0, 0, 3.1 * s), "metal"),
             S.box((3.4 * s, 0.5 * s, 3.4 * s), (0, 0, 7.6 * s), "white"),
             S.box((3.4 * s, 0.52 * s, 0.9 * s), (0, 0, 9.65 * s), "navy"),
             S.box((2.9 * s, 0.06 * s, 1.35 * s), (0, -0.27 * s, 8.25 * s), "dark", bevel=0.02),
             S.box((2.9 * s, 0.06 * s, 1.35 * s), (0, -0.27 * s, 6.65 * s), "dark", bevel=0.02),
             S.box((0.5 * s, 0.53 * s, 0.5 * s), (-1.2 * s, 0, 9.65 * s), "yellow")]
    S.parent(parts, par)
    return par

def pump(x0, y0):
    par = S.empty((x0, y0, 0), "pump")
    parts = [S.box((1.3, 0.9, 2.5), (0, 0, 1.25), "white"), S.box((1.36, 0.95, 0.35), (0, 0, 2.55), "navy"),
             S.box((0.85, 0.05, 0.6), (0, -0.47, 1.85), "dark", bevel=0.01), S.box((1.5, 1.1, 0.2), (0, 0, 0.1), "metal"),
             S.box((0.22, 0.3, 0.55), (0.78, -0.1, 1.2), "dark")]
    hose = S.tube([(0.7, -0.2, 1.6), (0.95, -0.35, 1.0), (0.9, -0.3, 0.6), (0.8, -0.15, 0.95)], 0.05, "dark")
    S.parent(parts + [hose], par)
    return par

def car(name, color="yellow"):
    par = S.empty((0, 0, 0), name)
    parts = [S.box((1.6, 0.8, 0.45), (0, 0, 0.45), color), S.box((0.9, 0.72, 0.4), (-0.1, 0, 0.85), "glass")]
    for x in (-0.5, 0.5):
        for y in (-0.42, 0.42):
            parts.append(S.cyl(0.2, 0.14, (x, y, 0.22), (math.pi / 2, 0, 0), "dark"))
    S.parent(parts, par)
    return par

def build():
    S.reset()
    B = {}
    # ---------- hero stage (S0, S6): platform, sign, pump, rocket, feather
    S.cyl(9, 0.4, (0, 2, -0.2), (0, 0, 0), "ground")
    S.box((12, 0.3, 0.12), (0, -1.6, 0.04), "dark", bevel=0)
    sign(0, 0.6, 1.0, "hero_sign"); pump(2.9, -0.6)
    rk, plume = toy_rocket("rocket"); fe = feather("feather")
    B["rocket"], B["feather"] = rk, fe
    for f in range(0, NF + 1, 3):
        s_ = 1 + 0.12 * float(RNG.uniform(-1, 1)); kf(plume, f, scale=(1, 1, s_))
    set_interp(plume)
    def fly(f_rest, f_launch, f_top, f0, f_end):
        # rocket waits low, then shoots up fast; feather drifts down slowly over f0..f_end
        kf(rk, f_rest, loc=(-3.6, -0.6, 1.0)); kf(rk, f_launch, loc=(-3.6, -0.6, 1.0)); kf(rk, f_top, loc=(-3.6, -0.6, 8.2))
        for f in range(f0, f_end + 1, 4):
            u = seg(f, f0, f_end)
            kf(fe, f, loc=(3.7 + 0.45 * math.sin(u * 9.0), -0.6, 9.6 - 6.4 * u),
               rot=(0, 0.45 * math.sin(u * 9.0 + 0.6), 0.25 * math.sin(u * 5.0)))
    fly(0, G(0, 1), G(0, 1, 0.7), 0, G(1) - 2)
    fly(G(6), G(6, 3), G(6, 3, 0.7), G(6), NF)
    set_interp(fe)

    # ---------- chart stage (S1): illustrative oil vs gas lines
    S.box((10.4, 0.2, 0.12), (CX, 0, -0.1), "metal", bevel=0)
    S.box((0.12, 0.2, 6.2), (CX - 5.2, 0, 3.0), "metal", bevel=0)
    oil = [(-5.0, 0.8), (-3.4, 0.8), (-3.1, 4.2), (-0.6, 4.2), (-0.3, 0.8), (5.0, 0.8)]
    gas = [(-5.0, 1.2), (-3.3, 1.2), (-2.8, 4.7), (-0.3, 4.7), (0.4, 4.3), (1.6, 3.4), (2.8, 2.6), (4.0, 1.9), (5.0, 1.5)]
    to = S.tube([(CX + x, -0.1, z) for x, z in oil], 0.08, "white", "oil")
    tg = S.tube([(CX + x, -0.25, z) for x, z in gas], 0.14, "yellow", "gas")
    S.grow(to, G(1) + 2, G(1, 2)); S.grow(tg, G(1) + 6, G(1, 3, 0.8))

    # ---------- barrel stage (S2)
    bar = S.empty((BX, 0, 0), "barrel")
    bp = [S.cyl(1.25, 3.4, (0, 0, 1.7), (0, 0, 0), "blue")]
    bp += [S.torus(1.27, 0.07, (0, 0, z), (0, 0, 0), "navy") for z in (0.15, 1.15, 2.25, 3.25)]
    bp.append(S.cyl(1.2, 0.05, (0, 0, 3.42), (0, 0, 0), "navy")); bp.append(S.cyl(0.18, 0.08, (0.6, 0.3, 3.46), (0, 0, 0), "metal"))
    S.parent(bp, bar)
    jug = S.empty((BX + 3.2, -0.4, 0), "jug")
    jp = [S.box((0.75, 0.75, 1.0), (0, 0, 0.5), "yellow", bevel=0.12), S.cyl(0.16, 0.25, (0.18, 0, 1.1), (0, 0, 0), "red"),
          S.torus(0.18, 0.05, (-0.18, 0, 1.05), (math.pi / 2, 0, 0), "yellow")]
    S.parent(jp, jug); S.pop(jug, G(2, 2, 0.1), None, dur=8)
    S.cyl(5.5, 0.2, (BX + 1.4, 1.0, -0.1), (0, 0, 0), "ground")

    # ---------- columns stage (S3-S4): OIL column; PUMP PRICE = blue cost + yellow margin cap
    S.cyl(5.0, 0.2, (MX, 0.8, -0.1), (0, 0, 0), "ground")
    oilc = S.box((1.4, 1.4, 1.0), (0, 0, 0), "dark", bevel=0.03, name="oilcol")
    cost = S.box((1.7, 1.7, 1.0), (0, 0, 0), "blue", bevel=0.03, name="cost")
    marg = S.box((1.7, 1.7, 1.0), (0, 0, 0), "yellow", bevel=0.03, name="margin")
    B["oilc"], B["cost"], B["marg"] = oilc, cost, marg
    up0, up_cost, up_price = G(3, 0, 0.2), G(3, 1, 0.1), G(3, "raise prices", 0.1)
    dn0 = G(4, 0, 0.2); dn_end = G(5) - 2
    def oil_h(f):
        return 2.0 + 1.3 * ease(seg(f, up0, up0 + 12)) - 1.3 * ease(seg(f, dn0, dn0 + 12))
    def cost_h(f):
        return 2.6 + 0.75 * ease(seg(f, up_cost, up_cost + 15)) - 0.75 * ease(seg(f, dn0 + 4, dn0 + 18))
    def price_h(f):
        return 3.5 + 0.75 * ease(seg(f, up_price, up_price + 8)) - 0.35 * seg(f, dn0 + 20, dn_end)
    B["hfun"] = (oil_h, cost_h, price_h)
    for f in list(range(G(3) - 2, G(5) + 2, 2)):
        h = oil_h(f); kf(oilc, f, loc=(MX - 1.6, 0, h / 2), scale=(1, 1, h))
        c = cost_h(f); kf(cost, f, loc=(MX + 1.3, 0, c / 2), scale=(1, 1, c))
        p = price_h(f); m = max(0.05, p - c); kf(marg, f, loc=(MX + 1.3, 0, c + m / 2), scale=(1, 1, m))
    for o in (oilc, cost, marg):
        set_interp(o)

    # ---------- drivers stage (S5)
    S.cyl(9, 0.2, (DX, 1.5, -0.1), (0, 0, 0), "ground")
    S.box((14, 1.8, 0.06), (DX, -1.0, 0.02), "dark", bevel=0)
    for k, x in enumerate((-3.0, 0.0, 3.0)):
        sign(DX + x, 1.2, 0.42, f"mini{k}")
    cars = [car(f"car{k}", "yellow" if k == 0 else "white") for k in range(3)]
    f0, f1, f_end = G(5) - 1, G(5, "shop around", 0.3), G(6) + 1
    xs = (-4.2, 0.0, 4.2)
    for k, cc in enumerate(cars):
        ph = k * 1.3
        for f in range(f0, f_end + 1, 2):
            tt = (f - f0) / FPS
            if k == 0 and f >= f1:
                x = DX - 4.2 + (DX - 4.2 - (DX - 4.2)) * 0
                tt1 = (f1 - f0) / FPS
                x0 = DX + 3.0 * math.sin(tt1 * 1.9 + ph)
                x = x0 + (DX - x0) * ease(seg(f, f1, f1 + 18))
            else:
                x = DX + 3.0 * math.sin(tt * 1.9 + ph)
            kf(cc, f, loc=(x, -1.0 + 0.6 * (k - 1) * 0.5, 0.05))
        set_interp(cc)
        if k > 0:
            kf(cc, f1 - 1, scale=1.0); kf(cc, f1 + 6, scale=0.0001)
            for fc in fcurves_of(cc):
                if fc.data_path == "scale":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
    B["cars"] = cars

    # ---------- camera
    cam, tgt = S.camera(38)
    S.cam_key(cam, tgt, 0, (0.6, -17.5, 7.6), (0.2, 0, 7.4))
    S.cam_key(cam, tgt, G(1) - 1, (-1.2, -16.5, 6.6), (0.0, 0, 6.4))
    S.cam_key(cam, tgt, G(1), (CX - 0.6, -22.0, 1.8), (CX, 0, 1.6))
    S.cam_key(cam, tgt, G(2) - 1, (CX + 0.6, -21.0, 1.9), (CX + 0.1, 0, 1.7))
    S.cam_key(cam, tgt, G(2), (BX - 2.5, -13.5, 3.2), (BX + 0.6, 0, 1.3))
    S.cam_key(cam, tgt, G(3) - 1, (BX + 3.0, -12.5, 3.0), (BX + 1.6, 0, 1.1))
    S.cam_key(cam, tgt, G(3), (MX - 2.5, -15.0, 2.6), (MX, 0, 1.6))
    S.cam_key(cam, tgt, G(4) - 1, (MX + 0.5, -14.0, 2.6), (MX, 0, 1.8))
    S.cam_key(cam, tgt, G(5) - 1, (MX + 2.6, -14.5, 2.6), (MX, 0, 1.6))
    S.cam_key(cam, tgt, G(5), (DX - 1.2, -13.0, 4.0), (DX, 0, 1.9))
    S.cam_key(cam, tgt, G(6) - 1, (DX + 1.2, -12.5, 3.8), (DX, 0, 1.9))
    S.cam_key(cam, tgt, G(6), (-0.8, -16.5, 6.7), (0.0, 0, 6.5))
    S.cam_key(cam, tgt, NF, (0.8, -18.0, 7.0), (0.2, 0, 6.6))
    CUTS[:] = [G(k) - 1 for k in range(1, 7)]
    for o in (cam, tgt):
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
anchors = {"row_l": (-1.45, 0.29, 8.25), "row_r": (1.45, 0.29, 8.25), "row_t": (0, 0.29, 8.92), "row_b": (0, 0.29, 7.58),
           "row2_l": (-1.45, 0.29, 6.65), "row2_r": (1.45, 0.29, 6.65), "row2_t": (0, 0.29, 7.32), "row2_b": (0, 0.29, 5.98),
           "oil_line": (CX - 1.9, -0.1, 4.25), "gas_line": (CX + 2.8, -0.25, 2.65),
           "barrel": (BX - 0.5, -1.2, 2.6), "jug": (BX + 3.2, -0.8, 0.9),
           "oilc": B["oilc"], "cost": B["cost"], "marg": B["marg"], "mini1": (DX, 1.0, 3.6), "car0": B["cars"][0]}
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Why does gas rise fast but fall *slowly?*")

def sign_text(img, a, price, glyph):
    """Price (illustrative) on the top row, an up/down triangle on the bottom row, sized to the projected panel."""
    d = ImageDraw.Draw(img, "RGBA")
    if price is not None:
        cx = (a["row_l"][0] + a["row_r"][0]) / 2; cy = (a["row_t"][1] + a["row_b"][1]) / 2
        hh = abs(a["row_b"][1] - a["row_t"][1]); f = S.font("Black", max(20, int(hh * 0.78)))
        d.text((cx, cy), f"${price:.2f}", font=f, fill=S.YEL + (255,), anchor="mm")
    if glyph:
        cx = (a["row2_l"][0] + a["row2_r"][0]) / 2; cy = (a["row2_t"][1] + a["row2_b"][1]) / 2
        hh = abs(a["row2_b"][1] - a["row2_t"][1]) * 0.32; ww = hh * 1.15
        if glyph == "up":
            d.polygon([(cx - ww, cy + hh), (cx + ww, cy + hh), (cx, cy - hh)], fill=S.YEL + (255,))
        else:
            d.polygon([(cx - ww, cy - hh), (cx + ww, cy - hh), (cx, cy + hh)], fill=S.INK + (255,))
    return img

def ticker(p0, p1, u, step=0.10):
    v = p0 + (p1 - p0) * max(0.0, min(1.0, u)); return round(round(v / step) * step, 2)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        u = seg(t, cue(0, 1) + 0.05, cue(0, 1) + 0.75)
        sign_text(img, a, ticker(3.19, 3.89, u), "up" if u > 0 else None)
        S.title(img, "Rocket up, *feather* down?", t, cue(0, "oil falls"))
        S.tag(img, 60, 470, "PRICES: ILLUSTRATIVE")
    elif k == 1:
        S.title(img, "It has a *name*", t, 0)
        S.tag(img, 60, 470, "SHAPE: ILLUSTRATIVE")
        x, y, _ = a["oil_line"]; S.label(img, x, y, "OIL", t, cue(1, 1), dx=-120, dy=110)
        x, y, _ = a["gas_line"]; S.label(img, x, y, "GAS", t, cue(1, 1) + 0.5, dx=80, dy=-130, hi=True)
        S.big_number(img, "ROCKETS & FEATHERS", W / 2, 1245, t, cue(1, 1), size=84)
        S.tag(img, 60, 535, "1997: QJE STUDY", hi=False, alpha=min(1, max(0, (t - cue(1, 2)) / 0.3)))
        S.tag(img, 60, 600, "2026: ST. LOUIS FED", hi=False, alpha=min(1, max(0, (t - cue(1, 2) - 0.5) / 0.3)))
    elif k == 2:
        S.title(img, "Start with the *barrel*", t, 0)
        x, y, _ = a["barrel"]; S.label(img, x, y, "42 GALLONS", t, cue(2, 0) + 0.4, dx=-200, dy=150)
        x, y, _ = a["jug"]; S.label(img, x, y, "1 GALLON", t, cue(2, 1) + 0.2, dx=40, dy=-150, hi=True)
        S.big_number(img, "$1 \u2192 2.4\u00a2", W / 2, 560, t, cue(2, 2), size=130, sub="per barrel \u2192 per gallon (EIA rule of thumb)")
    elif k in (3, 4):
        S.title(img, "Oil goes *up*" if k == 3 else "Oil goes *down*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["oilc"]; S.label(img, x, y, "OIL", t, 0.3 if k == 3 else 0, dx=-170, dy=-30)
        x, y, _ = a["cost"]; S.label(img, x, y, "STATION COST", t, cue(3, 1) if k == 3 else 0, dx=180, dy=60, size=36)
        if k == 3:
            x, y, _ = a["marg"]; S.label(img, x, y, "MARGIN", t, cue(3, "squeeze") + 0.3, dx=170, dy=-110, hi=True)
            S.big_number(img, "PRICE UP FAST", W / 2, 1245, t, cue(3, "raise prices") + 0.2, size=96)
        else:
            x, y, _ = a["marg"]; S.label(img, x, y, "FATTER MARGIN", t, cue(4, "fatter"), dx=150, dy=-120, hi=True)
    elif k == 5:
        S.title(img, "Less *shopping around*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t < cue(5, "shop around"):
            S.big_number(img, "PARTLY US", W / 2, 1240, t, 0.15, size=110)
        x, y, _ = a["mini1"]; S.label(img, x, y, "FEWER DRIVERS COMPARING", t, cue(5, "shop around"), dx=0, dy=-140, hi=True, size=36)
    elif k == 6:
        u = seg(t, 0.2, DUR[6] - 0.3)
        sign_text(img, a, ticker(3.89, 3.69, u, 0.01), "down")
        S.tag(img, 60, 470, "PRICES: ILLUSTRATIVE")
        if t < cue(6, 3):
            S.title(img, "Paying more *for longer*", t, 0)
        else:
            S.title(img, "Rockets up, *feathers down*", t, cue(6, 3))
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
    a0 = AN[0]; d = ImageDraw.Draw(img, "RGBA")
    for row, col, up in (("row", S.YEL, True), ("row2", S.INK, False)):
        cx = (a0[row + "_l"][0] + a0[row + "_r"][0]) / 2; cy = (a0[row + "_t"][1] + a0[row + "_b"][1]) / 2
        hh = abs(a0[row + "_b"][1] - a0[row + "_t"][1]) * 0.32; ww = hh * 1.15
        pts = [(cx - ww, cy + hh), (cx + ww, cy + hh), (cx, cy - hh)] if up else [(cx - ww, cy - hh), (cx + ww, cy - hh), (cx, cy + hh)]
        d.polygon(pts, fill=col + (255,))
    S.title(img, COVER_TITLE, 99, 0, y=330, size=104, max_lines=3)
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
procs = [subprocess.Popen([sys.executable, os.path.abspath(__file__), SPEC_PATH, OUT, "--part", str(k), "2"],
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in range(1, 7)]
cues += [{"t": START[0] + cue(0, 1) + 0.05, "sound": "swoosh_up", "gain_db": -5},
         {"t": START[1] + cue(1, 1), "sound": "stamp", "gain_db": -6},
         {"t": START[2] + cue(2, 1) + 0.2, "sound": "pop", "gain_db": -7}, {"t": START[2] + cue(2, 2), "sound": "register", "gain_db": -7},
         {"t": START[3] + cue(3, 0) + 0.2, "sound": "swoosh_up", "gain_db": -6}, {"t": START[3] + cue(3, "raise prices") + 0.15, "sound": "stamp", "gain_db": -5},
         {"t": START[4] + cue(4, 0) + 0.2, "sound": "thump", "gain_db": -5}, {"t": START[5] + 0.15, "sound": "stamp", "gain_db": -6},
         {"t": START[5] + cue(5, "shop around") + 0.3, "sound": "pop", "gain_db": -7},
         {"t": START[6] + cue(6, 3), "sound": "swoosh_up", "gain_db": -6}]
fx = SFX.build_track(cues, TOTAL + 1)
mus = SPEC.get("music"); bed = None
if mus:
    bed = SFX.music_bed(TOTAL + 1, seed=7, peak_db=mus.get("peak_db", -30) + (4 if V3 else 0), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
if V3:   # audio post v1: voice chain + music ducking + two-pass loudnorm (templates/narration/audio_post.py)
    import audio_post as AP
    L_ = int(TOTAL * SR)
    AUDIO_QA = AP.master(mix[:L_], (bed[:L_] if bed is not None else None), fx[:L_], SR, os.path.join(OUT, "silent.mp4"),
                         os.path.join(OUT, "video.mp4"), room=RE.room_tone(L_, SR, -50, 5), workdir=OUT)
else:
    mix[: len(fx)] += fx[: n]
    if bed is not None:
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
if V3:
    qa["narration"] = {k: NMETA[k] for k in ("engine", "wpm_speech", "wpm_overall", "passages", "unspeakable_leftovers")}
    qa["mastering"] = AUDIO_QA
    qa["pass_"] = qa["pass_"] and not NMETA["unspeakable_leftovers"] and AUDIO_QA["voice_minus_bed_1to4k_db"] >= 12
json.dump(qa, open(os.path.join(OUT, "qa-report.json"), "w"), indent=2, default=str)
print("done", round(TOTAL, 2), "pass" if qa["pass_"] else "FAIL duration")
