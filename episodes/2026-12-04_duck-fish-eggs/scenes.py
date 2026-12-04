"""Custom scenes · How did fish get into a pond no river reaches? (v4, MYTH_THEN_MECHANISM / VISUAL_CASE_FILE + SYSTEM_CUTAWAY)

Payoff-first cold open (EXP-10 slot B): a mallard flies over a lonely pond at dusk and a yellow egg drops into it.
Then the old guess (eggs stuck to feet or feathers, "almost no evidence"), the 2020 Hungarian experiment drawn as an
exact dot grid (400 dots x 20 = ~8,000 carp eggs fed to mallards), the central sequence: eggs ride through a
simplified duck gut, nearly all vanish, 18 come out whole, 6 of them go grey (12 alive) and 3 hatch into baby fish;
then the hour: most passed within an hour, a duck flies pond to pond (authors' estimate: up to ~60 km); payoff:
the pond with tiny fish, labeled "lab study, not yet shown in the wild".
Yellow = the fish eggs (and the fish they become). Everything code-drawn and generic. Environment: marsh_dusk (new).
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (185, 201, 192); WHITE = (255, 255, 255)
BODY = (139, 124, 106); BODY_D = (98, 86, 72); BREAST = (122, 78, 58); HEAD = (38, 112, 72); HEAD_L = (62, 150, 98)
BEAK = (229, 128, 46); WING = (160, 146, 126); SPEC = (66, 96, 190); FOOT = (232, 120, 50)
LAND = (34, 62, 46); LAND_L = (52, 88, 64); WATER = (58, 92, 128); WATER_L = (112, 152, 190); REED = (78, 110, 70)
GREY = (120, 128, 124); RED = (226, 96, 72); GUT = (196, 120, 110)
SOURCE = "Source: Lovas-Kiss et al., PNAS 2020"


# ---------------- pieces ----------------
def badge(d, xy, s, e, a=1.0):
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (8, 22, 18), a), fg=MUTED, role="badge", a=a)

def landscape(img, d, horizon=1010, seed=2):
    """Dusk field: a soft sun glow, low hills and a dark meadow below the horizon."""
    WD.glow(img, 780, horizon - 40, 220, (233, 168, 107), 70)
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    hills = [(0, horizon)] + [(x, horizon - 40 - 30 * math.sin(x / 210 + 1.3) - 14 * math.sin(x / 77)) for x in range(0, 1081, 30)] + [(1080, horizon)]
    d.polygon(hills + [(1080, 1920), (0, 1920)], fill=LAND)
    d.line(hills[1:-1], fill=LAND_L, width=4)
    for _ in range(60):
        x = rnd.randrange(0, 1080); y = rnd.randrange(horizon + 10, 1330)
        d.line([(x, y), (x + rnd.uniform(-4, 4), y - rnd.uniform(8, 20))], fill=LAND_L, width=3)
    return d

def pond(d, cx, cy, w, h, t=0.0, reeds=True):
    d.ellipse([cx - w / 2 - 10, cy - h / 2 - 6, cx + w / 2 + 10, cy + h / 2 + 8], fill=(26, 46, 36))
    d.ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=WATER)
    for k in range(3):
        yy = cy - h * 0.18 + k * h * 0.18
        xx = cx - w * 0.25 + 30 * math.sin(t * 1.3 + k)
        d.line([(xx, yy), (xx + w * 0.22, yy)], fill=WATER_L, width=3)
    if reeds:
        for k in range(9):
            side = -1 if k % 2 else 1
            x = cx + side * (w * 0.32 + 14 * (k // 2)); y = cy - h * 0.22 + 6 * (k % 3)
            sway = 4 * math.sin(t * 2 + k)
            d.line([(x, y), (x + sway, y - 52 - 8 * (k % 3))], fill=REED, width=5)
            d.ellipse([x + sway - 6, y - 70 - 8 * (k % 3), x + sway + 6, y - 44 - 8 * (k % 3)], fill=(110, 80, 52))

def egg(d, x, y, r=10, col=Y, a=1.0, e=None, embryo=False):
    c = WD.lerp(e["bottom"], col, a) if e else col
    d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    if embryo and a > 0.5:
        d.ellipse([x - r * 0.35, y - r * 0.35, x + r * 0.35, y + r * 0.35], fill=(120, 96, 20))

def fish(d, x, y, s=1.0, col=Y, facing=1):
    d.ellipse([x - 22 * s, y - 9 * s, x + 22 * s, y + 9 * s], fill=col)
    tx = x - facing * 20 * s
    d.polygon([(tx, y), (tx - facing * 16 * s, y - 11 * s), (tx - facing * 16 * s, y + 11 * s)], fill=col)
    d.ellipse([x + facing * 12 * s - 3 * s, y - 4 * s, x + facing * 12 * s + 3 * s, y + 2 * s], fill=NAVY)

def duck(d, x, y, s=1.0, flap=0.0, facing=1, standing=False):
    """Generic mallard, side view. flap in [-1, 1] lifts (+) or lowers (-) the wing; standing draws legs + folded wing."""
    X = lambda px: x + facing * px * s
    Yp = lambda py: y + py * s
    if standing:
        for lx in (-14, 16):
            d.line([(X(lx), Yp(22)), (X(lx), Yp(86))], fill=FOOT, width=max(3, int(7 * s)))
            d.polygon([(X(lx - 16), Yp(92)), (X(lx + 22), Yp(92)), (X(lx + 2), Yp(80))], fill=FOOT)
    d.polygon([(X(-70), Yp(-4)), (X(-104), Yp(-20)), (X(-98), Yp(10))], fill=BODY_D)        # tail
    d.ellipse([X(-80) if facing > 0 else X(80), Yp(-32), X(80) if facing > 0 else X(-80), Yp(32)], fill=BODY)
    d.ellipse([X(20) if facing > 0 else X(84), Yp(-26), X(84) if facing > 0 else X(20), Yp(28)], fill=BREAST)
    d.line([(X(60), Yp(-14)), (X(96), Yp(-46))], fill=HEAD, width=max(4, int(30 * s)))     # neck
    d.line([(X(66), Yp(-18)), (X(74), Yp(-26))], fill=WHITE, width=max(2, int(9 * s)))     # neck ring hint
    d.ellipse([X(80) if facing > 0 else X(124), Yp(-72), X(124) if facing > 0 else X(80), Yp(-30)], fill=HEAD)
    d.ellipse([X(100) - 4 * s, Yp(-58) - 4 * s, X(100) + 4 * s, Yp(-58) + 4 * s], fill=(16, 20, 18))
    d.polygon([(X(118), Yp(-58)), (X(154), Yp(-48)), (X(118), Yp(-40))], fill=BEAK)
    if standing:
        d.ellipse([X(-62) if facing > 0 else X(40), Yp(-24), X(40) if facing > 0 else X(-62), Yp(16)], fill=WING)
        d.line([(X(-40), Yp(4)), (X(10), Yp(4))], fill=SPEC, width=max(3, int(8 * s)))
    else:
        tipy = -120 * flap
        d.polygon([(X(-26), Yp(-12)), (X(34), Yp(-12)), (X(-30), Yp(-12 + tipy)), (X(-70), Yp(-6 + tipy * 0.9))], fill=WING)
        d.line([(X(-14), Yp(-12 + tipy * 0.35)), (X(16), Yp(-12 + tipy * 0.2))], fill=SPEC, width=max(3, int(8 * s)))

def clock(d, cx, cy, r, frac, e):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(14, 30, 24), outline=INK, width=5)
    if frac > 0:
        d.pieslice([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], -90, -90 + 360 * frac, fill=WD.lerp((14, 30, 24), Y, 0.55))
    ang = math.radians(-90 + 360 * frac)
    d.line([(cx, cy), (cx + (r - 18) * math.cos(ang), cy + (r - 18) * math.sin(ang))], fill=INK, width=6)
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=INK)


# ---------------- scenes ----------------
def df_hook(img, d, t, p, ctx):
    """Frame 0 after the cover: dusk meadow, a lonely pond with no stream in or out. A mallard flies across;
    a yellow egg drops from it into the pond with a ripple. Label on the question phrase: no river in or out."""
    e = ctx["env"]
    d = landscape(img, d)
    pond(d, 540, 1160, 680, 170, t)
    drop = p.get("drop_at", 0.9)
    dx = 60 + 200 * t
    dy = 780 + 10 * math.sin(t * 3)
    duck(d, dx, dy, 1.7, flap=math.sin(t * 9))
    # egg: released at 'drop', falls to the pond
    if t >= drop:
        ex0 = max(300, 60 + 200 * drop - 40)
        u = WD.seg(t, drop, drop + 0.8)
        ex = ex0 + 50 * u; ey = dy + 30 + (1150 - dy - 30) * (u ** 1.6)
        if u < 1:
            WD.glow(img, ex, ey, 40, Y, 90); d = ImageDraw.Draw(img)
            egg(d, ex, ey, 13)
        else:
            k = WD.seg(t, drop + 0.8, drop + 2.2)
            for i in range(3):
                rr = 20 + 120 * k * (1 - i * 0.25)
                d.ellipse([ex - rr, ey - rr * 0.3, ex + rr, ey + rr * 0.3], outline=WD.lerp(WATER, Y, 1 - k), width=4)
            egg(d, ex, ey + 6, 10, a=1 - 0.5 * k, e=e)
    a = WD.ease_out(WD.seg(t, p.get("q_at", 2.4), p.get("q_at", 2.4) + 0.4))
    if a > 0.02:
        WD.chip(d, (540, 1262), "no river in or out", e, fill=Y, fg=NAVY, role="label", a=a)
    badge(d, (540, 560), "ILLUSTRATION", e)
    return img

def df_guess(img, d, t, p, ctx):
    """The old guess: a standing mallard with yellow eggs stuck to its feet and breast feathers. On 'almost no
    evidence' a red stamp and the paper as source."""
    e = ctx["env"]
    d = landscape(img, d, horizon=1080, seed=4)
    pond(d, 230, 1215, 300, 80, t, reeds=False)
    s = 2.1 + 0.05 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    cx, cy = 480, 920
    duck(d, cx, cy, s, standing=True)
    stuck = [(-40, 205), (28, 208), (52, 205), (-20, 205), (40, 20), (55, 0), (30, -5), (62, 12)]
    for i, (px, py) in enumerate(stuck):
        a = WD.ease_out(WD.seg(t, 0.15 + 0.08 * i, 0.4 + 0.08 * i))
        if a > 0.02:
            egg(d, cx + px * s * 0.95, cy + py * (s / 2.3) - (8 if py > 100 else 0), 11, a=a, e=e)
    WD.label(d, "eggs on feet?", (cx + 52 * s * 0.95, cy + 180), (680, 1225), e, role="small", color=Y, a=WD.seg(t, 0.4, 0.8), maxw=300)
    WD.label(d, "on feathers?", (cx + 30 * s * 0.95, cy - 5), (400, 760), e, role="small", color=Y, a=WD.seg(t, 0.7, 1.1), maxw=300)
    a = WD.ease_out(WD.seg(t, p.get("no_at", 2.6), p.get("no_at", 2.6) + 0.3))
    if a > 0.02:
        WD.chip(d, (540, 650), "almost no evidence", e, fill=RED, fg=WHITE, role="label", a=a)
        WD.T(d, (540, 712), SOURCE, "source", MUTED, "mm", maxw=700, a=a)
    badge(d, (540, 560), "THE OLD GUESS", e)
    return img

GRID_X0, GRID_Y0, GRID_STEP = 331, 720, 22   # 20 x 20 = 400 dots, each dot = 20 eggs (exact)

def egg_grid(d, e, filled, grey=0.0, r=8):
    for i in range(400):
        if i >= filled:
            break
        gx = GRID_X0 + (i % 20) * GRID_STEP; gy = GRID_Y0 + (i // 20) * GRID_STEP
        col = WD.lerp(Y, GREY, grey)
        d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=col)

def df_lab(img, d, t, p, ctx):
    """Experiment case file: eight small duck icons; an exact 20x20 dot grid fills (each dot = 20 eggs) while a
    counter climbs to ~8,000 carp eggs. Source line under it."""
    e = ctx["env"]
    for k in range(8):
        a = WD.ease_out(WD.seg(t, 0.05 * k, 0.05 * k + 0.3))
        if a > 0.02:
            duck(d, 196 + k * 98, 640, 0.42, standing=True)
    fill_u = WD.ease_io(WD.seg(t, 0.3, p.get("fed_at", 2.6)))
    n = int(400 * fill_u)
    egg_grid(d, e, n)
    val = int(round(8000 * fill_u / 100.0) * 100)
    if val > 0:
        WD.T(d, (540, 1192), f"~{val:,} carp eggs fed", "label", Y, "mm", maxw=760)
    WD.T(d, (540, 1242), "1 dot = 20 eggs · " + SOURCE.replace("Source: ", ""), "source", MUTED, "mm", maxw=780)
    badge(d, (540, 560), "EXPERIMENT · HUNGARY · PUBLISHED 2020", e)
    return img

def gut_path():
    """Simplified passage through a large duck cutaway: beak -> neck -> body -> out the back (facing right)."""
    return [(905, 650), (850, 668), (800, 700), (760, 760), (700, 800), (620, 812), (540, 800), (470, 820), (400, 812), (330, 800), (250, 806)]

def df_gut(img, d, t, p, ctx):
    """Central sequence: eggs stream through a simplified duck gut; nearly all fade at the middle ('digested');
    18 come out the back and land as 18 large eggs (3 rows of 6). On 'still alive' 6 go grey (12 alive, embryo
    dots); on 'hatched' 3 of them become tiny fish."""
    e = ctx["env"]
    whole = p.get("whole_at", 1.6); alive = p.get("alive_at", 2.8); hatch = p.get("hatch_at", 4.0)
    # duck cutaway (large, facing right)
    cx, cy, s = 560, 790, 3.1
    duck(d, cx, cy, s, flap=-0.1)
    # translucent interior + gut line
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.ellipse([cx - 230, cy - 80, cx + 230, cy + 80], fill=(30, 20, 18, 120))
    img.paste(lay, (0, 0), lay); d = ImageDraw.Draw(img)
    pts = gut_path()
    d.line(pts, fill=GUT, width=16, joint="curve")
    # stream of eggs
    flow_end = max(whole, 0.8)
    for k in range(26):
        u = (t * 0.55 + k / 26) % 1.0
        if t > flow_end + 0.6:
            break
        x, y = WD.path_at(pts, u)
        survive = (k % 9 == 0)
        if u > 0.45 and not survive:
            a = 1 - WD.seg(u, 0.45, 0.6)
            if a <= 0.02:
                continue
            egg(d, x, y, 9, a=a, e=e)
        else:
            egg(d, x, y, 9)
    WD.label(d, "nearly all digested", (560, 808), (560, 935), e, role="small", color=INK, a=WD.seg(t, 0.4, 0.8) * (1 - WD.seg(t, whole, whole + 0.3)), maxw=420)
    badge(d, (540, 560), "DUCK GUT · SIMPLIFIED", e)
    # results: 18 whole eggs, 3 rows of 6
    a = WD.ease_out(WD.seg(t, whole, whole + 0.4))
    if a > 0.02:
        dead = set([1, 4, 8, 10, 13, 16])        # 6 of 18 not alive -> 12 alive
        hatched = [2, 7, 15]                      # 3 of the alive eggs hatch
        g = WD.seg(t, alive, alive + 0.4); h = WD.ease_out(WD.seg(t, hatch, hatch + 0.5))
        for i in range(18):
            x = 300 + (i % 6) * 96; y = 1000 + (i // 6) * 80
            if i in hatched and h > 0.02:
                fish(d, x, y, 1.0 + 0.2 * h, col=WD.lerp(e["bottom"], Y, h))
                continue
            col = WD.lerp(Y, GREY, g) if i in dead else Y
            egg(d, x, y, 24, col=WD.lerp(e["bottom"], col, a), embryo=(g > 0.5 and i not in dead))
        n_txt = "18 whole" if t < alive else ("12 alive" if t < hatch else "3 hatched")
        WD.chip(d, (540, 1262), n_txt, e, fill=Y, fg=NAVY, role="label", a=a)
    return img

def df_hour(img, d, t, p, ctx):
    """Top-down countryside: two ponds far apart (not connected); a duck icon flies the dashed route while a clock
    sweeps to one hour. Chip: most eggs passed within 1 hour; label: authors' estimate up to ~60 km."""
    e = ctx["env"]
    d.rectangle([0, 600, 1080, 1290], fill=(30, 54, 40))
    rnd = random.Random(8)
    for _ in range(40):
        x = rnd.randrange(0, 1080); y = rnd.randrange(610, 1280); r = rnd.choice([10, 16, 22])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(40, 70, 50))
    A, B = (240, 1150), (820, 760)
    for (px, py), w in ((A, 200), (B, 180)):
        d.ellipse([px - w / 2, py - w * 0.3, px + w / 2, py + w * 0.3], fill=WATER, outline=WATER_L, width=4)
    route = [(A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u - 160 * math.sin(math.pi * u)) for u in [k / 30 for k in range(31)]]
    for k in range(0, 30, 2):
        d.line([route[k], route[k + 1]], fill=MUTED, width=4)
    u = WD.ease_io(WD.seg(t, 0.2, min(p["_dur"] - 0.6, 3.8)))
    x, y = WD.path_at(route, u)
    duck(d, x, y, 0.55, flap=math.sin(t * 10))
    egg(d, x - 40, y + 14, 8)
    clock(d, 860, 1140, 76, u, e)
    WD.T(d, (860, 1245), "1 h", "small", INK, "mm", maxw=160)
    a = WD.ease_out(WD.seg(t, 0.3, 0.7))
    if a > 0.02:
        WD.chip(d, (540, 660), "most eggs passed within 1 hour", e, fill=Y, fg=NAVY, role="label", a=a)
    a2 = WD.ease_out(WD.seg(t, p.get("km_at", 2.4), p.get("km_at", 2.4) + 0.4))
    if a2 > 0.02:
        WD.T(d, (560, 1080), "authors' estimate:", "small", INK, "mm", maxw=420, a=a2)
        WD.T(d, (560, 1130), "up to ~60 km", "label", Y, "mm", maxw=420, a=a2)
    badge(d, (540, 560), "ILLUSTRATION · NOT TO SCALE", e)
    return img

def df_payoff(img, d, t, p, ctx):
    """Back at the lonely pond: tiny yellow fish swim; the duck flies off; chip: lab study, not yet shown in the
    wild. Slow push in."""
    e = ctx["env"]
    d = landscape(img, d)
    pond(d, 520, 1150, 600, 170, t)
    for k in range(3):
        fx = 420 + 90 * k + 40 * math.sin(t * 1.2 + k * 2)
        fy = 1140 + 22 * math.sin(t * 0.8 + k)
        fish(d, fx, fy, 0.9, col=Y, facing=1 if math.cos(t * 1.2 + k * 2) > 0 else -1)
    duck(d, 380 + 220 * t, 730 - 30 * t, 1.0, flap=math.sin(t * 9))
    a = WD.ease_out(WD.seg(t, 0.3, 0.7))
    if a > 0.02:
        WD.chip(d, (540, 600), "lab study · not yet shown in the wild", e, fill=WD.lerp(e["bottom"], (8, 22, 18), a), fg=INK, role="label", a=a)
    z = 1.0 + 0.05 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 540, 1000)


# ---------------- cover ----------------
def df_cover(img, d, t, p, ctx):
    """Cover (diagram_hero): a big mallard flies low over the lonely pond; a glowing yellow egg drops below it,
    with a tiny fish already in the water."""
    e = ctx["env"]
    d = landscape(img, d, horizon=1180, seed=3)
    pond(d, 560, 1360, 760, 200, 0.4)
    duck(d, 470, 960, 2.4, flap=0.7)
    WD.glow(img, 400, 1180, 70, Y, 120); d = ImageDraw.Draw(img)
    egg(d, 400, 1180, 24)
    for i, (yy, rr) in enumerate(((1230, 6), (1268, 4))):
        d.ellipse([400 - rr, yy - rr, 400 + rr, yy + rr], fill=WD.lerp(e["bottom"], Y, 0.6 - 0.2 * i))
    fish(d, 680, 1370, 1.5)
    return img
