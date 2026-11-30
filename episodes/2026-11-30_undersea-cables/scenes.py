"""Custom scenes · Why don't undersea internet cable breaks freeze your video? (v4, JOURNEY / MINIATURE_WORLD + FOLLOW_THE_JOURNEY)

A small illustrated ocean carries the logic: (1) a water-column cutaway with a ship on the surface, an anchor
dropping and an internet cable on the seafloor with data pulses running through it; (2) your video, a yellow dot,
crossing the ocean from coast to coast on that cable, with a to-scale-ish inset next to a garden hose;
(3) an anchor dragged across the sand hooks the cable and snaps it; (4) top-down: three cables between two coasts,
the middle one breaks and the yellow traffic shifts onto the others (slower, not stopped); (5) a repair ship drags a
grapnel, lifts the cable ends aboard and splices them; (6) the payoff network: several cables, one break, the dot
takes another road. Yellow = your video / the data you are following. Everything is code-drawn and generic:
no real ships, cable routes, maps or logos. Environment: seabed (new, deep teal water column).
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (169, 203, 211); WHITE = (255, 255, 255)
SAND = (198, 176, 128); SAND_D = (150, 128, 86); ROCK = (88, 92, 96)
HULL = (46, 58, 72); HULL_L = (214, 220, 228); RED = (226, 88, 64); CABLE = (40, 44, 52); CABLE_L = (92, 100, 112)
WATER_S = (40, 120, 150); LAND = (64, 110, 92); LAND_D = (44, 82, 68); SPARK = (255, 170, 60); GREEN_H = (70, 160, 90)


# ---------------- pieces ----------------
def badge(d, xy, s, e, a=1.0):
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (6, 26, 36), a), fg=MUTED, role="badge", a=a)

def surface(img, d, y=600, t=0.0):
    """Sea surface: light band above, gentle wave line."""
    d.rectangle([0, y - 90, 1080, y], fill=(18, 70, 92))
    pts = [(x, y + 6 * math.sin(x / 70 + t * 2.2)) for x in range(0, 1081, 20)]
    d.line(pts, fill=(120, 200, 220), width=5)
    # light rays
    g = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    for k, x in enumerate((160, 420, 700, 940)):
        gd.polygon([(x - 40, y), (x + 40, y), (x + 140 + 30 * k, y + 520), (x + 40 + 30 * k, y + 520)], fill=(150, 220, 240, 16))
    img.paste(g, (0, 0), g)
    return ImageDraw.Draw(img)

def seabed(d, y=1140, seed=3):
    rnd = random.Random(seed)
    pts = [(0, y)] + [(x, y + 10 * math.sin(x / 120) + rnd.uniform(-3, 3)) for x in range(0, 1081, 30)] + [(1080, y)]
    d.polygon(pts + [(1080, 1920), (0, 1920)], fill=SAND_D)
    d.line(pts[1:-1], fill=SAND, width=6)
    for _ in range(26):
        x = rnd.randrange(20, 1060); yy = y + rnd.randrange(30, 160); r = rnd.choice([4, 6, 9])
        d.ellipse([x - r, yy - r * 0.6, x + r, yy + r * 0.6], fill=(170, 148, 104))
    return d

def ship(img, d, cx, wy, s=1.0, col=HULL, crane=False):
    """Generic cargo/repair ship side view sitting on the waterline wy."""
    w = 300 * s; h = 56 * s
    WD.shadow(img, lambda m: m.polygon([(cx - w / 2, wy - h), (cx + w / 2, wy - h), (cx + w / 2 - 30 * s, wy + 12 * s), (cx - w / 2 + 24 * s, wy + 12 * s)], fill=255), (0, 8), 10, 90)
    d = ImageDraw.Draw(img)
    d.polygon([(cx - w / 2, wy - h), (cx + w / 2, wy - h), (cx + w / 2 - 30 * s, wy + 12 * s), (cx - w / 2 + 24 * s, wy + 12 * s)], fill=col)
    d.line([(cx - w / 2 + 6, wy - h * 0.45), (cx + w / 2 - 14 * s, wy - h * 0.45)], fill=RED, width=max(3, int(6 * s)))
    d.rectangle([cx - w * 0.36, wy - h - 70 * s, cx - w * 0.12, wy - h], fill=HULL_L)       # bridge
    d.rectangle([cx - w * 0.33, wy - h - 58 * s, cx - w * 0.15, wy - h - 44 * s], fill=(60, 80, 100))
    d.rectangle([cx - w * 0.30, wy - h - 100 * s, cx - w * 0.24, wy - h - 70 * s], fill=HULL_L)  # funnel
    if crane:
        d.line([(cx + w * 0.30, wy - h), (cx + w * 0.30, wy - h - 110 * s), (cx + w * 0.50, wy - h - 60 * s)], fill=(250, 200, 80), width=max(4, int(8 * s)))
    else:
        for k in range(3):
            x0 = cx - w * 0.05 + k * 46 * s
            d.rectangle([x0, wy - h - 34 * s, x0 + 40 * s, wy - h], fill=[(196, 90, 70), (70, 120, 170), (210, 170, 70)][k])
    return d

def anchor(d, x, y, s=1.0, col=(150, 160, 172), ang=0.0):
    """Anchor drawn around its ring at (x, y); ang tilts it (radians)."""
    def R(px, py):
        return (x + px * math.cos(ang) - py * math.sin(ang), y + px * math.sin(ang) + py * math.cos(ang))
    w = int(9 * s)
    d.ellipse([x - 12 * s, y - 12 * s, x + 12 * s, y + 12 * s], outline=col, width=w)
    d.line([R(0, 12 * s), R(0, 96 * s)], fill=col, width=w + 2)
    d.line([R(-30 * s, 30 * s), R(30 * s, 30 * s)], fill=col, width=w)
    arc = [R(48 * s * math.cos(a), 72 * s + 30 * s * math.sin(a)) for a in [math.radians(v) for v in range(0, 181, 15)]]
    d.line(arc, fill=col, width=w + 2, joint="curve")
    for px in (-48, 48):
        tip = R(px * s, 72 * s)
        d.polygon([tip, R((px + (12 if px < 0 else -12)) * s, 56 * s), R((px + (-10 if px < 0 else 10)) * s, 50 * s)], fill=col)
    return R(0, 104 * s)

def cable_line(d, pts, col=CABLE, w=16, hi=CABLE_L):
    d.line(pts, fill=col, width=w, joint="curve")
    d.line([(x, y - w * 0.22) for x, y in pts], fill=hi, width=max(2, w // 5), joint="curve")

def pulses(d, pts, t, speed=0.35, n=5, col=Y, r=9, upto=1.0, a=1.0):
    for k in range(n):
        u = (t * speed + k / n) % 1.0
        if u > upto:
            continue
        x, y = WD.path_at(pts, u)
        c = WD.lerp((40, 44, 52), col, a)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)

def spark(img, x, y, a, seed=1, n=12, r=80):
    if a <= 0.02:
        return ImageDraw.Draw(img)
    WD.glow(img, x, y, r * 0.9, SPARK, int(130 * a))
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(n):
        ang = rnd.uniform(0, 2 * math.pi); L = rnd.uniform(0.4, 1.0) * r * a
        d.line([(x, y), (x + L * math.cos(ang), y + L * math.sin(ang))], fill=(255, 220, 120), width=4)
    return d

def sea_cable_pts(y=1150, x0=-20, x1=1100, amp=14):
    return [(x, y + amp * math.sin(x / 150)) for x in range(x0, x1 + 1, 40)]

def coast(d, side, top=620, bot=1260, col=LAND):
    """Top-down coastline strip at the left or right edge (generic, not a real map)."""
    if side == "L":
        pts = [(0, top)] + [(150 + 30 * math.sin(y / 70) + 14 * math.sin(y / 23), y) for y in range(top, bot + 1, 20)] + [(0, bot)]
    else:
        pts = [(1080, top)] + [(930 - 30 * math.sin(y / 80) - 12 * math.sin(y / 29), y) for y in range(top, bot + 1, 20)] + [(1080, bot)]
    d.polygon(pts, fill=col)
    d.line(pts[1:-1], fill=(150, 210, 180), width=4)

def node(d, x, y, col=INK, r=22):
    d.ellipse([x - r, y - r, x + r, y + r], fill=(10, 30, 40), outline=col, width=6)

def route(a, b, bend, n=24):
    """Quadratic curve from a to b, bulging by 'bend' px vertically."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + bend
    return [((1 - u) ** 2 * a[0] + 2 * (1 - u) * u * mx + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * my + u * u * b[1]) for u in [k / n for k in range(n + 1)]]

def play_icon(d, x, y, s=1.0, col=Y):
    d.rounded_rectangle([x - 42 * s, y - 30 * s, x + 42 * s, y + 30 * s], radius=int(12 * s), fill=col)
    d.polygon([(x - 12 * s, y - 16 * s), (x - 12 * s, y + 16 * s), (x + 18 * s, y)], fill=NAVY)


# ---------------- scenes ----------------
def cb_hook(img, d, t, p, ctx):
    """Frame 0: water-column cutaway. A cargo ship moves on the surface, its anchor drops on its chain toward the
    seafloor, where an internet cable runs with yellow data pulses. Chip with the yearly fault count on 'two hundred'."""
    e = ctx["env"]
    d = surface(img, d, 700, t)
    d = seabed(d, 1180)
    pts = sea_cable_pts(1200)
    cable_line(d, pts, w=22)
    pulses(d, pts, t, speed=0.25, n=6, r=12)
    sx = 200 + 20 * t
    d = ship(img, d, sx, 700, 1.45)
    drop = WD.ease_io(WD.seg(t, 0.0, 3.2))
    ax = sx + 170
    ay = 740 + 300 * drop
    d.line([(ax, 650), (ax, ay)], fill=(170, 176, 186), width=6)
    anchor(d, ax, ay, 1.4, ang=0.15 * math.sin(t * 2))
    WD.label(d, "internet cable", (990, 1196), (930, 1110), e, role="label", color=INK, a=1.0, maxw=300)
    a = WD.ease_out(WD.seg(t, p.get("n_at", 0.4), p.get("n_at", 0.4) + 0.35))
    if a > 0.02:
        WD.chip(d, (700, 860), "~200 faults a year", e, fill=Y, fg=NAVY, role="label", a=a)
        WD.T(d, (700, 925), "Source: TeleGeography; APNIC", "source", MUTED, "mm", maxw=420, a=a)
    badge(d, (540, 1262), "SEAFLOOR · ILLUSTRATION", e)
    return img

def cb_journey(img, d, t, p, ctx):
    """Top-down: two coasts, one cable across the ocean; your video (yellow play badge) travels it. Then an
    inset compares the cable's width with a garden hose."""
    e = ctx["env"]
    coast(d, "L"); coast(d, "R")
    A, B = (190, 800), (890, 800)
    pts = route(A, B, 120)
    cable_line(d, pts, w=18)
    node(d, *A, r=30); node(d, *B, r=30)
    T = WD.T
    T(d, (230, 720), "you", "label", INK, "mm", maxw=200)
    T(d, (790, 720), "video server", "label", INK, "mm", maxw=260)
    u = WD.ease_io(WD.seg(t, 0.3, min(3.2, p["_dur"] * 0.55)))
    x, y = WD.path_at(pts[::-1], u)
    WD.glow(img, x, y, 60, Y, 90); d = ImageDraw.Draw(img)
    play_icon(d, x, y, 1.3)
    a = WD.ease_out(WD.seg(t, p.get("hose_at", 2.0), p.get("hose_at", 2.0) + 0.4))
    if a > 0.02:
        # inset: cable section vs garden hose, side by side (same scale, simplified)
        cx1, cx2, cy = 390, 690, 1080
        r = 62
        d.rounded_rectangle([200, 960, 880, 1200], radius=26, fill=WD.lerp(e["bottom"], (8, 34, 46), a), outline=WD.lerp(e["bottom"], e["line"], a), width=3)
        d.ellipse([cx1 - r, cy - r - 10, cx1 + r, cy + r - 10], fill=WD.lerp(e["bottom"], CABLE, a), outline=WD.lerp(e["bottom"], Y, a), width=6)
        d.ellipse([cx1 - 10, cy - 20, cx1 + 10, cy], fill=WD.lerp(e["bottom"], Y, a))
        d.ellipse([cx2 - r, cy - r - 10, cx2 + r, cy + r - 10], fill=WD.lerp(e["bottom"], GREEN_H, a))
        d.ellipse([cx2 - r + 12, cy - r + 2, cx2 + r - 12, cy + r - 22], fill=WD.lerp(e["bottom"], (20, 60, 30), a))
        T(d, (cx1, 1165), "the cable", "small", INK, "mm", maxw=240, a=a)
        T(d, (cx2, 1165), "garden hose", "small", INK, "mm", maxw=260, a=a)
        T(d, (540, 1240), "Source: TeleGeography · simplified", "source", MUTED, "mm", maxw=700, a=a)
    badge(d, (540, 540), "ACROSS THE OCEAN · NOT A REAL ROUTE", e)
    return img

def cb_break(img, d, t, p, ctx):
    """Seafloor close-up: a dragged anchor ploughs the sand, hooks the cable, the cable snaps with a spark;
    the pulses stop at the break. Chip: most faults come from fishing gear and anchors."""
    e = ctx["env"]
    d = surface(img, d, 600, t)
    d = seabed(d, 1120, seed=5)
    snap = p.get("snap_at", 1.6); cause = p.get("cause_at", 3.0)
    pts = sea_cable_pts(1135, amp=8)
    drag = WD.ease_io(WD.seg(t, 0.0, snap))
    ax = 120 + 360 * drag
    after = WD.ease_out(WD.seg(t, snap, snap + 0.6))
    bx = 540
    if t < snap:
        # cable pulled up into a V by the approaching fluke
        lift = 60 * WD.seg(t, snap - 0.6, snap)
        bent = [(x, y - lift * max(0, 1 - abs(x - bx) / 160)) for x, y in pts]
        cable_line(d, bent)
        pulses(d, bent, t, speed=0.3, n=6)
    else:
        left = [q for q in pts if q[0] < bx - 10 - 30 * after]
        right = [q for q in pts if q[0] > bx + 10 + 30 * after]
        left = left + [(bx - 10 - 30 * after, 1135 - 40 * after)]
        right = [(bx + 10 + 30 * after, 1135 - 30 * after)] + right
        cable_line(d, left); cable_line(d, right)
        pulses(d, left, t, speed=0.3, n=6, upto=0.92)
        d = spark(img, bx, 1110, 1 - WD.seg(t, snap + 0.3, snap + 1.4), seed=7)
    # chain from the ship off-frame left, anchor dragging
    d.line([(0, 640), (ax - 10, 1050)], fill=(170, 176, 186), width=5)
    anchor(d, ax, 985, 1.5, ang=-0.6)
    # sand plume behind the anchor
    for k in range(6):
        px = ax - 40 - k * 40
        if px > 40:
            r = 14 + 4 * k
            d.ellipse([px - r, 1105 - r * 0.6, px + r, 1105 + r * 0.6], fill=WD.lerp((150, 128, 86), SAND, 0.5 - k * 0.07))
    ship(img, d, 120 + 30 * drag, 600, 1.0)
    d = ImageDraw.Draw(img)
    a = WD.ease_out(WD.seg(t, cause, cause + 0.4))
    if a > 0.02:
        WD.chip(d, (540, 800), "most faults: fishing gear + anchors", e, fill=Y, fg=NAVY, role="label", a=a)
        WD.T(d, (540, 865), "Source: TeleGeography; APNIC", "source", MUTED, "mm", maxw=700, a=a)
    badge(d, (540, 540), "SEAFLOOR · ILLUSTRATION", e)
    return img

def cb_reroute(img, d, t, p, ctx):
    """Central sequence (top-down): three cables between two coasts carry yellow traffic. The middle one breaks;
    its pulses stop and the traffic shifts onto the upper and lower cables, which run busier."""
    e = ctx["env"]
    coast(d, "L"); coast(d, "R")
    A, B = (200, 940), (880, 940)
    routes = [route(A, B, -330), route(A, B, 20), route(A, B, 330)]
    cut = p.get("cut_at", 0.3); shift = p.get("shift_at", 1.8); slow = p.get("slow_at", 3.5)
    broken = t >= cut
    for i, r in enumerate(routes):
        if i == 1 and broken:
            mid = len(r) // 2
            gap = 2
            cable_line(d, r[:mid - gap + 1], w=16); cable_line(d, r[mid + gap:], w=16)
        else:
            cable_line(d, r, w=16)
    s = WD.ease_out(WD.seg(t, shift, shift + 0.8))
    # traffic: before the cut all three carry pulses; after, the middle stops and the others get more
    for i, r in enumerate(routes):
        if i == 1:
            if not broken:
                pulses(d, r, t, speed=0.35, n=4, r=12)
            else:
                pulses(d, r[: len(r) // 2 - 1], t, speed=0.35, n=4, upto=0.95, a=1 - s, r=12)
        else:
            pulses(d, r, t, speed=0.35, n=4, r=12)
            if s > 0.02:
                pulses(d, r, t + 0.6, speed=0.35, n=3, a=s, r=12)
    if broken:
        mx, my = routes[1][len(routes[1]) // 2]
        d = spark(img, mx, my, 1 - WD.seg(t, cut + 0.2, cut + 1.2), seed=11, r=70)
        d.line([(mx - 26, my - 26), (mx + 26, my + 26)], fill=RED, width=10)
        d.line([(mx - 26, my + 26), (mx + 26, my - 26)], fill=RED, width=10)
    node(d, *A, r=30); node(d, *B, r=30)
    if s > 0.02:
        WD.label(d, "traffic shifts", routes[0][9], (330, 660), e, role="label", color=Y, a=s, maxw=380)
    a = WD.ease_out(WD.seg(t, slow, slow + 0.4))
    if a > 0.02:
        WD.chip(d, (540, 1225), "slower, not stopped", e, fill=Y, fg=NAVY, role="label", a=a)
    badge(d, (540, 560), "THREE CABLES · SIMPLIFIED", e)
    return img

def cb_repair(img, d, t, p, ctx):
    """A repair ship on the surface lowers a grapnel that drags along the sand, hooks the broken cable and
    lifts it toward the deck; then a yellow splice joins the two ends."""
    e = ctx["env"]
    d = surface(img, d, 640, t)
    d = seabed(d, 1150, seed=9)
    hook = p.get("hook_at", 1.2); lift = p.get("lift_at", 2.2); spl = p.get("splice_at", 3.6)
    sx = 540
    d = ship(img, d, sx, 640, 1.0, col=(230, 236, 242), crane=True)
    gx0, gy0 = sx + 150, 590
    u = WD.ease_io(WD.seg(t, 0.0, hook))
    l = WD.ease_io(WD.seg(t, lift, lift + 1.2))
    gx = 300 + 300 * u
    gy = 1150 - 10 - (1150 - 760) * l
    d.line([(gx0, gy0), (gx, gy)], fill=(200, 206, 214), width=5)
    # cable: flat until hooked, then a loop pulled up by the grapnel
    pts = sea_cable_pts(1166, amp=6)
    if t < hook:
        left = [q for q in pts if q[0] < 600]; right = [q for q in pts if q[0] > 610]
        cable_line(d, left); cable_line(d, right)
    else:
        lx = [q for q in pts if q[0] < gx - 220]
        rx = [q for q in pts if q[0] > gx + 220]
        cable_line(d, lx + [(gx - 8, gy + 18)])
        cable_line(d, [(gx + 8, gy + 18)] + rx)
    # grapnel (small four-hook)
    for k in (-1, 1):
        d.arc([gx - 30 + k * 14, gy, gx + 30 + k * 14, gy + 40], 0, 180, fill=(220, 226, 232), width=6)
    d.line([(gx, gy - 20), (gx, gy + 20)], fill=(220, 226, 232), width=7)
    WD.label(d, "grapnel", (gx - 30, gy + 10), (gx - 160, gy + 10), e, role="small", color=INK, a=WD.seg(t, 0.2, 0.6), maxw=300)
    a = WD.ease_out(WD.seg(t, spl, spl + 0.4))
    if a > 0.02:
        jx, jy = gx, gy + 18
        d.rounded_rectangle([jx - 36, jy - 24, jx + 36, jy + 24], radius=14, fill=WD.lerp(e["bottom"], Y, a))
        WD.label(d, "spliced on board", (jx + 36, jy), (720, 960), e, role="label", color=Y, a=a, maxw=300)
    badge(d, (540, 1250), "REPAIR · SIMPLIFIED", e)
    return img

def cb_payoff(img, d, t, p, ctx):
    """Payoff network: five cables between two coasts, one broken; the yellow play badge travels another road.
    Slow push in."""
    e = ctx["env"]
    coast(d, "L"); coast(d, "R")
    A, B = (200, 960), (880, 960)
    bends = [-340, -170, 0, 170, 340]
    routes = [route(A, B, b) for b in bends]
    for i, r in enumerate(routes):
        if i == 2:
            mid = len(r) // 2
            cable_line(d, r[:mid - 1], w=10); cable_line(d, r[mid + 2:], w=10)
            mx, my = r[mid]
            d.line([(mx - 22, my - 22), (mx + 22, my + 22)], fill=RED, width=9)
            d.line([(mx - 22, my + 22), (mx + 22, my - 22)], fill=RED, width=9)
        else:
            cable_line(d, r, w=10)
            pulses(d, r, t, speed=0.3, n=3, r=7, col=(140, 150, 160))
    node(d, *A); node(d, *B)
    u = WD.ease_io(WD.seg(t, 0.2, min(3.0, p["_dur"] * 0.6)))
    x, y = WD.path_at(routes[1][::-1], u)
    WD.glow(img, x, y, 56, Y, 90); d = ImageDraw.Draw(img)
    play_icon(d, x, y, 1.0)
    a = WD.ease_out(WD.seg(t, 0.4, 0.8))
    if a > 0.02:
        WD.chip(d, (540, 600), "several cables, one break", e, fill=WD.lerp(e["bottom"], (6, 26, 36), a), fg=INK, role="label", a=a)
    z = 1.0 + 0.04 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 540, 960)


# ---------------- cover ----------------
def cb_cover(img, d, t, p, ctx):
    """Living cover (miniature_world): water-column cutaway, a ship on the surface, its anchor hooking the yellow
    internet cable on the seafloor with a spark."""
    e = ctx["env"]
    d = surface(img, d, 900, 0.0)
    d = seabed(d, 1400, seed=4)
    pts = [(x, 1425 + 10 * math.sin(x / 150)) for x in range(-20, 1101, 40)]
    bx = 640
    lift = [(x, y - 80 * max(0, 1 - abs(x - bx) / 240)) for x, y in pts]
    cable_line(d, lift, col=(70, 62, 10), w=26, hi=Y)
    d.line(lift, fill=Y, width=14, joint="curve")
    d = ship(img, d, 420, 900, 1.6)
    d.line([(600, 860), (bx - 10, 1200)], fill=(180, 186, 196), width=8)
    anchor(d, bx - 10, 1190, 1.7, ang=-0.25)
    d = spark(img, bx, 1350, 1.0, seed=6, r=130)
    return img
