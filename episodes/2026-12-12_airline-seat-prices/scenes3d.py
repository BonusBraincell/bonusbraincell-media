#!/usr/bin/env python3
"""BB-20261212-035 How do airlines decide what your seat costs? (slot A, 2026-12-12). Built on templates/studio3d (plumbing from examples/planes.py).
Toy cabin + three example fare buckets: cheap bucket drains, closes, price jumps; seats held back; bucket reopens.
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
ROWS = [1.5, 3.3, 5.1, 6.9, 8.7]
COLS = [-3.0, -2.0, -1.0, 1.0, 2.0, 3.0]
BKX, BKY = [-3.2, 0.0, 3.2], -3.6          # fare buckets ($129, $199, $349)
BCOL = ["white", "sky", "red"]
RIM, TOK = 1.4, 0.24                       # bucket rim height, token step
CUTS = []
# seat assignment (final state): B1 12 (10 + 2 reopened), B2 10, B3 8; neighbours row 3: (1.0 -> B1, 2.0 -> B3)
SEATS = [(c, r) for r in ROWS for c in COLS]
NB1, NB3 = (1.0, ROWS[2]), (2.0, ROWS[2])
rest = [s for s in SEATS if s not in (NB1, NB3)]
random.Random(12).shuffle(rest)
B1o = [NB1] + rest[:9]            # original 10 cheap seats (sold S3)
B1x = rest[9:11]                  # 2 reopened cheap seats (held, moved to B1 in S5, sold S6)
B2a, B2b = rest[11:16], rest[16:21]   # $199: 5 sold in S4, 5 in S6
B3s = [NB3] + rest[21:28]         # $349: 8 sold in S6
assert len(rest) == 28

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

def vis(o, events, d=6, s1=1.0):
    """events: [(frame, on_bool)], first entry is the state at frame 0."""
    st = events[0][1]
    o.scale = (s1 if st else 0.0001,) * 3; o.keyframe_insert("scale", frame=0)
    for f, on in events[1:]:
        o.scale = (s1 if st else 0.0001,) * 3; o.keyframe_insert("scale", frame=max(1, f - 1))
        st = on
        o.scale = (s1 if st else 0.0001,) * 3; o.keyframe_insert("scale", frame=f + d)

def passenger(x, y, color):
    par = S.empty((x, y + 0.08, 0), "pax")
    p = [S.cyl(0.3, 0.6, (0, 0, 0.82), (0, 0, 0), color, verts=24, bevel=0.05),
         S.sphere(0.24, (0, 0, 1.34), color, seg_=20)]
    S.parent(p, par)
    return par

def bucket(x, color):
    par = S.empty((x, BKY, 0), "bucket")
    p = [S.cone(0.95, 1.22, RIM, (0, 0, RIM / 2), (0, 0, 0), color, verts=48),
         S.cyl(1.12, 0.04, (0, 0, RIM - 0.03), (0, 0, 0), "dark", verts=48),
         S.torus(1.22, 0.07, (0, 0, RIM), (0, 0, 0), "dark")]
    S.parent(p, par)
    return par

def build():
    S.reset()
    B = {}
    # ---------- cabin (cutaway floor in a fuselage outline, low side walls)
    outline = [(-4.2, 0.5), (4.2, 0.5), (4.2, -10.0), (3.2, -12.0), (1.4, -13.3), (0.0, -13.7), (-1.4, -13.3), (-3.2, -12.0), (-4.2, -10.0)]
    S.extrude_profile(outline, 0.3, "metal", loc=(0, 0, 0.0), rot=(math.pi / 2, 0, 0), name="floor")
    for xx in (-4.25, 4.25):
        S.box((0.22, 10.6, 0.9), (xx, 4.8, 0.45), "white", bevel=0.05)
    S.box((8.7, 0.22, 0.9), (0, -0.45, 0.45), "white", bevel=0.05)
    S.box((1.2, 9.6, 0.02), (0, 5.2, 0.16), "navy", bevel=0.0)       # aisle carpet
    for (x, y) in SEATS:
        S.box((0.8, 0.78, 0.26), (x, y, 0.3), "dark", bevel=0.05)
        S.box((0.8, 0.16, 0.9), (x, y - 0.42, 0.85), "dark", bevel=0.05)
    # ---------- buckets, tokens, lids, ring
    toks = [[S.box((0.95, 0.95, 0.19), (BKX[i], BKY, RIM - 0.05 + TOK * (k + 0.5)), "white", bevel=0.03, name=f"tok{i}_{k}")
             for k in range(10)] for i in range(3)]
    bk_in = G(1, 3)                       # buckets pop in on "Think of them as buckets"
    bparts = []
    # bucket bodies pop: re-find the objects we just made (cone/disk/torus) by scaling an empty parent
    for i in range(3):
        par = bucket(BKX[i], BCOL[i])
        vis(par, [(0, False), (bk_in + 4 * i, True)], d=8)
        bparts.append(par)

    # sale frames
    sale = {}
    f3a, f3b = G(3, 0, 0.1), G(3, 1, 0.2)
    for j, s in enumerate(B1o):
        sale[s] = int(f3a + (f3b - f3a) * j / 9)
    f4a, f4b = G(4, 1), G(4, 2, 0.3)
    for j, s in enumerate(B2a):
        sale[s] = int(f4a + (f4b - f4a) * j / 4)
    f6 = G(6, 0, 0.15); st = 3
    order6 = list(B1x) + list(B2b) + list(B3s)
    gap = {len(B1x): 8, len(B1x) + len(B2b): 8}
    f = f6
    for j, s in enumerate(order6):
        f += gap.get(j, 0)
        sale[s] = f; f += st
    close1 = f3b + 8; reopen1 = G(5, 1); add1 = G(5, 2); ring_back = G(5, 2, 0.2)
    close1b = sale[B1x[-1]] + 5; close2 = sale[B2b[-1]] + 5; close3 = sale[B3s[-1]] + 5
    B["t_close1"], B["t_reopen"], B["t_close2"] = close1, reopen1, close2

    # passengers (full at frame 0 = opening state, rewind at S1 start, then sold)
    rew = G(1, 0, 0.1)
    for idx, s in enumerate(SEATS):
        col = BCOL[0] if (s in B1o or s in B1x) else (BCOL[1] if (s in B2a or s in B2b) else BCOL[2])
        o = passenger(s[0], s[1], col)
        vis(o, [(0, True), (rew + (idx % 10), False), (sale[s], True)])
        if s == NB1: B["nb1"] = o
        if s == NB3: B["nb3"] = o
    # held-back cushions on 10 seats (B3s + B1x), pop at "so seats are held back"
    fh = G(4, 3)
    for j, s in enumerate(list(B3s) + list(B1x)):
        c = S.box((0.8, 0.8, 0.14), (s[0], s[1] + 0.02, 0.5), "red", bevel=0.03)
        ev = [(0, False), (fh + j, True)]
        if s in B1x:
            ev.append((add1 + 2 * B1x.index(s), False))
        ev.append((sale[s] + 3, False)) if s in B3s else None
        vis(c, ev)
    B["held"] = (B3s[1][0], B3s[1][1], 0.6)
    # tokens: fill in S2, removed (top first) per sale
    fill = [G(2, 2), G(2, 3), G(2, 4)]
    for i in range(3):
        n_sold_frames = {0: [sale[s] for s in B1o], 1: [sale[s] for s in (B2a + B2b)], 2: []}[i]
        for k in range(10):
            o = toks[i][k]
            ev = [(0, False), (fill[i] + 2 * k, True)]
            if i == 0:
                ev.append((sorted(n_sold_frames)[9 - k], False))
                if k < 2:   # reopened tokens
                    ev.append((add1 + 3 * k, True)); ev.append((sale[B1x[1 - k]], False))
            elif i == 1:
                ev.append((sorted(n_sold_frames)[9 - k], False))
            else:
                if k >= 8:
                    ev.append((add1 + 3 * (k - 8), False))
                else:
                    ev.append((sorted(sale[s] for s in B3s)[7 - k], False))
            vis(o, ev, d=4)
    # lids
    def lid(i, events):
        o = S.cyl(1.32, 0.12, (BKX[i], BKY, 3.4), (0, 0, 0), "dark", verts=48, bevel=0.03, name=f"lid{i}")
        h = S.box((0.5, 0.14, 0.18), (0, 0, 0.12), "metal", bevel=0.03); S.parent([h], o)
        o.scale = (0.0001,) * 3; o.location = (BKX[i], BKY, 3.4)
        o.keyframe_insert("scale", frame=0); o.keyframe_insert("location", frame=0)
        for f_, closed in events:
            if closed:
                o.scale = (0.0001,) * 3; o.location = (BKX[i], BKY, 3.4); o.keyframe_insert("scale", frame=f_ - 1); o.keyframe_insert("location", frame=f_ - 1)
                o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f_ + 2)
                o.location = (BKX[i], BKY, RIM + 0.08); o.keyframe_insert("location", frame=f_ + 8)
            else:
                o.location = (BKX[i], BKY, RIM + 0.08); o.keyframe_insert("location", frame=f_)
                o.scale = (1,) * 3; o.keyframe_insert("scale", frame=f_)
                o.location = (BKX[i], BKY, 3.4); o.keyframe_insert("location", frame=f_ + 8)
                o.scale = (0.0001,) * 3; o.keyframe_insert("scale", frame=f_ + 12)
        return o
    lid(0, [(close1, True), (reopen1, False), (close1b, True)])
    lid(1, [(close2, True)])
    lid(2, [(close3, True)])
    # yellow ring = the price you see (cheapest open bucket)
    ring = S.torus(1.48, 0.11, (BKX[0], BKY, RIM + 0.05), (0, 0, 0), "yellow", name="ring"); B["ring"] = ring
    vis(ring, [(0, False), (G(3), True)], d=7)
    def ring_at(f_, x):
        ring.location = (x, BKY, RIM + 0.05); ring.keyframe_insert("location", frame=f_)
    ring_at(G(3), BKX[0]); ring_at(close1 + 4, BKX[0]); ring_at(close1 + 14, BKX[1])
    ring_at(ring_back - 1, BKX[1]); ring_at(ring_back + 10, BKX[0])
    ring_at(close1b + 2, BKX[0]); ring_at(close1b + 9, BKX[1])
    ring_at(close2 + 2, BKX[1]); ring_at(close2 + 9, BKX[2])
    for i in range(3):
        B[f"bk{i}"] = (BKX[i], BKY - 1.2, RIM * 0.5)
        B[f"bt{i}"] = (BKX[i], BKY, RIM + 2.6)
    B["nb1p"] = (NB1[0], NB1[1], 1.6); B["nb3p"] = (NB3[0], NB3[1], 1.6)

    # ---------- camera
    cam, tgt = S.camera(30)
    S.cam_key(cam, tgt, 0, (3.0, -5.0, 15.0), (0.0, 5.8, 0.0), lens=35)
    S.cam_key(cam, tgt, G(1) - 1, (2.2, -4.7, 14.6), (0.0, 5.8, 0.0), lens=35)
    S.cam_key(cam, tgt, G(1), (4.5, -15.0, 13.0), (0.0, 2.2, 0.4), lens=30)
    S.cam_key(cam, tgt, G(2) - 1, (3.5, -15.5, 12.5), (0.0, 2.0, 0.4), lens=30)
    S.cam_key(cam, tgt, G(2), (1.6, -15.5, 6.6), (0.0, -3.6, 1.9), lens=26)
    S.cam_key(cam, tgt, G(3) - 1, (0.6, -15.0, 6.4), (0.0, -3.6, 2.0), lens=26)
    S.cam_key(cam, tgt, G(3), (-2.5, -14.5, 12.5), (-0.6, 2.4, 0.4), lens=29)
    S.cam_key(cam, tgt, G(4) - 1, (-1.5, -14.0, 12.8), (-0.4, 2.4, 0.4), lens=29)
    S.cam_key(cam, tgt, G(4), (0.0, 0.6, 17.0), (0.0, 6.8, 0.0), lens=31)
    S.cam_key(cam, tgt, G(5) - 1, (0.8, 0.2, 16.5), (0.0, 6.8, 0.0), lens=31)
    S.cam_key(cam, tgt, G(5), (-1.4, -15.5, 7.0), (0.0, -3.6, 2.0), lens=26)
    S.cam_key(cam, tgt, G(6) - 1, (-0.4, -15.2, 6.8), (0.0, -3.6, 2.0), lens=26)
    S.cam_key(cam, tgt, G(6), (5.0, -16.0, 13.5), (0.0, 2.0, 0.4), lens=30)
    S.cam_key(cam, tgt, NF, (6.0, -18.0, 15.0), (0.0, 2.0, 0.4), lens=30)
    CUTS[:] = [G(1) - 1, G(2) - 1, G(3) - 1, G(4) - 1, G(5) - 1, G(6) - 1]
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
anchors = {k_: B[k_] for k_ in ("nb1p", "nb3p", "bk0", "bk1", "bk2", "bt0", "bt1", "bt2", "held", "ring")}
AN = S.project(anchors, range(0, NF + 1))
def rel(k, f):
    return (f - G(k)) / FPS

# ---------------------------------------------------------------- 2D overlays (Pillow)
from PIL import Image, ImageDraw  # noqa: E402
BG = S.backdrop()
COVER_TITLE = SPEC.get("cover_title", "Who decides what *your seat costs?*")

def neighbours(img, a, t=99.0, t_in=0.0, size=34):
    x, y, _ = a["nb1p"]; S.label(img, x, y, "PAID $129", t, t_in, dx=-200, dy=-150, size=size)
    x, y, _ = a["nb3p"]; S.label(img, x, y, "PAID $349", t, t_in + 0.25, dx=200, dy=-150, hi=True, size=size)

def price_labels(img, a, t, tins, size=32):
    for i, txt in enumerate(("$129 · 10", "$199 · 10", "$349 · REST")):
        x, y, _ = a[f"bk{i}"]; S.label(img, x, y, txt, t, tins[i], dx=0, dy=150, size=size)

def overlays(img, fi):
    t_g = fi / FPS
    k = max(j for j in range(len(START)) if START[j] <= t_g + 1e-9)
    t = t_g - START[k]; a = AN[min(fi, NF)]
    if k == 0:
        S.title(img, COVER_TITLE, t, 0)
        S.tag(img, 60, 470, "EXAMPLE PRICES")
        neighbours(img, a, t, cue(0, 1))
    elif k == 1:
        S.title(img, "Same seat, *several prices*", t, 0)
        if t < cue(1, 3): S.tag(img, 60, 470, "BOOKING OPENS", hi=False)
        x, y, _ = a["bk1"]; S.label(img, x, y, "FARE CLASSES", t, cue(1, 3) + 0.4, dx=0, dy=-230, hi=True, size=36)
    elif k == 2:
        S.title(img, "Each bucket: *limited seats*", t, 0)
        S.tag(img, 60, 470, "EXAMPLE PRICES")
        price_labels(img, a, t, (cue(2, 2), cue(2, 3), cue(2, 4)))
    elif k == 3:
        S.title(img, "The cheapest *open* bucket", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED MODEL")
        tc = rel(3, B["t_close1"])
        x, y, _ = a["ring"]
        if t < tc: S.label(img, x, y, "PRICE YOU SEE", t, 0.3, dx=150, dy=150, hi=True, size=32)
        x, y, _ = a["bt0"]; S.label(img, x, y, "CLOSED", t, tc + 0.2, dx=-40, dy=-90, size=32)
        S.big_number(img, "$129 → $199", W / 2, 640, t, tc + 0.3, size=120, sub="lowest price you can book")
    elif k == 4:
        S.title(img, "Seats *held back*", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED MODEL")
        x, y, _ = a["held"]; S.label(img, x, y, "HELD FOR LATE, HIGHER FARES", t, cue(4, 3) + 0.3, dx=0, dy=-260, hi=True, size=32)
    elif k == 5:
        S.title(img, "It works *both ways*", t, 0)
        S.tag(img, 60, 470, "SIMPLIFIED MODEL")
        tr = rel(5, B["t_reopen"])
        x, y, _ = a["bt0"]; S.label(img, x, y, "REOPENED", t, tr + 0.3, dx=60, dy=-120, size=32)
        x, y, _ = a["ring"]; S.label(img, x, y, "PRICE YOU SEE", t, cue(5, 2) + 0.4, dx=120, dy=170, hi=True, size=32)
        S.big_number(img, "$199 → $129", W / 2, 640, t, cue(5, 2) + 0.5, size=120, sub="cheap seats reopened")
    elif k == 6:
        if t < cue(6, 1):
            S.title(img, "Not the seat...", t, 0.1)
        else:
            S.title(img, "You buy the *open bucket*", t, cue(6, 1))
        S.tag(img, 60, 470, "EXAMPLE PRICES")
        S.tag(img, 60, 535, "Educational only, not financial advice.", hi=False, size=30)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        S.caption(img, caps[-1][1])
    S.handle(img)
    return img

def cover_from(png):
    img = S.composite(BG, png)
    neighbours(img, AN[0], size=36)
    S.title(img, COVER_TITLE, 99, 0, y=330, size=104, max_lines=3)
    S.tag(img, 60, 1300, "EXAMPLE PRICES", size=30)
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
cues = [{"t": START[i], "sound": "whoosh", "gain_db": -8} for i in (1, 2, 3, 4, 5, 6)]
cues += [{"t": START[0] + cue(0, 1) + 0.1, "sound": "pop", "gain_db": -8}, {"t": START[0] + cue(0, 1) + 0.35, "sound": "pop", "gain_db": -8},
         {"t": START[1] + cue(1, 3) + 0.1, "sound": "pop", "gain_db": -7},
         {"t": START[2] + cue(2, 2), "sound": "clink", "gain_db": -6}, {"t": START[2] + cue(2, 3), "sound": "clink", "gain_db": -6},
         {"t": START[2] + cue(2, 4), "sound": "clink", "gain_db": -6},
         {"t": START[3] + cue(3, 0) + 0.1, "sound": "coins", "gain_db": -8},
         {"t": B["t_close1"] / FPS + 0.25, "sound": "thump", "gain_db": -5}, {"t": B["t_close1"] / FPS + 0.45, "sound": "stamp", "gain_db": -7},
         {"t": START[4] + cue(4, 3) + 0.1, "sound": "pop", "gain_db": -7},
         {"t": B["t_reopen"] / FPS, "sound": "swoosh_up", "gain_db": -7}, {"t": START[5] + cue(5, 2) + 0.5, "sound": "chime", "gain_db": -8},
         {"t": B["t_close2"] / FPS + 0.25, "sound": "thump", "gain_db": -7},
         {"t": START[6] + cue(6, 3), "sound": "register", "gain_db": -8}]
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
