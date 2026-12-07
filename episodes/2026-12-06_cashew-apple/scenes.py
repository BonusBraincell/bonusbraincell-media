"""Custom scenes · Why don't you see cashew fruit in stores? (v4, BUILD_UP_FROM_PARTS / SYSTEM_CUTAWAY + TWO_WORLDS)

A cashew hangs on a branch: a red-orange "apple" with the nut hooked under it. Built up part by part: the apple is a
swollen stalk (dashed stalk inside, swelling arrows), the nut is the true fruit; the apple spoils within about a day
(24 h clock, browning); it is eaten or juiced locally and most go to waste (10 apples, 8 go dark = ~80 %, Osei 2025);
the central cutaway: the nut's double shell with caustic oil in honeycomb cells around the C-shaped kernel, same
family as poison ivy; roasting drives most of the oil off before shelling; the 1982 Pennsylvania case (CDC MMWR);
payoff two worlds: the raw nut in its shell crosses the ocean, the fruit stays where it fell.
Yellow = the nut / kernel (the thing we buy). Everything code-drawn and generic. Environment: roast_grove (new).
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (214, 195, 174); WHITE = (255, 255, 255)
LEAF = (78, 140, 86); LEAF_D = (46, 98, 60); VEIN = (120, 176, 120); BRANCH = (104, 74, 50); BRANCH_D = (70, 48, 32)
APPLE = (226, 84, 58); APPLE_HI = (246, 146, 84); APPLE_SH = (176, 54, 40); ROT = (92, 58, 34); ROT_SP = (54, 34, 20)
SHELL = (168, 150, 112); SHELL_D = (120, 104, 76); OIL = (120, 64, 18); OIL_D = (66, 34, 8)
GROUND = (64, 42, 28); GROUND_L = (86, 60, 40); WATER = (40, 78, 112); WATER_L = (88, 130, 170)
RED = (226, 96, 72); HULL = (60, 72, 92); GLASS = (220, 230, 240)


# ---------------- geometry helpers ----------------
def rot(pt, piv, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    x, y = pt[0] - piv[0], pt[1] - piv[1]
    return (piv[0] + x * ca - y * sa, piv[1] + x * sa + y * ca)

def apple_pts(x, y, s, wf=1.0):
    """Pear/bell outline of the cashew apple, stem at (x, y), hanging down. wf scales the width (stalk -> apple)."""
    h = 180 * s
    pts = []
    for k in range(41):
        u = k / 40                          # 0 top -> 1 bottom (right side)
        w = (22 + 46 * u ** 0.7 + 10 * math.sin(math.pi * u)) * s * wf
        if u > 0.86:                        # rounded bottom
            w *= math.sqrt(max(0.0, 1 - ((u - 0.86) / 0.14) ** 2)) * 0.7 + 0.3 * (1 - (u - 0.86) / 0.14)
        pts.append((x + w, y + h * u))
    left = [(2 * x - px, py) for (px, py) in reversed(pts)]
    return pts + left

def nut_arc(cx, cy, r, a0=15, a1=200, n=28):
    """Points along the kidney/hook arc (screen angles, degrees)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]

def fat_curve(d, pts, w, col):
    for (px, py) in pts:
        d.ellipse([px - w / 2, py - w / 2, px + w / 2, py + w / 2], fill=col)
    d.line(pts, fill=col, width=int(w), joint="curve")

def cashew(img, d, x, y, s=1.0, ang=0.0, wf=1.0, apple=APPLE, nut=Y, nut_glow=0.0, apple_a=1.0, e=None, stalk_ghost=0.0, swell=0.0):
    """One cashew hanging from (x, y): apple (swollen stalk) with the nut hooked under it. ang = swing (radians)."""
    piv = (x, y)
    h = 180 * s
    # nut under the apple: arc centred a bit below/beside the bottom, C opening up-left
    ncx, ncy, nr = x + 10 * s, y + h + 4 * s, 40 * s
    npts = [rot(p, piv, ang) for p in nut_arc(ncx, ncy, nr, 28, 172)]
    if nut_glow > 0.02:
        gx, gy = rot((ncx, ncy + 10 * s), piv, ang)
        WD.glow(img, gx, gy, 70 * s, Y, int(110 * nut_glow)); d = ImageDraw.Draw(img)
    fat_curve(d, npts, 38 * s, nut)
    # apple
    ap = [rot(p, piv, ang) for p in apple_pts(x, y, s, wf)]
    col = WD.lerp(e["bottom"], apple, apple_a) if e and apple_a < 1 else apple
    d.polygon(ap, fill=col)
    if apple_a > 0.5 and wf > 0.5:
        hi = [rot(p, piv, ang) for p in apple_pts(x - 18 * s * wf, y + 40 * s, s * 0.45, wf)]
        d.polygon(hi, fill=WD.lerp(col, APPLE_HI, 0.55 if apple == APPLE else 0.15))
    if stalk_ghost > 0.02:   # the original stalk, dashed, inside the apple
        for side in (-1, 1):
            for k in range(0, 10, 2):
                p0 = rot((x + side * 14 * s, y + h * k / 10), piv, ang); p1 = rot((x + side * 14 * s, y + h * (k + 1) / 10), piv, ang)
                d.line([p0, p1], fill=WD.lerp(col, WHITE, stalk_ghost), width=max(3, int(4 * s)))
    if swell > 0.02:         # outward swelling arrows
        for k, yy in enumerate((0.45, 0.7)):
            for side in (-1, 1):
                L = (16 + 26 * swell) * s
                p0 = rot((x + side * 16 * s, y + h * yy), piv, ang); p1 = rot((x + side * (16 * s + L), y + h * yy), piv, ang)
                d.line([p0, p1], fill=WHITE, width=max(3, int(5 * s)))
                hd = rot((x + side * (16 * s + L + 9 * s), y + h * yy), piv, ang)
                d.ellipse([hd[0] - 6 * s, hd[1] - 6 * s, hd[0] + 6 * s, hd[1] + 6 * s], fill=WHITE)
    # short stem
    d.line([rot((x, y - 22 * s), piv, ang), (x, y)], fill=BRANCH, width=max(4, int(9 * s)))
    return dict(nut=rot((ncx, ncy + nr), piv, ang), apple_mid=rot((x + 50 * s * wf, y + h * 0.55), piv, ang),
                stalk=rot((x, y + h * 0.3), piv, ang))

def leaf(d, cx, cy, L, ang, col=LEAF):
    pts = []
    for k in range(21):
        u = k / 20
        w = 0.32 * L * math.sin(math.pi * u)
        pts.append((u * L, -w))
    pts += [(u * L, 0.32 * L * math.sin(math.pi * u)) for u in [k / 20 for k in range(20, -1, -1)]]
    P = [rot((cx + px, cy + py), (cx, cy), ang) for (px, py) in pts]
    d.polygon(P, fill=col)
    d.line([rot((cx, cy), (cx, cy), ang), rot((cx + L * 0.95, cy), (cx, cy), ang)], fill=VEIN, width=3)

def branch(d, t, y0=600):
    d.line([(-20, y0 + 30), (300, y0 + 4), (620, y0 - 6), (1100, y0 + 24)], fill=BRANCH_D, width=30, joint="curve")
    d.line([(-20, y0 + 26), (300, y0), (620, y0 - 10), (1100, y0 + 20)], fill=BRANCH, width=22, joint="curve")
    for k, (lx, la, ll) in enumerate(((120, -0.5, 190), (250, 0.6, 210), (720, -0.9, 200), (880, 0.4, 230), (980, -0.3, 170), (60, 0.9, 160))):
        sway = 0.06 * math.sin(t * 1.6 + k)
        leaf(d, lx, y0 + 6, ll, la + sway, LEAF if k % 2 else LEAF_D)

def ground(d, y0=1130):
    d.rectangle([0, y0, 1080, 1300], fill=GROUND)
    d.line([(0, y0), (1080, y0)], fill=GROUND_L, width=5)

def badge(d, xy, s, e, a=1.0):
    return WD.chip(d, xy, s, e, fill=WD.lerp(e["bottom"], (24, 14, 8), a), fg=MUTED, role="badge", a=a)

def clock(d, cx, cy, r, frac):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(30, 20, 14), outline=INK, width=5)
    if frac > 0:
        d.pieslice([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], -90, -90 + 360 * frac, fill=WD.lerp((30, 20, 14), RED, 0.55))
    a = math.radians(-90 + 360 * frac)
    d.line([(cx, cy), (cx + (r - 18) * math.cos(a), cy + (r - 18) * math.sin(a))], fill=INK, width=6)
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=INK)

def lying_apple(d, cx, cy, s, rotness=0.0, seed=1):
    """An apple on its side (fallen), browning with spots as rotness goes 0 -> 1."""
    col = WD.lerp(APPLE, ROT, rotness)
    pts = [rot(p, (cx, cy), -math.pi / 2) for p in apple_pts(cx, cy - 90 * s, s)]
    pts = [(px - 0 * s, py) for (px, py) in pts]
    d.polygon(pts, fill=col)
    rnd = random.Random(seed)
    for k in range(7):
        r = (8 + rnd.random() * 14) * s * WD.clamp(rotness * 1.6 - k * 0.12)
        if r > 1:
            ox = cx - 70 * s + rnd.random() * 150 * s; oy = cy - 30 * s + rnd.random() * 50 * s
            d.ellipse([ox - r, oy - r * 0.8, ox + r, oy + r * 0.8], fill=ROT_SP)
    return col


# ---------------- scenes ----------------
def cg_hook(img, d, t, p, ctx):
    """Frame 0 after the cover: a branch with swaying leaves; a big cashew hangs and swings, the nut glowing yellow.
    On 'little hook' a label names the nut; on 'stores' a chip asks why the fruit never reaches stores."""
    e = ctx["env"]
    branch(d, t, 600)
    ang = 0.07 * math.sin(t * 1.9)
    c = cashew(img, ImageDraw.Draw(img), 540, 640, 1.95, ang, nut_glow=0.6 + 0.4 * WD.seg(t, p.get("nut_at", 1.5), p.get("nut_at", 1.5) + 0.4), e=e)
    d = ImageDraw.Draw(img)
    # two smaller cashews further back
    cashew(img, d, 200, 618, 0.8, 0.05 * math.sin(t * 2.2 + 1), apple=APPLE_SH, e=e)
    cashew(img, d, 880, 628, 0.9, 0.05 * math.sin(t * 2.0 + 2), apple=(236, 186, 64), e=e)
    d = ImageDraw.Draw(img)
    WD.label(d, "the nut", (c["nut"][0] + 40, c["nut"][1] - 30), (760, 1150), e, role="label", color=Y, a=WD.seg(t, p.get("nut_at", 1.5), p.get("nut_at", 1.5) + 0.4), maxw=260)
    a = WD.ease_out(WD.seg(t, p.get("q_at", 3.0), p.get("q_at", 3.0) + 0.4))
    if a > 0.02:
        WD.chip(d, (540, 1205), "the fruit: why not in stores?", e, fill=Y, fg=NAVY, role="label", a=a)
    badge(d, (540, 540), "ILLUSTRATION", e)
    z = 1.0 + 0.05 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 540, 1205)

def cg_anatomy(img, d, t, p, ctx):
    """Build-up: the cashew close up. Label 'CASHEW APPLE'; on 'swollen stalk' the original stalk shows dashed inside
    the apple and arrows push outward (the stalk swelled); on 'true fruit' the nut glows and is labeled. Size note
    apple ~8-10x the nut, ICAR source."""
    e = ctx["env"]
    d.line([(-20, 590), (500, 570), (1100, 600)], fill=BRANCH, width=22, joint="curve")
    leaf(d, 700, 584, 220, -0.4 + 0.04 * math.sin(t * 1.5), LEAF_D)
    sw = p.get("swell_at", 1.6); tf = p.get("true_at", 3.2)
    g = WD.seg(t, sw, sw + 0.5)
    swell = 0.5 + 0.5 * math.sin((t - sw) * 5) if t > sw else 0
    c = cashew(img, d, 360, 640, 2.1, 0.0, nut_glow=WD.seg(t, tf, tf + 0.4), e=e, stalk_ghost=g, swell=swell * g)
    d = ImageDraw.Draw(img)
    WD.label(d, "CASHEW APPLE", (c["apple_mid"][0] - 10, c["apple_mid"][1] - 60), (590, 750), e, role="label", color=INK, a=WD.seg(t, 0.1, 0.5), maxw=330)
    WD.T(d, (604, 808), "a swollen stalk", "small", INK, "lm", maxw=330, a=g)
    a = WD.seg(t, tf, tf + 0.4)
    WD.label(d, "TRUE FRUIT: the nut", (c["nut"][0] + 30, c["nut"][1] - 40), (590, 1060), e, role="label", color=Y, a=a, maxw=320)
    a2 = WD.ease_out(WD.seg(t, tf + 0.6, tf + 1.0))
    if a2 > 0.02:
        WD.T(d, (540, 1205), "apple: about 8-10x the nut's size", "small", INK, "mm", maxw=780, a=a2)
        WD.T(d, (540, 1250), "Source: ICAR-Directorate of Cashew Research, 2020", "source", MUTED, "mm", maxw=800, a=a2)
    badge(d, (540, 540), "ILLUSTRATION", e)
    return img

def cg_spoil(img, d, t, p, ctx):
    """The fallen apple on the ground at room temperature; a 24-hour clock sweeps while the apple browns and spots
    spread. Chip on 'spoil': starts to spoil within ~1 day."""
    e = ctx["env"]
    ground(d, 1080)
    u = WD.ease_io(WD.seg(t, 0.3, p["_dur"] - 0.4))
    lying_apple(d, 470, 1020, 1.7, rotness=u, seed=3)
    # the nut is gone (picked): small yellow outline where it was
    clock(d, 830, 760, 92, u)
    WD.T(d, (830, 880), "24 h", "small", INK, "mm", maxw=200)
    WD.T(d, (830, 925), "room temperature", "small", MUTED, "mm", maxw=320)
    a = WD.ease_out(WD.seg(t, p.get("spoil_at", 2.0), p.get("spoil_at", 2.0) + 0.4))
    if a > 0.02:
        WD.chip(d, (540, 1200), "starts spoiling within ~1 day", e, fill=RED, fg=WHITE, role="label", a=a)
        WD.T(d, (540, 1256), "Sources: Morton, Fruits of Warm Climates · UF/IFAS", "source", MUTED, "mm", maxw=800, a=a)
    badge(d, (540, 540), "ILLUSTRATION", e)
    return img

def juice_glass(d, cx, cy, a, e):
    col = WD.lerp(e["bottom"], GLASS, a); fill = WD.lerp(e["bottom"], (240, 170, 60), a)
    d.polygon([(cx - 55, cy - 120), (cx + 55, cy - 120), (cx + 42, cy + 60), (cx - 42, cy + 60)], fill=WD.lerp(e["bottom"], (60, 44, 34), a), outline=col)
    d.polygon([(cx - 50, cy - 80), (cx + 50, cy - 80), (cx + 42, cy + 56), (cx - 42, cy + 56)], fill=fill)
    d.line([(cx + 20, cy - 160), (cx + 6, cy - 60)], fill=WD.lerp(e["bottom"], RED, a), width=8)

def cg_waste(img, d, t, p, ctx):
    """Where it grows: a glass of cashew-apple juice and a bitten apple ('eaten or juiced locally'); then an exact
    row of 10 apples, 8 go dark on 'waste' (~80 % discarded each year; Osei et al. 2025 review)."""
    e = ctx["env"]
    a = WD.ease_out(WD.seg(t, 0.1, 0.5))
    juice_glass(d, 330, 820, a, e)
    if a > 0.02:
        cashew(img, d, 700, 640, 1.2, 0.2, apple_a=a, e=e, nut=WD.lerp(e["bottom"], Y, a))
        d = ImageDraw.Draw(img)
        WD.T(d, (540, 1000), "eaten or juiced where it grows", "label", INK, "mm", maxw=820, a=a)
    w = p.get("waste_at", 2.2)
    b = WD.ease_out(WD.seg(t, w - 0.6, w - 0.2))
    if b > 0.02:
        for i in range(10):
            cx = 144 + i * 88; cy = 1100
            rn = WD.seg(t, w + 0.06 * i, w + 0.06 * i + 0.35) if i < 8 else 0.0
            pts = apple_pts(cx, cy - 40, 0.42)
            d.polygon(pts, fill=WD.lerp(e["bottom"], WD.lerp(APPLE, ROT, rn), b))
        c = WD.ease_out(WD.seg(t, w + 0.4, w + 0.8))
        if c > 0.02:
            WD.chip(d, (540, 1200), "~80% discarded each year", e, fill=RED, fg=WHITE, role="label", a=c)
            WD.T(d, (540, 1256), "Source: Osei et al., Food Sci & Nutr 2025 (review)", "source", MUTED, "mm", maxw=820, a=c)
    badge(d, (540, 540), "WHERE CASHEWS GROW", e)
    return img

def shell_section(img, d, cx, cy, R, reveal=1.0, t=0.0, pulse=0.0):
    """Cross-section of the nut as nested kidney arcs: two-walled shell with a honeycomb oil layer, then the kernel."""
    a0, a1 = 8, 172
    arc = nut_arc(cx, cy, R, a0, a1, 40)
    n = max(2, int(len(arc) * reveal))
    fat_curve(d, arc, 2 * R * 0.62, SHELL_D)
    fat_curve(d, arc, 2 * R * 0.56, SHELL)
    if reveal > 0.02:
        part = arc[:n]
        fat_curve(d, part, 2 * R * 0.46, OIL_D)
        for k in range(n):
            ang = math.radians(a0 + (a1 - a0) * k / 40)
            for off in (-0.36, 0.36):
                qx = cx + (R + off * R) * math.cos(ang); qy = cy + (R + off * R) * math.sin(ang)
                rr = R * 0.075 * (1 + 0.2 * pulse)
                d.ellipse([qx - rr, qy - rr, qx + rr, qy + rr], fill=WD.lerp(OIL, (214, 132, 36), 0.35 + 0.5 * pulse), outline=OIL_D)
        fat_curve(d, part, 2 * R * 0.26, (210, 196, 160))
        fat_curve(d, part, 2 * R * 0.21, Y)
    return arc

def poison_ivy(d, cx, cy, s, a, e):
    col = WD.lerp(e["bottom"], LEAF, a)
    d.line([(cx, cy + 60 * s), (cx, cy)], fill=WD.lerp(e["bottom"], BRANCH, a), width=max(3, int(6 * s)))
    leaf(d, cx, cy, 70 * s, -math.pi / 2, col)
    leaf(d, cx, cy + 6 * s, 58 * s, -math.pi + 0.35, col)
    leaf(d, cx, cy + 6 * s, 58 * s, -0.35, col)

def cg_shell(img, d, t, p, ctx):
    """Central cutaway: a big nut cross-section is revealed layer by layer: outer shell, a honeycomb layer of caustic
    oil (cells pulse on 'caustic oil'), inner shell, the yellow C-shaped kernel. On 'poison ivy' a three-leaf
    poison-ivy sprig and chip: same plant family as poison ivy."""
    e = ctx["env"]
    rv = WD.ease_io(WD.seg(t, 0.3, max(0.9, p.get("oil_at", 1.6))))
    oil = p.get("oil_at", 1.6)
    pulse = 0.5 + 0.5 * math.sin((t - oil) * 6) if t > oil else 0.0
    cx, cy, R = 540, 760, 175
    shell_section(img, d, cx, cy, R, rv, t, pulse)
    a1 = WD.seg(t, 0.4, 0.8)
    WD.label(d, "two-walled shell", (cx - R * 1.1, cy + 40), (400, 650), e, role="small", color=INK, a=a1, maxw=300)
    a2 = WD.seg(t, oil, oil + 0.4)
    WD.label(d, "caustic oil cells", (cx - R * 0.5, cy + R * 1.25), (600, 1110), e, role="small", color=(236, 160, 70), a=a2, maxw=300)
    WD.label(d, "kernel", (cx + R * 0.55, cy + R * 0.85), (790, 1010), e, role="small", color=Y, a=WD.seg(t, oil + 0.3, oil + 0.7), maxw=130)
    pv = p.get("ivy_at", 3.2)
    b = WD.ease_out(WD.seg(t, pv, pv + 0.4))
    if b > 0.02:
        poison_ivy(d, 180, 1000, 1.3, b, e)
        WD.chip(d, (540, 1185), "same plant family as poison ivy", e, fill=Y, fg=NAVY, role="label", a=b)
        WD.T(d, (540, 1242), "Sources: UF/IFAS Extension · CDC MMWR 1983", "source", MUTED, "mm", maxw=800, a=b)
    badge(d, (540, 540), "CASHEW NUT · CUTAWAY · SIMPLIFIED", e)
    return img

def cg_roast(img, d, t, p, ctx):
    """Roasting: in-shell nuts tumble in a drum over flames; oil droplets fly off (label: most oil driven off). On
    'before shelling' one nut cracks open and the clean yellow kernel lifts out."""
    e = ctx["env"]
    cx, cy, R = 420, 860, 210
    d.ellipse([cx - R - 14, cy - R - 14, cx + R + 14, cy + R + 14], fill=(54, 40, 32), outline=MUTED, width=6)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(34, 24, 18))
    for k in range(8):   # drum ribs rotate
        ang = t * 2.2 + k * math.pi / 4
        d.line([(cx + R * 0.86 * math.cos(ang), cy + R * 0.86 * math.sin(ang)), (cx + R * math.cos(ang), cy + R * math.sin(ang))], fill=MUTED, width=6)
    rnd = random.Random(5)
    for k in range(9):   # tumbling in-shell nuts
        ang = t * 2.2 + k * 0.42 + 1.4
        rr = R * (0.45 + 0.25 * (k % 3) / 2)
        nx = cx + rr * math.cos(ang); ny = cy + rr * 0.8 * math.sin(ang) + 40
        fat_curve(d, nut_arc(nx, ny, 22, 30 * k, 140 + 30 * k, 10), 26, SHELL)
    for k in range(5):   # flames
        fx = cx - 160 + k * 80; fl = 40 + 14 * math.sin(t * 9 + k)
        d.polygon([(fx - 26, cy + R + 70), (fx + 26, cy + R + 70), (fx, cy + R + 70 - fl - 30)], fill=(240, 140, 50))
        d.polygon([(fx - 12, cy + R + 70), (fx + 12, cy + R + 70), (fx, cy + R + 70 - fl * 0.6 - 12)], fill=Y)
    for k in range(6):   # oil droplets leaving
        u = (t * 0.7 + k / 6) % 1.0
        ox = cx + R * 0.6 + 40 + 220 * u; oy = cy - 120 - 160 * u + 30 * math.sin(k)
        rr = 14 * (1 - u)
        if rr > 2:
            d.ellipse([ox - rr, oy - rr * 1.3, ox + rr, oy + rr], fill=OIL)
    WD.label(d, "most oil driven off", (cx + R * 0.7, cy - R * 0.6), (720, 640), e, role="small", color=(236, 160, 70), a=WD.seg(t, 0.4, 0.8), maxw=300)
    sh = p.get("shell_at", 2.4)
    c = WD.ease_out(WD.seg(t, sh, sh + 0.6))
    if c > 0.02:
        bx, by = 830, 1010
        # two shell halves separating, kernel rising
        fat_curve(d, nut_arc(bx - 30 * c, by + 10, 52, 100, 200, 10), 40, SHELL)
        fat_curve(d, nut_arc(bx + 30 * c, by + 10, 52, -20, 80, 10), 40, SHELL)
        WD.glow(img, bx, by - 60 * c, 60, Y, int(100 * c)); d = ImageDraw.Draw(img)
        fat_curve(d, nut_arc(bx, by - 60 * c, 34, 28, 172, 14), 30, Y)
        WD.T(d, (bx, by + 140), "then shelled", "small", INK, "mm", maxw=260, a=c)
    WD.T(d, (540, 1250), "Source: UF/IFAS Extension", "source", MUTED, "mm", maxw=820)
    badge(d, (540, 540), "PROCESSING · SIMPLIFIED", e)
    return img

def cg_case(img, d, t, p, ctx):
    """Case file 1982: a paper card slides in: PENNSYLVANIA · 1982, a bag of cashew pieces with shell bits, a red
    stamp 'poison-ivy-like rash' and '54 of 274 who ate them', source CDC MMWR (Mar 11, 1983)."""
    e = ctx["env"]
    u = WD.ease_out(WD.seg(t, 0.0, 0.5))
    x0 = 1100 - 560 * u
    card = [x0 - 380, 640, x0 + 380, 1160]
    WD.shadow(img, lambda m: m.rounded_rectangle(card, radius=26, fill=255), offset=(0, 16), blur=20, alpha=120)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(card, radius=26, fill=(236, 226, 206))
    WD.T(d, (x0, 700), "CASE FILE · PENNSYLVANIA · 1982", "small", (70, 50, 36), "mm", maxw=700)
    # bag of cashew pieces
    bx, by = x0 - 170, 900
    d.polygon([(bx - 100, by - 120), (bx + 100, by - 120), (bx + 120, by + 130), (bx - 120, by + 130)], fill=(196, 176, 140), outline=(120, 100, 76))
    rnd = random.Random(9)
    for k in range(12):
        px = bx - 80 + rnd.random() * 160; py = by - 80 + rnd.random() * 190
        if k in (3, 8):
            d.polygon([(px, py), (px + 22, py + 6), (px + 8, py + 22)], fill=(60, 50, 40))   # shell bit
        else:
            fat_curve(d, nut_arc(px, py, 12, -10 + 40 * k, 160 + 40 * k, 8), 12, Y)
    WD.label(d, "shell bits", (bx + 12, by + 50), (x0 + 60, 830), e, role="small", color=(70, 50, 36), a=WD.seg(t, 0.6, 1.0), maxw=280, dot=True)
    st = p.get("rash_at", 2.0)
    a = WD.ease_out(WD.seg(t, st, st + 0.3))
    if a > 0.02:
        WD.chip(d, (x0 + 120, 980), "poison-ivy-like rash", e, fill=RED, fg=WHITE, role="label", a=a)
        WD.T(d, (x0 + 120, 1050), "54 of 274 who ate them", "small", (70, 50, 36), "mm", maxw=460, a=a)
    WD.T(d, (540, 1235), "Source: CDC MMWR, Mar 11, 1983", "source", MUTED, "mm", maxw=800, a=u)
    return img

def ship(d, x, y, s, e):
    d.polygon([(x - 120 * s, y), (x + 140 * s, y), (x + 100 * s, y + 46 * s), (x - 100 * s, y + 46 * s)], fill=HULL)
    for k in range(4):
        d.rectangle([x - 90 * s + k * 52 * s, y - 40 * s, x - 50 * s + k * 52 * s, y], fill=[(196, 90, 60), (70, 120, 170), Y, (90, 150, 100)][k])
    d.rectangle([x + 90 * s, y - 70 * s, x + 120 * s, y], fill=(220, 224, 230))

def cg_payoff(img, d, t, p, ctx):
    """Two worlds. Top: the raw nut, still in its shell, rides a container ship across the ocean ('can travel in its
    shell'). Bottom: the cashew apple lies where it fell and darkens ('stays where it fell'). Slow push in."""
    e = ctx["env"]
    # top world: ocean
    d.rectangle([0, 600, 1080, 920], fill=WATER)
    for k in range(6):
        yy = 700 + k * 36; xx = (k * 170 + t * 60) % 1200 - 100
        d.line([(xx, yy), (xx + 120, yy)], fill=WATER_L, width=3)
    sx = 260 + 140 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    ship(d, sx, 820, 1.4, e)
    WD.glow(img, sx + 10, 740, 46, Y, 90); d = ImageDraw.Draw(img)
    fat_curve(d, nut_arc(sx + 10, 728, 24, 28, 172, 12), 22, Y)
    WD.T(d, (780, 650), "the nut: travels in its shell", "small", INK, "mm", maxw=520)
    # divider
    d.line([(60, 945), (1020, 945)], fill=MUTED, width=3)
    # bottom world: ground
    d.rectangle([0, 970, 1080, 1300], fill=GROUND)
    lying_apple(d, 520, 1120, 1.3, rotness=0.25 + 0.6 * WD.seg(t, 0.5, p["_dur"]), seed=6)
    WD.T(d, (540, 1212), "the fruit: stays where it fell", "small", INK, "mm", maxw=620)
    a = WD.ease_out(WD.seg(t, 0.3, 0.7))
    if a > 0.02:
        WD.T(d, (540, 1262), "Most African cashews are exported raw · UNCTAD 2021", "source", MUTED, "mm", maxw=860, a=a)
    z = 1.0 + 0.04 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 540, 950)


# ---------------- cover ----------------
def cg_cover(img, d, t, p, ctx):
    """Cover (macro_closeup): one huge cashew hanging from a leafy branch, apple glossy red-orange, the nut glowing."""
    e = ctx["env"]
    d.line([(-20, 860), (500, 830), (1100, 870)], fill=BRANCH_D, width=40, joint="curve")
    d.line([(-20, 852), (500, 822), (1100, 862)], fill=BRANCH, width=30, joint="curve")
    for (lx, la, ll, c) in ((90, -0.6, 260, LEAF_D), (230, 0.5, 280, LEAF), (760, -0.8, 270, LEAF), (900, 0.45, 300, LEAF_D)):
        leaf(d, lx, 850, ll, la, c)
    cashew(img, d, 540, 880, 2.6, 0.04, nut_glow=1.0, e=e)
    return img
