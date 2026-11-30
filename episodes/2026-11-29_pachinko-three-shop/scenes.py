"""Custom scenes · Why is pachinko legal in Japan? (v4, MYTH THEN MECHANISM in TWO WORLDS + FOLLOW THE JOURNEY)

A night street (new environment: neon_street). A generic pachinko cabinet with balls falling through pins opens
the story; the law card (Penal Code art. 185 + the carved-out exceptions) shows pachinko is not on the list.
Inside the parlor the balls you win become a special-prize token (the parlor can't pay cash for balls).
The central sequence follows that one yellow token around three separate businesses on one street:
parlor -> nearby exchange shop (cash goes to the player) -> wholesaler -> back to the parlor. The loop is
stamped THREE-SHOP SYSTEM. The payoff splits the street in two worlds: inside (no cash prize) | outside (cash).
Everything is code-drawn and generic: no real parlor, brand, machine design, logo or person (flat figure).
Yellow = the thing to track (the question, then the token). Cash = green.
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (217, 184, 198); DIM = (120, 80, 98)
PINK = (255, 95, 162); CYAN = (94, 230, 224); GREEN = (127, 224, 181); RED = (255, 107, 91)
CAB = (58, 28, 46); CAB_L = (96, 52, 76); GLASS = (24, 12, 20); STEEL = (206, 212, 224)
WALL = (52, 24, 38); WALL2 = (44, 20, 33); WALL3 = (60, 30, 44)
PAPER_INK = (40, 34, 28); PAPER_MUTED = (110, 98, 84)

# ---------------- pieces ----------------
def badge(d, xy, s, e, a=1.0):
    if e["light"]:
        return WD.chip(d, xy, s, e, fill=(60, 48, 36), fg=(247, 241, 227), role="badge", a=a)
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (8, 4, 6), a), fg=MUTED, role="badge", a=a)

def neon(img, box, col, a=1.0, w=6):
    """A neon tube rectangle with glow."""
    if a <= 0.02:
        return
    cx = (box[0] + box[2]) / 2; cy = (box[1] + box[3]) / 2
    WD.glow(img, cx, cy, max(box[2] - box[0], box[3] - box[1]) * 0.45, col, int(40 * a))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, radius=14, outline=WD.lerp((20, 10, 15), col, a), width=w)

def balls_path(k, t, x0, x1, y0, y1, seed=0):
    """Deterministic falling ball with a zig-zag through pins."""
    rnd = random.Random(seed * 97 + k)
    period = rnd.uniform(1.6, 2.4); ph = rnd.uniform(0, period)
    u = ((t + ph) % period) / period
    y = y0 + (y1 - y0) * u
    x = (x0 + x1) / 2 + (x1 - x0) * 0.36 * math.sin(u * rnd.uniform(9, 15) + rnd.uniform(0, 6))
    return x, y

def cabinet(img, cx, top, w=420, h=640, t=0.0, nballs=9, yellow_ball=False):
    """Generic pachinko-style cabinet: tall body, glass playfield with a pin grid, falling steel balls, tray."""
    d = ImageDraw.Draw(img)
    WD.shadow(img, lambda m: m.rounded_rectangle([cx - w / 2, top, cx + w / 2, top + h], radius=36, fill=255), (0, 20), 22, 130)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - w / 2, top, cx + w / 2, top + h], radius=36, fill=CAB, outline=CAB_L, width=5)
    px0, py0, px1, py1 = cx - w / 2 + 34, top + 34, cx + w / 2 - 34, top + h * 0.72
    d.rounded_rectangle([px0, py0, px1, py1], radius=150, fill=GLASS, outline=(140, 90, 120), width=4)
    for r in range(9):
        yy = py0 + 60 + r * (py1 - py0 - 110) / 8
        off = 0 if r % 2 else 18
        for c in range(9):
            xx = px0 + 40 + off + c * (px1 - px0 - 80) / 8.6
            if px0 + 30 < xx < px1 - 30:
                d.ellipse([xx - 3, yy - 3, xx + 3, yy + 3], fill=(170, 150, 165))
    # centre feature + pocket
    mx, my = cx, (py0 + py1) / 2 + 10
    d.ellipse([mx - 58, my - 46, mx + 58, my + 46], outline=PINK, width=5)
    d.rounded_rectangle([mx - 20, py1 - 70, mx + 20, py1 - 48], radius=8, outline=CYAN, width=4)
    for k in range(nballs):
        bx, by = balls_path(k, t, px0 + 40, px1 - 40, py0 + 40, py1 - 30, seed=3)
        col = Y if (yellow_ball and k == 0) else STEEL
        d.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=col)
        d.ellipse([bx - 5, by - 7, bx, by - 2], fill=(255, 255, 255))
    # tray with balls
    ty = top + h * 0.80
    d.rounded_rectangle([cx - w / 2 + 40, ty, cx + w / 2 - 40, ty + 70], radius=30, fill=(34, 16, 26), outline=CAB_L, width=4)
    for k in range(11):
        bx = cx - w / 2 + 80 + k * (w - 160) / 10
        d.ellipse([bx - 12, ty + 22, bx + 12, ty + 46], fill=STEEL)
    # handle
    d.ellipse([cx + w / 2 - 92, top + h - 70, cx + w / 2 - 44, top + h - 22], fill=(140, 90, 120))
    return ImageDraw.Draw(img)

def token(d, cx, cy, s=1.0, a=1.0, label=True, e=None):
    """The special-prize token: a small yellow tile with a darker inset (generic, no real design)."""
    w, h = 96 * s, 64 * s
    col = WD.lerp((40, 20, 30), Y, a)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=int(14 * s), fill=col)
    d.rounded_rectangle([cx - w / 2 + 12 * s, cy - h / 2 + 12 * s, cx + w / 2 - 12 * s, cy + h / 2 - 12 * s],
                        radius=int(8 * s), outline=WD.lerp(col, (150, 110, 0), 0.8), width=max(2, int(4 * s)))

def note(d, cx, cy, s=1.0, col=GREEN, a=1.0):
    """Generic banknote (no real design): rectangle, oval, yen sign."""
    w, h = 150 * s, 80 * s
    c = WD.lerp((30, 15, 22), col, a)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=int(10 * s), fill=c)
    d.ellipse([cx - 28 * s, cy - 26 * s, cx + 28 * s, cy + 26 * s], outline=WD.lerp(c, (20, 60, 40), 0.7), width=max(2, int(4 * s)))
    f = DZ.F(int(40 * s), "Black")
    d.text((cx, cy), "¥", font=f, fill=WD.lerp(c, (20, 60, 40), 0.9), anchor="mm")

def person(d, cx, base, s=1.0, col=(232, 210, 222)):
    """Plain flat figure (generic, not a likeness)."""
    d.ellipse([cx - 20 * s, base - 184 * s, cx + 20 * s, base - 144 * s], fill=col)
    d.rounded_rectangle([cx - 28 * s, base - 138 * s, cx + 28 * s, base - 56 * s], radius=int(14 * s), fill=col)
    d.line([(cx - 12 * s, base - 58 * s), (cx - 16 * s, base)], fill=col, width=int(18 * s))
    d.line([(cx + 12 * s, base - 58 * s), (cx + 16 * s, base)], fill=col, width=int(18 * s))

def shop(img, d, cx, base, w, h, name, sign_col, lit=1.0, e=None, door=True, fill=WALL):
    """Generic storefront: body, neon sign band with the role name, door/window."""
    WD.shadow(img, lambda m: m.rectangle([cx - w / 2, base - h, cx + w / 2, base], fill=255), (6, 12), 12, 90)
    d = ImageDraw.Draw(img)
    d.rectangle([cx - w / 2, base - h, cx + w / 2, base], fill=fill, outline=WD.lerp(fill, (0, 0, 0), 0.4), width=3)
    sb = [cx - w / 2 + 16, base - h + 16, cx + w / 2 - 16, base - h + 82]
    neon(img, sb, sign_col, lit, w=5)
    d = ImageDraw.Draw(img)
    WD.T(d, ((sb[0] + sb[2]) / 2, (sb[1] + sb[3]) / 2), name, "small", WD.lerp(MUTED, INK, lit), "mm", maxw=w - 50)
    if door:
        dw = min(110, w * 0.34)
        d.rectangle([cx - dw / 2, base - 150, cx + dw / 2, base], fill=WD.lerp((30, 14, 22), sign_col, 0.18 * lit))
    return ImageDraw.Draw(img)

def street(img, d, e, y=1180):
    d.rectangle([0, y, 1080, y + 18], fill=WD.lerp(e["bottom"], (90, 60, 75), 0.6))
    for k in range(0, 1080, 90):
        d.line([(k + 20, y + 54), (k + 60, y + 54)], fill=WD.lerp(e["bottom"], (120, 90, 100), 0.5), width=5)

def stamp(img, cx, cy, text, col, t, at, rot=-8, size=90, w=None):
    """Rubber-stamp text that slams down at 'at' (scale 1.5 -> 1)."""
    u = WD.seg(t, at, at + 0.18)
    if u <= 0:
        return
    s = 1.5 - 0.5 * WD.ease_out(u)
    f = DZ.F(size, "Black")
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    tw = tmp.textlength(text, font=f)
    bw = int(w or tw + 80); bh = int(size * 1.5)
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.rounded_rectangle([6, 6, bw - 6, bh - 6], radius=18, outline=col + (240,), width=10)
    ld.text((bw / 2, bh / 2), text, font=f, fill=col + (240,), anchor="mm")
    lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * s), int(lay.height * s)), Image.BICUBIC)
    img.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)
    DZ.REG["text"].append(dict(box=[cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], role="label", size=size, text=text[:60]))

def arrow(d, p0, p1, col, u=1.0, w=8, head=26, bend=0.0):
    """Curved arrow from p0 to p1, drawn up to fraction u."""
    if u <= 0.01:
        return
    mx = (p0[0] + p1[0]) / 2 - (p1[1] - p0[1]) * bend
    my = (p0[1] + p1[1]) / 2 + (p1[0] - p0[0]) * bend
    pts = [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * mx + s * s * p1[0],
            (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * my + s * s * p1[1]) for s in [j / 30 * u for j in range(31)]]
    d.line(pts, fill=col, width=w, joint="curve")
    if u > 0.95:
        (ax, ay), (bx, by) = pts[-3], pts[-1]
        ang = math.atan2(by - ay, bx - ax)
        d.polygon([(bx, by), (bx - head * math.cos(ang - 0.45), by - head * math.sin(ang - 0.45)),
                   (bx - head * math.cos(ang + 0.45), by - head * math.sin(ang + 0.45))], fill=col)

def bez(p0, p1, bend, s):
    mx = (p0[0] + p1[0]) / 2 - (p1[1] - p0[1]) * bend
    my = (p0[1] + p1[1]) / 2 + (p1[0] - p0[0]) * bend
    return ((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * mx + s * s * p1[0],
            (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * my + s * s * p1[1])

# ---------------- scenes ----------------
def pk_hook(img, d, t, p, ctx):
    """Frame 0: neon night, a generic pachinko cabinet with balls falling through pins (yellow ball to track).
    'crime' -> chip 'gambling: a crime'. 'cash' -> a banknote slides out with a big yellow '?'."""
    e = ctx["env"]
    crime = p.get("crime_at", 1.2); cash = p.get("cash_at", 3.0)
    cov = ctx.get("cover")
    u = 1.0 if cov else WD.ease_out(WD.seg(t, 0, 0.7))
    d = cabinet(img, 380 + 30 * (1 - u), 610, 500, 650, t + 1.0, nballs=11, yellow_ball=True)
    street(img, d, e, 1268)
    if t >= crime:
        a = WD.ease_out(WD.seg(t, crime, crime + 0.35))
        WD.chip(d, (540, 590), "Penal Code: gambling = crime", e, fill=RED, fg=(255, 255, 255), role="label", a=a)
    if t >= cash:
        a = WD.ease_out(WD.seg(t, cash, cash + 0.5))
        x = 740 + 70 * a
        note(d, x, 1010, 1.3, GREEN, a)
        WD.T(d, (x, 850), "?", "value", Y, "mm", size=int(160 * a + 1))
    badge(d, (810, 1180), "ILLUSTRATION", e)
    return img

def pk_law(img, d, t, p, ctx):
    """Paper world: Penal Code art. 185 sheet, then the carved-out exceptions appear as tabs; a 'pachinko' tab
    slides in greyed and is stamped NOT ON THE LIST."""
    e = ctx["env"]
    exc = p.get("exc_at", 0.8); pach = p.get("pach_at", 3.5)
    d.rounded_rectangle([140, 600, 940, 860], radius=12, fill=(252, 249, 240), outline=(200, 190, 170), width=3)
    WD.T(d, (190, 650), "PENAL CODE · ART. 185", "small", PAPER_MUTED, "lm", maxw=700)
    WD.T(d, (190, 730), "“A person who gambles shall", "label", PAPER_INK, "lm", maxw=720)
    WD.T(d, (190, 790), "be punished by a fine…”", "label", PAPER_INK, "lm", maxw=720)
    items = ["horse races", "bicycle races", "boat races", "motorcycle races", "lotteries"]
    WD.T(d, (540, 905), "legal by special law:", "small", PAPER_MUTED, "mm", maxw=760, a=WD.seg(t, exc - 0.2, exc + 0.2))
    for k, s in enumerate(items):
        a = WD.ease_out(WD.seg(t, exc + k * 0.25, exc + k * 0.25 + 0.3))
        if a <= 0.02:
            continue
        col, row = k % 2, k // 2
        x = 335 + col * 410 if k < 4 else 540
        y = 960 + row * 76
        WD.chip(d, (x, y), "✓ " + s, e, fill=(39, 120, 90), fg=(255, 255, 255), role="small", a=a)
    if t >= pach:
        a = WD.ease_out(WD.seg(t, pach, pach + 0.35))
        WD.chip(d, (400, 1195), "pachinko?", e, fill=(150, 140, 128), fg=(255, 255, 255), role="label", a=a)
        stamp(img, 680, 1195, "NOT LISTED", (196, 52, 48), t, pach + 0.5, rot=-6, size=46)
    d = ImageDraw.Draw(img)
    WD.T(d, (540, 1268), "Source: Penal Code (Japanese Law Translation); Chambers Gaming Law 2025", "source", PAPER_MUTED, "mm", maxw=860)
    return img

def pk_game(img, d, t, p, ctx):
    """Inside the parlor: the cabinet; chip OFFICIALLY: A GAME; balls fill the tray; a cash note heading to the
    player is crossed out (no cash for balls); then the balls become a yellow special-prize token at the counter."""
    e = ctx["env"]
    game = p.get("game_at", 0.3); balls = p.get("balls_at", 1.4); nocash = p.get("nocash_at", 2.6)
    tok = p.get("token_at", 99.0)
    d = cabinet(img, 320, 640, 430, 610, t, nballs=9)
    WD.chip(d, (320, 585), "officially: a game", e, fill=WD.lerp(e["bottom"], CYAN, 0.9), fg=NAVY, role="small",
            a=WD.ease_out(WD.seg(t, game, game + 0.35)))
    # counter on the right
    d.rounded_rectangle([600, 980, 960, 1200], radius=18, fill=WALL3, outline=CAB_L, width=4)
    WD.T(d, (780, 1015), "prize counter", "small", MUTED, "mm", maxw=320)
    if t >= balls:
        a = WD.ease_out(WD.seg(t, balls, balls + 0.4))
        k = int(10 * a)
        for i in range(k):
            bx = 650 + (i % 5) * 26; by = 1080 - (i // 5) * 24
            d.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=STEEL)
        WD.T(d, (705, 1140), "balls won", "small", INK, "mm", maxw=200, a=a)
    if t >= nocash and t < tok:
        a = WD.ease_out(WD.seg(t, nocash, nocash + 0.4))
        note(d, 780, 860, 1.1, GREEN, a)
        if a > 0.6:
            d.line([(700, 810), (860, 910)], fill=RED, width=12); d.line([(860, 810), (700, 910)], fill=RED, width=12)
            WD.T(d, (780, 760), "no cash for balls", "small", RED, "mm", maxw=300)
    if t >= tok:
        a = WD.ease_out(WD.seg(t, tok, tok + 0.4))
        WD.glow(img, 860, 1090, 90, Y, int(70 * a))
        d = ImageDraw.Draw(img)
        token(d, 860, 1090, 1.2 * (0.6 + 0.4 * WD.back(WD.seg(t, tok, tok + 0.4))), a)
        WD.T(d, (780, 900), "special prize", "label", Y, "mm", maxw=320, a=a)
    street(img, d, e, 1268)
    return img

# three shops on one street (central sequence)
A_PE = ((530, 720), (690, 720), -0.28)     # parlor -> exchange
A_EW = ((812, 1030), (765, 1135), -0.25)   # exchange -> wholesaler
A_WP = ((355, 1135), (300, 1030), -0.25)   # wholesaler -> parlor
def three(img, d, e, lit=(1, 1, 1)):
    d = shop(img, d, 300, 1010, 430, 420, "PARLOR", PINK, lit[0], e)
    d = shop(img, d, 812, 1010, 250, 320, "EXCHANGE", CYAN, lit[1], e, fill=WALL2)
    street(img, d, e, 1012)
    d.rounded_rectangle([360, 1060, 760, 1225], radius=14, fill=WALL3, outline=WD.lerp(WALL3, (0, 0, 0), 0.4), width=3)
    neon(img, [380, 1074, 740, 1134], (255, 170, 90), lit[2], w=5)
    d = ImageDraw.Draw(img)
    WD.T(d, (560, 1104), "WHOLESALER", "small", WD.lerp(MUTED, INK, lit[2]), "mm", maxw=320)
    WD.T(d, (560, 1180), "separate business", "small", WD.lerp(DIM, MUTED, lit[2]), "mm", maxw=340)
    return ImageDraw.Draw(img)

def pk_loop(img, d, t, p, ctx):
    """Follow the token: phase 1 parlor -> exchange (a flat figure walks it over, cash note to the player);
    phase 2 exchange -> wholesaler -> parlor (loop arrows)."""
    e = ctx["env"]
    ph = p.get("phase", 1)
    col = WD.lerp(e["bottom"], Y, 0.9)
    if ph == 1:
        walk = p.get("walk_at", 0.3); buy = p.get("buy_at", 2.0)
        d = three(img, d, e, lit=(1, WD.seg(t, walk, walk + 0.8), 0.2))
        uw = WD.ease_io(WD.seg(t, walk, buy - 0.1))
        px = 330 + (690 - 330) * uw
        person(d, px, 1010, 1.05)
        if t < buy + 0.25:
            token(d, px + 50, 900 - 8 * abs(math.sin(uw * 10)), 0.85)
        arrow(d, *A_PE[:2], col, WD.ease_out(WD.seg(t, walk, walk + 0.8)), bend=A_PE[2])
        if t >= buy:
            a = WD.ease_out(WD.seg(t, buy, buy + 0.4))
            note(d, px - 85, 905, 0.9, GREEN, a)
            WD.T(d, (812, 640), "cash paid here", "label", GREEN, "mm", maxw=300, a=a)
            WD.glow(img, 812, 960, 50, Y, int(50 * a)); d = ImageDraw.Draw(img)
            token(d, 812, 960, 0.75, a)
        badge(d, (540, 1268), "ONE STREET · ILLUSTRATION", e)
    else:
        sell = p.get("sell_at", 0.3); back = p.get("back_at", 2.0)
        d = three(img, d, e, lit=(1, 1, 0.2 + 0.8 * WD.seg(t, sell, sell + 0.6)))
        arrow(d, *A_PE[:2], WD.lerp(e["bottom"], Y, 0.45), 1.0, bend=A_PE[2])
        u1 = WD.ease_io(WD.seg(t, sell, sell + 1.1)); u2 = WD.ease_io(WD.seg(t, back, back + 1.3))
        arrow(d, *A_EW[:2], col, u1, bend=A_EW[2])
        arrow(d, *A_WP[:2], col, u2, bend=A_WP[2])
        if t < back:
            x, y = bez(A_EW[0], A_EW[1], A_EW[2], u1)
        else:
            x, y = bez(A_WP[0], A_WP[1], A_WP[2], u2)
        WD.glow(img, x, y, 60, Y, 70); d = ImageDraw.Draw(img)
        token(d, x, y, 0.85)
        if t >= back + 1.3:
            WD.chip(d, (300, 790), "back to the parlor", e, fill=Y, fg=NAVY, role="small", a=WD.ease_out(WD.seg(t, back + 1.3, back + 1.7)))
        badge(d, (540, 1268), "ONE STREET · ILLUSTRATION", e)
    return img

def pk_system(img, d, t, p, ctx):
    """The whole loop: three yellow arrows, the token circling, stamp THREE-SHOP SYSTEM, chip 'tacitly accepted'."""
    e = ctx["env"]
    stamp_at = p.get("stamp_at", 1.6); tac = p.get("tacit_at", 3.0)
    d = three(img, d, e)
    col = WD.lerp(e["bottom"], Y, 0.9)
    legs = [A_PE, A_EW, A_WP]
    for L in legs:
        arrow(d, L[0], L[1], col, 1.0, bend=L[2])
    u = (t * 0.42) % 1.0
    k = int(u * 3); s_ = u * 3 - k
    x, y = bez(legs[k][0], legs[k][1], legs[k][2], s_)
    WD.glow(img, x, y, 60, Y, 70); d = ImageDraw.Draw(img)
    token(d, x, y, 0.85)
    WD.T(d, (540, 545), "3 businesses · 1 loop", "label", INK, "mm", maxw=700, a=WD.ease_out(WD.seg(t, 0.1, 0.5)))
    stamp(img, 540, 880, "THREE-SHOP SYSTEM", Y, t, stamp_at, rot=-4, size=58)
    d = ImageDraw.Draw(img)
    if t >= tac:
        WD.chip(d, (540, 1268), "tacitly accepted by authorities", e, fill=WD.lerp(e["bottom"], CYAN, 0.9), fg=NAVY,
                role="small", a=WD.ease_out(WD.seg(t, tac, tac + 0.35)))
    return WD.zoom(img, 1.0 + 0.035 * WD.seg(t, 0, ctx["dur"]), 540, 980)

def pk_payoff(img, d, t, p, ctx):
    """Two worlds split by a wall: INSIDE (cabinet, 'no cash prize') | OUTSIDE (exchange window, cash)."""
    e = ctx["env"]
    nd = p.get("next_at", 1.2)
    d.rectangle([536, 620, 544, 1250], fill=WD.lerp(e["bottom"], MUTED, 0.5))
    WD.T(d, (300, 620), "INSIDE", "small", MUTED, "mm", maxw=380)
    WD.T(d, (790, 620), "OUTSIDE", "small", MUTED, "mm", maxw=380)
    d = cabinet(img, 290, 670, 380, 520, t, nballs=8)
    WD.T(d, (290, 1225), "no cash prize", "label", INK, "mm", maxw=360)
    a = WD.ease_out(WD.seg(t, nd, nd + 0.5))
    d.rounded_rectangle([630, 690, 950, 1040], radius=16, fill=WALL2, outline=WD.lerp(WALL2, CYAN, a), width=5)
    d.rounded_rectangle([690, 790, 890, 930], radius=10, fill=WD.lerp((20, 10, 16), CYAN, 0.15 + 0.2 * a))
    if a > 0.02:
        WD.glow(img, 790, 1150, 80, GREEN, int(60 * a)); d = ImageDraw.Draw(img)
        note(d, 790, 1130 - 20 * a, 1.4, GREEN, a)
        WD.T(d, (790, 1225), "cash", "label", GREEN, "mm", maxw=300, a=a)
    return img

def pk_cover(img, d, t, p, ctx):
    """Living cover: the cabinet big with balls mid-fall (one yellow), a banknote and a big yellow '?' beside it."""
    e = ctx["env"]
    neon(img, [200, 745, 640, 820], PINK, 0.9)
    d = ImageDraw.Draw(img)
    WD.T(d, (420, 783), "PACHINKO", "label", (255, 200, 225), "mm", maxw=400)
    d = cabinet(img, 420, 840, 480, 680, 1.3, nballs=11, yellow_ball=True)
    note(d, 820, 1250, 1.5, GREEN, 1.0)
    WD.T(d, (820, 1080), "?", "value", Y, "mm", size=170)
    return img
