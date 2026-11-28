"""Custom scenes · What happens if an elevator cable snaps? (v4, BUILD_UP_FROM_PARTS / SYSTEM_CUTAWAY)

A cutaway hoistway built layer by layer: (1) several steel hoist ropes, any one usually able to hold the car,
(2) a separate governor rope loop over a governor wheel at the top, (3) flyweights that swing out with speed and
trip a clamp on that rope, (4) the stopped rope yanking the safeties up so they clamp the guide rails,
(5) buffers in the pit, then 1854: Otis's platform with its rope cut, caught by a spring on toothed rails.
Yellow = the governor rope / the active safety part (the thing to track). Everything is code-drawn and generic:
no real elevator models, logos or people (the 1854 figure is a plain silhouette). Environment: hoistway
(new, concrete and steel), with case_file for the 1854 scene.
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (174, 184, 200); WHITE = (255, 255, 255)
CONC = (52, 60, 74); CONC_D = (36, 42, 54); STEEL = (150, 160, 176); STEEL_D = (96, 106, 124)
CAR = (196, 204, 216); CAR_D = (120, 130, 148); ROPE = (214, 220, 230); SPARK = (255, 170, 60)
WOOD = (150, 105, 62); WOOD_D = (110, 74, 40); SEPIA = (60, 48, 36)

# ---------------- pieces ----------------
def badge(d, xy, s, e, a=1.0):
    if e["light"]:
        return WD.chip(d, xy, s, e, fill=(60, 48, 36), fg=(247, 241, 227), role="badge", a=a)
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (20, 26, 36), a), fg=MUTED, role="badge", a=a)

def shaft(img, d, x0=170, x1=910, y0=420, y1=1330, rails=True):
    """Hoistway cutaway: concrete side walls, dark shaft, two T guide rails."""
    d.rectangle([x0 - 70, y0, x0, y1], fill=CONC)
    d.rectangle([x1, y0, x1 + 70, y1], fill=CONC)
    for y in range(y0 + 40, y1, 160):  # wall joints
        d.line([(x0 - 70, y), (x0, y)], fill=CONC_D, width=3)
        d.line([(x1, y), (x1 + 70, y)], fill=CONC_D, width=3)
    d.rectangle([x0, y0, x1, y1], fill=(20, 24, 32))
    if rails:
        for x in (x0 + 26, x1 - 26):
            d.rectangle([x - 7, y0, x + 7, y1], fill=STEEL_D)
            d.rectangle([x - 14, y0, x + 14, y0 + 0], fill=STEEL_D)
    return d

def car(img, d, cx, top, w=360, h=420, door=True):
    """Elevator car seen from the front: frame, crosshead with rope hitch, sliding doors, little window."""
    WD.shadow(img, lambda m: m.rectangle([cx - w / 2, top, cx + w / 2, top + h], fill=255), (0, 12), 16, 120)
    d = ImageDraw.Draw(img)
    d.rectangle([cx - w / 2, top, cx + w / 2, top + h], fill=CAR, outline=CAR_D, width=6)
    d.rectangle([cx - w / 2 - 14, top - 26, cx + w / 2 + 14, top], fill=STEEL_D)          # crosshead
    d.rectangle([cx - w / 2 - 14, top + h, cx + w / 2 + 14, top + h + 22], fill=STEEL_D)  # plank
    if door:
        d.rectangle([cx - w / 2 + 40, top + 60, cx - 3, top + h - 24], fill=(170, 178, 192), outline=CAR_D, width=3)
        d.rectangle([cx + 3, top + 60, cx + w / 2 - 40, top + h - 24], fill=(170, 178, 192), outline=CAR_D, width=3)
        d.rounded_rectangle([cx - 46, top + 18, cx + 46, top + 44], radius=8, fill=(40, 46, 58))
    return d

def sheave(d, cx, cy, r, ang=0.0, col=STEEL, spokes=5):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=STEEL_D, outline=col, width=8)
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], outline=(70, 78, 94), width=5)
    for k in range(spokes):
        a = ang + k * 2 * math.pi / spokes
        d.line([(cx, cy), (cx + r * 0.74 * math.cos(a), cy + r * 0.74 * math.sin(a))], fill=col, width=10)
    d.ellipse([cx - r * 0.16, cy - r * 0.16, cx + r * 0.16, cy + r * 0.16], fill=col)

def ropes(d, xs, y0, y1, col=ROPE, w=7):
    for x in xs:
        d.line([(x, y0), (x, y1)], fill=col, width=w)

def dashes(d, x, y0, y1, off, col, w=8, L=34, gap=26):
    """A rope drawn as moving dashes (shows the rope travelling)."""
    y = y0 + (off % (L + gap)) - (L + gap)
    while y < y1:
        a, b = max(y, y0), min(y + L, y1)
        if b > a:
            d.line([(x, a), (x, b)], fill=col, width=w)
        y += L + gap

def spark(img, x, y, a, seed=1, n=10, r=70):
    if a <= 0.02:
        return ImageDraw.Draw(img)
    WD.glow(img, x, y, r * 0.9, SPARK, int(120 * a))
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(n):
        ang = rnd.uniform(0, 2 * math.pi); L = rnd.uniform(0.4, 1.0) * r * a
        d.line([(x, y), (x + L * math.cos(ang), y + L * math.sin(ang))], fill=(255, 220, 120), width=4)
    return d

def person(d, cx, base, s=1.0, col=SEPIA):
    """Plain silhouette (generic, not a likeness): head, body, arm raised."""
    d.ellipse([cx - 22 * s, base - 200 * s, cx + 22 * s, base - 156 * s], fill=col)
    d.rounded_rectangle([cx - 30 * s, base - 150 * s, cx + 30 * s, base - 60 * s], radius=int(14 * s), fill=col)
    d.line([(cx - 14 * s, base - 62 * s), (cx - 18 * s, base)], fill=col, width=int(20 * s))
    d.line([(cx + 14 * s, base - 62 * s), (cx + 18 * s, base)], fill=col, width=int(20 * s))
    d.line([(cx + 26 * s, base - 140 * s), (cx + 70 * s, base - 200 * s)], fill=col, width=int(16 * s))
    d.line([(cx - 26 * s, base - 140 * s), (cx - 50 * s, base - 80 * s)], fill=col, width=int(16 * s))
    # top hat (period, generic)
    d.rectangle([cx - 20 * s, base - 236 * s, cx + 20 * s, base - 196 * s], fill=col)
    d.rectangle([cx - 32 * s, base - 200 * s, cx + 32 * s, base - 192 * s], fill=col)

# ---------------- scenes ----------------
def el_hook(img, d, t, p, ctx):
    """Frame 0: the hoistway; one hoist rope snaps with a spark. A ghost 'movie version' car plunges,
    the real car stays put on its other ropes."""
    e = ctx["env"]
    d = shaft(img, d)
    snap = p.get("snap_at", 0.5); real = p.get("real_at", 3.0)
    cx, top = 540, 850
    sheave(d, 540, 650, 100, ang=0.0)
    xs = [480, 520, 560, 600]
    u = WD.ease_out(WD.seg(t, snap, snap + 0.5))
    # three intact ropes, one broken rope (whips up, lower piece goes slack)
    ropes(d, xs[:2] + xs[3:], 650, top - 26)
    bx = xs[2]
    if t < snap:
        ropes(d, [bx], 650, top - 26)
    else:
        mid = 760
        d.line([(bx, 650), (bx + 40 * u, mid - 50 * u)], fill=ROPE, width=7)
        pts = [(bx, top - 26), (bx + 26 * u, top - 70), (bx - 10 * u, top - 110 + 20 * u)]
        d.line(pts, fill=ROPE, width=7, joint="curve")
        d = spark(img, bx, mid - 20, 1 - WD.seg(t, snap + 0.3, snap + 1.2), seed=3)
    # ghost movie car falls
    g = WD.seg(t, snap + 0.6, snap + 2.4)
    if 0 < g < 1:
        gy = top + 900 * WD.ease_io(g) ** 1.6
        lay = img.copy(); ld = ImageDraw.Draw(lay)
        ld.rectangle([cx - 180, gy, cx + 180, gy + 360], outline=(255, 120, 90), width=6)
        img = Image.blend(img, lay, 0.55 * (1 - g * 0.6)); d = ImageDraw.Draw(img)
        if g < 0.6:
            WD.T(d, (cx, gy + 180), "the movie version", "label", (255, 150, 120), "mm", maxw=320)
    d = car(img, d, cx, top, h=360)
    # counterweight on the right rail side
    d.rectangle([740, 820, 830, 1060], fill=STEEL_D, outline=STEEL, width=4)
    d.line([(635, 650), (785, 820)], fill=ROPE, width=6)
    a = WD.ease_out(WD.seg(t, real, real + 0.4))
    if a > 0.02:
        WD.chip(d, (540, 1260), "real elevator: still hanging", e, fill=Y, fg=NAVY, role="label", a=a)
    badge(d, (540, 520), "ELEVATOR SHAFT · ILLUSTRATION", e)
    return img

def el_ropes(img, d, t, p, ctx):
    """Layer 1: close on the car top: six ropes counted in; then five dim and one (yellow) is enough."""
    e = ctx["env"]
    d = shaft(img, d, 150, 930, 420, 1330)
    one = p.get("one_at", 2.5)
    cx, top = 540, 860
    xs = [400 + k * 56 for k in range(6)]
    for k, x in enumerate(xs):
        a = WD.ease_out(WD.seg(t, 0.15 + k * 0.12, 0.4 + k * 0.12))
        dim = WD.seg(t, one, one + 0.5)
        if k == 2:
            col = WD.lerp(ROPE, Y, dim)
        else:
            col = WD.lerp(ROPE, (64, 70, 84), dim * 0.8)
        y_top = 640 - 0
        y_bot = y_top + (top - 26 - y_top) * a
        if a > 0.02:
            d.line([(x, y_top), (x, y_bot)], fill=col, width=12 if k == 2 and dim > 0 else 10)
    d = car(img, d, cx, top, w=480, h=360)
    WD.chip(d, (540, 700), "4 to 8 steel ropes", e, fill=(20, 26, 36), fg=INK, role="label") if t < one else None
    a = WD.ease_out(WD.seg(t, one + 0.2, one + 0.6))
    if a > 0.02:
        WD.label(d, "usually 1 can hold the car", (xs[2], 780), (600, 700), e, role="label", color=Y, a=a, maxw=330)
    badge(d, (540, 520), "LAYER 1 · HOIST ROPES", e)
    WD.T(d, (540, 1268), "Source: HowStuffWorks; Otis", "source", MUTED, "mm")
    return img

def gov_loop(d, gx, gy, by, rx, off, col, moving=True):
    """Governor rope loop: two runs between the top wheel and the bottom tension wheel."""
    if moving:
        dashes(d, gx - rx, gy, by, off, col)
        dashes(d, gx + rx, gy, by, -off, col)
    else:
        d.line([(gx - rx, gy), (gx - rx, by)], fill=col, width=8)
        d.line([(gx + rx, gy), (gx + rx, by)], fill=col, width=8)

def el_gov(img, d, t, p, ctx):
    """Layer 2: side cutaway. A separate rope loop over a governor wheel at the top (yellow), tied to the car."""
    e = ctx["env"]
    d = shaft(img, d)
    sh = p.get("show_at", 1.0)
    a = WD.ease_out(WD.seg(t, sh - 0.3, sh + 0.4))
    gx, gy, by, r = 760, 660, 1180, 66
    top = 870 + 30 * math.sin(t * 0.8)  # car gently moving
    ropes(d, [380, 420, 460], 420, top - 26)
    col = WD.lerp((40, 46, 58), Y, a)
    gov_loop(d, gx, gy, by, r, t * 120, col)
    sheave(d, gx, gy, r + 6, ang=t * 3.0, col=WD.lerp(STEEL, Y, a))
    sheave(d, gx, by, r - 14, ang=t * 3.0)
    d = car(img, d, 420, top, w=360, h=320)
    # tie arm from the car to the down-going run
    d.line([(600, top + 40), (gx - r, top + 40)], fill=WD.lerp(STEEL_D, Y, a), width=10)
    d.ellipse([gx - r - 12, top + 28, gx - r + 12, top + 52], fill=WD.lerp(STEEL_D, Y, a))
    if a > 0.02:
        WD.label(d, "governor", (gx - 40, gy + 30), (620, 770), e, role="label", color=Y, a=a, maxw=260)
        WD.label(d, "its own rope loop", (gx - r, 1150), (560, 1245), e, role="small", color=INK, a=a, maxw=260)
    badge(d, (540, 520), "LAYER 2 · THE GOVERNOR", e)
    return img

def el_fly(img, d, t, p, ctx):
    """Inside the governor wheel: it spins faster with the car, flyweights swing out and trip a clamp on the rope."""
    e = ctx["env"]
    cl = p.get("clamp_at", 3.4)
    cx, cy, r = 500, 880, 250
    # spin speed rises until the clamp; the rope stops after it
    sp = 1.5 + 6.0 * WD.ease_io(WD.seg(t, 0.2, cl))
    clamped = t >= cl
    ang = 1.5 * t + 3.0 * WD.seg(t, 0.2, cl) ** 2 * cl if not clamped else 1.5 * cl + 3.0 * cl
    # rope down the right side of the wheel
    rx = cx + r + 6
    if clamped:
        d.line([(rx, cy), (rx, 1300)], fill=Y, width=12)
    else:
        dashes(d, rx, cy, 1300, t * 60 * sp, Y, w=12)
    d.arc([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], 270, 360, fill=Y, width=12)
    sheave(d, cx, cy, r, ang=ang, col=STEEL, spokes=6)
    # flyweights: two arms pivoting at the hub, swing out with speed
    out = WD.ease_out(WD.seg(t, 0.4, cl))
    for k in (0, 1):
        base = ang + k * math.pi
        L = 70 + 120 * out
        px, py = cx + L * math.cos(base), cy + L * math.sin(base)
        d.line([(cx, cy), (px, py)], fill=WD.lerp(STEEL, Y, out), width=12)
        d.ellipse([px - 34, py - 34, px + 34, py + 34], fill=WD.lerp(STEEL, Y, out), outline=NAVY, width=4)
    # clamp jaw closes on the rope
    jc = WD.ease_out(WD.seg(t, cl, cl + 0.25))
    jy = cy + 160
    d.rectangle([rx - 70 + 40 * jc, jy - 40, rx - 22 + 40 * jc - 30, jy + 40], fill=STEEL_D, outline=STEEL, width=4)
    d.rectangle([rx + 52 - 40 * jc, jy - 40, rx + 92 - 40 * jc, jy + 40], fill=STEEL_D, outline=STEEL, width=4)
    if clamped:
        d = spark(img, rx, jy, 1 - WD.seg(t, cl + 0.2, cl + 0.9), seed=8, r=50)
    a = WD.ease_out(WD.seg(t, 0.8, 1.2))
    if a > 0.02:
        WD.label(d, "flyweights", (cx - 120, cy - 60), (230, 640), e, role="label", color=INK, a=a, maxw=280)
    a2 = WD.ease_out(WD.seg(t, cl, cl + 0.3))
    if a2 > 0.02:
        WD.label(d, "clamp", (rx - 20, jy + 30), (560, 1230), e, role="label", color=Y, a=a2, maxw=220)
    # speed meter (illustrative)
    d.rounded_rectangle([160, 1180, 420, 1214], radius=17, fill=(30, 36, 48))
    d.rounded_rectangle([160, 1180, 160 + 260 * (sp - 1.5) / 6.0 + 10, 1214], radius=17, fill=WD.lerp(INK, (255, 120, 90), (sp - 1.5) / 6))
    WD.T(d, (290, 1250), "car speed", "small", MUTED, "mm", size=30)
    badge(d, (540, 520), "INSIDE THE GOVERNOR · SIMPLIFIED", e)
    return img

def el_safe(img, d, t, p, ctx):
    """Layer 3: the governor rope stops, the car keeps moving, so the rope lifts the safety linkage and
    the wedges clamp both guide rails. The car stops."""
    e = ctx["env"]
    st = p.get("stop_at", 0.6); cl = p.get("clamp_at", 3.0)
    x0, x1 = 170, 910
    d.rectangle([x0 - 70, 420, x0, 1330], fill=CONC); d.rectangle([x1, 420, x1 + 70, 1330], fill=CONC)
    d.rectangle([x0, 420, x1, 1330], fill=(20, 24, 32))
    # moving car = wall joints and rails scroll up; stops at the clamp
    speed = 1 - WD.ease_out(WD.seg(t, cl, cl + 0.5))
    off = (t if t < cl else cl + 0.25) * 340
    for y in range(-200, 1400, 160):
        yy = 420 + (y - off) % 1000
        d.line([(x0 - 70, yy), (x0, yy)], fill=CONC_D, width=3); d.line([(x1, yy), (x1 + 70, yy)], fill=CONC_D, width=3)
    for x in (x0 + 26, x1 - 26):
        d.rectangle([x - 9, 420, x + 9, 1330], fill=STEEL_D)
    cx, top, w, h = 540, 700, 560, 420
    d = car(img, d, cx, top, w=w, h=h)
    # governor rope (stopped = solid yellow) on the right with the lever
    gxr = 850
    d.line([(gxr, 420), (gxr, 1330)], fill=Y, width=10)
    lift = WD.ease_out(WD.seg(t, st + 0.6, cl))
    # linkage: lever from rope to the plank, lifting the wedges
    ly = top + h + 11
    d.line([(gxr, ly - 40 - 30 * lift), (cx + w / 2 - 20, ly)], fill=WD.lerp(STEEL, Y, lift), width=12)
    d.line([(cx - w / 2 + 20, ly), (cx + w / 2 - 20, ly)], fill=WD.lerp(STEEL_D, Y, lift * 0.6), width=8)
    # wedges at each rail slide up into the rail
    for side, rx in ((-1, x0 + 26), (1, x1 - 26)):
        wy = ly - 40 * lift
        gap = 38 - 26 * WD.ease_out(WD.seg(t, cl - 0.4, cl))
        wx = rx - side * gap
        poly = [(wx, wy - 50), (wx - side * 36, wy + 10), (wx, wy + 10)]
        d.polygon(poly, fill=WD.lerp(STEEL, Y, lift))
    if t >= cl:
        for rx in (x0 + 26, x1 - 26):
            d = spark(img, rx, ly - 20, 1 - WD.seg(t, cl + 0.1, cl + 1.0), seed=int(rx), r=60)
    a = WD.ease_out(WD.seg(t, 0.3, 0.7))
    if a > 0.02:
        WD.label(d, "guide rail", (x0 + 26, 630), (260, 620), e, role="small", color=INK, a=a, maxw=240)
    a2 = WD.ease_out(WD.seg(t, cl - 0.2, cl + 0.2))
    if a2 > 0.02:
        WD.label(d, "safeties clamp", (x0 + 60, ly - 30), (380, 1230), e, role="label", color=Y, a=a2, maxw=330)
    if t < cl:
        for k in range(3):  # motion streaks under the car
            yy = 1200 + k * 30
            d.line([(cx - 80 + k * 50, yy), (cx - 80 + k * 50, yy + 50 * speed)], fill=(90, 100, 120), width=4)
    badge(d, (540, 520), "LAYER 3 · SAFETIES", e)
    return img

def el_buffer(img, d, t, p, ctx):
    """Layer 4: the pit. A spring buffer under the car; the car eases down onto it and it compresses."""
    e = ctx["env"]
    d = shaft(img, d)
    hit = p.get("hit_at", 1.2)
    floor = 1250
    d.rectangle([100, floor, 980, 1330], fill=CONC)
    comp = WD.ease_out(WD.seg(t, hit, hit + 0.9))
    bh = 200 - 80 * comp
    for bx in (420, 660):
        d.rectangle([bx - 46, floor - 16, bx + 46, floor], fill=STEEL_D)
        n = 6
        for k in range(n):  # spring coils
            y0 = floor - 16 - bh * k / n; y1 = floor - 16 - bh * (k + 1) / n
            d.line([(bx - 36, y0), (bx + 36, (y0 + y1) / 2)], fill=WD.lerp(STEEL, Y, comp), width=10)
            d.line([(bx + 36, (y0 + y1) / 2), (bx - 36, y1)], fill=WD.lerp(STEEL, Y, comp), width=10)
        d.rectangle([bx - 50, floor - 16 - bh - 16, bx + 50, floor - 16 - bh], fill=STEEL)
    desc = WD.ease_io(WD.seg(t, 0, hit))
    top = 560 + (floor - 16 - 200 - 16 - 22 - 420 - 560) * desc + 80 * comp
    d = car(img, d, 540, top, w=400, h=420)
    a = WD.ease_out(WD.seg(t, 0.2, 0.6))
    if a > 0.02:
        WD.label(d, "buffer", (420 - 50, floor - 90), (220, 1180), e, role="label", color=Y, a=a, maxw=200)
    badge(d, (540, 520), "LAYER 4 · PIT BUFFERS · ILLUSTRATION", e)
    return img

def el_1854(img, d, t, p, ctx):
    """1854, New York (case_file paper): a platform hoist on a wooden tower, a silhouette on it;
    the rope is cut, the platform drops a few inches and the spring catches the toothed rails."""
    e = ctx["env"]
    cut = p.get("cut_at", 2.6); hold = p.get("held_at", 4.6)
    px0, px1 = 300, 780
    # tower posts with saw teeth
    for x, side in ((px0, 1), (px1, -1)):
        d.rectangle([x - 26, 620, x + 26, 1270], fill=WOOD, outline=WOOD_D, width=4)
        for y in range(650, 1260, 34):
            d.polygon([(x + side * 26, y), (x + side * 50, y + 10), (x + side * 26, y + 30)], fill=WOOD_D)
    d.rectangle([px0 - 40, 600, px1 + 40, 640], fill=WOOD, outline=WOOD_D, width=4)
    drop = WD.ease_out(WD.seg(t, cut, cut + 0.35)) * 34  # "a few inches" (illustrative)
    py = 960 + drop
    # rope from the top beam
    if t < cut:
        d.line([(540, 640), (540, py - 250)], fill=SEPIA, width=8)
    else:
        u = WD.ease_out(WD.seg(t, cut, cut + 0.6))
        d.line([(540, 640), (540, 760 - 60 * u)], fill=SEPIA, width=8)
        d.line([(540, py - 250), (560 + 30 * u, py - 330 + 40 * u)], fill=SEPIA, width=8)
        d.line([(520, 790), (560, 750)], fill=(192, 57, 43), width=8); d.line([(520, 750), (560, 790)], fill=(192, 57, 43), width=8)
    # spring (arc) above the platform, ends engage teeth after the cut
    sp = WD.ease_out(WD.seg(t, cut, cut + 0.3))
    d.arc([px0 + 30 - 24 * sp, py - 300, px1 - 30 + 24 * sp, py - 210 + 40 * sp], 180, 360, fill=WD.lerp(SEPIA, (200, 150, 20), sp), width=12)
    # platform + figure
    d.rectangle([px0 + 30, py - 250, px0 + 40, py], fill=WOOD_D); d.rectangle([px1 - 40, py - 250, px1 - 30, py], fill=WOOD_D)
    d.rectangle([px0 + 20, py, px1 - 20, py + 30], fill=WOOD, outline=WOOD_D, width=4)
    person(d, 540, py, 1.0)
    for k in range(4):  # cargo boxes
        d.rectangle([px0 + 60 + k * 30, py - 60, px0 + 110 + k * 30, py], fill=(185, 150, 100), outline=WOOD_D, width=3) if k < 2 else None
    a = WD.ease_out(WD.seg(t, 0.2, 0.6))
    if a > 0.02:
        WD.label(d, "toothed rails", (px1 + 30, 1160), (640, 1215), e, role="small", color=e["ink"], a=a, maxw=200)
    a2 = WD.ease_out(WD.seg(t, cut + 0.2, cut + 0.6))
    if a2 > 0.02:
        WD.label(d, "spring catches", (px0 + 30, py - 255), (420, 690), e, role="small", color=e["ink"], a=a2, maxw=260)
    a3 = WD.ease_out(WD.seg(t, hold, hold + 0.4))
    if a3 > 0.02:
        WD.chip(d, (540, 1110), "held", e, fill=(200, 150, 20), fg=(20, 16, 10), role="label", a=a3)
    badge(d, (540, 520), "1854 · NEW YORK · SIMPLIFIED", e)
    WD.T(d, (540, 1268), "Source: ASME; Otis", "source", e["muted"], "mm")
    z = 1.0 + 0.07 * WD.ease_io(WD.seg(t, 0, cut)) - 0.03 * WD.ease_out(WD.seg(t, cut, cut + 0.4))
    return WD.zoom(img, z, 540, 1268)

def el_payoff(img, d, t, p, ctx):
    """Back to the shaft: hoist ropes in white, the governor loop in yellow; chip names the rope that saves you."""
    e = ctx["env"]
    d = shaft(img, d)
    gx, gy, by, r = 760, 660, 1170, 62
    top = 860
    sheave(d, 430, 640, 90)
    ropes(d, [390, 420, 450, 480], 640, top - 26)
    gov_loop(d, gx, gy, by, r, t * 80, Y)
    sheave(d, gx, gy, r + 6, ang=t * 2.0, col=Y)
    sheave(d, gx, by, r - 14, ang=t * 2.0)
    d = car(img, d, 430, top, w=340, h=320)
    d.line([(600, top + 40), (gx - r, top + 40)], fill=Y, width=10)
    a = WD.ease_out(WD.seg(t, 0.2, 0.6))
    if a > 0.02:
        WD.label(d, "pulls the safeties", (gx - r, 1100), (690, 1245), e, role="label", color=Y, a=a, maxw=520)
    z = 1.0 + 0.05 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 540, 900)

# ---------------- cover ----------------
def el_cover(img, d, t, p, ctx):
    """Living cover (diagram_hero): the shaft with one rope snapping (spark), the car held, governor loop in yellow."""
    e = ctx["env"]
    d = shaft(img, d, 130, 950, 600, 1700)
    top = 1080
    sheave(d, 470, 760, 120)
    xs = [420, 455, 490, 525]
    ropes(d, xs[:2] + xs[3:], 760, top - 26, w=9)
    d.line([(490, 760), (530, 900)], fill=ROPE, width=9)
    d.line([(490, top - 26), (515, top - 90), (480, top - 130)], fill=ROPE, width=9)
    d = spark(img, 510, 910, 1.0, seed=4, r=95)
    gx, gy, by, r = 790, 800, 1640, 64
    gov_loop(d, gx, gy, by, r, 0, Y, moving=False)
    sheave(d, gx, gy, r + 6, ang=0.4, col=Y)
    sheave(d, gx, by, r - 14)
    d = car(img, d, 470, top, w=420, h=470)
    d.line([(680, top + 46), (gx - r, top + 46)], fill=Y, width=12)
    return img
