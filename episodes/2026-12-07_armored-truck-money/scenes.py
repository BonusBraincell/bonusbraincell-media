"""Custom scenes · How do armored-truck companies make money? (v4, BUILD_UP_FROM_PARTS / MINIATURE_WORLD + DATA_STORY)

A generic armored truck (no brand) rolls down a night street with its cargo of cash bags showing through a cutaway:
the cash is not how it gets paid. Brink's 2025 annual report (10-K) gives the rule: it "charges per service performed
or based on the value of goods transported". Central sequence: a miniature street (store -> vault -> bank ATM) where
the truck does one job after another (pick up the cash, count/sort/wrap it, refill the ATM) and each job drops a
line onto a monthly invoice. The store's cash goes back to the store's account (generally credited the next day).
Then an exact to-scale bar of Brink's 2025 revenue: cash & valuables management $3,799M (72%) vs smart devices +
ATM management $1,462M (28%, usually multi-year contracts). Payoff: the cash rides as cargo, the jobs become the pay.
Yellow = the thing to track (cash in the hook, then the billable jobs, then the highlighted revenue segment).
Everything code-drawn and generic. Environment: armor_night.
"""
import math, random
from PIL import Image, ImageDraw
import world as WD
import design as DZ

Y = DZ.C["track"]; NAVY = DZ.C["bg"]
INK = (244, 246, 251); MUTED = (184, 208, 200); WHITE = (255, 255, 255)
STEEL = (120, 136, 140); STEEL_D = (74, 88, 92); STEEL_L = (168, 182, 186); GLASS = (40, 70, 84); GLASS_HI = (90, 140, 160)
TIRE = (22, 24, 26); HUB = (140, 146, 150); ROAD = (30, 40, 38); ROAD_L = (210, 200, 120)
BLDG = (44, 66, 60); BLDG_D = (30, 48, 44); WIN_ON = (255, 214, 140); WIN_OFF = (52, 74, 68)
BAG = (226, 222, 206); BAG_D = (150, 146, 130); PAPER = (246, 242, 230); PAPER_D = (196, 190, 172)
GREEN = (110, 200, 150); RED = (226, 88, 70)


# ---------------- shared drawing ----------------
def street(img, d, t, y_road=1080, lights=True, a=1.0, skyline=False, dashes=True):
    """Road band with dashed centre line and streetlights."""
    if skyline:
        rnd = random.Random(21)
        x = -20
        while x < 1100:
            bw = rnd.randint(90, 170); bh = rnd.randint(160, 380)
            d.rectangle([x, y_road - bh, x + bw - 8, y_road], fill=WD.lerp(BLDG_D, (14, 24, 22), 0.5))
            for wy in range(int(y_road - bh + 24), int(y_road - 30), 44):
                for wx in range(x + 16, x + bw - 30, 34):
                    if rnd.random() < 0.28:
                        d.rectangle([wx, wy, wx + 14, wy + 20], fill=WD.lerp(BLDG_D, WIN_ON, 0.55))
            x += bw
    d.rectangle([0, y_road, 1080, y_road + 120], fill=ROAD)
    d.line([(0, y_road), (1080, y_road)], fill=(70, 92, 86), width=4)
    for x in (range(-40, 1100, 120) if dashes else []):
        d.rectangle([x, y_road + 58, x + 60, y_road + 66], fill=WD.lerp(ROAD, ROAD_L, 0.6))
    if lights:
        for lx in (150, 930):
            d.rectangle([lx - 5, y_road - 330, lx + 5, y_road], fill=(60, 78, 74))
            d.line([(lx, y_road - 330), (lx + (30 if lx < 540 else -30), y_road - 350)], fill=(60, 78, 74), width=8)
            gx = lx + (40 if lx < 540 else -40)
            WD.glow(img, gx, y_road - 340, 90, (255, 210, 140), 70)
    return ImageDraw.Draw(img)

def bag(d, cx, cy, s, col=BAG, dollar=True, a=1.0):
    """Tied cash bag (canvas sack) with a $ mark."""
    c = col; cd = WD.lerp(c, (0, 0, 0), 0.35)
    d.ellipse([cx - 34 * s, cy - 26 * s, cx + 34 * s, cy + 34 * s], fill=c, outline=cd, width=max(2, int(3 * s)))
    d.polygon([(cx - 12 * s, cy - 24 * s), (cx + 12 * s, cy - 24 * s), (cx + 20 * s, cy - 44 * s), (cx - 20 * s, cy - 44 * s)], fill=c, outline=cd)
    d.line([(cx - 14 * s, cy - 26 * s), (cx + 14 * s, cy - 26 * s)], fill=cd, width=max(2, int(4 * s)))
    if dollar and s > 0.45:
        d.text((cx, cy + 6 * s), "$", font=DZ.F(int(40 * s), "Black"), fill=cd, anchor="mm")

def truck(img, x, y, s=1.0, cut=0.0, bag_col=Y, bags=6, wheel_t=0.0, shadow=True):
    """Generic armored truck, side view facing right. (x, y) = rear-bottom corner of the body on the road line.
    cut 0..1 opens a cutaway panel on the cargo box showing cash bags."""
    L = 520 * s; Hb = 300 * s; cab = 170 * s
    x0, y0 = x, y - Hb - 40 * s
    if shadow:
        def sh(m):
            m.rounded_rectangle([x0, y - 30 * s, x0 + L + cab, y + 10 * s], radius=20, fill=255)
        WD.shadow(img, sh, offset=(0, 10), blur=18, alpha=150)
    d = ImageDraw.Draw(img)
    # cargo box
    d.rounded_rectangle([x0, y0, x0 + L, y - 40 * s], radius=int(26 * s), fill=STEEL, outline=STEEL_D, width=max(3, int(6 * s)))
    for k in range(1, 4):   # armour plate seams
        xx = x0 + L * k / 4
        d.line([(xx, y0 + 10 * s), (xx, y - 50 * s)], fill=STEEL_D, width=max(2, int(4 * s)))
    for k in range(5):      # rivets
        for yy in (y0 + 22 * s, y - 62 * s):
            rx = x0 + 30 * s + k * (L - 60 * s) / 4
            d.ellipse([rx - 5 * s, yy - 5 * s, rx + 5 * s, yy + 5 * s], fill=STEEL_L)
    # small armoured window slit
    d.rounded_rectangle([x0 + L * 0.08, y0 + 40 * s, x0 + L * 0.2, y0 + 60 * s], radius=6, fill=GLASS)
    # cutaway
    if cut > 0.02:
        cx0, cy0, cx1, cy1 = x0 + L * 0.12, y0 + 80 * s, x0 + L * 0.9, y - 60 * s
        w = (cx1 - cx0) * WD.ease_out(cut)
        mid = (cx0 + cx1) / 2
        d.rounded_rectangle([mid - w / 2, cy0, mid + w / 2, cy1], radius=int(16 * s), fill=(20, 30, 30), outline=STEEL_D, width=max(2, int(4 * s)))
        if cut > 0.4:
            n = bags
            for k in range(n):
                row = k // 3; col = k % 3
                bx = cx0 + (cx1 - cx0) * (0.2 + 0.3 * col) + (12 * s if row else 0)
                by = cy1 - 40 * s - row * 62 * s
                if abs(bx - mid) < w / 2 - 20 * s:
                    bag(d, bx, by, 0.85 * s, col=bag_col)
    # cab
    d.rounded_rectangle([x0 + L - 10 * s, y0 + 70 * s, x0 + L + cab, y - 40 * s], radius=int(30 * s), fill=STEEL_L, outline=STEEL_D, width=max(3, int(6 * s)))
    d.polygon([(x0 + L + 30 * s, y0 + 90 * s), (x0 + L + cab - 34 * s, y0 + 90 * s), (x0 + L + cab - 6 * s, y0 + 170 * s), (x0 + L + 30 * s, y0 + 170 * s)], fill=GLASS)
    d.line([(x0 + L + 60 * s, y0 + 96 * s), (x0 + L + 90 * s, y0 + 160 * s)], fill=GLASS_HI, width=max(2, int(5 * s)))
    d.rectangle([x0 + L + cab - 14 * s, y - 92 * s, x0 + L + cab + 4 * s, y - 70 * s], fill=(255, 226, 150))  # headlight
    # bumper
    d.rectangle([x0 - 8 * s, y - 56 * s, x0 + L + cab + 8 * s, y - 40 * s], fill=STEEL_D)
    # wheels
    for wx in (x0 + 110 * s, x0 + L - 40 * s, x0 + L + cab - 70 * s):
        r = 46 * s
        d.ellipse([wx - r, y - 40 * s - r, wx + r, y - 40 * s + r], fill=TIRE)
        d.ellipse([wx - r * 0.45, y - 40 * s - r * 0.45, wx + r * 0.45, y - 40 * s + r * 0.45], fill=HUB)
        ang = wheel_t * 6
        for k in range(3):
            aa = ang + k * 2.094
            d.line([(wx, y - 40 * s), (wx + r * 0.42 * math.cos(aa), y - 40 * s + r * 0.42 * math.sin(aa))], fill=STEEL_D, width=max(2, int(4 * s)))
    return dict(x0=x0, y0=y0, L=L, cab=cab, front=x0 + L + cab)

def building(d, x, y, w, h, kind, a=1.0, lit=True):
    """Simple facade on the road line. kind: store / vault / bank."""
    d.rectangle([x - w / 2, y - h, x + w / 2, y], fill=BLDG, outline=BLDG_D, width=4)
    if kind == "store":
        d.polygon([(x - w / 2 - 14, y - h + 70), (x + w / 2 + 14, y - h + 70), (x + w / 2, y - h + 120), (x - w / 2, y - h + 120)], fill=(84, 150, 120))
        for k in range(5):
            xx = x - w / 2 + k * w / 5
            d.polygon([(xx, y - h + 120), (xx + w / 10, y - h + 120), (xx + w / 20, y - h + 140)], fill=(84, 150, 120))
        d.rectangle([x - w / 2 + 24, y - h + 160, x + w / 2 - 24, y - 70], fill=WIN_ON if lit else WIN_OFF)
        d.rectangle([x - 34, y - 110, x + 34, y], fill=BLDG_D)
    elif kind == "vault":
        d.rectangle([x - w / 2, y - h, x + w / 2, y - h + 30], fill=BLDG_D)
        r = w * 0.28; cy = y - h * 0.48
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=STEEL, outline=STEEL_L, width=8)
        d.ellipse([x - r * 0.35, cy - r * 0.35, x + r * 0.35, cy + r * 0.35], outline=STEEL_D, width=6)
        for k in range(6):
            aa = k * math.pi / 3
            d.line([(x + r * 0.35 * math.cos(aa), cy + r * 0.35 * math.sin(aa)), (x + r * 0.7 * math.cos(aa), cy + r * 0.7 * math.sin(aa))], fill=STEEL_D, width=6)
    elif kind == "bank":
        d.polygon([(x - w / 2 - 16, y - h), (x + w / 2 + 16, y - h), (x, y - h - 70)], fill=BLDG_D)
        for k in range(4):
            xx = x - w / 2 + 30 + k * (w - 60) / 3
            d.rectangle([xx - 10, y - h + 30, xx + 10, y - 20], fill=WD.lerp(BLDG, WHITE, 0.25))
    return (x - w / 2, y - h, x + w / 2, y)

def atm(d, cx, cy, s=1.0, lit=1.0, col=STEEL_L):
    d.rounded_rectangle([cx - 46 * s, cy - 80 * s, cx + 46 * s, cy + 80 * s], radius=int(12 * s), fill=col, outline=STEEL_D, width=max(2, int(4 * s)))
    d.rectangle([cx - 30 * s, cy - 62 * s, cx + 30 * s, cy - 20 * s], fill=WD.lerp(GLASS, GLASS_HI, lit))
    for r_ in range(3):
        for c_ in range(3):
            kx = cx - 22 * s + c_ * 22 * s; ky = cy - 4 * s + r_ * 16 * s
            d.rectangle([kx - 7 * s, ky - 5 * s, kx + 7 * s, ky + 5 * s], fill=STEEL_D)
    d.rectangle([cx - 28 * s, cy + 50 * s, cx + 28 * s, cy + 58 * s], fill=(20, 24, 26))

def smart_safe(d, cx, cy, s=1.0, col=STEEL):
    d.rounded_rectangle([cx - 60 * s, cy - 70 * s, cx + 60 * s, cy + 80 * s], radius=int(12 * s), fill=col, outline=STEEL_D, width=max(2, int(4 * s)))
    d.rectangle([cx - 36 * s, cy - 52 * s, cx + 36 * s, cy - 42 * s], fill=(20, 24, 26))   # bill slot
    d.rectangle([cx - 36 * s, cy - 26 * s, cx + 10 * s, cy + 2 * s], fill=GLASS_HI)       # screen
    for r_ in range(2):
        for c_ in range(2):
            d.rectangle([cx + 18 * s + c_ * 14 * s, cy - 24 * s + r_ * 14 * s, cx + 28 * s + c_ * 14 * s, cy - 14 * s + r_ * 14 * s], fill=STEEL_D)
    d.ellipse([cx - 14 * s, cy + 22 * s, cx + 14 * s, cy + 50 * s], outline=STEEL_D, width=max(2, int(4 * s)))

def badge(d, xy, s, e, a=1.0):
    WD.chip(d, xy, s, e, fill=(226, 240, 234), fg=NAVY, role="small", a=a)

def invoice(img, d, x, y, w, items, shown, e, hi=-1, head_hi=0.0, a=1.0):
    """Paper invoice card: title + item rows (a check mark + text). shown = number of rows visible (float for fade)."""
    rows = len(items)
    h = 110 + 62 * rows
    def sh(m):
        m.rounded_rectangle([x, y, x + w, y + h], radius=18, fill=255)
    WD.shadow(img, sh, offset=(0, 12), blur=16, alpha=120)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x, y, x + w, y + h], radius=18, fill=PAPER, outline=PAPER_D, width=3)
    hc = WD.lerp(NAVY, (150, 110, 0), head_hi)
    WD.T(d, (x + 28, y + 46), "MONTHLY INVOICE", "small", hc, "lm", maxw=w - 56, size=32)
    d.line([(x + 24, y + 80), (x + w - 24, y + 80)], fill=PAPER_D, width=3)
    for k, it in enumerate(items):
        u = WD.clamp(shown - k)
        if u <= 0.02:
            continue
        yy = y + 116 + k * 62
        if k == hi:
            d.rounded_rectangle([x + 14, yy - 26, x + w - 14, yy + 26], radius=12, fill=WD.lerp(PAPER, Y, u))
        d.line([(x + 34, yy), (x + 46, yy + 12), (x + 68, yy - 14)], fill=WD.lerp(PAPER, (40, 130, 80), u), width=6)
        WD.T(d, (x + 88, yy), it, "small", WD.lerp(PAPER, NAVY, u), "lm", maxw=w - 110, size=32)
    return d


# ---------------- scenes ----------------
def ab_hook(img, d, t, p, ctx):
    """Frame 0 after the cover: the armored truck is already rolling in from the left on a night street; it brakes at
    centre, a cutaway opens on its cargo of yellow cash bags; on 'not how' a question chip lands."""
    e = ctx["env"]
    d = street(img, d, t, y_road=1140, skyline=True)
    stop = p.get("cut_at", 1.4)
    u = WD.ease_out(WD.seg(t, 0.0, max(0.8, stop - 0.2)))
    x = WD.lerp(-300, 110, u)
    tr = truck(img, x, 1140, 1.12, cut=WD.seg(t, stop - 0.1, stop + 0.5), wheel_t=u * 3)
    d = ImageDraw.Draw(img)
    if WD.seg(t, stop, stop + 0.5) > 0.5:
        WD.glow(img, x + 290, 940, 180, Y, int(40 * WD.seg(t, stop, stop + 0.8))); d = ImageDraw.Draw(img)
        truck(img, x, 1140, 1.12, cut=1.0, wheel_t=u * 3, shadow=False); d = ImageDraw.Draw(img)
    WD.label(d, "cash bags", (x + 140, 955), (300, 700), e, role="label", color=Y, a=WD.seg(t, stop + 0.4, stop + 0.8), maxw=320)
    qa = WD.ease_out(WD.seg(t, p.get("q_at", 2.4), p.get("q_at", 2.4) + 0.35))
    if qa > 0.02:
        WD.chip(d, (540, 590), "How does it get paid?", e, fill=WHITE, fg=NAVY, role="label", a=qa)
    z = 1.0 + 0.04 * WD.ease_io(WD.seg(t, 0, p["_dur"]))
    return WD.zoom(img, z, 520, 940)

def ab_report(img, d, t, p, ctx):
    """Evidence: a generic annual-report page (no logo). A yellow highlighter sweeps the 10-K sentence
    'charges per service performed or based on the value of goods transported'."""
    e = ctx["env"]
    x0, y0, x1, y1 = 150, 600, 930, 1215
    def sh(m):
        m.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=255)
    WD.shadow(img, sh, offset=(0, 18), blur=24, alpha=140)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=PAPER, outline=PAPER_D, width=3)
    WD.T(d, (x0 + 40, y0 + 52), "ANNUAL REPORT 2025", "label", NAVY, "lm", maxw=600, size=40)
    WD.T(d, (x0 + 40, y0 + 102), "Form 10-K · The Brink's Company", "small", (90, 96, 110), "lm", maxw=640, size=30)
    d.line([(x0 + 36, y0 + 136), (x1 - 36, y0 + 136)], fill=PAPER_D, width=3)
    # filler text lines (grey bars, not readable text)
    for k in range(3):
        yy = y0 + 176 + k * 34
        d.rounded_rectangle([x0 + 40, yy - 8, x1 - 40 - (k * 70), yy + 8], radius=6, fill=(214, 210, 196))
    # the quoted sentence
    hl = WD.ease_io(WD.seg(t, p.get("hl_at", 1.2), p.get("hl_at", 1.2) + 1.0))
    hv = WD.ease_io(WD.seg(t, p.get("val_at", 2.6), p.get("val_at", 2.6) + 0.8))
    lines = ["“...charges per service performed", "or based on the value of", "goods transported”"]
    ly = [y0 + 330, y0 + 392, y0 + 454]
    f = DZ.F(40, "Bold")
    for k, (ln, yy) in enumerate(zip(lines, ly)):
        tw = d.textlength(ln, font=f)
        if k == 0:
            # highlight 'charges per service performed'
            seg0 = d.textlength("“...", font=f)
            ww = (tw - seg0) * hl
            if ww > 2:
                d.rectangle([x0 + 40 + seg0 - 4, yy - 26, x0 + 40 + seg0 + ww + 4, yy + 26], fill=Y)
        else:
            ww = tw * hv
            if ww > 2:
                d.rectangle([x0 + 36, yy - 26, x0 + 40 + ww + 4, yy + 26], fill=WD.lerp(PAPER, Y, 0.75))
        WD.T(d, (x0 + 40, yy), ln, "label", NAVY, "lm", maxw=x1 - x0 - 80, size=40)
    for k in range(4):
        yy = y0 + 530 + k * 34
        if yy < y1 - 20:
            d.rounded_rectangle([x0 + 40, yy - 8, x1 - 40 - ((k + 1) % 3) * 90, yy + 8], radius=6, fill=(214, 210, 196))
    WD.T(d, (540, 1262), "Source: Brink's 2025 annual report (Form 10-K)", "source", MUTED, "mm", maxw=900)
    return WD.zoom(img, 1.0 + 0.03 * WD.ease_io(WD.seg(t, 0, p["_dur"])), 540, 900)

ITEMS = ["Pick up cash", "Count · sort · wrap", "Refill ATM"]
SX, VX, BX = 210, 540, 845          # store, vault, bank x on the street
ROADY = 1170

def town(img, d, t, e, truck_x, shown, hi, wheel_t, head_hi=0.0, bills=0.0, atm_lit=0.0, bag_at=None):
    d = street(img, d, t, y_road=ROADY, lights=False, dashes=False)
    building(d, SX, ROADY, 230, 250, "store")
    building(d, VX, ROADY, 230, 290, "vault")
    building(d, BX, ROADY, 210, 240, "bank")
    atm(d, BX + 62, ROADY - 84, 0.62, lit=atm_lit)
    WD.T(d, (SX, ROADY + 52), "STORE", "small", MUTED, "mm", maxw=220, size=30)
    WD.T(d, (VX, ROADY + 52), "CASH VAULT", "small", MUTED, "mm", maxw=260, size=30)
    WD.T(d, (BX - 20, ROADY + 52), "BANK ATM", "small", MUTED, "mm", maxw=220, size=30)
    tr = truck(img, truck_x - 0.5 * 345, ROADY - 6, 0.5, cut=0.0, wheel_t=wheel_t)
    d = ImageDraw.Draw(img)
    if bag_at is not None:
        bag(d, bag_at[0], bag_at[1], 0.7, col=BAG)
    if bills > 0.02:   # bills fanning out of the vault: count, sort, wrap
        for k in range(5):
            u = WD.clamp(bills * 1.4 - k * 0.12)
            if u <= 0:
                continue
            bx = VX - 120 + k * 60; by = ROADY - 330 + 40 * (1 - u) - 10 * math.sin(k * 1.3 + t * 3)
            d.rounded_rectangle([bx - 26, by - 14, bx + 26, by + 14], radius=4, fill=WD.lerp(BLDG, (150, 200, 150), u), outline=(70, 120, 80), width=2)
    d = invoice(img, d, 230, 520, 620, ITEMS, shown, e, hi=hi, head_hi=head_hi)
    WD.T(d, (230 + 620 - 24, 520 + 46), "ILLUSTRATIVE", "small", (120, 112, 90), "rm", maxw=260, size=26)
    return d

def ab_town(img, d, t, p, ctx):
    """Central miniature street: the truck pulls up at the store ('Pick up'); on 'a job' the first line drops onto
    the invoice; it drives to the cash vault; bills fan out ('Count it, sort it, wrap it'); on 'Another job' line 2."""
    e = ctx["env"]
    j1 = p.get("job1_at", 1.4); dr = p.get("count_at", 2.4); j2 = p.get("job2_at", 4.0)
    tx = WD.lerp(-120, SX + 40, WD.ease_out(WD.seg(t, 0.0, 0.9)))
    tx = WD.lerp(tx, VX + 40, WD.ease_io(WD.seg(t, j1 + 0.2, dr + 0.2)))
    shown = WD.ease_out(WD.seg(t, j1, j1 + 0.4)) + WD.ease_out(WD.seg(t, j2, j2 + 0.4))
    hi = 1 if t >= j2 else 0
    bills = WD.seg(t, dr + 0.1, dr + 1.2)
    bagp = None
    pk = WD.seg(t, 0.8, j1)
    if 0 < pk < 1:
        bagp = (WD.lerp(SX, SX + 40, pk), ROADY - 60)
    d = town(img, d, t, e, tx, shown, hi, wheel_t=tx / 80, bills=bills, bag_at=bagp)
    return img

def ab_atm(img, d, t, p, ctx):
    """Same street continues: the truck drives on to the bank's ATM ('Refill'), the ATM lights up, line 3 drops;
    on 'monthly invoice' the invoice header glows."""
    e = ctx["env"]
    j3 = p.get("job3_at", 1.4); mo = p.get("month_at", 2.4)
    tx = WD.lerp(VX + 40, BX - 150, WD.ease_io(WD.seg(t, 0.1, 1.1)))
    shown = 2 + WD.ease_out(WD.seg(t, j3, j3 + 0.4))
    d = town(img, d, t, e, tx, shown, 2 if t >= j3 else 1, wheel_t=tx / 80, atm_lit=WD.seg(t, 0.9, 1.3),
             head_hi=WD.ease_out(WD.seg(t, mo, mo + 0.4)))
    if WD.seg(t, mo, mo + 0.4) > 0.02:
        WD.chip(d, (540, 880), "billed per job", e, fill=Y, fg=NAVY, role="label", a=WD.seg(t, mo, mo + 0.4))
    WD.T(d, (540, 1262), "Billing: monthly, per service · Brink's 2025 10-K", "source", MUTED, "mm", maxw=900)
    return img

def ab_back(img, d, t, p, ctx):
    """The cash itself: a bag leaves the vault and turns into a credit on the store's bank account ('credited the
    next day'). The truck stays parked; the bag is the customer's money, not the company's."""
    e = ctx["env"]
    d = street(img, d, t, y_road=1150, lights=False, dashes=False)
    building(d, 270, 1150, 300, 380, "vault")
    WD.T(d, (270, 1150 + 50), "CASH VAULT", "small", MUTED, "mm", maxw=260, size=30)
    # account card on the right
    ca = WD.ease_out(WD.seg(t, 0.2, 0.7))
    cx0, cy0, cx1, cy1 = 470, 660, 915, 930
    def sh(m):
        m.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=255)
    WD.shadow(img, sh, offset=(0, 14), blur=18, alpha=int(120 * ca))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=WD.lerp(e["surface"], (232, 244, 238), ca))
    WD.T(d, (cx0 + 30, cy0 + 50), "STORE'S", "small", WD.lerp(e["bottom"], NAVY, ca), "lm", maxw=320, size=30)
    WD.T(d, (cx0 + 30, cy0 + 92), "BANK ACCOUNT", "label", WD.lerp(e["bottom"], NAVY, ca), "lm", maxw=340, size=38)
    cr = p.get("cred_at", 2.6)
    ok = WD.ease_out(WD.seg(t, cr, cr + 0.4))
    # the bag travels vault -> card
    mv = WD.ease_io(WD.seg(t, 0.6, cr))
    bx = WD.lerp(340, 690, mv); by = WD.lerp(980, 860, mv) - 120 * math.sin(math.pi * mv)
    if ok < 0.6:
        WD.glow(img, bx, by, 70, Y, 60); d = ImageDraw.Draw(img)
        bag(d, bx, by, 1.0 - 0.4 * ok, col=Y)
    if ok > 0.02:
        d.rounded_rectangle([cx0 + 30, cy0 + 140, cx1 - 30, cy0 + 220], radius=16, fill=WD.lerp((232, 244, 238), Y, ok))
        d.line([(cx0 + 54, cy0 + 182), (cx0 + 70, cy0 + 198), (cx0 + 98, cy0 + 166)], fill=WD.lerp(Y, NAVY, ok), width=7)
        WD.T(d, (cx0 + 118, cy0 + 180), "credited next day", "small", WD.lerp(Y, NAVY, ok), "lm", maxw=250, size=30)
        WD.T(d, (cx0 + 30, cy0 + 245), "in certain operations", "small", WD.lerp((232, 244, 238), (70, 90, 84), ok), "lm", maxw=380, size=28)
    WD.label(d, "customer's cash", (340, 930), (370, 600), e, role="small", color=Y, a=WD.seg(t, 0.8, 1.2) * (1 - ok), maxw=360)
    WD.T(d, (540, 1262), "“generally credited ... the following day” · Brink's 10-K", "source", MUTED, "mm", maxw=940)
    return img

TOTAL = 5261; CVM = 3799; DA = 1462
BX0, BX1, BY0, BY1 = 120, 920, 770, 900

def rev_bar(img, d, t, e, grow, hi_left, hi_right):
    """Exact to-scale stacked bar of Brink's 2025 revenue ($M): 3,799 | 1,462 of 5,261."""
    wl = (BX1 - BX0) * CVM / TOTAL
    d.rounded_rectangle([BX0, BY0, BX1, BY1], radius=18, fill=(26, 44, 40), outline=e["line"], width=3)
    gx = BX0 + (BX1 - BX0) * grow
    lcol = WD.lerp((86, 116, 108), Y, hi_left); rcol = WD.lerp((86, 116, 108), Y, hi_right)
    if gx > BX0 + 4:
        d.rounded_rectangle([BX0, BY0, min(gx, BX0 + wl), BY1], radius=18, fill=lcol)
    if gx > BX0 + wl + 4:
        d.rounded_rectangle([BX0 + wl + 6, BY0, gx, BY1], radius=18, fill=rcol)
    return BX0 + wl

def ab_bar(img, d, t, p, ctx):
    """DATA_STORY: the bar grows to scale; the left segment (cash & valuables management, $3.8B) turns yellow on
    'three point eight', the counter runs to $3.8B, then 72% lands on 'Seventy-two'."""
    e = ctx["env"]
    va = p.get("val_at", 1.4); pc = p.get("pct_at", 3.0)
    grow = WD.ease_out(WD.seg(t, 0.1, 1.0))
    mid = rev_bar(img, d, t, e, grow, WD.seg(t, va - 0.2, va + 0.3), 0.0)
    WD.T(d, (BX0, 590), "BRINK'S REVENUE, 2025", "small", MUTED, "lm", maxw=600, size=32)
    WD.T(d, (BX0, 640), "total $5.26 billion", "label", INK, "lm", maxw=600, size=40)
    a1 = WD.seg(t, va - 0.2, va + 0.3)
    if a1 > 0.02:
        v = WD.counter(t, va - 0.1, 0.8, 0.0, 3.8)
        WD.T(d, ((BX0 + mid) / 2, (BY0 + BY1) / 2), f"${v:.1f}B", "value", NAVY, "mm", maxw=mid - BX0 - 30, size=84)
        WD.T(d, (BX0, 975), "Cash & valuables management", "label", Y, "lm", maxw=800, size=40, a=a1)
        WD.T(d, (BX0, 1027), "trucks, counting, vaults, basic ATM service", "small", MUTED, "lm", maxw=800, size=30, a=a1)
    a2 = WD.ease_out(WD.seg(t, pc, pc + 0.35))
    if a2 > 0.02:
        WD.chip(d, ((BX0 + mid) / 2, BY0 - 50), "72%", e, fill=Y, fg=NAVY, role="label", a=a2)
    if grow > 0.95:
        WD.T(d, ((mid + BX1) / 2, (BY0 + BY1) / 2), "28%", "label", (20, 34, 30), "mm", maxw=200, size=40)
    WD.T(d, (540, 1235), "Exact scale · Source: Brink's 2025 annual report (10-K)", "source", MUTED, "mm", maxw=900)
    return img

def ab_rest(img, d, t, p, ctx):
    """Same bar: the right segment ($1.5B, 28%) takes the yellow; below it a smart safe in a store and an ATM it runs
    for a bank; on 'multi-year' a contract chip lands."""
    e = ctx["env"]
    sm = p.get("smart_at", 0.8); at = p.get("atm_at", 2.0); my = p.get("multi_at", 3.2)
    sw = WD.ease_out(WD.seg(t, 0.0, 0.5))
    mid = rev_bar(img, d, t, e, 1.0, 1 - sw, sw)
    WD.T(d, (BX0, 590), "BRINK'S REVENUE, 2025", "small", MUTED, "lm", maxw=600, size=32)
    WD.T(d, ((BX0 + mid) / 2, (BY0 + BY1) / 2), "$3.8B · 72%", "label", WD.lerp(NAVY, (20, 34, 30), sw), "mm", maxw=mid - BX0 - 30, size=44)
    WD.T(d, ((mid + BX1) / 2, (BY0 + BY1) / 2), "28%", "label", NAVY, "mm", maxw=200, size=44)
    WD.chip(d, ((mid + BX1) / 2, BY0 - 50), "$1.5B", e, fill=Y, fg=NAVY, role="label", a=sw)
    a1 = WD.ease_out(WD.seg(t, sm, sm + 0.4)); a2 = WD.ease_out(WD.seg(t, at, at + 0.4))
    if a1 > 0.02:
        smart_safe(d, 300, 1110 - int(20 * (1 - a1)), 0.95, col=WD.lerp(e["bottom"], STEEL, a1))
        WD.T(d, (300, 1205), "smart devices in stores", "small", INK, "mm", maxw=340, size=30, a=a1)
    if a2 > 0.02:
        atm(d, 700, 1105 - int(20 * (1 - a2)), 1.05, lit=a2, col=WD.lerp(e["bottom"], STEEL_L, a2))
        WD.T(d, (700, 1205), "ATMs run for banks", "small", INK, "mm", maxw=340, size=30, a=a2)
    a3 = WD.ease_out(WD.seg(t, my, my + 0.35))
    if a3 > 0.02:
        WD.chip(d, (540, 970), "usually multi-year contracts", e, fill=WHITE, fg=NAVY, role="label", a=a3)
    WD.T(d, (540, 1262), "DRS + ATM Managed Services · Brink's 2025 10-K", "source", MUTED, "mm", maxw=900)
    return img

def ab_payoff(img, d, t, p, ctx):
    """Image to remember: the truck again; its bags are plain cargo (muted, labelled CARGO) while yellow job tickets
    (Pick up · Count · Refill ATM) fly out of it into a PAY slot."""
    e = ctx["env"]
    d = street(img, d, t, y_road=1180, skyline=True)
    tr = truck(img, 90, 1180, 0.95, cut=1.0, bag_col=BAG, wheel_t=0)
    d = ImageDraw.Draw(img)
    WD.label(d, "CARGO", (tr["x0"] + tr["L"] * 0.5, 960), (250, 700), e, role="label", color=INK, maxw=260)
    pa = p.get("pay_at", 2.0)
    # pay slot
    px, py = 790, 600
    d.rounded_rectangle([px - 110, py - 60, px + 110, py + 60], radius=20, fill=WD.lerp(e["bottom"], Y, WD.seg(t, pa, pa + 0.4)), outline=Y, width=5)
    WD.T(d, (px, py), "PAY", "label", NAVY if t > pa + 0.2 else Y, "mm", maxw=200, size=48)
    tix = ["Pick up", "Count", "Refill ATM"]
    for k, s in enumerate(tix):
        st = pa - 0.9 + k * 0.45
        u = WD.ease_io(WD.seg(t, st, st + 1.1))
        if u <= 0.0:
            continue
        sx, sy = tr["x0"] + tr["L"] * (0.3 + 0.25 * k), 920
        ex, ey = px, py + 82 + k * 56
        x = WD.lerp(sx, ex, u); y = WD.lerp(sy, ey, u) - 140 * math.sin(math.pi * u)
        WD.chip(d, (x, y), s, e, fill=Y, fg=NAVY, role="small", a=1.0)
    return img

def ab_cover(img, d, t, p, ctx):
    """Cover (miniature_world): a big armored truck on a night street, cutaway full of glowing yellow cash bags,
    streetlights; room above for the headline."""
    e = ctx["env"]
    yr = 1210
    d = street(img, d, 0, y_road=yr, skyline=True)
    d.rectangle([0, yr + 120, 1080, 1920], fill=WD.lerp(ROAD, (0, 0, 0), 0.25))
    d.rectangle([0, yr + 120, 1080, yr + 132], fill=(70, 92, 86))
    for x in range(-60, 1100, 160):
        d.polygon([(x, 1560), (x + 90, 1560), (x + 80, 1578), (x - 10, 1578)], fill=WD.lerp(ROAD, ROAD_L, 0.45))
    WD.glow(img, 540, 1010, 320, Y, 45)
    truck(img, 50, yr, 1.27, cut=1.0, bags=6)
    return img
