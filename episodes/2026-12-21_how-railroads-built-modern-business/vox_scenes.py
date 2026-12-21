#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
BB-20261221-052 "How did railroads build modern business?" (Vox map, U.S. + Atlantic; based on the Dec 18 Taiwan episode script).
Usage: python3 vox_scenes.py path/to/spec.json OUT_DIR [--stills]"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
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
LEAD, TAIL = 0.08, 0.12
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
from PIL import ImageFilter
L0 = V.MapTex(8, -180, 180, -60, 84, k=1.0)
L2 = V.MapTex(18, -135, -55, 15, 60, k=1.4)      # U.S. detail
M = V.Map([L0, L2])
US = (-96.0, 38.6, 50)

C = dict(NY=(-74.0, 40.7), PHL=(-75.16, 39.95), BAL=(-76.6, 39.3), HBG=(-76.9, 40.27), PIT=(-80.0, 40.44), BUF=(-78.88, 42.89),
         DUN=(-79.33, 42.48), BNG=(-75.9, 42.1), CHI=(-87.63, 41.88), CLE=(-81.69, 41.5), CIN=(-84.5, 39.1), STL=(-90.2, 38.63),
         WHE=(-80.72, 40.06), OMA=(-95.93, 41.26), CHY=(-104.82, 41.14), PRO=(-112.55, 41.62), OGD=(-111.97, 41.22),
         REN=(-119.8, 39.53), SAC=(-121.49, 38.58), OAK=(-122.27, 37.8), SEA=(-122.33, 47.61), POR=(-122.68, 45.52),
         BOI=(-116.2, 43.62), SLC=(-111.89, 40.76), LAS=(-115.14, 36.17), LA=(-118.24, 34.05), TUC=(-110.97, 32.22),
         ELP=(-106.49, 31.76), SAT=(-98.49, 29.42), HOU=(-95.37, 29.76), NOL=(-90.07, 29.95), KC=(-94.58, 39.1),
         DAL=(-96.8, 32.78), LR=(-92.29, 34.75), FTW=(-85.14, 41.08), ROA=(-79.94, 37.27), NFK=(-76.29, 36.85),
         LOU=(-85.76, 38.25), CHA=(-85.31, 35.05), ATL=(-84.39, 33.75), BHM=(-86.8, 33.52), CLT=(-80.84, 35.23),
         GSO=(-79.79, 36.07), JAX=(-81.66, 30.33), NWK=(-74.17, 40.73), CAI=(-89.18, 37.0), JKS=(-90.18, 32.3),
         RIC=(-77.44, 37.54), NSH=(-86.78, 36.16), BOS=(-71.06, 42.36), ALB=(-73.75, 42.65), DEN=(-104.99, 39.74))
def L(*ks): return [C[k] for k in ks]
HIST = [L("NY", "BNG", "DUN"), L("PHL", "HBG", "PIT", "CLE", "CHI"), L("BAL", "WHE", "CIN", "STL"), L("BUF", "CLE"),
        L("CHI", "OMA"), L("OMA", "CHY", "PRO", "REN", "SAC"), L("CHI", "CAI", "JKS", "NOL"), L("BOS", "ALB", "BUF"),
        L("BAL", "RIC", "CLT", "ATL"), L("LOU", "NSH", "CHA", "ATL"), L("STL", "KC", "DEN")]
TRANS = L("OMA", "CHY", "PRO", "REN", "SAC")
UPN = [L("OAK", "SAC", "REN", "OGD", "CHY", "OMA", "CHI"), L("SEA", "POR", "BOI", "OGD"), L("LA", "LAS", "SLC"),
       L("LA", "TUC", "ELP", "SAT", "HOU", "NOL"), L("OMA", "KC", "DAL", "HOU"), L("KC", "STL"), L("DAL", "LR", "STL")]
NSN = [L("CHI", "FTW", "CLE", "BUF"), L("CLE", "PIT", "HBG", "PHL", "NWK"), L("HBG", "ROA", "NFK"), L("STL", "LOU", "CHA", "ATL"),
       L("CHI", "CIN", "CHA"), L("ATL", "BHM", "NOL"), L("ATL", "CLT", "GSO", "NFK"), L("ATL", "JAX")]

def rail(img, P, pts, u, w=5, col=V.INK, under=None, ties=True):
    """Railroad line (ink with cross-ties), drawn on to fraction u of its screen length."""
    if u <= 0:
        return None
    sp = [P(*p) for p in pts]
    segs = [(a, b, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(sp, sp[1:])]
    Ltot = sum(s[2] for s in segs) * min(1, u)
    d = ImageDraw.Draw(img)
    out, acc, end = [sp[0]], 0, sp[0]
    for a, b, l in segs:
        if acc + l >= Ltot:
            f = (Ltot - acc) / max(l, 1e-6)
            end = (lerp(a[0], b[0], f), lerp(a[1], b[1], f)); out.append(end); break
        out.append(b); acc += l; end = b
    if under:
        d.line(out, fill=under, width=w + 12, joint="curve")
    d.line(out, fill=col, width=w, joint="curve")
    if ties:
        for (a, b) in zip(out, out[1:]):
            l = math.hypot(b[0] - a[0], b[1] - a[1])
            if l < 1:
                continue
            ux, uy = (b[0] - a[0]) / l, (b[1] - a[1]) / l
            s = 6
            while s < l:
                x, y = a[0] + ux * s, a[1] + uy * s
                d.line([(x - uy * 8, y + ux * 8), (x + uy * 8, y - ux * 8)], fill=col, width=2)
                s += 16
    return end

# ---------- props ----------
def silhouette(w, h, draw_shape, draw_detail, rim=9):
    """Grayscale paper cutout with white rim + drop shadow (like cut_ship)."""
    o = 30
    shape = Image.new("L", (w + 2 * o, h + 2 * o), 0)
    draw_shape(ImageDraw.Draw(shape), o)
    r = shape.filter(ImageFilter.MaxFilter(rim))
    out = Image.new("RGBA", shape.size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), r.filter(ImageFilter.GaussianBlur(7)))
    out.paste((248, 246, 240, 255), (0, 0), r)
    draw_detail(ImageDraw.Draw(out), o)
    return out

def money(s=1.0, seed=0):
    w, h = int(140 * s), int(40 * s)
    spr, pad = V.paper_sprite(w, h, fill=(200, 204, 190), seed=50 + seed, jag=2)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad, pad, pad + w, pad + h], outline=V.INK, width=2)
    d.rectangle([pad + w * .42, pad, pad + w * .58, pad + h], fill=(150, 146, 140))
    return spr

def dot(img, x, y, r=10):
    ImageDraw.Draw(img).ellipse([x - r, y - r, x + r, y + r], fill=V.INK)

def note(img, x, y, text, size=24, alpha=1.0, anchor="mm"):
    """Small typewriter source/date note on cream paper (not yellow: yellow = focus)."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(img)
    f = V.font("mono", size)
    tw = d.textlength(text, font=f)
    w_, h_ = int(tw + size), int(size * 1.6)
    spr, pad = V.paper_sprite(w_, h_, fill=V.PAPER2, seed=len(text), jag=2, shadow=True, grain=False)
    ImageDraw.Draw(spr).text((pad + w_ / 2, pad + h_ / 2 + 1), text, font=f, fill=V.INK, anchor="mm")
    cx = x + (w_ / 2 if anchor[0] == "l" else (-w_ / 2 if anchor[0] == "r" else 0))
    V.paste_rot(img, spr, cx, y, 0, 1.0, alpha)

def stamp(img, cx, cy, text, t, t_in, size=64, angle=-12):
    if t < t_in:
        return
    u = ease_out(seg(t, t_in, t_in + 0.18))
    f = V.font("mono", size)
    d0 = ImageDraw.Draw(img)
    tw = d0.textlength(text, font=f)
    w_, h_ = int(tw + 50), int(size * 1.6)
    lay = Image.new("RGBA", (w_ + 20, h_ + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([10, 10, 10 + w_, 10 + h_], outline=(150, 40, 34, 230), width=7)
    d.text((10 + w_ / 2, 10 + h_ / 2), text, font=f, fill=(150, 40, 34, 230), anchor="mm")
    V.paste_rot(img, lay, cx, cy, angle, lerp(1.6, 1.0, u), u)

def veil(img, a):
    if a <= 0:
        return img
    return Image.blend(img, Image.new("RGB", (W, H), V.PAPER), a)

def certificate(title, sub, w=300, h=200, seed=0):
    spr, pad = V.paper_sprite(w, h, fill=(238, 232, 214), seed=60 + seed, jag=3)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad + 10, pad + 10, pad + w - 10, pad + h - 10], outline=V.INK, width=3)
    d.rectangle([pad + 18, pad + 18, pad + w - 18, pad + h - 18], outline=V.INK2, width=1)
    d.text((pad + w / 2, pad + 58), title, font=V.font("serif_b", int(h * 0.24)), fill=V.INK, anchor="mm")
    d.text((pad + w / 2, pad + 100), sub, font=V.font("mono", 15), fill=V.INK2, anchor="mm")
    for k in range(3):
        y = pad + 128 + k * 14
        d.line([(pad + 36, y), (pad + w - 90, y)], fill=V.INK2, width=2)
    cx, cy = pad + w - 52, pad + h - 52
    d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], outline=V.INK, width=3)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], outline=V.INK2, width=2)
    return spr

def locomotive(s=1.0):
    w, h = int(330 * s), int(170 * s)
    def body(d, o, fill, out=None):
        d.rectangle([o + 40 * s, o + 60 * s, o + 220 * s, o + 125 * s], fill=fill, outline=out, width=3 if out else 0)   # boiler
        d.rectangle([o + 200 * s, o + 20 * s, o + 300 * s, o + 125 * s], fill=fill, outline=out, width=3 if out else 0)  # cab
        d.polygon([(o + 70 * s, o + 60 * s), (o + 60 * s, o + 5 * s), (o + 110 * s, o + 5 * s), (o + 100 * s, o + 60 * s)], fill=fill, outline=out)  # stack
        d.polygon([(o + 40 * s, o + 110 * s), (o, o + 160 * s), (o + 50 * s, o + 160 * s)], fill=fill, outline=out)  # cowcatcher
    def sh(d, o):
        body(d, o, 255)
        for x in (90, 160, 250):
            d.ellipse([o + (x - 32) * s, o + 105 * s, o + (x + 32) * s, o + 169 * s], fill=255)
    def det(d, o):
        body(d, o, (160, 156, 150), V.INK)
        d.rectangle([o + 222 * s, o + 36 * s, o + 280 * s, o + 76 * s], fill=(236, 233, 225), outline=V.INK, width=2)
        for x in (90, 160, 250):
            d.ellipse([o + (x - 30) * s, o + 107 * s, o + (x + 30) * s, o + 167 * s], fill=(70, 66, 62), outline=V.INK, width=3)
            d.ellipse([o + (x - 8) * s, o + 129 * s, o + (x + 8) * s, o + 145 * s], fill=(200, 196, 188))
        d.line([(o + 90 * s, o + 137 * s), (o + 250 * s, o + 137 * s)], fill=V.INK, width=4)
    return silhouette(w, h, sh, det)

def person(img, x, y, s=1.0, col=V.INK, alpha=1.0):
    if alpha <= 0.01:
        return
    lay = Image.new("RGBA", (int(60 * s) + 4, int(90 * s) + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([18 * s, 0, 42 * s, 24 * s], fill=col + (255,))
    d.rounded_rectangle([8 * s, 28 * s, 52 * s, 88 * s], radius=int(16 * s), fill=col + (255,))
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda q: int(q * alpha)))
    img.paste(lay, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)

def tree_layer(u, n_workers=0, labels0="GEN'L SUPT.", labels1=("DIVISION",) * 4, yel=None, you=0.0, wscale=1.0):
    """Paper org-chart tree on a transparent layer (W x 900). yel: 'mid' (manager layers) or None."""
    lay = Image.new("RGBA", (W, 900), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, y0 = W / 2, 60
    def box(x, y, w, h, txt=None, fill=(244, 242, 236), fs=26, a=1.0):
        if a <= 0.01:
            return
        al = int(255 * a)
        d.rectangle([x - w / 2 + 5, y - h / 2 + 7, x + w / 2 + 5, y + h / 2 + 7], fill=(20, 18, 15, int(70 * a)))
        d.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], fill=fill + (al,), outline=V.INK + (al,), width=3)
        if txt:
            d.text((x, y), txt, font=V.font("mono", fs), fill=V.INK + (al,), anchor="mm")
    def link(x0, y0_, x1, y1, a):
        if a <= 0.01:
            return
        ym = (y0_ + y1) / 2
        d.line([(x0, y0_), (x0, ym), (x1, ym), (x1, y1)], fill=V.INK + (int(255 * a),), width=3)
    a0 = ease(seg(u, 0.0, 0.2)); a1 = ease(seg(u, 0.2, 0.5)); a2 = ease(seg(u, 0.5, 0.85))
    ycol = V.YEL2 if yel == "mid" else (244, 242, 236)
    xs1 = [cx + (k - 1.5) * 235 for k in range(4)]
    y1, y2, y3 = y0 + 190, y0 + 360, y0 + 520
    for k, x in enumerate(xs1):
        link(cx, y0 + 35, x, y1 - 35, a1)
        for j in range(3):
            link(x, y1 + 35, x + (j - 1) * 66, y2 - 22, a2)
    box(cx, y0, 360, 72, labels0, fs=30, a=a0)
    for k, x in enumerate(xs1):
        box(x, y1, 200, 66, labels1[k] if k < len(labels1) else labels1[-1], fill=ycol, fs=22, a=a1)
        for j in range(3):
            box(x + (j - 1) * 66, y2, 52, 44, None, fill=ycol, a=a2)
    # worker rows
    nw = int(n_workers)
    if nw:
        cols = 22
        for q in range(nw):
            r_, c_ = divmod(q, cols)
            x = cx + (c_ - (cols - 1) / 2) * 40
            y = y3 + r_ * 40
            d.rectangle([x - 15, y - 15, x + 15, y + 15], fill=(214, 210, 202, 255), outline=V.INK + (255,), width=2)
        for k, x in enumerate(xs1):
            for j in range(3):
                link(x + (j - 1) * 66, y2 + 22, x + (j - 1) * 66, y3 - 15, 1)
    if you > 0.01:
        sc = lerp(0.6, 1.0, ease_out(you))
        bw, bh = 220 * sc, 84 * sc
        x, y = cx + 120, y3 + 40
        d.rectangle([x - bw / 2 + 6, y - bh / 2 + 8, x + bw / 2 + 6, y + bh / 2 + 8], fill=(20, 18, 15, 80))
        d.rectangle([x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2], fill=V.YEL2 + (255,), outline=V.INK + (255,), width=4)
        d.text((x, y), "YOU", font=V.font("mono", int(44 * sc)), fill=V.INK + (255,), anchor="mm")
        link(xs1[2] + 66, y2 + 22, x, y - bh / 2, you)
    return lay

def chart_card(scale=0.42):
    """Small paper card with the org chart (for the map scenes and cover)."""
    lay = tree_layer(1.0)
    bb = lay.getbbox()
    lay = lay.crop((bb[0] - 30, bb[1] - 30, bb[2] + 30, bb[3] + 30))
    w_, h_ = lay.size
    spr, pad = V.paper_sprite(w_, h_, fill=(241, 239, 233), seed=77, jag=5)
    spr.paste(lay, (pad, pad), lay)
    return spr.resize((int(spr.width * scale), int(spr.height * scale)), Image.LANCZOS)

STOCK = certificate("STOCK", "SHARE OF OWNERSHIP", seed=1)
BOND = certificate("BOND", "LOAN WITH INTEREST", seed=2)
STOCK_S = certificate("STOCK", "", 150, 100, seed=3)
BOND_S = certificate("BOND", "", 150, 100, seed=4)
LOCO = locomotive(0.8)
CHART = chart_card(0.42)
MONEY = [money(1.0, k) for k in range(4)]

def pile(img, x, ybase, n, spr_list, label, alpha=1.0):
    for k in range(int(n)):
        V.paste_rot(img, spr_list[k % len(spr_list)], x + ((k * 37) % 11 - 5), ybase - k * 18, ((k * 53) % 9 - 4), 0.9, alpha)
    if label:
        V.tag(img, x, ybase + 80, label, alpha=alpha, anchor="mm", size=26, seed=len(label))

# ---------- scenes ----------
def hist_lines(img, P, u, under=None):
    for k, ln in enumerate(HIST):
        f = k / len(HIST)
        rail(img, P, ln, ease(seg(u, f * 0.6, f * 0.6 + 0.4)), under=under)

def s0(img_t, t):
    i = 0
    img, P = M.render(V.cam_at([(0, (-95, 39.0, 52)), (DUR[i], (-94, 39.0, 47))], t))
    V.place_label(img, P, -106, 44.2, "UNITED  STATES", 28)
    V.place_label(img, P, -56, 34, "ATLANTIC", 24, italic=True)
    hist_lines(img, P, seg(t, 0.0, cue(i, 2)), under=V.YEL2)
    u1 = ease_out(seg(t, cue(i, 0), cue(i, 0) + .4))
    V.paste_rot(img, CHART, 760, 600, 3, 0.95 + .1 * u1, u1)
    V.tag(img, 760, 755, "BOSS'S BOSS", alpha=u1, anchor="mm", size=24, seed=2)
    u2 = ease_out(seg(t, cue(i, 1), cue(i, 1) + .4))
    V.paste_rot(img, STOCK, 250, 1060, -5, 0.8 * u2 + 0.01, u2)
    V.tag(img, 250, 1185, "STOCK MARKET", alpha=u2, anchor="mm", size=24, seed=3)
    note(img, 60, 460, "SELECTED 1800s LINES, SIMPLIFIED", size=20, anchor="lm", alpha=ease(seg(t, 0.3, .8)))
    V.fig_card(img, 1, "Your boss's boss?", 0, t)
    V.ransom(img, "RAILROADS", W / 2, 1290, t, cue(i, 2) + 0.2, size=104, seed=2)
    return img

def s1(img_t, t):
    i = 1
    img, P = M.render(V.cam_at([(0, (-100, 39.0, 32)), (DUR[i], (-112, 39.0, 32))], t))
    V.place_label(img, P, -116, 46, "WEST", 26)
    u = ease(seg(t, 0.1, DUR[i] - 0.5))
    end = rail(img, P, TRANS, u, w=6, under=V.YEL2)
    ox, oy = P(*C["OMA"])
    dot(img, ox, oy)
    px, py = P(*C["PRO"])
    if u > 0.55:
        dot(img, px, py)
        note(img, px, py - 70, "1869 · FIRST TRANSCONTINENTAL · NPS", size=20, alpha=ease(seg(u, .55, .7)))
    n = int(14 * ease(seg(t, cue(i, 0), DUR[i] - .3)))
    for k in range(n):
        V.paste_rot(img, MONEY[k % 4], 170 + (k % 2) * 130, 1200 - (k // 2) * 26, (k % 3 - 1) * 3, 1.1)
    V.tag(img, 235, 1270, "MONEY STACKS ILLUSTRATIVE", alpha=ease(seg(t, cue(i, 0), cue(i, 0) + .3)), anchor="mm", size=20, seed=5)
    V.fig_card(img, 2, "Huge bills", 0.1, t)
    V.ransom(img, "NEVER BEFORE", 700, 1060, t, cue(i, 2), size=72, seed=7)
    return img

LON_ = (-0.13, 51.5); BER = (13.4, 52.52); NYC = (-74.0, 40.7)
def s2(img_t, t):
    i = 2
    tc = cue(i, 4) - 0.15
    if t < tc:
        img, P = M.render(V.cam_at([(0, (-93, 39.2, 48)), (tc, (-80, 40, 44))], t))
        img = veil(img, 0.55 * ease(seg(t, 0, .4)))
        u1 = ease_out(seg(t, cue(i, 0), cue(i, 0) + .4))
        V.paste_rot(img, STOCK, 290, 820, -4, 1.4 * u1 + .01, u1)
        V.tag(img, 290, 1040, "A SLICE OF OWNERSHIP", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=24, seed=6)
        u2 = ease_out(seg(t, cue(i, 2), cue(i, 2) + .4))
        V.paste_rot(img, BOND, 790, 820, 4, 1.4 * u2 + .01, u2)
        V.tag(img, 790, 1040, "A LOAN + INTEREST", alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)), anchor="mm", size=24, seed=7)
        if t > cue(i, 3):
            stamp(img, 790, 1150, "+ INTEREST", t, cue(i, 3) + .1, size=44, angle=-6)
    else:
        tt = t - tc
        img, P = M.render(V.cam_at([(0, (-32, 45, 128)), (DUR[i] - tc, (-30, 45, 120))], tt))
        V.place_label(img, P, -40, 37, "ATLANTIC  OCEAN", 26, italic=True)
        d = ImageDraw.Draw(img)
        nx, ny = P(*NYC)
        for k, (src, nm) in enumerate(((LON_, "BRITAIN"), (BER, "GERMANY"))):
            sx, sy = P(*src)
            dot(img, sx, sy)
            V.dashed_line(d, (sx, sy), (nx, ny), ease(seg(tt, 0.1 + k * .2, 0.8 + k * .2)), width=4)
            V.tag(img, sx - 30 if k else sx - 20, sy - 70 if k else sy + 50, nm, anchor="mm" if k else "rm", size=26, seed=8 + k,
                  alpha=ease(seg(tt, 0.1 + k * .2, .4 + k * .2)))
            for j in range(2):
                q = ((tt - 0.5) * 0.5 + j / 2 + k * .25) % 1
                if tt > 0.5:
                    V.paste_rot(img, (STOCK_S, BOND_S)[(j + k) % 2], lerp(sx, nx, q), lerp(sy, ny, q) - 50, 0, 1.0)
        dot(img, nx, ny)
        V.tag(img, nx + 10, ny + 50, "NEW YORK", anchor="lm", size=26, seed=10)
    V.fig_card(img, 3, "Selling slices", 0.1, t)
    return img

def s3(img_t, t):
    i = 3
    img, P = M.render(V.cam_at([(0, (-75.5, 36.5, 24)), (DUR[i], (-74.5, 36.6, 18))], t))
    V.place_label(img, P, -78.5, 42.6, "NEW  YORK", 28)
    nx, ny = P(*NYC)
    dot(img, nx, ny, 12)
    V.ink_circle(img, nx, ny, 120, 100, ease_out(seg(t, cue(i, 0), cue(i, 0) + .6)), seed=4)
    nr = 12 * ease(seg(t, cue(i, 1), cue(i, 3)))
    no = 5 * ease(seg(t, cue(i, 1), cue(i, 3)))
    pile(img, 330, 1230, nr, [STOCK_S, BOND_S], "RAILROADS" if nr > 1 else None)
    pile(img, 750, 1230, no, [STOCK_S], "OTHERS" if no > 1 else None)
    V.tag(img, 540, 1235, "PILES ILLUSTRATIVE", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=20, seed=11)
    note(img, W / 2, 890, "BIGGEST SHARE OF NYSE STOCKS & BONDS UNTIL WWI · HBS BAKER LIBRARY", size=19, alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)))
    V.fig_card(img, 4, "Wall Street", 0.1, t)
    V.ransom(img, "WALL STREET", W / 2, 780, t, cue(i, 0) + .2, size=100, seed=12)
    return img

OWN = [(-118, 36), (-104, 45), (-97, 32), (-88, 44), (-80, 34), (-71, 43), (-110, 41), (-93, 37), (-84, 30), (-76, 39),
       (-122, 46), (-99, 40), (-86, 38), (-73, 41.5)]
def s4(img_t, t):
    i = 4
    img, P = M.render(V.cam_at([(0, (-95, 39, 58)), (DUR[i], (-95, 39, 52))], t))
    V.place_label(img, P, -100, 48, "UNITED  STATES", 30)
    hist_lines(img, P, 1.0)
    for k, (lo, la) in enumerate(OWN):
        x, y = P(lo, la)
        person(img, x, y, 0.7, V.INK2, ease(seg(t, 0.05 + k * 0.04, 0.3 + k * 0.04)) * (1 - 0.5 * ease(seg(t, cue(i, 2), cue(i, 2) + .4))))
    V.tag(img, P(-118, 36)[0], P(-118, 36)[1] + 60, "OWNERS", alpha=ease(seg(t, 0.2, .5)), anchor="lm", size=24, seed=13)
    u = ease(seg(t, cue(i, 1), DUR[i]))
    pts = [P(*p) for p in L("CHI", "OMA", "CHY")]
    seglen = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    s_ = u * sum(seglen); x, y = pts[0]
    for (a, b), l in zip(zip(pts, pts[1:]), seglen):
        if s_ <= l:
            x, y = lerp(a[0], b[0], s_ / l), lerp(a[1], b[1], s_ / l); break
        s_ -= l; x, y = b
    V.paste_rot(img, LOCO, x, y - 60, 0, 0.8, ease(seg(t, cue(i, 1) - .3, cue(i, 1))))
    person(img, x + 30, y - 170, 0.9, V.INK, ease(seg(t, cue(i, 2), cue(i, 2) + .3)))
    V.tag(img, x + 70, y - 180, "MANAGER", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)), anchor="lm", size=24, seed=14)
    V.tag(img, W - 60, 1330, "ILLUSTRATIVE", anchor="rm", size=20, seed=15)
    V.fig_card(img, 5, "Who runs it?", 0.1, t)
    V.ransom(img, "HIRED MANAGERS", W / 2, 1200, t, cue(i, 2), size=92, seed=16)
    return img

def chart_bg(t, i, cam):
    img, P = M.render(cam)
    return veil(img, 0.82)

def s5(img_t, t):
    i = 5
    img = chart_bg(t, i, (-93, 39, 48))
    lay = tree_layer(seg(t, cue(i, 1), DUR[i] - .3))
    img.paste(lay, (0, 470), lay)
    V.ransom(img, "1855", 860, 400, t, cue(i, 0), size=110, seed=21)
    note(img, W / 2, 1150, "OUR SKETCH · ORIGINAL: LIBRARY OF CONGRESS (D. C. McCALLUM)", size=19, alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)))
    V.tag(img, W / 2, 1250, "ERIE RAILROAD", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=28, seed=22)
    V.fig_card(img, 6, "The first org chart", 0.1, t)
    return img

def s6(img_t, t):
    i = 6
    img = chart_bg(t, i, (-93, 39, 48))
    nw = 66 * ease(seg(t, cue(i, 1), cue(i, 2) + .4))
    lay = tree_layer(1.0, n_workers=nw, yel="mid" if t > cue(i, 3) else None)
    img.paste(lay, (0, 420), lay)
    V.ransom(img, "50,000+ WORKERS", W / 2, 1170, t, cue(i, 2), size=76, seed=23)
    V.ransom(img, "1,000+ MANAGERS", W / 2, 1290, t, cue(i, 3), size=76, seed=24)
    note(img, W - 50, 445, "PENNSYLVANIA RR · EARLY 1870s", anchor="rm", size=22, alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.fig_card(img, 7, "Layers", 0.1, t)
    return img

def s7(img_t, t):
    i = 7
    img = chart_bg(t, i, (-93, 39, 48))
    flip = t > cue(i, 1)
    lay = tree_layer(1.0, n_workers=66, labels0="SHAREHOLDERS" if flip else "GEN'L SUPT.",
                     labels1=("MANAGERS",) * 4 if t > cue(i, 2) else ("DIVISION",) * 4, you=ease(seg(t, cue(i, 3), cue(i, 3) + .5)))
    img.paste(lay, (0, 420), lay)
    if flip:
        V.paste_rot(img, STOCK_S, 820, 470, 8, 0.9, ease(seg(t, cue(i, 1), cue(i, 1) + .3)))
    V.ransom(img, "SOUND FAMILIAR?", W / 2, 1250, t, cue(i, 0), size=84, seed=25)
    V.fig_card(img, 8, "Your company", 0.1, t)
    return img

def s8(img_t, t):
    i = 8
    img, P = M.render(V.cam_at([(0, (-97, 38.5, 64)), (DUR[i], (-96, 38.5, 60))], t))
    uw = ease(seg(t, cue(i, 0), cue(i, 1) + .3)); ue = ease(seg(t, cue(i, 1), cue(i, 2) + .3))
    joined = ease(seg(t, cue(i, 2), cue(i, 2) + .5))
    for ln in UPN:
        rail(img, P, ln, uw, w=5, under=V.YEL2 if joined > .5 else None, ties=False)
    for ln in NSN:
        rail(img, P, ln, ue, w=5, under=V.YEL2 if joined > .5 else None, ties=False)
    x, y = P(-111, 47.5); V.tag(img, x, y, "UNION PACIFIC", alpha=uw, anchor="mm", size=26, seed=26)
    x, y = P(-80, 44.5); V.tag(img, x, y, "NORFOLK SOUTHERN", alpha=ue, anchor="mm", size=26, seed=27)
    for k in ("CHI", "STL", "NOL"):
        x, y = P(*C[k]); dot(img, x, y, 12 * joined + 1)
    stamp(img, W / 2, 1200, "UNDER REVIEW", t, cue(i, 3), size=60)
    note(img, W / 2, 1320, "AS OF DEC. 21, 2026 · SURFACE TRANSPORTATION BOARD", size=21, alpha=ease(seg(t, cue(i, 3), cue(i, 3) + .3)))
    note(img, W - 50, 445, "ROUTES SIMPLIFIED", size=20, anchor="rm", alpha=uw)
    V.fig_card(img, 9, "Still news", 0.1, t)
    return img

def s9(img_t, t):
    i = 9
    img, P = M.render(V.cam_at([(0, (-95, 37.5, 50)), (DUR[i], (-93, 37.5, 42))], t))
    hist_lines(img, P, 1.0, under=V.YEL2)
    V.paste_rot(img, CHART, 640, 620, 3, 1.15, ease_out(seg(t, cue(i, 1) - .2, cue(i, 1) + .3)))
    V.ink_circle(img, 640, 620, 260, 200, ease_out(seg(t, cue(i, 1), cue(i, 1) + .6)), seed=5)
    V.ransom(img, "TRACK + ORG CHART", W / 2, 1270, t, cue(i, 1), size=80, seed=30)
    V.fig_card(img, 10, "The takeaway", 0.1, t)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9]

# ---------- cover (= frame 0) ----------
def cover():
    img, P = M.render((-94, 37.0, 46))
    hist_lines(img, P, 1.0, under=V.YEL2)
    V.place_label(img, P, -106, 44.0, "UNITED  STATES", 28)
    V.paste_rot(img, CHART, 740, 700, 3, 1.15)
    V.paste_rot(img, STOCK, 250, 1190, -6, 0.85)
    V.fig_card(img, 1, "How did railroads build\nmodern business?", 0, 99, x=50, y=250, w=980, size=76)
    V.ransom(img, "YOUR BOSS'S BOSS", W / 2, 1450, 1, 0, size=96, seed=6, stagger=0)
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
    nw = max(2, min(6, (os.cpu_count() or 2) - 1))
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
    for i, k, snd in ((0, 0, "pop"), (0, 1, "pop"), (0, 2, "stamp"), (1, 0, "thump"), (1, 2, "stamp"), (2, 0, "paper"),
                      (2, 2, "paper"), (2, 3, "clink"), (2, 4, "whoosh"), (3, 0, "stamp"), (3, 1, "riser"), (4, 1, "thump"),
                      (4, 2, "stamp"), (5, 0, "stamp"), (5, 1, "paper"), (6, 2, "register"), (6, 3, "stamp"), (7, 0, "pop"),
                      (7, 3, "chime"), (8, 0, "swoosh_up"), (8, 2, "pop"), (8, 3, "stamp"), (9, 1, "stamp")):
        cues.append({"t": START[i] + cue(i, k), "sound": snd, "gain_db": -5})
    for k in range(8):
        cues.append({"t": START[6] + cue(6, 1) + 0.15 * k, "sound": "tick", "gain_db": -13})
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
