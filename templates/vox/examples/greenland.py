#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
Vox-style pilot: 'Why does Greenland look as big as Africa?' (re-make of BB-20261205-024, same verified script).
Usage: python3 vox_scenes.py path/to/spec.json OUT_DIR [--stills]"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "templates", "vox"))
sys.path.insert(0, os.path.join(REPO, "templates"))
import vox as V
from vox import W, H, FPS, ease, ease_out, seg, lerp, back

SPEC_PATH = sys.argv[1]
OUT = sys.argv[2]
STILLS = "--stills" in sys.argv
os.makedirs(OUT, exist_ok=True)
SPEC = json.load(open(SPEC_PATH))
import render_episode as RE
VOICE = RE.narrator_for(SPEC)[0]   # approved-roster rotation from templates/voices.json (never hardcode)
COVER_HOLD = 0.6
LEAD, TAIL = 0.15, 0.45
SPEED_K = 1.0               # keep 1.0 (house length 35-50 s). The 2026-12-07 pilot used 0.90 + holds to reach 63.6 s.
HOLD = {}                   # optional extra visual beats after a scene's narration, e.g. {1: 0.8}

# ---------- narration ----------
def narrate():
    import render_episode as RE
    from kokoro_onnx import Kokoro
    kk = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
    info = []
    for i, sc in enumerate(SPEC["scenes"]):
        p = os.path.join(OUT, f"vo_{i}.wav")
        if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(__file__) - 1e9:
            rng = np.random.default_rng(1000 + i)
            RE.tts_scene(RE.clean_tts(sc["tts"]), VOICE, float(sc.get("speed", 1.05)) * SPEED_K, p, kk, rng, {})
        with wave.open(p) as w:
            d = w.getnframes() / w.getframerate()
        info.append(d)
    return info

VO = narrate()
DUR = [LEAD + d + TAIL + HOLD.get(i, 0) for i, d in enumerate(VO)]
START = []
acc = COVER_HOLD
for d in DUR:
    START.append(acc); acc += d
TOTAL = acc
print("scene durations", [round(d, 2) for d in DUR], "total", round(TOTAL, 2))

# phrase timing: '|' phrases spread over speech by character weight
PH = []
for i, sc in enumerate(SPEC["scenes"]):
    parts = [p.strip() for p in sc["caption"].split("|")]
    wts = [len(p) + 6 for p in parts]
    tot = sum(wts); t = LEAD; out = []
    for p, w_ in zip(parts, wts):
        out.append((t, p)); t += VO[i] * w_ / tot
    PH.append(out)

def cue(i, k):
    return PH[i][min(k, len(PH[i]) - 1)][0]

def cap_chunks(i):
    """Group phrases into on-screen captions of <= ~30 chars (two balanced lines)."""
    ch, cur, t0 = [], "", None
    for t, p in PH[i]:
        if cur and len(cur) + 1 + len(p) > 30:
            ch.append((t0, cur)); cur, t0 = p, t
        else:
            cur = (cur + " " + p).strip(); t0 = t if t0 is None else t0
    ch.append((t0, cur))
    return ch
CAPS = [cap_chunks(i) for i in range(len(PH))]

# ---------- map ----------
L0 = V.MapTex(8, -180, 180, -60, 84, k=1.0)
L1 = V.MapTex(20, -100, 70, -45, 84, k=1.45)
M = V.Map([L0, L1])
GREEN = V.region(names=["Greenland"])
AFRICA = V.region(continent="Africa")
M.add_highlight("greenland", GREEN)
M.add_highlight("africa", AFRICA)
G_CENTER = (-41.0, 72.0)

# 14 true-size Greenlands placed inside Africa: k-means on Africa's pixels (projected on L0)
def africa_spots(k=14):
    m = np.asarray(L0.mask(AFRICA)) > 127
    ys, xs = np.nonzero(m)
    pts = np.stack([xs, ys], 1).astype(float)[:: 7]
    rng = np.random.default_rng(2)
    c = pts[rng.choice(len(pts), k, replace=False)]
    for _ in range(30):
        lab = np.argmin(((pts[:, None] - c[None]) ** 2).sum(2), 1)
        c = np.array([pts[lab == j].mean(0) for j in range(k)])
    c = c[np.lexsort((c[:, 0], np.round(c[:, 1] / 40)))]
    out = []
    for x, y in c:
        lon = x / L0.ppd + L0.lon0
        lat = V.inv_merc(L0.ytop - y / L0.ppr)
        out.append((lon, lat))
    return out
SPOTS = africa_spots()
MINI = [V.true_shape(GREEN, lo, la, G_CENTER) for lo, la in SPOTS]

# ---------- scenes ----------
HOOK_CAM = (-14, 67.8, 150)
HOOK_END = (-14, 66, 142)

def s0(img_t, t):
    i = 0
    cam = V.cam_at([(0, HOOK_CAM), (DUR[i], HOOK_END)], t)
    img, P = M.render(cam, [("greenland", 1), ("africa", 1)])
    V.place_label(img, P, -41, 74, "GREENLAND", 34)
    V.place_label(img, P, 18, 8, "AFRICA", 40)
    V.place_label(img, P, -38, 25, "ATLANTIC  OCEAN", 26, italic=True)
    gx, gy = P(-41, 73); ax, ay = P(18, 3)
    V.ink_circle(img, gx, gy, 230, 210, ease_out(seg(t, cue(i, 1), cue(i, 1) + .7)), seed=1)
    V.ink_circle(img, ax, ay, 300, 330, ease_out(seg(t, cue(i, 3), cue(i, 3) + .7)), seed=2)
    V.fig_card(img, 1, "Same size?", 0, 99)
    V.ransom(img, "NOT CLOSE", W / 2, 1180, t, cue(i, 4), size=118, seed=4)
    return img

def s1(img_t, t):
    i = 1
    cam = V.cam_at([(0, HOOK_END), (1.1, (18, 3, 92))], t)
    gl = 1 - ease(seg(t, 0.1, 0.9))
    img, P = M.render(cam, [("greenland", gl), ("africa", 1)])
    V.place_label(img, P, 18, 3, "AFRICA", 38, alpha=1 - ease(seg(t, cue(i, 1), cue(i, 1) + .4)))
    t0, t1 = cue(i, 1), cue(i, 4) + 0.2
    n = 0
    for k, sh in enumerate(MINI):
        tk = t0 + (t1 - t0) * k / 13
        u = seg(t, tk, tk + 0.25)
        if u > 0:
            n = k + 1
            V.cutout_poly(img, P, sh, fill=V.YEL2, alpha=min(1, u * 2.5), rim=4)
    V.fig_card(img, 2, "Real size", 0, t + 99 if False else t)
    if n:
        d = ImageDraw.Draw(img)
        V.ransom(img, f"x{n}", W - 230, 1240, 1, 0, size=130, seed=10 + min(n, 14), stagger=0)
    return img

def s2(img_t, t):
    i = 2
    cam = V.cam_at([(0, (18, 3, 92)), (1.2, (-32, 31, 86)), (DUR[i], (-34, 30, 82))], t)
    img, P = M.render(cam, [("africa", 1 - ease(seg(t, 0, 0.8)))])
    V.place_label(img, P, -40, 44, "ATLANTIC  OCEAN", 28, italic=True)
    V.place_label(img, P, -100 + 8, 40, "NORTH  AMERICA", 26)
    V.place_label(img, P, 2, 46, "EUROPE", 26)
    V.fig_card(img, 3, "Made for sailors", 0.2, t)
    if t < cue(i, 5) - 0.05:
        V.ransom(img, "1569", 400, 1010, t, cue(i, 1), size=150, seed=21)
    # rhumb line Lisbon -> Caribbean, drawn from 'a straight line'
    a = P(-9.14, 38.72); b = P(-66.1, 18.4)
    u = ease(seg(t, cue(i, 5), cue(i, 8) + .6))
    d = ImageDraw.Draw(img)
    V.dashed_line(d, a, b, u, width=5)
    V.tag(img, a[0] + 16, a[1] - 34, "LISBON", alpha=ease(seg(t, cue(i, 5) - .3, cue(i, 5))), anchor="lm", seed=2)
    d.ellipse([a[0] - 9, a[1] - 9, a[0] + 9, a[1] + 9], fill=V.INK)
    if u > 0:
        sx, sy = lerp(a[0], b[0], u), lerp(a[1], b[1], u)
        bob = math.sin(t * 5) * 4
        V.paste_rot(img, SHIP, sx, sy - 60 + bob, math.sin(t * 3) * 3, 0.85)
    heading = math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
    V.compass(img, 860, 1215, 88, alpha=ease(seg(t, cue(i, 6), cue(i, 6) + .5)), needle=heading)
    V.tag(img, 860, 1350, "ONE HEADING", alpha=ease(seg(t, cue(i, 7), cue(i, 7) + .4)), anchor="mm", seed=5)
    return img

def globe_layer(img, t, i):
    """Paper globe: meridians converge at the poles, then straighten into a flat rectangle."""
    cx, cy, R = W / 2, 930, 330
    u = ease(seg(t, cue(i, 4), cue(i, 6) + .3))           # globe -> rectangle
    st = ease(seg(t, cue(i, 7), cue(i, 9) + .2))          # sideways stretch at 60N
    sv = ease(seg(t, cue(i, 10), cue(i, 11) + .3))        # vertical stretch
    app = ease_out(seg(t, 0.0, 0.5))
    if app <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    hw = lerp(R, R * 1.05, u); hh = lerp(R, R * 1.25, u)
    # outline morphs circle -> rectangle (superellipse exponent 2 -> 12)
    ex = lerp(2, 14, u)
    pts = []
    for k in range(240):
        a = 2 * math.pi * k / 240
        c, s = math.cos(a), math.sin(a)
        x = hw * np.sign(c) * abs(c) ** (2 / ex); y = hh * np.sign(s) * abs(s) ** (2 / ex)
        pts.append((cx + x, cy + y))
    sh = [(x + 8, y + 12) for x, y in pts]
    d.polygon(sh, fill=(20, 18, 15, 70))
    d.polygon(pts, fill=(244, 242, 236, 255), outline=V.INK + (255,))
    d.line(pts + [pts[0]], fill=V.INK + (255,), width=5)
    # meridians
    for m in range(-5, 6):
        f = m / 6
        line = []
        for k in range(61):
            v = -1 + 2 * k / 60
            xg = f * math.sqrt(max(0, 1 - v * v)) * hw          # on the globe: converge at poles
            xr = f * hw                                          # on the rectangle: parallel
            line.append((cx + lerp(xg, xr, u), cy + v * hh))
        d.line(line, fill=V.INK2 + (255,), width=2)
    # parallels
    for la in (-60, -30, 0, 30, 60):
        v = -math.sin(math.radians(la))
        vy = lerp(v, -V.merc(la) / V.merc(78), u)
        half = lerp(math.sqrt(max(0, 1 - v * v)), 1.0, u) * hw
        col = V.YEL + (255,) if la == 60 else V.INK2 + (200,)
        d.line([(cx - half, cy + vy * hh), (cx + half, cy + vy * hh)], fill=col, width=5 if la == 60 else 2)
    # little circle at 60N that stretches
    v = -math.sin(math.radians(60)); vy = lerp(v, -V.merc(60) / V.merc(78), u)
    r0 = 34
    rx = r0 * lerp(1, 2, st); ry = r0 * lerp(1, 2, sv)
    px, py = cx + 0.18 * hw, cy + vy * hh
    d.ellipse([px - rx, py - ry, px + rx, py + ry], fill=V.YEL2 + (235,), outline=V.INK + (255,), width=3)
    if app < 1:
        lay.putalpha(lay.getchannel("A").point(lambda q: int(q * app)))
    img.paste(lay, (0, 0), lay)

def s3(img_t, t):
    i = 3
    cam = V.cam_at([(0, (-34, 30, 82)), (DUR[i], (-30, 45, 100))], t)
    img, P = M.render(cam)
    veil = Image.new("RGB", (W, H), V.PAPER)
    img = Image.blend(img, veil, 0.55 * ease(seg(t, 0, 0.5)))
    globe_layer(img, t, i)
    V.fig_card(img, 4, "Round world,\nflat paper", 0.1, t)
    V.tag(img, W / 2, 1360, "POLES", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)) * (1 - ease(seg(t, cue(i, 4), cue(i, 4) + .3))), anchor="mm", seed=7)
    V.tag(img, W / 2 + 330, 690, "60° N", alpha=ease(seg(t, cue(i, 7), cue(i, 7) + .3)), anchor="lm", seed=8)
    return img

def s4(img_t, t):
    i = 4
    cam = V.cam_at([(0, (-30, 45, 100)), (1.2, (-38, 60, 92)), (cue(i, 7), (-38, 60, 92)), (cue(i, 9) + .5, (-42, 68, 78))], t)
    gl = ease(seg(t, cue(i, 7), cue(i, 7) + .6))
    img, P = M.render(cam, [("greenland", gl)])
    d = ImageDraw.Draw(img)
    # heavy 60N parallel
    y60 = P(0, 60)[1]
    u = ease(seg(t, cue(i, 1), cue(i, 2) + .4))
    if u > 0:
        V.dashed_line(d, (0, y60), (W, y60), u, dash=26, gap=14, fill=V.INK, width=6)
        V.tag(img, 60, y60 - 36, "60° N", alpha=u, anchor="lm", seed=9)
    V.place_label(img, P, -41, 74, "GREENLAND", 34, alpha=gl)
    # the stretch: unit square -> 2 wide -> 2 tall -> x4
    side = 120
    sx = lerp(1, 2, ease(seg(t, cue(i, 3), cue(i, 3) + .5)))
    sy = lerp(1, 2, ease(seg(t, cue(i, 4), cue(i, 4) + .5)))
    app = ease_out(seg(t, cue(i, 1), cue(i, 1) + .4)) * (1 - ease(seg(t, cue(i, 7), cue(i, 7) + .4)))
    if app > 0:
        base = V.cut_square(side, fill=(247, 245, 239), seed=12, label="EQUATOR")
        V.paste_rot(img, base, 250, 1110, -3, 1.0, app)
        big = V.cut_square(side, fill=V.YEL2, seed=13)
        big = big.resize((int(big.width * sx), int(big.height * sy)))
        V.paste_rot(img, big, 650 + side * (sx - 1) / 2, 1110 - side * (sy - 1) / 2, 2, 1.0, app)
        V.tag(img, 650 + side * (sx - 1) / 2, 1110 + side * 0.5 + 50, "AT 60° N", alpha=app, anchor="mm", seed=14)
    V.ransom(img, "x4", 880, 830, t, cue(i, 5), size=150, seed=31)
    if t > cue(i, 8):
        V.tag(img, W / 2, 1300, "NEARLY ALL OF IT ABOVE 60° N", alpha=ease(seg(t, cue(i, 8), cue(i, 8) + .4)), anchor="mm", seed=15)
    V.fig_card(img, 5, "4x the area\nat 60° north", 0.2, t)
    return img

def slid(t, i):
    u = ease(seg(t, cue(i, 1) - .2, cue(i, 5) + .4))
    lat = lerp(G_CENTER[1], 2.0, u); lon = lerp(G_CENTER[0], -30.0, u)
    return lat, lon, u

def s5(img_t, t):
    i = 5
    lat, lon, u = slid(t, i)
    cam = (lerp(-40, -22, u), lerp(60, 22, u), lerp(96, 124, u))
    img, P = M.render(cam, [("greenland", 0.35), ("africa", ease(seg(t, cue(i, 3), cue(i, 4))))])
    V.place_label(img, P, -41, 79, "WHERE IT REALLY IS", 24, alpha=1 - u * .5)
    V.cutout_poly(img, P, V.true_shape(GREEN, lon, lat, G_CENTER), fill=V.YEL2, rim=5)
    gx, gy = P(lon, lat)
    V.tag(img, gx + 150, gy, f"LAT {abs(lat):.0f}° {'N' if lat >= 0 else 'S'}", anchor="lm", seed=16)
    ey = P(0, 0)[1]
    if 0 < ey < H:
        d = ImageDraw.Draw(img)
        V.dashed_line(d, (0, ey), (W, ey), 1, dash=26, gap=14, fill=V.INK, width=5)
        V.tag(img, 60, ey + 34, "EQUATOR", anchor="lm", seed=17)
    V.fig_card(img, 6, "Slide it south", 0.1, t)
    return img

def s6(img_t, t):
    i = 6
    cam = V.cam_at([(0, (-22, 22, 124)), (1.4, (-6, 10, 132))], t)
    img, P = M.render(cam, [("greenland", 0.35), ("africa", 1)])
    V.cutout_poly(img, P, V.true_shape(GREEN, -30, 2, G_CENTER), fill=V.YEL2, rim=5)
    V.place_label(img, P, 20, 5, "AFRICA", 40)
    V.place_label(img, P, -41, 79, "GREENLAND ON MERCATOR", 22)
    V.fig_card(img, 7, "Shapes, not sizes", 0.2, t)
    V.ransom(img, "AFRICA =", W / 2, 1090, t, cue(i, 6), size=104, seed=41)
    V.ransom(img, "14 GREENLANDS", W / 2, 1225, t, cue(i, 7), size=100, seed=42)
    V.compass(img, 900, 1610, 70, alpha=0.8)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6]
SHIP = V.cut_ship(0.8)

# ---------- cover (= frame 0) ----------
def cover():
    img, P = M.render((-14, 75.9, 165), [("greenland", 1), ("africa", 1)])
    V.place_label(img, P, -41, 74, "GREENLAND", 34)
    V.place_label(img, P, 18, 8, "AFRICA", 40)
    gx, gy = P(-41, 73); ax, ay = P(18, 3)
    V.ink_circle(img, gx, gy, 215, 195, 1, seed=1)
    V.ink_circle(img, ax, ay, 280, 300, 1, seed=2)
    V.fig_card(img, 1, "Why does Greenland look\nas big as Africa?", 0, 99, x=50, y=250, w=980, size=82)
    V.ransom(img, "SAME SIZE?", W / 2, 1450, 1, 0, size=120, seed=4, stagger=0)
    return V.paper_finish(img, 0)

def frame(t_global, fi):
    if t_global < COVER_HOLD:
        return COVER
    k = max(j for j in range(len(START)) if START[j] <= t_global + 1e-9)
    t = t_global - START[k]
    img = SCENES[k](None, t)
    caps = [c for c in CAPS[k] if c[0] <= t]
    if caps and t < DUR[k] - 0.05:
        V.caption(img, caps[-1][1])
    V.chrome_handle(img)
    img = V.paper_finish(img, fi)
    # dissolve: cover -> scene 1, and a quick paper-flash cross-fade between scenes
    if k == 0 and t < 0.3:
        img = Image.blend(COVER, img, ease(t / 0.3))
    return img

COVER = cover()
COVER.save(os.path.join(OUT, "cover.png"))
COVER.convert("RGB").save(os.path.join(OUT, "cover.jpg"), quality=92)

if STILLS:
    for k in range(len(SCENES)):
        for f_ in (0.15, 0.5, 0.9):
            t = START[k] + DUR[k] * f_
            frame(t, int(t * FPS)).save(os.path.join(OUT, f"still_{k}_{int(f_*100)}.jpg"), quality=85)
    sys.exit(0)

# ---------- render (2 workers) ----------
NF = int(round(TOTAL * FPS))
def worker(wi, nw):
    a, b = NF * wi // nw, NF * (wi + 1) // nw
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                          "-pix_fmt", "yuv420p", os.path.join(OUT, f"part{wi}.mp4")], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(frame(fi / FPS, fi).tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    nw = 2
    pids = []
    for wi in range(nw):
        pid = os.fork()
        if pid == 0:
            worker(wi, nw); os._exit(0)
        pids.append(pid)
    for pid in pids:
        os.waitpid(pid, 0)
    with open(os.path.join(OUT, "parts.txt"), "w") as f:
        for wi in range(nw):
            f.write(f"file 'part{wi}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "parts.txt"),
                    "-c", "copy", os.path.join(OUT, "silent.mp4")], check=True)
    # ---------- audio: narration + paper/pop sfx + room tone ----------
    import render_episode as RE
    import sfx as SFX
    SR = 48000
    n = int(TOTAL * SR) + SR
    mix = np.zeros(n, np.float32)
    for i in range(len(VO)):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(OUT, f"vo_{i}.wav"), "-ar", str(SR),
                              "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32)
        s0_ = int((START[i] + LEAD) * SR)
        mix[s0_:s0_ + len(a)] += a[: n - s0_]
    cues = [{"t": START[0] - 0.05, "sound": "paper"}]
    for i in range(1, len(START)):
        cues.append({"t": START[i], "sound": "whoosh", "gain_db": -6})
    for i, k in ((0, 4), (2, 1), (4, 5), (6, 6), (6, 7)):
        cues.append({"t": START[i] + cue(i, k), "sound": "stamp", "gain_db": -4})
    for k in range(14):
        cues.append({"t": START[1] + cue(1, 1) + (cue(1, 4) + .2 - cue(1, 1)) * k / 13, "sound": "pop", "gain_db": -9})
    fx = SFX.build_track(cues, TOTAL + 1)
    mix[: len(fx)] += fx[: n]
    mus = SPEC.get("music")
    if mus:
        bed = SFX.music_bed(TOTAL + 1, seed=7, peak_db=mus.get("peak_db", -30), bpm=mus.get("bpm", 92), mood=mus.get("mood", "curious"))
        mix[: len(bed)] += bed[: n]
    mix += RE.room_tone(n, SR, -50, 5)
    mix = np.clip(mix / max(1.0, np.max(np.abs(mix)) / 0.89), -1, 1)
    mix[: int(TOTAL * SR)].astype(np.float32).tofile(os.path.join(OUT, "mix.f32"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "silent.mp4"), "-f", "f32le", "-ar", str(SR),
                    "-ac", "1", "-i", os.path.join(OUT, "mix.f32"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", os.path.join(OUT, "video.mp4")], check=True)
    # captions.srt
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    rows = []
    for i in range(len(CAPS)):
        for j, (t0, txt) in enumerate(CAPS[i]):
            t1 = CAPS[i][j + 1][0] if j + 1 < len(CAPS[i]) else DUR[i] - 0.05
            rows.append((START[i] + t0, START[i] + t1, txt))
    with open(os.path.join(OUT, "captions.srt"), "w") as f:
        for k, (a, b, txt) in enumerate(rows, 1):
            f.write(f"{k}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
    st = RE.audio_stats(os.path.join(OUT, "video.mp4")) if hasattr(RE, "audio_stats") else {}
    lo, hi = SPEC.get("duration_range", [30, 55])
    qa = {"workflow": "vox", "kit": "templates/vox v1", "duration_s": round(TOTAL, 2), "duration_range": [lo, hi],
          "duration_ok": lo <= TOTAL <= hi, "size": [W, H], "fps": FPS, "first_frame": "cover", "narrator": VOICE,
          "audio": st if isinstance(st, dict) else {}, "scenes": len(SCENES),
          "pass_": lo <= TOTAL <= hi}
    json.dump(qa, open(os.path.join(OUT, "qa-report.json"), "w"), indent=2, default=str)
    print("done", TOTAL, "pass" if qa["pass_"] else "FAIL duration")
