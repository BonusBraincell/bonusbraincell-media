"""Custom scenes · Why aren't credit card numbers random? (v4, CALCULATION_REVEAL / DATA_STORY)

A generic, unbranded card whose number looks random, then its anatomy (issuer digits, account digits, one
check digit), then the central sequence: the Luhn check worked live on a short MADE-UP number (5281373):
double every second digit from the right, add the digits of 14, total 30 ends in 0 -> passes; change one digit
(8 -> 9) and the total becomes 31 -> fails. Then the 1960 patent (paper world) and the checkout warning.
Yellow = the digit or value to track. Everything is code-drawn: no real card designs, logos or real numbers
(the card number on screen is either masked or random flicker; the worked example is 7 digits, not a card).
Environment: slate (new: chalkboard-dark green for worked arithmetic), case_file for the patent scene.
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (179, 204, 194); DIM = (92, 120, 110)
RED = (255, 107, 91); GREEN = (127, 224, 181)
CARD = (36, 74, 138); CARD_D = (24, 52, 102); CHIPC = (214, 178, 96)
TILE = (41, 72, 63); TILE_L = (78, 122, 108)

EX = [5, 2, 8, 1, 3, 7, 3]          # made-up example, passes Luhn (total 30)
DBL = {1, 3, 5}                      # indices doubled (2nd, 4th, 6th digit from the right)
TYPO_I, TYPO_V = 2, 9                # 8 -> 9 makes the total 31

def contrib(digits):
    out = []
    for i, v in enumerate(digits):
        if i in DBL:
            v2 = v * 2
            out.append(v2 - 9 if v2 > 9 else v2)
        else:
            out.append(v)
    return out

assert sum(contrib(EX)) == 30
_t = list(EX); _t[TYPO_I] = TYPO_V
assert sum(contrib(_t)) == 31

def badge(d, xy, s, e, a=1.0):
    if e["light"]:
        return WD.chip(d, xy, s, e, fill=(60, 48, 36), fg=(247, 241, 227), role="badge", a=a)
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (8, 18, 15), a), fg=MUTED, role="badge", a=a)

# ---------------- card ----------------
def card(img, cx, cy, w=760, h=480, ang=0.0):
    """Generic payment card (no brand): rounded body, gold chip, contactless arcs, a soft sheen."""
    lay = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([40, 40, 40 + w, 40 + h], radius=40, fill=CARD + (255,))
    ld.polygon([(40 + w * 0.55, 40), (40 + w, 40), (40 + w, 40 + h * 0.55)], fill=CARD_D + (255,))
    ld.rounded_rectangle([40, 40, 40 + w, 40 + h], radius=40, outline=(70, 110, 176, 255), width=4)
    ld.rounded_rectangle([40 + 70, 40 + 110, 40 + 190, 40 + 200], radius=16, fill=CHIPC + (255,))
    for k in range(3):
        ld.line([(40 + 125, 40 + 115 + k * 28), (40 + 135, 40 + 115 + k * 28)], fill=(170, 136, 64, 255), width=3)
    for k in range(3):
        r = 18 + k * 14
        ld.arc([40 + w - 120 - r, 40 + 150 - r, 40 + w - 120 + r, 40 + 150 + r], -50, 50, fill=(200, 215, 240, 255), width=5)
    mask = Image.new("L", lay.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([40, 40, 40 + w, 40 + h], radius=40, fill=255)
    lay.putalpha(Image.composite(lay.getchannel("A"), mask, mask))
    if abs(ang) > 0.01:
        lay = lay.rotate(ang, resample=Image.BICUBIC, expand=False)
    WD.shadow(img, lambda m: m.rounded_rectangle([cx - w / 2, cy - h / 2 + 8, cx + w / 2, cy + h / 2 + 8], radius=40, fill=255), (0, 22), 24, 140)
    img.paste(lay, (int(cx - w / 2 - 40), int(cy - h / 2 - 40)), lay)
    return ImageDraw.Draw(img)

def slots(cx, y, n=16, gw=30, gap=10, ggap=26):
    """x centers for a 4x4 grouped card number row."""
    xs = []; total = n * gw + (n - 1) * gap + 3 * (ggap - gap)
    x = cx - total / 2 + gw / 2
    for k in range(n):
        xs.append(x)
        x += gw + (ggap if k % 4 == 3 else gap)
    return xs

def field(d, box, txt, e, border, a=1.0, cursor=False):
    d.rounded_rectangle(box, radius=18, fill=(250, 251, 253), outline=border, width=6)
    WD.T(d, (box[0] + 28, box[1] - 30), "card number", "small", MUTED, "lm", maxw=400)
    if txt:
        WD.T(d, (box[0] + 30, (box[1] + box[3]) / 2), txt, "value", (20, 30, 50), "lm", maxw=box[2] - box[0] - 60, size=64)
    if cursor:
        x = box[0] + 34 + d.textlength(txt, font=DZ.fit(d, txt or "0", "value", 900, 1, 64)[0]) if txt else box[0] + 34
        d.line([(x, box[1] + 22), (x, box[3] - 22)], fill=(20, 30, 50), width=4)

# ---------------- scenes ----------------
def cn_hook(img, d, t, p, ctx):
    """Frame 0: a card slides in, its 16 digits flickering like random noise; 'It isn't' freezes them (masked).
    A checkout field below gets one wrong digit and turns red with 'check failed' before any bank is asked."""
    e = ctx["env"]
    still = p.get("still_at", 1.6); wrong = p.get("wrong_at", 2.6); flag = p.get("flag_at", 4.0)
    u = WD.ease_out(WD.seg(t, 0, 0.7)) if not ctx.get("cover") else 1.0
    cx = 540 + 40 * (1 - u); cy = 820
    d = card(img, cx, cy, 700, 440, ang=-4 * (1 - u))
    xs = slots(cx, cy + 110, gw=30, gap=10, ggap=26)
    rnd = random.Random(int(t * 12))
    for k, x in enumerate(xs):
        if t < still:
            WD.T(d, (x, cy + 110), str(rnd.randint(0, 9)), "label", INK, "mm", size=44)
        else:
            col = Y if k == 15 else INK
            d.ellipse([x - 7, cy + 103, x + 7, cy + 117], fill=col)
    if t >= still:
        a = WD.ease_out(WD.seg(t, still, still + 0.4))
        WD.chip(d, (cx, cy - 190), "not random", e, fill=Y, fg=NAVY, role="label", a=a)
    # checkout field
    fa = WD.ease_out(WD.seg(t, wrong - 0.4, wrong))
    if fa > 0.02:
        box = [170, 1090, 910, 1190]
        typed = "5291 373"[: max(0, min(8, int((t - wrong + 0.4) * 10)))]
        fl = WD.seg(t, flag, flag + 0.3)
        field(d, box, typed, e, WD.lerp((150, 170, 190), RED, fl), a=fa, cursor=fl < 1)
        if fl > 0:
            WD.chip(d, (540, 1240), "check failed: retype number", e, fill=RED, fg=(255, 255, 255), role="small", a=WD.ease_out(fl))
    badge(d, (540, 560), "CHECKOUT · ILLUSTRATION", e)
    return img

def cn_card(img, d, t, p, ctx):
    """Card anatomy on a 16-slot number row: issuer digits (first 6-8, yellow) with a 4 = Visa example,
    then the account digits, then the last digit circled with lines from every other digit into it."""
    e = ctx["env"]; ph = p.get("phase", 1)
    visa = p.get("visa_at", 1.8); acct = p.get("acct_at", 0.3); last = p.get("last_at", 1.2); chk = p.get("check_at", 2.4)
    cx, cy = 540, 800
    d = card(img, cx, cy, 760, 470)
    xs = slots(cx, cy + 120)
    yrow = cy + 120
    show4 = ph > 1 or t >= visa
    for k, x in enumerate(xs):
        if k == 0 and show4:
            WD.T(d, (x, yrow), "4", "value", Y, "mm", size=60)
        elif k == 15 and ph > 1 and t >= last:
            WD.T(d, (x, yrow), "?", "value", Y, "mm", size=58)
        else:
            col = Y if (ph == 1 and k < 8) else (INK if not (ph > 1 and t >= chk and k < 15) else Y)
            d.ellipse([x - 9, yrow - 9, x + 9, yrow + 9], fill=col)
    by = cy + 300
    def bracket(x0, x1, txt, col, a):
        if a <= 0.02:
            return
        c = WD.lerp(e["bottom"], col, a)
        d.line([(x0, by - 30), (x0, by), (x1, by), (x1, by - 30)], fill=c, width=5)
        WD.T(d, ((x0 + x1) / 2, by + 46), txt, "label", c, "mm", maxw=max(220, x1 - x0 + 40))
    # issuer bracket (first 6 to 8 digits)
    a1 = WD.ease_out(WD.seg(t, 0.2, 0.6)) if ph == 1 else 1.0
    bracket(xs[0] - 22, xs[7] + 22, "issuer · first 6-8", Y if ph == 1 else MUTED, a1)
    if show4 and ph == 1:
        a = WD.ease_out(WD.seg(t, visa, visa + 0.4))
        WD.label(d, "4 = Visa", (xs[0], yrow - 40), (xs[0] + 210, cy - 140), e, role="label", color=Y, a=a, maxw=300)
    if ph > 1:
        a2 = WD.ease_out(WD.seg(t, acct, acct + 0.4))
        bracket(xs[8] - 22, xs[14] + 22, "account", INK, a2)
        a3 = WD.ease_out(WD.seg(t, last, last + 0.4))
        if a3 > 0.02:
            x = xs[15]
            d.ellipse([x - 40, yrow - 44, x + 40, yrow + 44], outline=WD.lerp(CARD, Y, a3), width=7)
            WD.label(d, "check digit", (x, yrow + 48), (x - 40, by + 120), e, role="label", color=Y, a=a3, maxw=320)
        a4 = WD.ease_out(WD.seg(t, chk, chk + 0.6))
        if a4 > 0.02:
            for k in range(15):
                x = xs[k]; mx = (x + xs[15]) / 2; top = yrow - 60 - 0.25 * abs(xs[15] - x)
                n = 16
                pts = [((1 - s) ** 2 * x + 2 * (1 - s) * s * mx + s * s * xs[15],
                        (1 - s) ** 2 * (yrow - 14) + 2 * (1 - s) * s * top + s * s * (yrow - 44)) for s in [j / n * a4 for j in range(n + 1)]]
                d.line(pts, fill=WD.lerp(CARD, Y, 0.85), width=3)
    badge(d, (540, 520), "SAMPLE CARD · NOT A REAL NUMBER", e)
    if ph == 1:
        WD.T(d, (540, 1268), "Source: ANSI (IIN); Scientific American; Chase", "source", MUTED, "mm")
    return img

def tile(d, x, y, v, fill, fg, w=92, h=120, outline=None):
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=18, fill=fill, outline=outline, width=5 if outline else 0)
    WD.T(d, (x, y), str(v), "value", fg, "mm", size=72)

XS = [216 + 108 * k for k in range(7)]
Y1, Y2, YT = 700, 900, 1110

def cn_math(img, d, t, p, ctx):
    """The worked Luhn check on the made-up number 5281373.
    phase 1: double the 2nd, 4th, 6th digits from the right (x2 badges, results under them)
    phase 2: 7 x 2 = 14 is two digits, so 1 + 4 = 5
    phase 3: all contributions slide into a total that counts up to 30: ends in 0, passes
    phase 4: one digit changes 8 -> 9, the total ticks to 31: fails"""
    e = ctx["env"]; ph = p.get("phase", 1)
    dbl = p.get("double_at", 1.6); split = p.get("split_at", 1.2); add = p.get("add_at", 0.5)
    ok = p.get("pass_at", 2.6); chg = p.get("change_at", 0.4); fail = p.get("fail_at", 2.0)
    digits = list(EX)
    if ph == 4 and t >= chg:
        digits[TYPO_I] = TYPO_V
    # row 1: the number
    for i, x in enumerate(XS):
        a = WD.ease_out(WD.seg(t, 0.1 + i * 0.1, 0.4 + i * 0.1)) if ph == 1 else 1.0
        if a < 0.02:
            continue
        hot = (ph == 1 and i in DBL and t >= dbl + (5 - i) * 0.25)
        if ph == 4 and i == TYPO_I and t >= chg:
            tile(d, x, Y1, digits[i], RED, (255, 255, 255))
        else:
            tile(d, x, Y1 + 40 * (1 - a), digits[i], Y if hot else WD.lerp(e["bottom"], TILE, a), NAVY if hot else INK,
                 outline=(TILE_L if i == 6 else None))
    WD.T(d, (XS[6], Y1 - 92), "check", "small", MUTED, "mm", maxw=200)
    # x2 marks and row 2 contributions
    con = contrib(digits)
    for i, x in enumerate(XS):
        if i in DBL:
            ti = dbl + (5 - i) * 0.25
            a = 1.0 if ph > 1 else WD.ease_out(WD.seg(t, ti, ti + 0.3))
            if a > 0.02:
                WD.chip(d, (x, Y1 + 104), "×2", e, fill=Y if ph == 1 else TILE_L, fg=NAVY if ph == 1 else INK, role="small", a=a)
                raw = digits[i] * 2
                if i == 5 and ph == 2:
                    s = WD.ease_out(WD.seg(t, split, split + 0.5))
                    if s < 0.5:
                        tile(d, x, Y2, "14", Y, NAVY, w=104)
                    else:
                        tile(d, x, Y2, "5", Y, NAVY)
                        WD.T(d, (x, Y2 + 104), "1 + 4", "label", Y, "mm", maxw=200)
                elif i == 5 and ph == 1:
                    tile(d, x, Y2 + 30 * (1 - a), "14", WD.lerp(e["bottom"], TILE, a), INK, w=104)
                else:
                    tile(d, x, Y2 + 30 * (1 - a), con[i], WD.lerp(e["bottom"], TILE, a), INK)
        elif ph >= 2 or (ph == 1 and t >= dbl + 1.6):
            a = 1.0 if ph >= 2 else WD.ease_out(WD.seg(t, dbl + 1.6, dbl + 2.0))
            d.line([(x, Y1 + 66), (x, Y2 - 66)], fill=WD.lerp(e["bottom"], DIM, a), width=4)
            tile(d, x, Y2, con[i], WD.lerp(e["bottom"], TILE, a), WD.lerp(e["bottom"], INK, a))
    # total
    if ph >= 3:
        u = WD.ease_out(WD.seg(t, add, add + 1.2)) if ph == 3 else 1.0
        for i, x in enumerate(XS):
            if ph == 3 and 0.02 < u < 0.98:
                tx = WD.lerp((x, Y2), (540, YT), u)
                d.ellipse([tx[0] - 10, tx[1] - 10, tx[0] + 10, tx[1] + 10], fill=Y)
        tot = round(sum(contrib(EX)) * u) if ph == 3 else (30 if t < chg + 0.5 else 31)
        col = RED if (ph == 4 and tot == 31) else Y
        d.rounded_rectangle([330, YT - 80, 750, YT + 80], radius=26, fill=(8, 22, 18), outline=col, width=6)
        WD.T(d, (430, YT), "total", "label", MUTED, "mm", maxw=160)
        WD.T(d, (620, YT), str(tot), "value", col, "mm", size=110)
        if ph == 3:
            a = WD.ease_out(WD.seg(t, ok, ok + 0.4))
            if a > 0.02:
                WD.chip(d, (540, 1232), "ends in 0: passes", e, fill=GREEN, fg=NAVY, role="label", a=a)
        if ph == 4:
            a = WD.ease_out(WD.seg(t, fail, fail + 0.4))
            if a > 0.02:
                WD.chip(d, (540, 1232), "ends in 1: fails", e, fill=RED, fg=(255, 255, 255), role="label", a=a)
    badge(d, (540, 540), "MADE-UP EXAMPLE · LUHN CHECK", e)
    return img

def cn_patent(img, d, t, p, ctx):
    """Paper world: a 1960 patent sheet slides in; a simplified drawing of digit wheels; '1960' stamp lands."""
    e = ctx["env"]; stamp = p.get("stamp_at", 2.2)
    u = WD.ease_out(WD.seg(t, 0, 0.6))
    x0, y0 = 200, 640 + 80 * (1 - u)
    WD.shadow(img, lambda m: m.rectangle([x0, y0, x0 + 680, y0 + 560], fill=255), (10, 16), 18, 90)
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x0 + 680, y0 + 560], fill=(250, 246, 236), outline=(185, 168, 130), width=3)
    WD.T(d, (x0 + 340, y0 + 60), "PATENT", "label", (60, 48, 36), "mm", maxw=400)
    WD.T(d, (x0 + 340, y0 + 112), "H. P. Luhn · IBM", "small", (90, 80, 70), "mm", maxw=500)
    # simplified drawing: a row of digit wheels feeding a check wheel
    for k in range(5):
        cx = x0 + 110 + k * 100; cy = y0 + 300
        d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], outline=(60, 70, 90), width=4)
        for j in range(6):
            a = j * math.pi / 3 + t * 0.6
            d.line([(cx, cy), (cx + 30 * math.cos(a), cy + 30 * math.sin(a))], fill=(120, 128, 140), width=2)
        d.line([(cx, cy + 40), (x0 + 340, y0 + 440)], fill=(150, 150, 150), width=2)
    d.ellipse([x0 + 300, y0 + 410, x0 + 380, y0 + 490], outline=(47, 93, 138), width=6)
    WD.T(d, (x0 + 340, y0 + 450), "✓", "label", (47, 93, 138), "mm", maxw=80)
    for k in range(3):
        d.line([(x0 + 60, y0 + 500 + k * 18), (x0 + 620, y0 + 500 + k * 18)], fill=(205, 196, 176), width=3)
    s = WD.seg(t, stamp, stamp + 0.25)
    if s > 0:
        z = 1.4 - 0.4 * WD.ease_out(s)
        w = 300 * z; h = 140 * z; cx, cy = x0 + 530, y0 + 450
        d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=16, outline=(192, 57, 43), width=8)
        WD.T(d, (cx, cy), "1960", "value", (192, 57, 43), "mm", size=int(96 * z))
    badge(d, (540, 540), "1960 · SIMPLIFIED DRAWING", e)
    WD.T(d, (540, 1268), "Source: Scientific American; Wikipedia", "source", (91, 90, 85), "mm")
    return img

def cn_payoff(img, d, t, p, ctx):
    """Back at checkout: the red warning field; two chips: catches typos (yellow) vs stops thieves (dimmed, crossed);
    a label ties the red box to Luhn's math. Slow push-in."""
    e = ctx["env"]; thief = p.get("thief_at", 0.9); luhn = p.get("luhn_at", 3.0)
    d = card(img, 540, 760, 600, 380)
    xs = slots(540, 850, gw=26, gap=9, ggap=22)
    for k, x in enumerate(xs):
        d.ellipse([x - 7, 843, x + 7, 857], fill=Y if k == 15 else INK)
    a = WD.ease_out(WD.seg(t, 0.1, 0.5))
    WD.chip(d, (360, 1010), "typos: caught", e, fill=Y, fg=NAVY, role="label", a=a)
    b = WD.ease_out(WD.seg(t, thief, thief + 0.4))
    if b > 0.02:
        bx = WD.chip(d, (740, 1010), "thieves: no", e, fill=(60, 80, 74), fg=MUTED, role="label", a=b)
    box = [170, 1110, 910, 1200]
    c = WD.ease_out(WD.seg(t, luhn - 1.2, luhn - 0.8))
    if c > 0.02:
        d.rounded_rectangle(box, radius=18, fill=(250, 251, 253), outline=RED, width=6)
        WD.T(d, (200, 1155), "check failed", "label", RED, "lm", maxw=400)
        la = WD.ease_out(WD.seg(t, luhn, luhn + 0.4))
        if la > 0.02:
            WD.chip(d, (720, 1155), "Luhn's math", e, fill=Y, fg=NAVY, role="label", a=la)
    z = 1.0 + 0.04 * WD.ease_io(WD.seg(t, 0, p.get("_dur", 6)))
    return WD.zoom(img, z, 540, 960)

# ---------------- cover ----------------
def cn_cover(img, d, t, p, ctx):
    """Living cover (macro_closeup): the card large and tilted, digits masked, last one a yellow ? in a circle,
    arcs from the other digits into it."""
    e = ctx["env"]
    cx, cy = 540, 1080
    d = card(img, cx, cy, 840, 530, ang=-3)
    xs = slots(cx, cy + 140, gw=36, gap=11, ggap=28)
    yrow = cy + 140
    for k, x in enumerate(xs[:15]):
        d.ellipse([x - 10, yrow - 10, x + 10, yrow + 10], fill=INK)
        mx = (x + xs[15]) / 2; top = yrow - 70 - 0.25 * abs(xs[15] - x)
        pts = [((1 - s) ** 2 * x + 2 * (1 - s) * s * mx + s * s * xs[15],
                (1 - s) ** 2 * (yrow - 16) + 2 * (1 - s) * s * top + s * s * (yrow - 50)) for s in [j / 16 for j in range(17)]]
        d.line(pts, fill=WD.lerp(CARD, Y, 0.8), width=3)
    x = xs[15]
    d.ellipse([x - 48, yrow - 52, x + 48, yrow + 52], outline=Y, width=8)
    WD.T(d, (x, yrow), "?", "value", Y, "mm", size=70)
    return img
