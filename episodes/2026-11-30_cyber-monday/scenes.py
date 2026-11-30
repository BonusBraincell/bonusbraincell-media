"""Custom scenes · Why does Cyber Monday exist? (v4, COUNTDOWN/TIMELINE told as a DATA STORY + VISUAL CASE FILE)

A pale teal 2005 office (new environment: cubicle). A wall calendar for November 2005 opens the story with a
crown hovering over the Monday after Thanksgiving (Nov 28, 2005): "#1 online shopping day?". The crown falls off:
in 2005 it wasn't. Exhibit: the Shop.org (part of the NRF) press release of Nov. 21, 2005, whose real headline
says only "one of the biggest". The 2005 theory: back at the office, faster internet. The central sequence is
comScore's ranking of the day among holiday-season online spending days, 2005-2010 (8, 12, 9, 3, 2, 1: exact
data, rank axis), with the CYBER MON tile climbing to a crown in 2010. Then Adobe's $14.25 billion record for
Cyber Monday 2025, and the payoff timeline: the name (2005) came first, the crown (2010) later.
Everything is code-drawn and generic: no logos, real web pages, products or people. Yellow = the thing to track.
"""
import math
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (10, 30, 62); MUTED = (63, 88, 85); SOFT = (134, 163, 159)
WHITE = (255, 255, 255); PAPER = (250, 247, 238); PAPER_LINE = (205, 196, 176)
BLUE = (47, 111, 214); CARD = (196, 150, 106); CARD_D = (160, 116, 76); RED = (217, 72, 59)
BEIGE = (226, 219, 198); BEIGE_D = (184, 175, 150)

RANKS = [(2005, 8), (2006, 12), (2007, 9), (2008, 3), (2009, 2), (2010, 1)]   # comScore blog, Nov 22, 2011


def F(s, w="Bold"):
    return DZ.F(s, w)


# ---------------- pieces ----------------
def crown(d, cx, cy, s=1.0, col=Y, a=1.0, ang=0.0):
    """A simple five-point crown, optionally rotated (degrees)."""
    pts = [(-90, 50), (-90, -20), (-50, 10), (-0, -55), (50, 10), (90, -20), (90, 50)]
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    P = [(cx + s * (x * ca - y * sa), cy + s * (x * sa + y * ca)) for x, y in pts]
    c = WD.lerp((200, 214, 211), col, a)
    d.polygon(P, fill=c, outline=WD.lerp(c, INK, 0.55))
    for (x, y) in [(-90, -20), (0, -55), (90, -20)]:
        px, py = cx + s * (x * ca - y * sa), cy + s * (x * sa + y * ca)
        d.ellipse([px - 11 * s, py - 11 * s, px + 11 * s, py + 11 * s], fill=c, outline=WD.lerp(c, INK, 0.55))


def calendar(img, d, box, t, hi_a=0.0, sticker_a=0.0, e=None):
    """November 2005 wall calendar. Nov 1, 2005 = Tuesday; Thanksgiving = Thu Nov 24; Monday after = Nov 28."""
    x0, y0, x1, y1 = box
    WD.shadow(img, lambda m: m.rounded_rectangle(box, radius=26, fill=255), (0, 18), 22, 90)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=26, fill=WHITE, outline=SOFT, width=4)
    d.rounded_rectangle([x0, y0, x1, y0 + 110], radius=26, fill=RED)
    d.rectangle([x0, y0 + 80, x1, y0 + 110], fill=RED)
    WD.T(d, ((x0 + x1) / 2, y0 + 56), "NOVEMBER 2005", "kicker", WHITE, "mm", maxw=x1 - x0 - 40, max_lines=1)
    cw = (x1 - x0 - 40) / 7; top = y0 + 130
    for i, wd in enumerate("SMTWTFS"):
        d.text((x0 + 20 + cw * (i + 0.5), top + 22), wd, font=F(int(min(36, cw * 0.32)), "ExtraBold"), fill=MUTED, anchor="mm")
    rh = (y1 - top - 60) / 5
    cells = {}
    for day in range(1, 31):
        k = day + 1  # Tuesday offset
        r, c = divmod(k, 7)
        cx = x0 + 20 + cw * (c + 0.5); cy = top + 60 + rh * (r + 0.5)
        cells[day] = (cx, cy, cw, rh)
        if day == 28 and hi_a > 0:
            d.rounded_rectangle([cx - cw / 2 + 5, cy - rh / 2 + 5, cx + cw / 2 - 5, cy + rh / 2 - 5], radius=14,
                                fill=WHITE, outline=WD.lerp(WHITE, INK, hi_a), width=6)
        if day == 24:
            d.rounded_rectangle([cx - cw / 2 + 5, cy - rh / 2 + 5, cx + cw / 2 - 5, cy + rh / 2 - 5], radius=14,
                                fill=(238, 228, 214))
        d.text((cx, cy), str(day), font=F(int(min(50, cw * 0.42)), "ExtraBold"), fill=INK if day in (24, 28) else (70, 84, 104), anchor="mm")
    return cells


def sticker(img, d, cx, cy, s="CYBER MONDAY", a=1.0, ang=-6, size=46):
    """A yellow label stuck on with a slight tilt (rotated layer); the text is registered for layout QA."""
    if a <= 0.02:
        return
    f = F(size, "Black")
    tw = d.textlength(s, font=f)
    lay = Image.new("RGBA", (int(tw + 80), size + 60), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([4, 4, lay.width - 4, lay.height - 4], radius=14, fill=Y + (int(255 * a),), outline=INK + (int(255 * a),), width=5)
    ld.text((lay.width / 2, lay.height / 2), s, font=f, fill=INK + (int(255 * a),), anchor="mm")
    sc = 0.6 + 0.4 * WD.back(a)
    lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)
    DZ.REG["text"].append(dict(box=(cx - tw / 2, cy - size * 0.6, cx + tw / 2, cy + size * 0.6), role="label", size=size, text=s))


def stamp(img, cx, cy, s, a=1.0, col=RED, ang=8, size=50):
    if a <= 0.02:
        return
    f = F(size, "Black"); tmp = ImageDraw.Draw(img)
    tw = tmp.textlength(s, font=f)
    lay = Image.new("RGBA", (int(tw + 70), size + 50), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    al = int(235 * min(1, a))
    ld.rounded_rectangle([5, 5, lay.width - 5, lay.height - 5], radius=10, fill=(255, 255, 255, int(230 * min(1, a))), outline=col + (al,), width=7)
    ld.text((lay.width / 2, lay.height / 2), s, font=f, fill=col + (al,), anchor="mm")
    sc = 1.0 + 0.5 * (1 - WD.ease_out(a))
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.BICUBIC).rotate(ang, expand=True, resample=Image.BICUBIC)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)
    DZ.REG["text"].append(dict(box=(cx - tw / 2, cy - size * 0.6, cx + tw / 2, cy + size * 0.6), role="label", size=size, text=s))


def release(img, d, box, t, e, reveal=0.0, hi_name=0.0, hi_big=0.0, hi_date=0.0):
    """The press release sheet (generic layout; only the date line, sender and headline text are real)."""
    x0, y0, x1, y1 = box
    WD.shadow(img, lambda m: m.rectangle(box, fill=255), (10, 20), 20, 110)
    d = ImageDraw.Draw(img)
    d.rectangle(box, fill=PAPER, outline=PAPER_LINE, width=3)
    mx = x0 + 50
    WD.T(d, (mx, y0 + 60), "PRESS RELEASE", "kicker", INK, "lm", maxw=x1 - x0 - 100)
    WD.T(d, (mx, y0 + 122), "Shop.org · part of the National Retail Federation", "small", (91, 90, 85), "lm", maxw=x1 - x0 - 90, max_lines=1)
    # date line with highlighter
    ds = "Washington, DC · Nov. 21, 2005"
    f = F(34, "Bold")
    if hi_date > 0:
        x_ = mx + d.textlength("Washington, DC · ", font=f)
        tw = d.textlength("Nov. 21, 2005", font=f)
        d.rectangle([x_ - 6, y0 + 160, x_ + (tw + 12) * WD.ease_out(hi_date) - 6, y0 + 206], fill=Y)
    WD.T(d, (mx, y0 + 184), ds, "small", INK, "lm", maxw=x1 - x0 - 100)
    d.line([(mx, y0 + 230), (x1 - 50, y0 + 230)], fill=PAPER_LINE, width=3)
    # headline: grey bars until revealed
    lines = ["“Cyber Monday” Quickly Becoming", "One of the Biggest Online", "Shopping Days of the Year"]
    hy = y0 + 300
    hs = 60
    while hs > 36 and max(d.textlength(l, font=F(hs, "Black")) for l in lines) > (x1 - 50) - mx:
        hs -= 2
    fh = F(hs, "Black")
    for i, l in enumerate(lines):
        yy = hy + i * int(hs * 1.3)
        if reveal < 1:
            w_ = d.textlength(l, font=fh)
            d.rounded_rectangle([mx, yy - 20, mx + w_ * 0.98, yy + 20], radius=10, fill=WD.lerp((222, 214, 196), PAPER, reveal))
        if reveal > 0:
            if i == 0 and hi_name > 0:
                w_ = d.textlength("“Cyber Monday”", font=fh)
                d.rectangle([mx - 6, yy - hs * 0.62, mx + (w_ + 12) * WD.ease_out(hi_name) - 6, yy + hs * 0.62], fill=WD.lerp(PAPER, Y, min(1, hi_name)))
            if i == 1 and hi_big > 0:
                w_ = d.textlength("One of the Biggest", font=fh)
                d.rectangle([mx - 6, yy - hs * 0.62, mx + (w_ + 12) * WD.ease_out(hi_big) - 6, yy + hs * 0.62], fill=Y)
            WD.T(d, (mx, yy), l, "label", WD.lerp(PAPER, INK, reveal), "lm", maxw=x1 - x0 - 60, size=hs, max_lines=1)
    # body lines (illegible, generic)
    for i in range(7):
        yy = hy + int(hs * 4.2) + i * 40
        if yy > y1 - 40:
            break
        d.rounded_rectangle([mx, yy - 8, x1 - 50 - (i * 37 % 160), yy + 8], radius=8, fill=(228, 221, 204))


def monitor(img, d, cx, base, t, e, cart_n=0, glow_a=0.0, k=1.0):
    """Generic 2005 CRT monitor on a desk, a shopping cart on screen filling with items (k = scale)."""
    def B(x0, y0, x1, y1):
        return [cx + x0 * k, base + y0 * k, cx + x1 * k, base + y1 * k]
    WD.shadow(img, lambda m: m.rounded_rectangle(B(-210, -380, 210, -60), radius=int(30 * k), fill=255), (0, 14), 18, 90)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(B(-210, -380, 210, -60), radius=int(30 * k), fill=BEIGE, outline=BEIGE_D, width=5)
    d.rounded_rectangle(B(-170, -345, 170, -110), radius=int(18 * k), fill=(28, 52, 92))
    if glow_a > 0:
        WD.glow(img, cx, base - 228 * k, 200 * k, BLUE, int(60 * glow_a)); d = ImageDraw.Draw(img)
    sx, sy = cx - 70 * k, base - 220 * k
    P = lambda x, y: (sx + x * k, sy + y * k)
    d.line([P(-60, -50), P(-30, -50), P(0, 30), P(120, 30), P(140, -30), P(-10, -30)], fill=WHITE, width=int(7 * k), joint="curve")
    d.ellipse([*P(5, 42), *P(25, 62)], fill=WHITE); d.ellipse([*P(95, 42), *P(115, 62)], fill=WHITE)
    for q in range(min(cart_n, 3)):
        d.rectangle([*P(20 + q * 38, -22), *P(50 + q * 38, 22)], fill=[Y, (127, 224, 181), (255, 138, 92)][q])
    d.rectangle(B(-40, -60, 40, -30), fill=BEIGE_D)
    d.rounded_rectangle(B(-120, -32, 120, -8), radius=10, fill=BEIGE)
    return ImageDraw.Draw(img)


def desk(d, y, x0=90, x1=990):
    d.rectangle([x0, y, x1, y + 34], fill=(170, 135, 100))
    d.rectangle([x0, y + 34, x1, y + 52], fill=(140, 108, 78))


def box3d(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=CARD_D, width=4)
    d.rectangle([x + w / 2 - 12, y, x + w / 2 + 12, y + h], fill=(224, 200, 150))


# ---------------- scenes ----------------
def cm_hook(img, d, t, p, ctx):
    e = ctx["env"]
    crown_at, name_at, no_at = p.get("crown_at", 1.2), p.get("name_at", 3.2), p.get("no_at", 4.4)
    cells = calendar(img, d, (120, 610, 960, 1290), t, hi_a=WD.seg(t, 0.0, 0.5), sticker_a=0, e=e)
    d = ImageDraw.Draw(img)
    cx, cy, cw, rh = cells[28]
    # question chip
    qa = WD.ease_out(WD.seg(t, 0.0, 0.4))
    if qa > 0.02:
        WD.chip(d, (540, 535), "#1 online shopping day?", e, fill=INK, fg=WHITE, role="kicker", a=qa)
    # crown: floats down toward the Monday cell from frame 0, wobbles; falls off on "wasn't"
    fall = WD.ease_io(WD.seg(t, no_at, no_at + 0.9))
    bob = 8 * math.sin(t * 4.0)
    ky = WD.lerp(cy - 330, cy - 120, WD.ease_out(WD.seg(t, 0.0, crown_at + 0.4))) + bob * (1 - fall)
    kx = cx + 170 * fall
    ky = ky + 520 * fall ** 1.6
    crown(d, kx, ky, s=1.25, a=1.0, ang=70 * fall)
    # name sticker on the cell
    sa = WD.ease_out(WD.seg(t, name_at, name_at + 0.35))
    if sa > 0.02:
        sticker(img, d, cx + 270, cy + 4, "CYBER MONDAY", sa, ang=-5, size=52)
    stamp(img, 560, 930, "NOT #1 IN 2005", WD.seg(t, no_at + 0.25, no_at + 0.55), ang=-7, size=58)
    return img


def cm_release(img, d, t, p, ctx):
    e = ctx["env"]
    date_at = p.get("date_at", 1.5)
    u = WD.ease_out(WD.seg(t, 0.0, 0.7))
    dy = int(420 * (1 - u))
    release(img, d, (100, 590 + dy, 980, 1290 + dy), t, e, reveal=0.0, hi_date=WD.seg(t, date_at, date_at + 0.5))
    d = ImageDraw.Draw(img)
    WD.T(d, (540, 530), "EXHIBIT A", "kicker", (91, 90, 85), "mm")
    return img


def cm_theory(img, d, t, p, ctx):
    e = ctx["env"]
    up_at, th_at, work_at, net_at = p.get("up_at", 0.6), p.get("theory_at", 3.0), p.get("work_at", 3.8), p.get("net_at", 5.0)
    x0, x1, yb = 150, 930, 820
    WD.T(d, (540, 540), "Monday-after-Thanksgiving online sales", "label", INK, "mm", maxw=820)
    d.line([(x0, yb), (x1, yb)], fill=SOFT, width=5)
    u = WD.ease_io(WD.seg(t, up_at, up_at + 1.6))
    pts = []
    for q in range(41):
        f = q / 40
        if f > u:
            break
        pts.append((x0 + (x1 - x0) * f, yb - 30 - 170 * f ** 1.5 - 12 * math.sin(f * 17)))
    if len(pts) > 1:
        d.line(pts, fill=INK, width=11, joint="curve")
        d.ellipse([pts[-1][0] - 16, pts[-1][1] - 16, pts[-1][0] + 16, pts[-1][1] + 16], fill=Y, outline=INK, width=4)
    WD.T(d, (150, yb + 32), "ILLUSTRATION", "badge", MUTED, "lm")
    ta = WD.ease_out(WD.seg(t, th_at, th_at + 0.35))
    if ta > 0.02:
        WD.chip(d, (540, 878), "THE 2005 THEORY", e, fill=INK, fg=WHITE, role="label", a=ta)
    wa = WD.ease_out(WD.seg(t, work_at - 0.3, work_at + 0.3))
    if wa > 0.02:
        off = int(200 * (1 - wa))
        desk(d, 1250 + off, 60, 1020)
        d = monitor(img, d, 400, 1250 + off, t, e, cart_n=int(WD.seg(t, work_at, work_at + 2.0) * 3.99),
                    glow_a=WD.seg(t, net_at, net_at + 0.4), k=0.8)
        na = WD.ease_out(WD.seg(t, net_at, net_at + 0.4))
        if na > 0.02:
            for q in range(3):
                ph = (t * 1.6 + q / 3) % 1
                yy = 1080 + q * 30 + off
                xs = 840 - 200 * ph
                d.line([(xs, yy), (xs - 110, yy)], fill=WD.lerp(e["bottom"], Y, na), width=12)
            d.rounded_rectangle([850, 1050 + off, 900, 1170 + off], radius=10, fill=WHITE, outline=SOFT, width=4)
            WD.T(d, (900, 985 + off), "faster connection at work", "label", INK, "rm", maxw=380, a=na, max_lines=2)
    return img


def cm_name(img, d, t, p, ctx):
    e = ctx["env"]
    name_at, big_at = p.get("name_at", 0.8), p.get("big_at", 3.0)
    hn = WD.seg(t, name_at, name_at + 0.5) * (1 - 0.85 * WD.seg(t, big_at - 0.2, big_at + 0.2))
    release(img, d, (100, 540, 980, 1240), t, e, reveal=WD.ease_out(WD.seg(t, 0.1, 0.6)), hi_name=hn,
            hi_big=WD.seg(t, big_at, big_at + 0.5))
    d = ImageDraw.Draw(img)
    WD.T(d, (130, 1275), "Headline of the Shop.org release, Nov. 21, 2005", "source", (91, 90, 85), "lm", maxw=800)
    return img


def cm_climb(img, d, t, p, ctx):
    """CENTRAL: comScore rank among holiday-season online spending days, 2005-2010 (1 = heaviest)."""
    e = ctx["env"]
    a8, a3, a1 = p.get("e8_at", 1.4), p.get("e3_at", 2.6), p.get("e1_at", 4.6)
    X0, X1, Yt, Yb = 250, 870, 680, 1170
    def xy(i, r):
        return (X0 + (X1 - X0) * i / 5, Yt + (Yb - Yt) * (r - 1) / 11)
    WD.T(d, (540, 545), "Cyber Monday's rank among holiday online spending days", "label", INK, "mm", maxw=760, max_lines=2)
    for r in (1, 3, 6, 9, 12):
        _, yy = xy(0, r)
        d.line([(X0 - 20, yy), (X1 + 20, yy)], fill=WD.lerp(e["bottom"], WHITE, 0.55), width=3)
        WD.T(d, (X0 - 40, yy), f"#{r}", "small", MUTED, "rm")
    for i, (yr, _) in enumerate(RANKS):
        x, _ = xy(i, 12)
        WD.T(d, (x, Yb + 50), str(yr), "small", INK, "mm")
    keys = [(0.0, 0.0), (a8, 0.0), (a8 + 0.4, 1.0), (a3 - 0.5, 2.0), (a3, 3.0), (a1 - 0.8, 4.0), (a1, 5.0)]
    pos = 5.0
    for (ta, pa), (tb, pb) in zip(keys, keys[1:]):
        if t <= tb:
            pos = pa + (pb - pa) * WD.ease_io(WD.seg(t, ta, tb)); break
    appear = WD.ease_out(WD.seg(t, 0.1, 0.5))
    pts = [xy(i, r) for i, (_, r) in enumerate(RANKS)]
    seg_i = min(5, int(math.floor(pos))); fr = pos - seg_i
    trail = pts[:seg_i + 1]
    if seg_i < 5:
        trail = trail + [(pts[seg_i][0] + (pts[seg_i + 1][0] - pts[seg_i][0]) * fr, pts[seg_i][1] + (pts[seg_i + 1][1] - pts[seg_i][1]) * fr)]
    if len(trail) > 1:
        d.line(trail, fill=INK, width=10, joint="curve")
    for i, pt in enumerate(pts):
        if pos >= i - 0.01:
            d.ellipse([pt[0] - 13, pt[1] - 13, pt[0] + 13, pt[1] + 13], fill=INK)
    for (i, txt, at, dx, dy) in ((0, "8th", a8, 10, -70), (3, "3rd", a3, 70, 30), (5, "#1", a1, 0, 80)):
        la = WD.ease_out(WD.seg(t, at, at + 0.3))
        if la > 0.02:
            x, y = pts[i]
            WD.T(d, (x + dx, y + dy), txt, "kicker", INK, "mm", a=la)
    if appear > 0.02:
        tx, ty = trail[-1]
        d.rounded_rectangle([tx - 80, ty - 60, tx + 80, ty + 46], radius=14, fill=Y, outline=INK, width=5)
        d.rectangle([tx - 78, ty - 58, tx + 78, ty - 28], fill=RED)
        d.text((tx, ty + 10), "CYBER MON", font=F(28, "Black"), fill=INK, anchor="mm")
    ca = WD.seg(t, a1, a1 + 0.45)
    if ca > 0:
        cx_, cy_ = pts[5]
        crown(d, cx_, cy_ - 110 - 160 * (1 - WD.ease_out(ca)), s=0.62, a=1.0)
    WD.T(d, (540, 1268), "Source: comScore (2011)", "source", MUTED, "mm")
    return img


def cm_record(img, d, t, p, ctx):
    e = ctx["env"]
    rec_at = p.get("rec_at", 4.0)
    for q in range(6):
        u = WD.ease_out(WD.seg(t, 0.2 + q * 0.3, 0.5 + q * 0.3))
        if u <= 0:
            continue
        col, row = [(0, 0), (1, 0), (2, 0), (0.5, 1), (1.5, 1), (1, 2)][q]
        bx = 245 + col * 200; by = 1130 - row * 140 - 180 * (1 - u)
        box3d(d, bx, by, 190, 130)
    v = WD.counter(t, 0.3, 2.2, 0.0, 14.25)
    WD.T(d, (540, 600), WD.number(v, 2, "$", "") + " billion", "value", INK, "mm", maxw=900, size=130)
    WD.T(d, (540, 715), "U.S. online spending · Cyber Monday 2025", "label", MUTED, "mm", maxw=860)
    ra = WD.ease_out(WD.seg(t, rec_at, rec_at + 0.3))
    if ra > 0.02:
        WD.chip(d, (540, 805), "RECORD", e, fill=Y, fg=INK, role="kicker", a=ra)
    WD.T(d, (540, 1300), "Source: Adobe Analytics, Dec. 2, 2025", "source", MUTED, "mm")
    return img


def cm_payoff(img, d, t, p, ctx):
    e = ctx["env"]
    first_at, crown_at = p.get("first_at", 0.2), p.get("crown_at", 1.6)
    xa, xb, yy = 300, 790, 980
    d.line([(xa + 90, yy), (xb - 120, yy)], fill=INK, width=10)
    d.polygon([(xb - 120, yy - 28), (xb - 70, yy), (xb - 120, yy + 28)], fill=INK)
    fa = WD.seg(t, first_at - 0.2, first_at + 0.3); ca = WD.seg(t, crown_at, crown_at + 0.4)
    sticker(img, d, xa, yy - 170, "CYBER MONDAY", fa, ang=-6, size=48)
    d = ImageDraw.Draw(img)
    WD.T(d, (xa, yy + 90), "2005", "value", INK, "mm", size=110)
    WD.T(d, (xa, yy + 185), "the name", "label", MUTED, "mm")
    crown(d, xb, yy - 160, s=1.2, col=Y if ca > 0 else (200, 214, 211), a=max(0.25, ca))
    WD.T(d, (xb, yy + 90), "2010", "value", INK, "mm", size=110)
    WD.T(d, (xb, yy + 185), "#1 online day", "label", MUTED, "mm")
    WD.T(d, (540, 1275), "Shop.org release (2005) · comScore (2011)", "source", MUTED, "mm")
    return img


def cm_record(img, d, t, p, ctx):
    e = ctx["env"]
    rec_at = p.get("rec_at", 4.0)
    # boxes stacking (decoration)
    for k in range(6):
        u = WD.ease_out(WD.seg(t, 0.2 + k * 0.35, 0.55 + k * 0.35))
        if u <= 0:
            continue
        col, row = [(0, 0), (1, 0), (2, 0), (0.5, 1), (1.5, 1), (1, 2)][k]
        bx = 300 + col * 160; by = 1080 - row * 120 - 400 * (1 - u)
        box3d(d, bx, by, 150, 110)
    v = WD.counter(t, 0.3, 2.2, 0.0, 14.25)
    WD.T(d, (540, 640), WD.number(v, 2, "$", "") + " billion", "value", INK, "mm", maxw=820, size=118)
    WD.T(d, (540, 750), "U.S. online spending · Cyber Monday 2025", "small", MUTED, "mm", maxw=820)
    ra = WD.ease_out(WD.seg(t, rec_at, rec_at + 0.3))
    if ra > 0.02:
        WD.chip(d, (540, 850), "RECORD", e, fill=Y, fg=INK, role="label", a=ra)
    WD.T(d, (540, 1265), "Source: Adobe Analytics, Dec. 2, 2025", "source", MUTED, "mm")
    return img


def cm_payoff(img, d, t, p, ctx):
    e = ctx["env"]
    first_at, crown_at = p.get("first_at", 0.2), p.get("crown_at", 1.6)
    xa, xb, yy = 300, 780, 930
    d.line([(xa, yy), (xb - 60, yy)], fill=INK, width=8)
    d.polygon([(xb - 60, yy - 22), (xb - 20, yy), (xb - 60, yy + 22)], fill=INK)
    fa = WD.seg(t, first_at, first_at + 0.4); ca = WD.seg(t, crown_at, crown_at + 0.4)
    sticker(img, d, xa, yy - 110, "CYBER MONDAY", max(0.05, 1 - 0.0 * ca) if fa > 0 else 0.05, ang=-6, size=38)
    d = ImageDraw.Draw(img)
    WD.T(d, (xa, yy + 70), "2005", "value", INK, "mm", size=80)
    WD.T(d, (xa, yy + 140), "the name", "small", MUTED, "mm")
    crown(d, xb + 20, yy - 100, s=0.8, col=Y if ca > 0 else (200, 214, 211), a=max(0.2, ca))
    WD.T(d, (xb + 20, yy + 70), "2010", "value", INK, "mm", size=80)
    WD.T(d, (xb + 20, yy + 140), "#1 online day", "small", MUTED, "mm")
    WD.T(d, (540, 1265), "Shop.org release (2005) · comScore (2011)", "source", MUTED, "mm")
    return img


def cm_cover(img, d, t, p, ctx):
    """DOCUMENT STILL LIFE: the press release (date highlighted) under a November 2005 calendar corner whose
    Monday after Thanksgiving wears a CYBER MONDAY sticker."""
    e = ctx["env"]
    release(img, d, (60, 600, 940, 1300), 0, e, reveal=1.0, hi_name=0.0, hi_big=0.0, hi_date=1.0)
    d = ImageDraw.Draw(img)
    cells = calendar(img, d, (470, 1040, 1030, 1545), 0, hi_a=1.0, e=e)
    d = ImageDraw.Draw(img)
    cx, cy, cw, rh = cells[28]
    sticker(img, d, cx + 150, cy - 10, "CYBER MONDAY", 1.0, ang=-8, size=50)
    return img
