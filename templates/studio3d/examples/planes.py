#!/usr/bin/env python3
"""3D studio kit v1 REFERENCE EPISODE: 'How do planes actually fly?' (not posted; built 2026-12-08).
Copy per episode as episodes/<D>_<slug>/scenes3d.py and rewrite BUILD + OVERLAYS for the topic.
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
S.use_spec(SPEC, SPEC_PATH)                # art direction v1 (2026-12-11): theme.json from creative-brief, if the spec names one
import render_episode as RE
VOICE = RE.narrator_for(SPEC)[0]          # approved-roster rotation (templates/voices.json); never hardcode
V3 = SPEC.get("narration_engine") == "v3"  # narration v3 (2026-12-11): passage synthesis, normalization, measured phrase cues
COVER_HOLD, LEAD, TAIL = (0.6, 0.0, 0.0) if V3 else (0.6, 0.15, 0.45)
SPEED_K = 1.0
HOLD = {}                                 # extra beats after a scene's narration, e.g. {5: 0.6}

# ---------------------------------------------------------------- narration + timing (same as Vox kit)
sys.path.insert(0, os.path.join(TPL, "narration"))
import narrate as NV3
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
        PH.append(list(zip(NMETA["chunk_times"][i], parts))); continue
    wts = [len(p) + 6 for p in parts]; tot = sum(wts); t = LEAD; out = []
    for p, w_ in zip(parts, wts):
        out.append((t, p)); t += VO[i] * w_ / tot
    PH.append(out)
def cue(i, k):
    """Phrase onset inside scene i: k = chunk index, or a word/phrase from the caption (preferred: survives rewrites)."""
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
WZ = 10.0                     # wing-section stage height
SY = -150.0                   # wing-section stage depth: far from the airport set (camera clip hides it)
A = (0.0, 80.0, 9.0)          # airliner hero position over the ground disc
AOA = math.radians(5)
RAW = [(x - 2.0, z) for x, z in S.naca4("2412", 4.0, 70)]           # chord 4, centered
FOIL = [(x * math.cos(AOA) + z * math.sin(AOA), -x * math.sin(AOA) + z * math.cos(AOA)) for x, z in RAW]
nh = len(FOIL) // 2
UP = sorted(FOIL[: nh + 1]); LO = sorted([FOIL[0]] + FOIL[nh + 1:] + [FOIL[nh]])
def zu(x): return np.interp(x, [p[0] for p in UP], [p[1] for p in UP])
def zl(x): return np.interp(x, [p[0] for p in LO], [p[1] for p in LO])
XLE, XTE = min(p[0] for p in FOIL), max(p[0] for p in FOIL)

def stream_z(x, h):
    """Illustrative streamline around the wing (labelled ILLUSTRATIVE on screen): upwash ahead,
    flow hugging the surfaces, net downwash behind the trailing edge. Qualitative, not CFD."""
    sig = 1 / (1 + np.exp(-(x - 0.8) / 0.9))
    hump = (0.45 if h > 0 else -0.1) * np.exp(-abs(h) / 2.5) * np.exp(-((x + 0.8) / 1.9) ** 2)
    up = 0.18 * np.exp(-abs(h) / 3) * np.exp(-((x + 3.0) / 1.4) ** 2)
    z = h + hump + up - 1.2 * np.exp(-abs(h) / 3.2) * sig
    inside = (x > XLE - 0.3) & (x < XTE + 0.3)
    if h > 0:
        z = np.where(inside, np.maximum(z, zu(np.clip(x, XLE, XTE)) + 0.22 + 0.25 * (h - 0.9)), z)
    else:
        z = np.where(inside, np.minimum(z, zl(np.clip(x, XLE, XTE)) - 0.22 - 0.25 * (-h - 0.8)), z)
    return np.convolve(np.pad(z, 6, mode="edge"), np.ones(13) / 13, mode="valid")

XS = np.arange(-8, 8.01, 0.1)
TOP_H, BOT_H = [0.9, 1.7, 2.6], [-0.8, -1.6, -2.5]

def airliner():
    par = S.empty((0, 0, 0), "plane")
    parts = [
        S.cyl(0.55, 7.0, (0, 0, 0), (0, math.pi / 2, 0), "white"),
        S.sphere(0.55, (3.5, 0, 0), "white", scale=(1.7, 1, 1)),
        S.cone(0.55, 0.14, 2.2, (-4.6, 0, 0.1), (0, -math.pi / 2, 0), "white"),
        S.box((1.9, 4.4, 0.13), (-0.3, 2.45, -0.28), "yellow", rot=(0, 0, math.radians(-24))),
        S.box((1.9, 4.4, 0.13), (-0.3, -2.45, -0.28), "yellow", rot=(0, 0, math.radians(24))),
        S.box((0.9, 1.8, 0.08), (-4.6, 1.0, 0.15), "white", rot=(0, 0, math.radians(-25))),
        S.box((0.9, 1.8, 0.08), (-4.6, -1.0, 0.15), "white", rot=(0, 0, math.radians(25))),
        S.box((1.3, 0.12, 1.6), (-4.75, 0, 1.0), "blue", rot=(0, math.radians(-25), 0)),
        S.cyl(0.3, 1.2, (0.7, 1.9, -0.62), (0, math.pi / 2, 0), "metal", metallic=0.6),
        S.cyl(0.3, 1.2, (0.7, -1.9, -0.62), (0, math.pi / 2, 0), "metal", metallic=0.6),
        S.box((5.6, 1.13, 0.12), (0.4, 0, 0.18), "dark", bevel=0.05),     # window band
    ]
    S.parent(parts, par)
    return par

def cut(o, f, before, after, attr="location"):
    """Hard cut: hold `before` up to f-1, jump to `after` at f."""
    kw0 = {attr: before}; kw1 = {attr: after}
    S.key(o, f - 1, **kw0); S.key(o, f, **kw1)

def build():
    S.reset()
    B = {}
    S.ground(55, 0, "ground").location = (0, 80, -0.05)
    # runway
    S.box((90, 7, 0.06), (0, 80, 0.03), "dark", bevel=0)
    for k in range(-20, 21):
        S.box((2.2, 0.35, 0.02), (k * 4.4, 80, 0.07), "white", bevel=0)
    # airliner: S0 hero flight, S5 takeoff roll, S6 climb
    P = airliner(); B["plane"] = P
    lift_up = S.arrow(3.4, 0.22, "yellow", (0.2, 0, 0.7)); lift_up.parent = P; B["lift_up"] = lift_up
    S.key(lift_up, 0, scale=0.0001)
    downs = []
    for sy in (2.6, -2.6):
        for dx in (-0.6, 0.6):
            a = S.arrow(1.6, 0.09, "sky", (dx - 0.6, sy, -0.6), (math.pi, 0, 0)); a.parent = P; downs.append(a)
            S.key(a, 0, scale=0.0001)
    S.key(P, 0, loc=(A[0] - 1.2, A[1], A[2]), rot=(math.radians(-4), 0, 0))
    S.key(P, G(1) - 1, loc=(A[0] + 1.6, A[1], A[2] + 0.3), rot=(math.radians(3), 0, 0))
    # S5: takeoff roll (cut in), accelerating, then rotate and lift off
    f5, f5e = G(5), G(6)
    xs0, xs1 = -26.0, 8.0
    S.key(P, f5 - 1, loc=(A[0] + 1.6, A[1], A[2] + 0.3))
    for j in range(0, 9):
        u = j / 8; f = int(lerp(f5, f5e - int(0.4 * FPS), u))
        x = xs0 + (xs1 - xs0) * u * u                                  # constant acceleration
        S.key(P, f, loc=(x, 80, 1.55), rot=(0, 0, 0), interp="LINEAR")
    S.key(P, f5e, loc=(xs1 + 5, 80, 2.4), rot=(0, math.radians(-8), 0))
    S.key(P, NF, loc=(xs1 + 30, 80, 9.5), rot=(0, math.radians(-10), 0))
    # lift arrow grows with speed (2x speed -> 4x lift; arrow length kept proportional, labelled ILLUSTRATIVE)
    S.key(lift_up, f5, scale=0.0001)
    S.key(lift_up, G(5, 2), scale=0.4); S.key(lift_up, G(5, 3), scale=0.4)
    S.key(lift_up, G(5, 3, 0.5), scale=1.3); S.key(lift_up, f5e, scale=1.3); S.key(lift_up, f5e + 8, scale=0.0001)
    for a in downs:
        S.key(a, G(6, 0) - 1, scale=0.0001); S.key(a, G(6, 0, 0.4), scale=1.0)

    # ---- wing-section stage
    wing = S.extrude_profile(FOIL, 3.0, "white", loc=(0, SY, WZ), name="wing", rough=0.3)
    S.pop(wing, G(1) - 1, dur=1)
    B["wing"] = wing
    # myth particles: released together, top ones faster over the wing (top air arrives first)
    t_rel, t_arr = START[1] + cue(1, 0), START[1] + cue(1, 4) + 0.35
    def run(h, boost, base):
        x, xs = -6.5, []
        for _ in range(int((t_arr + 2.5 - t_rel) * FPS)):
            bump = math.exp(-((x + 0.2) / 2.2) ** 2)
            x += base * (1 + boost * bump) / FPS; xs.append(x)
        return xs
    def time_to_te(base):
        xs = run(0.9, 0.85, base); return next((i for i, x in enumerate(xs) if x >= XTE), len(xs)) / FPS
    lo_, hi_ = 0.5, 8.0
    for _ in range(30):
        mid = (lo_ + hi_) / 2
        lo_, hi_ = (mid, hi_) if time_to_te(mid) > (t_arr - t_rel) else (lo_, mid)
    base = (lo_ + hi_) / 2
    parts = {}
    for nm, h, boost, col in (("top", 0.9, 0.85, "yellow"), ("bot", -0.8, -0.15, "sky")):
        xs = run(h, boost, base)
        o = S.sphere(0.3, (0, 0, 0), col)
        f0 = int(round(t_rel * FPS))
        S.key(o, 0, scale=0.0001); S.key(o, f0 - 1, loc=(xs[0], SY - 1.6, WZ + float(stream_z(np.array([xs[0]]), h)[0])), scale=0.0001)
        S.key(o, f0, scale=1.0)
        for j in range(0, len(xs), 2):
            x = xs[j]; z = float(np.interp(x, XS, stream_z(XS, h)))
            S.key(o, f0 + j, loc=(x, SY - 1.6, WZ + z), interp="LINEAR")
        S.key(o, G(2) - 1, scale=1.0); S.key(o, G(2), scale=0.0001)
        parts[nm] = o
    B.update(parts)
    # streamlines drawn on in S2 (illustrative)
    tubes = []
    for k, h in enumerate(TOP_H + BOT_H):
        zs = stream_z(XS, h)
        tb = S.tube([(x, SY - 1.6 + 0.1 * k, WZ + z) for x, z in zip(XS, zs)], 0.05, "white", f"stream{k}")
        S.grow(tb, G(2, 1) + 2 * k, G(2, 3, 0.4) + 2 * k); tubes.append(tb)
        S.key(tb, 0, scale=1.0)
    # downwash arrows behind trailing edge (S2-S4)
    dws = []
    for k, (x, z) in enumerate(((2.9, -0.7), (3.7, -1.6), (3.0, -2.5))):
        a = S.arrow(1.3, 0.1, "sky", (x, SY - 1.6, WZ + z), (0, math.radians(160), 0))
        S.pop(a, G(2, 3) + 3 * k, G(5) - 2, dur=7); dws.append(a)
    # big lift arrow on the section (S3-S4)
    lift = S.arrow(3.2, 0.2, "yellow", (0.2, SY - 1.6, WZ + 0.6))
    S.pop(lift, G(3, 1), G(5) - 2, dur=8); B["lift"] = lift
    # pressure zones (S4, illustrative)
    low = S.sphere(1.0, (0.0, SY + 0.4, WZ + 1.15), "blue", scale=(2.2, 1.6, 0.35))
    high = S.sphere(1.0, (0.3, SY + 0.4, WZ - 0.85), "orange", scale=(2.0, 1.6, 0.3))
    S.pop(low, G(4, 1), G(5) - 2, dur=8); S.pop(high, G(4, 2), G(5) - 2, dur=8)
    B["low"], B["high"] = low, high
    pushes = []
    for x in (-1.0, 0.3, 1.5):
        a = S.arrow(0.9, 0.07, "orange", (x, SY - 1.6, WZ - 1.7)); S.pop(a, G(4, 2, 0.3), G(5) - 2, dur=6); pushes.append(a)

    # ---- camera
    cam, tgt = S.camera(38)
    def clip(f, v):
        cam.data.clip_end = v; cam.data.keyframe_insert("clip_end", frame=f)
    clip(G(1) - 1, 500); clip(G(1), 60); clip(G(5) - 1, 60); clip(G(5), 500)
    c0a = S.orbit_point(A, 20, 35, 12); c0b = S.orbit_point((A[0] + 1.6, A[1], A[2]), 23, 18, 9)
    S.cam_key(cam, tgt, 0, c0a, A)
    S.cam_key(cam, tgt, G(1) - 1, c0b, (A[0] + 1.6, A[1], A[2] + 0.3))
    # S1-S4 on the section
    side = lambda dx, dy, dz: (dx + 0.8, SY - 16 + dy, WZ + dz)
    S.cam_key(cam, tgt, G(1), side(-0.5, 0, 1.4), (0.8, SY, WZ))
    S.cam_key(cam, tgt, G(2) - 1, side(0.3, 1.5, 1.0), (1.0, SY, WZ))
    S.cam_key(cam, tgt, G(3) - 1, side(0.6, 0.5, 2.0), (1.2, SY, WZ - 0.5))
    S.cam_key(cam, tgt, G(4) - 1, side(-1.5, -1.5, 3.2), (0.8, SY, WZ + 0.3))
    S.cam_key(cam, tgt, G(5) - 1, side(-4.5, 1.0, 3.5), (0.6, SY, WZ))
    # S5 runway chase (cut), S6 climb wide
    for j in range(0, 9):
        u = j / 8; f = int(lerp(f5, f5e - int(0.4 * FPS), u)); x = xs0 + (xs1 - xs0) * u * u
        S.cam_key(cam, tgt, f, (x + 1 + 2 * u, 80 - 22 - 2 * u, 3.6 + u), (x + 0.5, 80, 3.2))
    S.cam_key(cam, tgt, f5e, (xs1 - 1, 80 - 27, 5.0), (xs1 + 5, 80, 3.2))
    S.cam_key(cam, tgt, NF, (xs1 + 22, 80 - 21, 9.0), (xs1 + 30, 80, 9.8))
    # hard cuts at G(1) and G(5): make the two keys around each cut CONSTANT-step
    for o in (cam, tgt, P):
        ad = o.animation_data
        if ad and ad.action:
            fcs = []
            try:
                fcs = list(ad.action.fcurves)
            except Exception:
                for layer in ad.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            fcs += list(bag.fcurves)
            for fc in fcs:
                for kp in fc.keyframe_points:
                    if int(kp.co[0]) in (G(1) - 1, G(5) - 1):
                        kp.interpolation = "CONSTANT"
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
anchors = {"te": (XTE, SY - 1.6, WZ + float(zu(XTE))), "top": B["top"], "bot": B["bot"],
           "lift_tip": (0.2, SY - 1.6, WZ + 3.9), "low": (0.0, SY - 1.6, WZ + 1.3), "high": (0.3, SY - 1.6, WZ - 0.95),
           "wingtip": (-1.2, 80 + 4.4, 1.3), "plane": B["plane"]}
AN = S.project(anchors, range(0, NF + 1))

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "How do planes *actually* fly?")

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, "What's actually *holding it up?*", t, cue(0, 2))
    elif k == 1:
        S.title(img, "The *myth*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        if t < cue(1, 4):
            x, y, _ = a["te"]; S.label(img, x, y, "BACK OF THE WING", t, cue(1, 1), dx=80, dy=220)
        else:
            x, y, _ = a["top"]; S.label(img, x, y, "TOP: ARRIVES FIRST", t, cue(1, 4), dy=-150, hi=True)
            x, y, _ = a["bot"]; S.label(img, x, y, "BOTTOM: LATER", t, cue(1, 4) + 0.3, dx=-230, dy=-90)
        S.big_number(img, "WRONG", W / 2, 640, t, cue(1, 3), size=150)
    elif k == 2:
        S.title(img, "It *bends* the air down", t, cue(2, 1))
        S.tag(img, 60, 470, "ILLUSTRATIVE")
    elif k == 3:
        S.title(img, "Air down, *wing up*", t, 0)
        x, y, _ = a["lift_tip"]; S.label(img, x, y, "LIFT", t, cue(3, 1) + 0.3, dx=200, dy=-40, hi=True)
        S.big_number(img, "NEWTON", W / 2, 1180, t, cue(3, 2), size=130, sub="every push gets a push back")
    elif k == 4:
        S.title(img, "Same story, as *pressure*", t, 0)
        S.tag(img, 60, 470, "ILLUSTRATIVE")
        x, y, _ = a["low"]; S.label(img, x, y, "LOWER PRESSURE", t, cue(4, 1) + 0.2, dy=-230)
        x, y, _ = a["high"]; S.label(img, x, y, "HIGHER PRESSURE", t, cue(4, 2) + 0.2, dx=200, dy=150, hi=True)
    elif k == 5:
        S.title(img, "Speed matters *a lot*", t, 0)
        S.tag(img, 60, 470, "ARROW: ILLUSTRATIVE")
        if t < cue(5, 3):
            S.big_number(img, "2x SPEED", W / 2, 650, t, cue(5, 2), size=130)
        else:
            S.big_number(img, "4x LIFT", W / 2, 610, t, cue(5, 3), size=150)
    elif k == 6:
        S.title(img, "A machine for *throwing air down*", t, 0)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -7} for i in (1, 5)]
cues += [{"t": START[1] + cue(1, 3), "sound": "stamp", "gain_db": -4}, {"t": START[3] + cue(3, 1), "sound": "swoosh_up", "gain_db": -5},
         {"t": START[3] + cue(3, 2), "sound": "thump", "gain_db": -5}, {"t": START[5] + cue(5, 3), "sound": "stamp", "gain_db": -4}]
fx = SFX.build_track(cues, TOTAL + 1)
mus = SPEC.get("music"); bed = None
if mus:
    bed = SFX.music_bed(TOTAL + 1, seed=7, peak_db=mus.get("peak_db", -30) + (4 if V3 else 0), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
if V3:   # audio post v1: voice chain + music ducking + two-pass loudnorm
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
