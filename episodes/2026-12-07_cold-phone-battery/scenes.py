"""Custom scenes · Why does your phone battery die in the cold? (v4, CONSEQUENCE_UNFOLDING / COUNTERFACTUAL_MODEL + SYSTEM_CUTAWAY)

A phone shows 30% in falling snow, the thermometer drops, the screen goes black (example: He et al. 2019 recorded a
phone at -15 C shutting off while showing 30%). X-ray: the battery still holds its charge. Central sequence: a
simplified cutaway of a lithium-ion cell (anode, liquid electrolyte with a separator, cathode) with yellow
lithium ions crossing while electrons run through the outside wire; then ONE condition changes: the temperature dial
drops below Apple's 0-35 C design range, the liquid ices over, the ions slow, the resistance gauge climbs. An
illustrative voltage trace: warm stays above the phone's minimum, cold sags below it on a power spike -> OFF.
Warm-up: the ions speed up again (Apple: battery life returns to normal). Payoff: the ions as a traffic jam that
starts moving: the 30% was there the whole time.
Yellow = the lithium ions / the charge (the thing to track). Everything code-drawn and generic. Environment: cold_snap.
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (185, 211, 228); WHITE = (255, 255, 255)
BODY = (26, 30, 38); BODY_HI = (60, 68, 82); SCREEN = (16, 44, 70); SCREEN_HI = (40, 92, 130); DARKSCR = (8, 10, 14)
ICE = (190, 228, 246); ICE_D = (120, 176, 206); LIQ = (40, 110, 170); LIQ_COLD = (150, 196, 222)
ANODE = (58, 62, 72); ANODE_L = (96, 102, 116); CATH = (150, 92, 80); CATH_L = (190, 128, 110)
RED = (232, 88, 70); GREEN = (110, 200, 150); WARM = (255, 170, 90)


# ---------------- shared drawing ----------------
def snow(img, t, n=70, seed=3, a=1.0, speed=1.0):
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for k in range(n):
        x0 = rnd.uniform(0, 1080); y0 = rnd.uniform(0, 1920); r = rnd.choice([3, 4, 5, 6]); v = rnd.uniform(60, 140) * speed
        x = (x0 + 30 * math.sin(t * 0.9 + k)) % 1080
        y = (y0 + v * t) % 1920
        c = WD.lerp(NAVY, WHITE, 0.55 * a + 0.2 * (r / 6) * a)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return d

def flake(d, cx, cy, r, col, w=3):
    for k in range(6):
        ang = math.radians(60 * k + 15)
        x1, y1 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        d.line([(cx, cy), (x1, y1)], fill=col, width=w)
        for s in (0.55,):
            bx, by = cx + r * s * math.cos(ang), cy + r * s * math.sin(ang)
            for sg in (-1, 1):
                a2 = ang + sg * math.radians(40)
                d.line([(bx, by), (bx + r * 0.3 * math.cos(a2), by + r * 0.3 * math.sin(a2))], fill=col, width=max(2, w - 1))

def battery_icon(d, cx, cy, w, h, frac, fill=Y, outline=INK, a=1.0, bg=SCREEN):
    ol = WD.lerp(bg, outline, a); fc = WD.lerp(bg, fill, a)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h * 0.22, outline=ol, width=max(4, int(h * 0.08)))
    d.rounded_rectangle([cx + w / 2, cy - h * 0.2, cx + w / 2 + h * 0.14, cy + h * 0.2], radius=4, fill=ol)
    pad = h * 0.14
    if frac > 0.005:
        d.rounded_rectangle([cx - w / 2 + pad, cy - h / 2 + pad, cx - w / 2 + pad + (w - 2 * pad) * frac, cy + h / 2 - pad], radius=h * 0.1, fill=fc)

def phone(img, cx, cy, w, h, screen_on=1.0, pct=30, frost=0.0, tilt=0.0, show_pct=True, xray=0.0):
    """A generic phone. screen_on 0 -> black screen. xray 1 -> translucent body with the battery pack visible."""
    def body(m):
        m.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=w * 0.16, fill=255)
    WD.shadow(img, body, offset=(0, 22), blur=26, alpha=130)
    d = ImageDraw.Draw(img)
    bc = WD.lerp(BODY, (40, 70, 96), xray)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=w * 0.16, fill=bc, outline=BODY_HI, width=5)
    m = w * 0.06
    scr = [cx - w / 2 + m, cy - h / 2 + m, cx + w / 2 - m, cy + h / 2 - m]
    sc = WD.lerp(DARKSCR, SCREEN, screen_on)
    if xray > 0.02:
        sc = WD.lerp(sc, (30, 62, 88), xray)
    d.rounded_rectangle(scr, radius=w * 0.12, fill=sc)
    if screen_on > 0.02 and xray < 0.5:
        d.rounded_rectangle([scr[0], scr[1], scr[2], scr[1] + (scr[3] - scr[1]) * 0.45], radius=w * 0.12, fill=WD.lerp(sc, SCREEN_HI, 0.35 * screen_on))
        bw = w * 0.52; bh = bw * 0.42
        battery_icon(d, cx - bh * 0.07, cy - h * 0.04, bw, bh, pct / 100, a=screen_on, bg=sc)
        if show_pct:
            WD.T(d, (cx, cy + h * 0.17), f"{pct}%", "value", WD.lerp(sc, Y, screen_on), "mm", maxw=w * 0.9, size=int(w * 0.30))
    d.rounded_rectangle([cx - w * 0.14, cy - h / 2 + m * 0.45, cx + w * 0.14, cy - h / 2 + m * 0.45 + 14], radius=7, fill=(10, 12, 16))
    if frost > 0.02:   # ice creeping in from the corners
        rnd = random.Random(11)
        for k in range(int(26 * frost)):
            corner = k % 4
            fx = cx + (-1 if corner in (0, 3) else 1) * (w / 2 - rnd.uniform(10, w * 0.32))
            fy = cy + (-1 if corner < 2 else 1) * (h / 2 - rnd.uniform(10, h * 0.20))
            flake(d, fx, fy, rnd.uniform(12, 26) * (0.6 + 0.4 * frost), WD.lerp(sc, ICE, 0.85), 3)
    return dict(screen=scr)

def thermometer(img, d, x, top, bot, temp, e, band=True, labels=True, a=1.0):
    """Vertical thermometer, scale -20..40 C mapped bot..top. Band = Apple's 0-35 C design range."""
    def ty(c):
        return bot - (c + 20) / 60 * (bot - top)
    d.rounded_rectangle([x - 22, top - 20, x + 22, bot + 10], radius=22, fill=(30, 52, 72), outline=MUTED, width=4)
    if band:
        d.rectangle([x - 34, ty(35), x - 26, ty(0)], fill=GREEN)
    col = WD.lerp(ICE_D, RED, WD.clamp((temp + 15) / 37))
    d.ellipse([x - 40, bot - 10, x + 40, bot + 70], fill=col, outline=MUTED, width=4)
    d.rounded_rectangle([x - 11, ty(temp), x + 11, bot + 20], radius=10, fill=col)
    if labels:
        for c in (35, 0, -15):
            d.line([(x + 22, ty(c)), (x + 38, ty(c))], fill=MUTED, width=3)
        WD.T(d, (x + 46, ty(35)), "35°", "small", MUTED, "lm", maxw=120, size=34)
        WD.T(d, (x + 46, ty(0)), "0°", "small", MUTED, "lm", maxw=120, size=34)
    return ty

def readout(d, xy, temp, e, a=1.0):
    s = ("−" if temp < -0.5 else "") + f"{abs(round(temp)):d} °C"
    WD.chip(d, xy, s, e, fill=(232, 244, 252) if temp < 0 else (255, 214, 170), fg=NAVY, role="label", a=a)

# ---------------- the cell cutaway (central sequence) ----------------
CX0, CX1, CY0, CY1 = 250, 910, 600, 1060      # cell box
AN1, CA0, SEP = 410, 750, 580                 # anode right edge, cathode left edge, separator x

def cell(img, d, t, cold=0.0, ion_speed=1.0, e=None, wire=True, ions_n=16, jam=0.0, label_a=1.0, flow_t=None):
    """Simplified Li-ion cell. cold 0..1 tints the liquid icy; ion_speed scales motion; jam packs ions together."""
    d.rounded_rectangle([CX0 - 10, CY0 - 10, CX1 + 10, CY1 + 10], radius=30, fill=(18, 34, 48), outline=MUTED, width=4)
    # anode: layers
    d.rectangle([CX0, CY0, AN1, CY1], fill=ANODE)
    for k in range(12):
        yy = CY0 + 20 + k * (CY1 - CY0 - 40) / 11
        d.line([(CX0 + 14, yy), (AN1 - 14, yy)], fill=ANODE_L, width=6)
    # cathode: layered oxide
    d.rectangle([CA0, CY0, CX1, CY1], fill=CATH)
    for k in range(8):
        for j in range(4):
            px = CA0 + 24 + j * 38 + (k % 2) * 18; py = CY0 + 30 + k * 56
            d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=CATH_L)
    # electrolyte
    lc = WD.lerp(LIQ, LIQ_COLD, cold)
    d.rectangle([AN1, CY0, CA0, CY1], fill=lc)
    for k in range(9):   # liquid shimmer / ice streaks
        yy = CY0 + 30 + k * 50
        off = 40 * math.sin(t * 2.0 * (1 - 0.8 * cold) + k)
        d.line([(AN1 + 20 + off, yy), (AN1 + 90 + off, yy)], fill=WD.lerp(lc, WHITE, 0.18 + 0.25 * cold), width=4)
    if cold > 0.05:
        rnd = random.Random(5)
        for k in range(int(18 * cold)):
            flake(d, rnd.uniform(AN1 + 20, CA0 - 20), rnd.uniform(CY0 + 20, CY1 - 20), rnd.uniform(10, 20), WD.lerp(lc, WHITE, 0.7), 3)
    # separator (dashed)
    for yy in range(CY0, CY1, 34):
        d.line([(SEP, yy), (SEP, yy + 18)], fill=WD.lerp(lc, WHITE, 0.75), width=5)
    # ions: travel anode -> cathode through the liquid
    rnd = random.Random(2)
    ft = t if flow_t is None else flow_t
    pos = []
    for k in range(ions_n):
        lane = CY0 + 40 + (k * 37) % (CY1 - CY0 - 80)
        ph = rnd.random()
        u = (ph + 0.22 * ft) % 1.0
        if jam > 0:
            u = WD.lerp(u, 0.30 + 0.30 * (k % 6) / 6 + 0.02 * math.sin(ft + k), jam)
        x = AN1 + 18 + u * (CA0 - AN1 - 36)
        pos.append((x, lane))
        r = 16
        d.ellipse([x - r, lane - r, x + r, lane + r], fill=Y, outline=(120, 90, 0), width=2)
    # outside wire with electrons (white) anode -> load -> cathode
    if wire:
        wy = 1150
        d.line([((CX0 + AN1) / 2, CY1 + 10), ((CX0 + AN1) / 2, wy), ((CA0 + CX1) / 2, wy), ((CA0 + CX1) / 2, CY1 + 10)], fill=MUTED, width=8, joint="curve")
        lx = (CX0 + CX1) / 2
        d.rounded_rectangle([lx - 46, wy - 70, lx + 46, wy + 70], radius=16, fill=BODY, outline=BODY_HI, width=4)
        d.rounded_rectangle([lx - 36, wy - 60, lx + 36, wy + 60], radius=12, fill=WD.lerp(DARKSCR, SCREEN_HI, WD.clamp(ion_speed)))
        pts = [((CX0 + AN1) / 2, CY1 + 10), ((CX0 + AN1) / 2, wy), ((CA0 + CX1) / 2, wy), ((CA0 + CX1) / 2, CY1 + 10)]
        for k in range(7):
            u = (k / 7 + 0.18 * ft) % 1.0
            px, py = WD.path_at(pts, u)
            if abs(px - lx) < 50 and abs(py - wy) < 72:
                continue
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=WHITE)
    if label_a > 0.02:
        WD.T(d, ((CX0 + AN1) / 2, CY0 + 36), "ANODE", "small", INK, "mm", maxw=150, a=label_a, size=30)
        WD.T(d, ((CA0 + CX1) / 2, CY0 + 36), "CATHODE", "small", INK, "mm", maxw=150, a=label_a, size=30)
    return pos

def gauge(d, cx, cy, frac, title, e, a=1.0):
    """Horizontal gauge low -> high with a moving marker."""
    x0, x1 = cx - 300, cx + 300
    d.rounded_rectangle([x0, cy - 16, x1, cy + 16], radius=16, fill=(30, 52, 72), outline=MUTED, width=3)
    d.rounded_rectangle([x0 + 4, cy - 12, x0 + 4 + (x1 - x0 - 8) * WD.clamp(frac), cy + 12], radius=12, fill=WD.lerp(GREEN, RED, frac))
    WD.T(d, (x0, cy - 48), title, "small", INK, "lm", maxw=400, a=a, size=34)
    WD.T(d, (x0, cy + 46), "low", "small", MUTED, "lm", maxw=120, a=a, size=28)
    WD.T(d, (x1, cy + 46), "high", "small", MUTED, "rm", maxw=120, a=a, size=28)

def badge(d, xy, s, e, a=1.0):
    WD.chip(d, xy, s, e, fill=(232, 244, 252), fg=NAVY, role="small", a=a)


# ---------------- scenes ----------------
def cb_hook(img, d, t, p, ctx):
    """Frame 0 after the cover: snow falls on a phone showing 30%; the thermometer drops to -15 C; on 'dies' the
    screen goes black."""
    e = ctx["env"]
    snow(img, t, 60)
    die = p.get("die_at", 3.0)
    temp = WD.lerp(18, -15, WD.ease_io(WD.seg(t, 0.4, max(0.9, die - 0.3))))
    on = 1 - WD.ease_out(WD.seg(t, die, die + 0.25))
    sh = 6 * math.sin(t * 40) * WD.seg(t, die - 0.2, die) * (1 - WD.seg(t, die, die + 0.1))
    phone(img, 600 + sh, 870, 380, 700, on, 30, frost=WD.seg(t, 0.8, die))
    d = ImageDraw.Draw(img)
    thermometer(img, d, 170, 640, 1080, temp, e)
    readout(d, (190, 1215), temp, e)
    if on < 0.5:
        WD.T(d, (600, 870), "OFF", "label", (90, 100, 116), "mm", maxw=300, a=WD.seg(t, die + 0.2, die + 0.6))
    badge(d, (170, 560), "EXAMPLE", e)
    z = 1.0 + 0.05 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 600, 870)

def cb_xray(img, d, t, p, ctx):
    """X-ray: the dark phone turns translucent; inside, the battery pack still glows with its 30% charge.
    On 'hard to get out' ice crystals lock around the pack's terminal."""
    e = ctx["env"]
    snow(img, t, 30, a=0.6)
    xr = WD.ease_out(WD.seg(t, 0.2, 0.9))
    phone(img, 540, 860, 420, 760, 0.0, 30, xray=xr)
    d = ImageDraw.Draw(img)
    # battery pack inside
    bx0, by0, bx1, by1 = 400, 620, 680, 1110
    a = xr
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=WD.lerp((30, 62, 88), (44, 56, 70), a), outline=WD.lerp((30, 62, 88), INK, a), width=5)
    fill_top = by1 - (by1 - by0 - 24) * 0.30
    WD.glow(img, 540, (fill_top + by1) / 2, 150, Y, int(90 * a)); d = ImageDraw.Draw(img)
    d.rounded_rectangle([bx0 + 14, fill_top, bx1 - 14, by1 - 14], radius=18, fill=WD.lerp((30, 62, 88), Y, a))
    d.rounded_rectangle([510, by0 - 26, 570, by0], radius=8, fill=WD.lerp((30, 62, 88), INK, a))
    WD.label(d, "charge still stored", (bx1 - 30, (fill_top + by1) / 2), (330, 1080), e, role="small", color=Y, a=WD.seg(t, 0.9, 1.3), maxw=330)
    lk = p.get("lock_at", 3.0)
    la = WD.ease_out(WD.seg(t, lk, lk + 0.5))
    if la > 0.02:
        rnd = random.Random(4)
        for k in range(14):
            ang = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(40, 120)
            flake(d, 540 + rr * math.cos(ang) * 1.3, by0 + 10 + rr * math.sin(ang) * 0.6, 18 + 8 * la, WD.lerp(e["bottom"], ICE, la), 4)
        WD.label(d, "slow to come out", (470, by0 - 10), (340, 560), e, role="small", color=ICE, a=la, maxw=420)
    badge(d, (800, 560), "SIMPLIFIED", e, a=xr)
    WD.T(d, (540, 1262), "Charge recovers when warm · He et al. 2019 · Apple", "source", MUTED, "mm", maxw=900, a=xr)
    return img

def cb_cell(img, d, t, p, ctx):
    """Central cutaway: anode | liquid electrolyte with separator | cathode. Yellow lithium ions cross the liquid;
    electrons run through the outside wire and light the phone."""
    e = ctx["env"]
    u = WD.ease_out(WD.seg(t, 0.0, 0.5))
    pos = cell(img, d, t, cold=0.0, ion_speed=1.0, e=e, label_a=u)
    d = ImageDraw.Draw(img)
    la = WD.seg(t, p.get("ion_at", 1.0), p.get("ion_at", 1.0) + 0.4)
    ion = min(pos, key=lambda q: q[1])
    WD.label(d, "lithium ions", ion, (max(ion[0] + 60, 470), 540), e, role="label", color=Y, a=la, maxw=300)
    WD.T(d, ((AN1 + CA0) / 2, CY1 - 34), "LIQUID ELECTROLYTE", "small", INK, "mm", maxw=330, a=WD.seg(t, p.get("liq_at", 1.5), p.get("liq_at", 1.5) + 0.4), size=28)
    fa = WD.seg(t, p.get("flow_at", 3.0), p.get("flow_at", 3.0) + 0.4)
    if fa > 0.02:
        WD.T(d, (150, 1150), "electrons →", "small", INK, "mm", maxw=200, a=fa, size=30)
        WD.chip(d, (580, 1255), "ion flow = power", e, fill=Y, fg=NAVY, role="label", a=fa)
    badge(d, (250, 535), "SIMPLIFIED MODEL", e, a=u)
    return img

def cb_cold(img, d, t, p, ctx):
    """One condition changes: the thermometer drops from 22 C past 0 C (Apple's 0-35 C design range, green band) to
    -15 C. The liquid ices over and thickens, the ions slow to a crawl, the resistance gauge climbs."""
    e = ctx["env"]
    drop = p.get("drop_at", 0.3); slow = p.get("slow_at", 2.0); res = p.get("res_at", 3.0)
    ku = WD.ease_io(WD.seg(t, drop, drop + 1.6))
    temp = WD.lerp(22, -15, ku)
    cold = WD.ease_out(WD.seg(t, drop + 0.4, slow + 0.6))
    sp = 1.0 - 0.85 * WD.ease_out(WD.seg(t, slow - 0.3, slow + 0.8))
    # integrate ion motion so slowing doesn't jump
    ft = t if t < slow - 0.3 else (slow - 0.3) + (t - (slow - 0.3)) * (0.15 + 0.85 * (1 - WD.seg(t, slow - 0.3, slow + 0.8)) * 0.5)
    cell(img, d, t, cold=cold, ion_speed=sp, e=e, wire=False, flow_t=ft)
    d = ImageDraw.Draw(img)
    thermometer(img, d, 110, 640, 1010, temp, e)
    readout(d, (175, 1150), temp, e)
    WD.T(d, (110 + 0, 560), "Apple's range", "small", GREEN, "mm", maxw=220, size=28)
    ta = WD.seg(t, slow - 0.6, slow - 0.1)
    if ta > 0.02:
        WD.chip(d, ((AN1 + CA0) / 2, CY0 + 60), "liquid thickens", e, fill=(232, 244, 252), fg=NAVY, role="small", a=ta)
        WD.T(d, ((AN1 + CA0) / 2, CY1 - 34), "ions slow down", "small", NAVY, "mm", maxw=330, a=WD.seg(t, slow, slow + 0.4), size=30)
    ra = WD.seg(t, res - 0.2, res + 0.2)
    gauge(d, 600, 1170, 0.18 + 0.72 * WD.ease_out(WD.seg(t, res - 0.2, res + 1.0)), "INTERNAL RESISTANCE", e, a=1.0)
    badge(d, (760, 520), "SIMPLIFIED MODEL", e)
    WD.T(d, (540, 1262), "Apple: designed for 0–35 °C (32–95 °F) · Sun et al. 2023", "source", MUTED, "mm", maxw=900)
    return img

def cb_volt(img, d, t, p, ctx):
    """Illustrative voltage trace over time. Dashed red line = the phone's minimum voltage. Each power spike makes the
    voltage dip; the warm trace (white) stays above, the cold trace (yellow) starts lower and dips deeper; on
    'dips below' it crosses the line and the phone switches OFF."""
    e = ctx["env"]
    gx0, gx1, gy0, gy1 = 130, 900, 590, 1110
    d.rounded_rectangle([gx0 - 30, gy0 - 40, gx1 + 20, gy1 + 30], radius=26, fill=(14, 30, 44), outline=(60, 96, 124), width=3)
    d.line([(gx0, gy0), (gx0, gy1), (gx1, gy1)], fill=MUTED, width=4)
    WD.T(d, (gx0 + 10, gy0 + 6), "VOLTAGE", "small", MUTED, "lm", maxw=240, size=28)
    WD.T(d, (gx1, gy1 + 44 - 30), "time →", "small", MUTED, "rm", maxw=200, size=28)
    minv = 960
    for x in range(gx0, gx1, 30):
        d.line([(x, minv), (x + 16, minv)], fill=RED, width=5)
    WD.T(d, (gx0 + 20, minv + 34), "phone's minimum", "small", RED, "lm", maxw=360, size=30)
    spikes = [0.18, 0.40, 0.62, 0.84]
    def v(xu, base, depths):
        y = base + 6 * math.sin(xu * 40)
        for s, dp in zip(spikes, depths):
            y += dp * math.exp(-((xu - s) / 0.025) ** 2)
        return y
    off_at = p.get("off_at", 4.0)
    grow = WD.seg(t, 0.2, max(1.0, off_at))
    xmax = gx0 + (gx1 - gx0) * min(grow, 0.865)
    warm = [(x, v((x - gx0) / (gx1 - gx0), 700, (70, 70, 70, 70))) for x in range(gx0, int(xmax), 4)]
    coldp = [(x, v((x - gx0) / (gx1 - gx0), 790, (95, 115, 135, 215))) for x in range(gx0, int(xmax), 4)]
    if len(warm) > 1:
        d.line(warm, fill=(220, 228, 236), width=6)
        d.line(coldp, fill=Y, width=8)
        WD.T(d, (gx0 + 30, 650), "warm", "small", INK, "lm", maxw=200, size=30)
        WD.T(d, (gx0 + 30, 745), "cold", "small", Y, "lm", maxw=200, size=30)
    # power-demand ticks
    for s in spikes:
        sx = gx0 + (gx1 - gx0) * s
        if sx < xmax:
            d.polygon([(sx - 10, gy1 - 10), (sx + 4, gy1 - 40), (sx + 2, gy1 - 22), (sx + 12, gy1 - 22), (sx - 4, gy1 + 8), (sx - 2, gy1 - 10)], fill=Y)
    WD.T(d, (gx0 + 20, gy1 + 60 - 30 + 20), "bolt = phone asks for power", "small", MUTED, "lm", maxw=520, size=28)
    oa = WD.ease_out(WD.seg(t, off_at, off_at + 0.3))
    if oa > 0.02:
        sx = gx0 + (gx1 - gx0) * 0.84
        d.ellipse([sx - 34, minv + 10, sx + 34, minv + 78], outline=RED, width=6)
        WD.chip(d, (sx - 60, 620), "OFF", e, fill=RED, fg=WHITE, role="label", a=oa)
    badge(d, (420, 545 - 10), "ILLUSTRATIVE", e)
    WD.T(d, (540, 1235), "Source: He et al., ICCPS 2019", "source", MUTED, "mm", maxw=860)
    return img

def cb_warm(img, d, t, p, ctx):
    """Warm-up: indoor warm glow, the phone screen comes back on, an inset shows the ions flowing fast again."""
    e = ctx["env"]
    wa = WD.ease_out(WD.seg(t, 0.0, 1.2))
    g = Image.new("RGBA", (1080, 1920), WARM + (int(60 * wa),))
    img.paste(g, (0, 0), g); d = ImageDraw.Draw(img)
    snow(img, t, int(30 * (1 - wa)), a=0.5 * (1 - wa))
    on = WD.ease_out(WD.seg(t, p.get("on_at", 1.0), p.get("on_at", 1.0) + 0.4))
    phone(img, 650, 840, 330, 600, on, 30, frost=1 - wa, show_pct=False)
    d = ImageDraw.Draw(img)
    # inset: ions flowing again
    icx, icy, r = 250, 760, 140
    d.ellipse([icx - r, icy - r, icx + r, icy + r], fill=WD.lerp(LIQ_COLD, LIQ, wa), outline=INK, width=5)
    sp = 0.3 + 1.7 * wa
    for k in range(7):
        lane = icy - 90 + k * 30
        u = (k * 0.37 + 0.35 * t * sp) % 1.0
        x = icx - 120 + u * 240
        if (x - icx) ** 2 + (lane - icy) ** 2 < (r - 18) ** 2:
            d.ellipse([x - 13, lane - 13, x + 13, lane + 13], fill=Y)
    WD.T(d, (icx, icy + r + 40), "ions speed up", "small", INK, "mm", maxw=300, a=WD.seg(t, 0.8, 1.2), size=32)
    ra = WD.seg(t, p.get("apple_at", 2.5), p.get("apple_at", 2.5) + 0.4)
    if ra > 0.02:
        WD.chip(d, (560, 1200), "battery life back to normal", e, fill=Y, fg=NAVY, role="label", a=ra)
    WD.T(d, (540, 1268), "Source: Apple Support (iPhone and iPad in the cold)", "source", MUTED, "mm", maxw=940)
    return img

def cb_payoff(img, d, t, p, ctx):
    """Image to remember: the lithium ions as a traffic jam in an icy channel; the ice melts and the jam moves.
    The 30% battery bar above: it was there the whole time."""
    e = ctx["env"]
    mv = p.get("move_at", 2.0)
    thaw = WD.ease_io(WD.seg(t, mv, mv + 1.2))
    y0, y1 = 730, 1090
    d.rounded_rectangle([80, y0, 920, y1], radius=44, fill=WD.lerp(LIQ_COLD, LIQ, thaw), outline=INK, width=6)
    for k in range(4):
        yy = y0 + 45 + k * 90
        for x in range(110, 900, 80):
            d.line([(x, yy + 45), (x + 38, yy + 45)], fill=WD.lerp(LIQ_COLD, LIQ, 0.5 + 0.5 * thaw), width=4)
    move = 300 * WD.seg(t, mv, p["_dur"]) ** 1.2 * thaw
    f = DZ.F(28, "Black")
    for lane in range(3):
        yy = y0 + 90 + lane * 90
        for k in range(9):
            x = 150 + k * 84 + lane * 26 + move * (1 + 0.12 * lane)
            x = 125 + (x - 125) % 760
            d.rounded_rectangle([x - 34, yy - 26, x + 34, yy + 26], radius=16, fill=Y, outline=(120, 90, 0), width=3)
            d.text((x, yy), "Li+", font=f, fill=NAVY, anchor="mm")
    if thaw < 0.95:
        rnd = random.Random(8)
        for k in range(14):
            flake(d, rnd.uniform(120, 880), rnd.uniform(y0 + 25, y1 - 25), 22, WD.lerp(WHITE, LIQ, thaw), 4)
    battery_icon(d, 480, 600, 360, 140, 0.30, bg=e["top"])
    WD.T(d, (720, 600), "30%", "value", Y, "lm", maxw=240, size=96)
    WD.label(d, "lithium ions", (200, y0 + 270), (200, 1170), e, role="small", color=INK, maxw=300)
    snow(img, t, int(20 * (1 - thaw)), a=0.4)
    return img

def cb_cover(img, d, t, p, ctx):
    """Cover (object_hero): a big frosted phone, slightly tilted feel, battery at 30% glowing, snow, ice in the corners."""
    e = ctx["env"]
    snow(img, 1.3, 70, seed=9)
    WD.glow(img, 560, 1060, 300, Y, 50)
    phone(img, 560, 1080, 470, 860, 1.0, 30, frost=0.9)
    d = ImageDraw.Draw(img)
    flake(d, 170, 860, 70, ICE, 7); flake(d, 920, 1290, 54, ICE, 6); flake(d, 160, 1380, 40, ICE_D, 5)
    return img
