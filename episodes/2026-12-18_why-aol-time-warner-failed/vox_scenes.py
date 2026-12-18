#!/usr/bin/env python3
"""Vox kit v1 REFERENCE EPISODE (approved by Rob 2026-12-07). Copy this file per episode as vox_scenes.py.
BB-20261218-047 'Why was AOL-Time Warner such a disaster?' (Vox desk: paper trail, no map).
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
LEAD, TAIL = 0.12, 0.26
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

# ---------- desk (Vox desk: no map layer) ----------
from PIL import ImageFilter, ImageFont
RNG = np.random.default_rng(18)
GREY = (196, 192, 184)
GREY2 = (168, 164, 156)

def desk_base():
    img = Image.new("RGB", (W, H), V.PAPER)
    d = ImageDraw.Draw(img)
    # faint ledger rules + margin line: a desk blotter
    for y in range(120, H, 64):
        d.line([(0, y), (W, y)], fill=(222, 219, 210), width=2)
    d.line([(96, 0), (96, H)], fill=(214, 200, 170), width=3)
    return img
BASE = desk_base()

def camz(img, z=1.0, cx=W / 2, cy=H / 2):
    """Push-in camera on the desk layer (overlays are drawn after)."""
    if abs(z - 1.0) < 1e-3:
        return img
    w, h = W / z, H / z
    x0 = min(max(0, cx - w / 2), W - w); y0 = min(max(0, cy - h / 2), H - h)
    return img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

def text_c(d, xy, s, kind, size, fill=V.INK, anchor="mm"):
    d.text(xy, s, font=V.font(kind, size), fill=fill, anchor=anchor)

def name_card(name, sub, w=380, h=250, fill=(247, 245, 239), seed=0, size=96):
    spr, pad = V.paper_sprite(w, h, fill=fill, seed=200 + seed, jag=4)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad + 12, pad + 12, pad + w - 12, pad + h - 12], outline=V.INK, width=3)
    f = V.font("serif_b", size)
    while d.textlength(name, font=f) > w - 50:
        size -= 4; f = V.font("serif_b", size)
    text_c(d, (pad + w / 2, pad + h / 2 - 18), name, "serif_b", size)
    V.spaced(d, (pad + w / 2, pad + h - 46), sub, V.font("mono", 22), V.INK2, spacing=0.25)
    return spr

def certificate(seed=0, s=1.0, who="AOL"):
    w, h = int(300 * s), int(190 * s)
    spr, pad = V.paper_sprite(w, h, fill=(240, 236, 222), seed=300 + seed, jag=3)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad + 8 * s, pad + 8 * s, pad + w - 8 * s, pad + h - 8 * s], outline=V.INK2, width=max(2, int(3 * s)))
    d.rectangle([pad + 16 * s, pad + 16 * s, pad + w - 16 * s, pad + h - 16 * s], outline=V.INK2, width=1)
    for k in range(0, int(w - 40 * s), int(14 * s)):   # guilloche-ish border ticks
        x = pad + 20 * s + k
        d.arc([x, pad + 18 * s, x + 14 * s, pad + 30 * s], 0, 180, fill=GREY2, width=1)
        d.arc([x, pad + h - 30 * s, x + 14 * s, pad + h - 18 * s], 180, 360, fill=GREY2, width=1)
    V.spaced(d, (pad + w / 2, pad + 52 * s), "SHARE CERTIFICATE", V.font("serif_sb", int(20 * s)), V.INK, spacing=0.2)
    text_c(d, (pad + w / 2, pad + 100 * s), who, "serif_b", int(46 * s))
    d.ellipse([pad + w - 78 * s, pad + h - 78 * s, pad + w - 30 * s, pad + h - 30 * s], fill=V.YEL2, outline=V.INK, width=2)
    d.line([(pad + 30 * s, pad + h - 44 * s), (pad + 140 * s, pad + h - 44 * s)], fill=V.INK2, width=2)
    return spr
CERT = [certificate(k, 0.8) for k in range(6)]
CERT_BIG = certificate(9, 1.25)

def building(s=1.0, seed=0):
    """Generic office tower cutout (grayscale paper, white rim)."""
    w, h = int(230 * s), int(400 * s)
    o = 30
    lay = Image.new("RGBA", (w + 2 * o, h + 2 * o), (0, 0, 0, 0))
    shape = Image.new("L", lay.size, 0)
    sd = ImageDraw.Draw(shape)
    body = [o + 20 * s, o + 40 * s, o + w - 20 * s, o + h]
    top = [o + 70 * s, o, o + w - 70 * s, o + 44 * s]
    sd.rectangle(body, fill=255); sd.rectangle(top, fill=255)
    rim = shape.filter(ImageFilter.MaxFilter(9))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.paste((20, 18, 15, 110), (6, 9), rim.filter(ImageFilter.GaussianBlur(7)))
    out.paste((248, 246, 240, 255), (0, 0), rim)
    d = ImageDraw.Draw(out)
    d.rectangle(body, fill=(150, 146, 140), outline=V.INK, width=3)
    d.rectangle(top, fill=(120, 116, 110), outline=V.INK, width=3)
    for r in range(9):
        for c in range(4):
            x = o + 38 * s + c * 42 * s; y = o + 62 * s + r * 38 * s
            d.rectangle([x, y, x + 26 * s, y + 22 * s], fill=(222, 218, 210))
    return out
TOWER = building(1.0)

def bar(w, h, fill, seed=0, hatch=False):
    spr, pad = V.paper_sprite(int(w), max(4, int(h)), fill=fill, seed=400 + seed, jag=2.5)
    d = ImageDraw.Draw(spr)
    if hatch:
        for k in range(-int(h), int(w), 12):
            d.line([(pad + k, pad + h), (pad + k + h, pad)], fill=tuple(int(c * .8) for c in fill), width=2)
    d.rectangle([pad, pad, pad + w, pad + h], outline=V.INK, width=3)
    return spr, pad

def paste_bottom(img, spr, pad, cx, ybot, alpha=1.0):
    """Paste a sprite so its paper (not padding) bottom sits on ybot."""
    V.paste_rot(img, spr, cx, ybot - (spr.height - 2 * pad) / 2, 0, 1.0, alpha)

def note(img, x, y, s, size=22, alpha=1.0, anchor="mm", color=V.INK2):
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(img)
    col = tuple(int(V.PAPER[i] + (color[i] - V.PAPER[i]) * alpha) for i in range(3))
    d.text((x, y), s, font=V.font("mono", size), fill=col, anchor=anchor)

def illus(img, alpha=1.0, y=1385):
    note(img, 120, y, "ILLUSTRATIVE", 22, alpha, anchor="lm")

def stamp_sprite(text, size=64):
    f = V.font("anton", size)
    d0 = ImageDraw.Draw(Image.new("L", (10, 10)))
    tw = d0.textlength(text, font=f)
    w, h = int(tw + 70), int(size * 1.6)
    spr = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    col = (30, 30, 32, 235)
    d.rectangle([4, 4, w - 4, h - 4], outline=col, width=7)
    d.text((w / 2, h / 2 + 2), text, font=f, fill=col, anchor="mm")
    # worn ink: knock out speckles
    a = np.asarray(spr).copy()
    m = RNG.random(a.shape[:2]) < 0.16
    a[m, 3] = 0
    return Image.fromarray(a, "RGBA")
STAMP = stamp_sprite("WRITTEN DOWN", 70)

def page_10k():
    w, h = 800, 900
    spr, pad = V.paper_sprite(w, h, fill=(248, 247, 242), seed=500, jag=3)
    d = ImageDraw.Draw(spr)
    x0 = pad + 56
    text_c(d, (pad + w / 2, pad + 60), "UNITED STATES SECURITIES AND EXCHANGE COMMISSION", "serif_sb", 20, V.INK2)
    text_c(d, (pad + w / 2, pad + 125), "FORM 10-K", "serif_b", 64)
    text_c(d, (pad + w / 2, pad + 185), "AOL TIME WARNER INC.  ·  FISCAL YEAR 2002", "mono", 24, V.INK2)
    d.line([(x0, pad + 222), (pad + w - 56, pad + 222)], fill=V.INK, width=3)
    rng = np.random.default_rng(7)
    ys = list(range(int(pad + 262), int(pad + 470), 30)) + list(range(int(pad + 640), int(pad + h - 90), 30))
    for y in ys:   # filler lines (abstract body text)
        L = rng.uniform(0.55, 1.0) * (w - 112)
        d.line([(x0, y), (x0 + L, y)], fill=(200, 197, 190), width=10)
    return spr, pad
PAGE, PAGE_PAD = page_10k()
QUOTE1 = "AOL Time Warner had a net loss of"
QUOTE2 = "$98.696 billion in 2002"

def joined_halves():
    w, h = 860, 300
    spr, pad = V.paper_sprite(w, h, fill=(247, 245, 239), seed=600, jag=4)
    d = ImageDraw.Draw(spr)
    d.rectangle([pad + 12, pad + 12, pad + w - 12, pad + h - 12], outline=V.INK, width=3)
    split = pad + 300
    text_c(d, (pad + 160, pad + h / 2 - 10), "AOL", "serif_b", 104)
    text_c(d, (split + (w - 300) / 2, pad + h / 2 - 10), "TIME WARNER", "serif_b", 80)
    V.spaced(d, (pad + w / 2, pad + h - 44), "AOL TIME WARNER INC.", V.font("mono", 22), V.INK2, spacing=0.25)
    left = spr.crop((0, 0, split, spr.height)); right = spr.crop((split, 0, spr.width, spr.height))
    return spr, left, right, split
JOINED, LEFT, RIGHT, SPLITX = joined_halves()

def bill_card():
    w, h = 520, 330
    spr, pad = V.paper_sprite(w, h, fill=(247, 245, 239), seed=700, jag=4)
    d = ImageDraw.Draw(spr)
    text_c(d, (pad + w / 2, pad + 58), "INVOICE", "serif_b", 54)
    d.line([(pad + 40, pad + 98), (pad + w - 40, pad + 98)], fill=V.INK, width=3)
    d.text((pad + 44, pad + 140), "Deal paid in shares", font=V.font("type", 30), fill=V.INK, anchor="lm")
    d.text((pad + 44, pad + 190), "Due later:", font=V.font("type", 30), fill=V.INK, anchor="lm")
    d.rectangle([pad + 40, pad + 222, pad + w - 40, pad + 282], fill=V.YEL2)
    d.text((pad + w / 2, pad + 252), "WRITE-DOWNS", font=V.font("type", 36), fill=V.INK, anchor="mm")
    return spr
BILL = bill_card()

def pie(img, cx, cy, r, slice_deg, alpha=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([cx - r + 8, cy - r + 12, cx + r + 8, cy + r + 12], fill=(20, 18, 15, 70))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(205, 201, 193, 255), outline=V.INK + (255,), width=4)
    a0 = -90
    d.pieslice([cx - r, cy - r, cx + r, cy + r], a0, a0 + slice_deg, fill=V.YEL2 + (255,), outline=V.INK + (255,), width=4)
    for k in range(1, 7):   # other owners' slices (lines only)
        a = math.radians(a0 + slice_deg + (360 - slice_deg) * k / 7)
        d.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], fill=V.INK2 + (255,), width=2)
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(lay, (0, 0), lay)

def disclaimer(img, alpha=1.0):
    note(img, W / 2, 1362, "Educational only, not financial advice.", 24, alpha, color=V.INK)

# ---------- scenes ----------
AOL_C = name_card("AOL", "INTERNET", seed=1)
TW_C = name_card("TIME WARNER", "MEDIA", w=460, seed=2, size=70)

def handoff(img, t, t0, t1, n=6, p0=(300, 760), p1=(770, 1010)):
    for k in range(n):
        tk = lerp(t0, t1, k / max(1, n - 1))
        u = ease(seg(t, tk, tk + 0.7))
        x = lerp(p0[0] + 40, p1[0] - 30, u); y = lerp(p0[1] + 70, p1[1] - 150, u) - math.sin(u * math.pi) * 170
        V.paste_rot(img, CERT[k], x + k * 6, y - k * 8, lerp(-8, 6, u) + k * 2, 1.0, min(1, seg(t, tk - .2, tk) * 5 + 0.0))

def s0(_, t):
    i = 0
    img = BASE.copy()
    V.paste_rot(img, AOL_C, 300, 760, -4)
    V.paste_rot(img, TW_C, 760, 1030, 3)
    handoff(img, t, 0.05, cue(i, 1) + 0.3)
    V.tag(img, 540, 1225, "STOCK, NOT CASH", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=34, seed=3)
    img = camz(img, lerp(1.0, 1.06, ease(seg(t, 0, DUR[i]))), 540, 900)
    V.fig_card(img, 1, "Paid in stock", 0, t)
    if t > cue(i, 2) - .05:
        V.ransom(img, "BACKFIRED", W / 2, 1290, t, cue(i, 3) - 0.15, size=112, seed=4)
    return img

MEMO_LINES = [("DATE:", "JAN. 10, 2000", 0), ("BUYER:", "AOL", 1), ("TARGET:", "TIME WARNER", 2),
              ("PRICE:", "ABOUT $165 BILLION", 3), ("PAID IN:", "AOL SHARES", 4)]
MEMO, MEMO_PAD = V.paper_sprite(840, 470, fill=(247, 246, 240), seed=800, jag=4)
ImageDraw.Draw(MEMO).text((MEMO_PAD + 40, MEMO_PAD + 52), "DEAL TERMS", font=V.font("mono", 34), fill=V.INK, anchor="lm")
ImageDraw.Draw(MEMO).line([(MEMO_PAD + 40, MEMO_PAD + 86), (MEMO_PAD + 800, MEMO_PAD + 86)], fill=V.INK, width=3)

def s1(_, t):
    i = 1
    img = BASE.copy()
    m = MEMO.copy(); d = ImageDraw.Draw(m)
    for k, (lab, val, c) in enumerate(MEMO_LINES):
        tin = cue(i, c) - 0.05 if c else 0.1
        n = int(max(0, t - tin) * 30)
        if n <= 0:
            continue
        y = MEMO_PAD + 130 + k * 64
        d.text((MEMO_PAD + 40, y), lab, font=V.font("mono", 30), fill=V.INK2, anchor="lm")
        hl = val in ("ABOUT $165 BILLION", "AOL SHARES")
        txt = val[:n]
        if hl and n >= len(val):
            tw = d.textlength(val, font=V.font("type", 38))
            d.rectangle([MEMO_PAD + 250, y - 24, MEMO_PAD + 262 + tw, y + 24], fill=V.YEL2)
        d.text((MEMO_PAD + 256, y), txt, font=V.font("type", 38), fill=V.INK, anchor="lm")
    V.paste_rot(img, m, 540, 720, -1.5)
    note(img, 540, 985, "EQUITY VALUE $164.75B · CNN MONEY, JAN. 10, 2000", 20, ease(seg(t, cue(i, 3), cue(i, 3) + .4)))
    u = ease_out(seg(t, cue(i, 4), cue(i, 4) + .6))
    for k in range(5):
        V.paste_rot(img, CERT[k], 540 + (k - 2) * 120 * u, 1260 - abs(k - 2) * 20 * u, (k - 2) * 9 * u, 0.95, min(1, u * 3))
    img = camz(img, lerp(1.04, 1.0, ease(seg(t, 0, DUR[i]))), 540, 800)
    V.fig_card(img, 2, "The deal", 0, t)
    if t > cue(i, 3) - .05 and t < cue(i, 4) + 0.2:
        V.ransom(img, "$165 BILLION", W / 2, 1160, t, cue(i, 3), size=104, seed=5)
    return img

K_BAR = 3.4   # px per $1B, to scale
def s2(_, t):
    i = 2
    img = BASE.copy()
    ybase = 1210
    out = ease(seg(t, cue(i, 2) - .2, cue(i, 2) + .3))
    ga = ease_out(seg(t, 0.05, 0.9))
    for (x, val, name, fill, sd, lab) in ((330, 163, "AOL", V.YEL2, 1, "$163B"), (750, 83, "TIME WARNER", GREY, 2, "$83B")):
        if out >= 1:
            break
        hgt = val * K_BAR * ga
        spr, pad = bar(220, hgt, fill, seed=sd, hatch=fill == V.YEL2)
        paste_bottom(img, spr, pad, x, ybase + out * 700)
        d = ImageDraw.Draw(img)
        a = 1 - out
        V.spaced(d, (x, ybase + 40 + out * 700), name, V.font("serif_sb", 30), V.INK, spacing=0.2, alpha=a)
        if ga > 0.9:
            text_c(d, (x, ybase - hgt - 40 + out * 700), lab, "serif_b", 56)
    if out < 1:
        note(img, 540, ybase + 100 + out * 700, "STOCK MARKET VALUE BEFORE THE DEAL · CNN MONEY", 20, 1 - out)
        V.ink_circle(img, 330, ybase - 163 * K_BAR / 2, 170, 330, ease_out(seg(t, cue(i, 1), cue(i, 1) + .6)) * (1 - out), seed=6)
        V.tag(img, 545, 800, "ABOUT 2x", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)) * (1 - out), anchor="mm", size=34, seed=7)
    # ownership split bar
    v = ease(seg(t, cue(i, 2) + .1, cue(i, 3) + .2))
    if v > 0:
        x0, x1, y0, hh = 100, 980, 760, 170
        tot = x1 - x0
        a_w = tot * 0.55 * v
        spr, pad = bar(max(8, a_w), hh, V.YEL2, seed=3, hatch=True)
        V.paste_rot(img, spr, x0 + a_w / 2, y0 + hh / 2)
        if v > 0.98:
            spr2, pad2 = bar(tot * 0.45, hh, GREY, seed=4)
            V.paste_rot(img, spr2, x0 + tot * 0.55 + tot * 0.45 / 2, y0 + hh / 2)
            d = ImageDraw.Draw(img)
            text_c(d, (x0 + tot * 0.55 / 2, y0 + hh / 2), "55%", "serif_b", 84)
            text_c(d, (x0 + tot * 0.55 + tot * 0.45 / 2, y0 + hh / 2), "45%", "serif_b", 84)
            V.spaced(d, (x0 + tot * 0.55 / 2, y0 + hh + 46), "AOL OWNERS", V.font("serif_sb", 30), V.INK, spacing=0.2)
            V.spaced(d, (x0 + tot * 0.55 + tot * 0.45 / 2, y0 + hh + 46), "TIME WARNER OWNERS", V.font("serif_sb", 24), V.INK, spacing=0.15)
            note(img, 540, y0 + hh + 100, "OWNERSHIP OF THE NEW COMPANY · CNN MONEY", 20)
    V.fig_card(img, 3, "Worth on paper", 0, t)
    if t > cue(i, 3) - .05:
        V.ransom(img, "55%", W / 2, 1230, t, cue(i, 3), size=140, seed=8)
    return img

def s3(_, t):
    i = 3
    img = BASE.copy()
    infl = ease(seg(t, cue(i, 2), cue(i, 2) + .6))
    ap = ease_out(seg(t, 0.05, 0.5))
    # certificate as money, with a price tag that swells
    V.paste_rot(img, CERT_BIG, 330, 820, -4, 1.0, ap)
    d = ImageDraw.Draw(img)
    tag_w = lerp(120, 300, infl)
    d.line([(400, 760), (430, 980)], fill=V.INK, width=3)
    spr, pad = bar(tag_w, 80, V.YEL2, seed=9)
    V.paste_rot(img, spr, 430 + tag_w / 2 - 20, 1010, -6, 1.0, ap)
    text_c(ImageDraw.Draw(img), (430 + tag_w / 2 - 20, 1010), "PRICE" if infl < 0.5 else "HIGH PRICE", "type", 36)
    V.tag(img, 330, 600, "SHARES = MONEY", alpha=ease(seg(t, cue(i, 1), cue(i, 1) + .3)), anchor="mm", size=34, seed=10)
    # the thing being bought slides in and gets 'BOUGHT'
    bu = ease(seg(t, cue(i, 3) - .1, cue(i, 3) + .6))
    V.paste_rot(img, TOWER, lerp(1180, 800, ease_out(seg(t, 0.2, 1.0))), 900, 0, 1.0)
    if bu > 0:
        for k in range(3):
            V.paste_rot(img, CERT[k], lerp(330, 790, bu) + k * 14, lerp(820, 1140, bu) - k * 10, 4 + k * 3, 0.8, 1)
        V.tag(img, 800, 640, "BOUGHT", alpha=ease(seg(t, cue(i, 3) + .4, cue(i, 3) + .7)), anchor="mm", size=34, seed=11)
    illus(img)
    img = camz(img, lerp(1.0, 1.05, ease(seg(t, 0, DUR[i]))), 560, 900)
    V.fig_card(img, 4, "Shares as money", 0, t)
    return img

GW_X, GW_BASE, A_H, G_H = 600, 1250, 380, 300
def goodwill_stack(img, t, i, ga=1.0, gscale=1.0, crush=0.0):
    spr, pad = bar(300, A_H, GREY, seed=12)
    paste_bottom(img, spr, pad, GW_X, GW_BASE)
    d = ImageDraw.Draw(img)
    text_c(d, (GW_X, GW_BASE - A_H / 2 - 22), "ASSETS", "serif_b", 50)
    text_c(d, (GW_X, GW_BASE - A_H / 2 + 34), "what it bought", "italic", 34, V.INK2)
    if ga > 0:
        gh = G_H * gscale
        sprg, padg = bar(300, gh, V.YEL2, seed=13, hatch=True)
        yb = GW_BASE - A_H - 6 - (1 - ga) * 260
        paste_bottom(img, sprg, padg, GW_X + crush * 8, yb, alpha=min(1, ga * 2))
        V.tag(img, GW_X + 170, yb - max(gh, 120) / 2 - 40 * crush, "GOODWILL", alpha=ga, anchor="lm", size=34, seed=14)
    return d

def bracket(img, x, ytop, ybot, label, u, seed=0):
    if u <= 0:
        return
    d = ImageDraw.Draw(img)
    yb = lerp(ybot, ytop, u)
    d.line([(x, ybot), (x, yb)], fill=V.INK, width=4)
    d.line([(x, ybot), (x + 26, ybot)], fill=V.INK, width=4)
    if u > 0.98:
        d.line([(x, ytop), (x + 26, ytop)], fill=V.INK, width=4)
        lab = Image.new("RGBA", (420, 70), (0, 0, 0, 0))
        ImageDraw.Draw(lab).text((210, 35), label, font=V.font("serif_sb", 40), fill=V.INK, anchor="mm")
        lab = lab.rotate(90, expand=True)
        img.paste(lab, (int(x - 70), int((ytop + ybot) / 2 - 210)), lab)

def s4(_, t):
    i = 4
    img = BASE.copy()
    ga = ease_out(seg(t, cue(i, 2), cue(i, 2) + .7))
    goodwill_stack(img, t, i, ga)
    bracket(img, 360, GW_BASE - A_H - 6 - G_H, GW_BASE, "PRICE PAID", ease(seg(t, cue(i, 0), cue(i, 0) + .7)), seed=1)
    if t > cue(i, 4):
        V.ink_circle(img, GW_X, GW_BASE - A_H - G_H / 2, 230, 200, ease_out(seg(t, cue(i, 4), cue(i, 4) + .6)), seed=15)
    note(img, 540, 1330, "EXCESS OF PRICE OVER FAIR VALUE OF NET ASSETS = GOODWILL · 2002 10-K", 18)
    illus(img, y=1385)
    img = camz(img, lerp(1.0, 1.05, ease(seg(t, 0, DUR[i]))), 600, 900)
    V.fig_card(img, 5, "Goodwill", 0, t)
    return img

def s5(_, t):
    i = 5
    img = BASE.copy()
    # online ad sales card with a falling arrow
    ua = ease(seg(t, 0.1, cue(i, 1) + .5))
    card, cp = V.paper_sprite(330, 240, fill=(247, 246, 240), seed=900, jag=3)
    cd = ImageDraw.Draw(card)
    cd.text((cp + 165, cp + 36), "ONLINE AD MARKET", font=V.font("mono", 22), fill=V.INK, anchor="mm")
    pts = [(cp + 30, cp + 80), (cp + 110, cp + 100), (cp + 190, cp + 150), (cp + 290, cp + 205)]
    n = 1 + int(ua * 3)
    cd.line(pts[:n + 1] if n < 3 else pts, fill=V.INK, width=6)
    if ua > 0.95:
        cd.polygon([(cp + 300, cp + 212), (cp + 268, cp + 210), (cp + 292, cp + 186)], fill=V.INK)
    V.paste_rot(img, card, 230, 640, -3, 1.0, ease_out(seg(t, 0, .4)))
    note(img, 230, 800, "ILLUSTRATIVE TREND", 18)
    sh = ease(seg(t, cue(i, 3) + .25, cue(i, 3) + .7))
    goodwill_stack(img, t, i, 1.0, lerp(1.0, 0.25, sh), crush=sh)
    # rubber stamp drops on 'written down'
    st = seg(t, cue(i, 3) - .05, cue(i, 3) + .25)
    if st > 0:
        sc = lerp(1.6, 1.0, ease_out(st))
        V.paste_rot(img, STAMP, GW_X - 20, GW_BASE - A_H - G_H * lerp(1.0, 0.25, sh) / 2 - 10, -8, sc * 0.78, min(1, st * 3))
    note(img, 540, 1330, "2002 10-K: AOL BELOW EXPECTATIONS AS ONLINE AD MARKET DECLINED", 18)
    img = camz(img, 1.0 + 0.04 * ease(seg(t, cue(i, 3), cue(i, 3) + .3)) * (1 - ease(seg(t, cue(i, 3) + .3, cue(i, 3) + .8))), 600, 900)
    V.fig_card(img, 6, "Written down", 0, t)
    return img

def s6(_, t):
    i = 6
    img = BASE.copy()
    V.paste_rot(img, PAGE, 540, 900, -1.0)
    d = ImageDraw.Draw(img)
    px0 = 540 - (PAGE.width - 2 * PAGE_PAD) / 2 + 56
    yq = 900 - 450 + 545
    hu = ease(seg(t, cue(i, 1) - .1, cue(i, 1) + .5))
    fq = V.font("serif", 44); fq2 = V.font("serif_b", 52)
    w2 = d.textlength(QUOTE2, font=fq2)
    if hu > 0:
        d.rectangle([px0 - 8, yq + 36, px0 - 8 + (w2 + 16) * hu, yq + 104], fill=V.YEL2)
    d.text((px0, yq), QUOTE1, font=fq, fill=V.INK, anchor="lm")
    d.text((px0, yq + 70), QUOTE2, font=fq2, fill=V.INK, anchor="lm")
    note(img, 540, 1295, "SOURCE: AOL TIME WARNER FORM 10-K, FISCAL 2002 (SEC)", 19)
    z = lerp(1.0, 1.16, ease(seg(t, 0.2, cue(i, 1) + .4)))
    img = camz(img, z, 520, yq + 40)
    V.fig_card(img, 7, "The 2002 filing", 0, t)
    if t > cue(i, 1) - .05:
        V.ransom(img, "$98.7 BILLION", W / 2, 1240, t, cue(i, 1), size=104, seed=16)
    V.tag(img, W / 2, 1375, "U.S. RECORD AT THE TIME", alpha=ease(seg(t, cue(i, 2), cue(i, 2) + .3)), anchor="mm", size=32, seed=17)
    return img

def s7(_, t):
    i = 7
    img = BASE.copy()
    cy = 880
    sp = ease(seg(t, cue(i, 1), cue(i, 1) + .8))
    lx = 540 - JOINED.width / 2 + LEFT.width / 2
    rx = 540 + JOINED.width / 2 - RIGHT.width / 2
    V.paste_rot(img, LEFT, lx - 70 * sp, cy - 40 * sp, -5 * sp)
    V.paste_rot(img, RIGHT, rx + 60 * sp, cy + 120 * sp, 4 * sp)
    cut = ease(seg(t, 0.15, cue(i, 1)))
    xs = 540 - JOINED.width / 2 + SPLITX
    if sp < 0.05:
        d = ImageDraw.Draw(img)
        V.dashed_line(d, (xs, cy - 190), (xs, cy + 190), cut, dash=16, gap=10, fill=V.INK, width=5)
    V.tag(img, 540, 1160, "DEC. 9, 2009 · SPIN-OFF", alpha=ease(seg(t, cue(i, 1) + .3, cue(i, 1) + .6)), anchor="mm", size=32, seed=18)
    note(img, 540, 1225, "AOL SHARES DISTRIBUTED TO TIME WARNER STOCKHOLDERS · AT&T IR", 18,
         ease(seg(t, cue(i, 1) + .3, cue(i, 1) + .6)))
    img = camz(img, lerp(1.05, 1.0, ease(seg(t, 0, DUR[i]))), 540, 900)
    V.fig_card(img, 8, "Split", 0, t)
    if t > 0.05:
        V.ransom(img, "2009", 820, 560, t, cue(i, 0) + 0.1, size=110, seed=19)
    return img

def s8(_, t):
    i = 8
    img = BASE.copy()
    # pie: your slice shrinks to 55% of its size as new shares are printed (55/45 split)
    th = ease(seg(t, cue(i, 1) - .2, cue(i, 1) + .8))
    fade = ease(seg(t, cue(i, 3) - .3, cue(i, 3) + .3))
    if fade < 1:
        pie(img, 540, 830, 270, lerp(72, 72 * 0.55, th), 1 - fade)
        V.tag(img, 540 + 130, 520, "YOUR SLICE", alpha=ease(seg(t, cue(i, 0), cue(i, 0) + .3)) * (1 - fade), anchor="lm", size=32, seed=20)
        for k in range(4):
            u = ease_out(seg(t, cue(i, 1) + k * .15, cue(i, 1) + k * .15 + .4))
            V.paste_rot(img, CERT[k], 540 + math.cos(k * 1.7 + 1) * 390, 830 + math.sin(k * 1.7 + 1) * 330, (k - 2) * 7, 0.75 * u + .01, u * (1 - fade))
        note(img, 540, 1150, "NEW SHARES PRINTED FOR THE SELLER'S OWNERS · ILLUSTRATIVE", 18, ease(seg(t, cue(i, 1), cue(i, 1) + .3)) * (1 - fade))
    if fade > 0:
        for k in range(3):
            u = ease(seg(t, cue(i, 2) + k * .12, cue(i, 3)))
            V.paste_rot(img, CERT[k], lerp(250 + k * 60, 540, u), lerp(1050, 820, u), lerp(-10, 0, u), lerp(0.8, 0.4, u), 1 - u)
        V.paste_rot(img, BILL, 540, 820, -3, lerp(0.6, 1.0, ease_out(fade)), fade)
    disclaimer(img, ease(seg(t, 0.2, .6)))
    img = camz(img, lerp(1.0, 1.05, ease(seg(t, 0, DUR[i]))), 540, 850)
    V.fig_card(img, 9, "Who pays", 0, t)
    if t > cue(i, 3) - .05:
        V.ransom(img, "THE BILL", W / 2, 1215, t, cue(i, 3) + 0.1, size=112, seed=21)
    return img

SCENES = [s0, s1, s2, s3, s4, s5, s6, s7, s8]

# ---------- cover (= frame 0) ----------
def cover():
    img = BASE.copy()
    V.paste_rot(img, AOL_C, 280, 830, -5, 1.15)
    V.paste_rot(img, TW_C, 790, 1060, 3, 1.1)
    for k in range(4):
        V.paste_rot(img, CERT[k], 520 + k * 34, 900 - k * 48 + math.sin(k) * 10, -10 + k * 6, 1.05)
    V.fig_card(img, 1, "Why was AOL-Time Warner\nsuch a disaster?", 0, 99, x=50, y=250, w=980, size=78)
    V.ransom(img, "$98.7 BILLION", W / 2, 1330, 1, 0, size=118, seed=16, stagger=0)
    V.ransom(img, "LOSS", W / 2, 1480, 1, 0, size=104, seed=22, stagger=0)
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
    for i, k in ((0, 3), (1, 3), (2, 3), (6, 1), (8, 3)):          # ransom pops: BACKFIRED, $165B, 55%, $98.7B, THE BILL
        cues.append({"t": START[i] + cue(i, k), "sound": "stamp", "gain_db": -5})
    for k in range(6):                                                 # certificates hand over (hook)
        cues.append({"t": START[0] + 0.05 + (cue(0, 1) + 0.3 - 0.05) * k / 5 + 0.3, "sound": "paper", "gain_db": -10})
    cues.append({"t": START[1] + cue(1, 4), "sound": "paper", "gain_db": -8})           # certificates fan
    cues.append({"t": START[2] + 0.1, "sound": "riser", "gain_db": -12})                # bars grow
    cues.append({"t": START[3] + cue(3, 2), "sound": "riser", "gain_db": -12})          # price tag swells
    cues.append({"t": START[3] + cue(3, 3) + 0.5, "sound": "register", "gain_db": -9}) # BOUGHT
    cues.append({"t": START[4] + cue(4, 2) + 0.3, "sound": "thump", "gain_db": -7})     # goodwill block lands
    cues.append({"t": START[5] + cue(5, 3) + 0.2, "sound": "thump", "gain_db": -3})     # WRITTEN DOWN stamp
    cues.append({"t": START[5] + cue(5, 3) + 0.3, "sound": "crack", "gain_db": -9})
    cues.append({"t": START[7] + cue(7, 1), "sound": "paper", "gain_db": -4})           # card splits
    cues.append({"t": START[8] + cue(8, 1), "sound": "pop", "gain_db": -9})             # new shares
    cues.append({"t": START[8] + cue(8, 3), "sound": "register", "gain_db": -8})        # the bill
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
