"""Bonus Braincell 3D studio kit v1 (2026-12-08).

Clean "studio model" 3D for machines, mechanisms and objects, rendered headless with Blender's
Workbench engine (bpy 5.x from pip; EEVEE/Cycles are too slow on the 2-CPU cloud workspace).
Two halves:
  * BLENDER side (needs `import bpy`): scene reset, materials, primitives, keyframes, camera rig,
    point projection, frame rendering.
  * OVERLAY side (Pillow only): gradient backdrop, title card, labels, number pops, captions, handle.
Rules and daily steps: templates/studio3d/S3D.md. Reference episode: examples/planes.py.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
W, H, FPS = 1080, 1920, 30          # delivery size
RW, RH = 720, 1280                  # Blender render size (upscaled 1.5x in the overlay pass)

# Brand palette (design-system.json v4): navy + one yellow for the thing to track
NAVY = (10, 30, 62); NAVY2 = (19, 44, 90); INK = (244, 246, 251); MUTED = (154, 168, 204)
YEL = (248, 214, 7); COBALT = (0, 32, 209)
# 3D material colors (linear-ish hexes chosen to read well under Workbench studio light)
C = {
    "white": "#EEF1F6", "metal": "#B9C2CF", "dark": "#2A3346", "navy": "#1E3A6E", "blue": "#3D7BE0",
    "sky": "#7FB4F5", "yellow": "#F8D607", "orange": "#F59A23", "red": "#E5484D", "green": "#3DBE7A",
    "ground": "#24406F", "glass": "#9FD3FF",
}

# =====================================================================  THEME (art direction v1, 2026-12-11)
# A theme (templates/creative/briefs -> theme.json) re-skins the whole kit without touching episode code:
# palette roles remap the named material colors, Workbench lighting/matcap/outline/DOF change, the 2D
# backdrop, title/caption/label treatments and a light grade + grain change. No theme = the v1 navy look.
THEME = None
_BASE_C = dict(C)
ACC_TXT = YEL                      # accent used for TEXT (darker variant on light themes)
_BASE = dict(NAVY=NAVY, NAVY2=NAVY2, INK=INK, MUTED=MUTED, YEL=YEL)

def _rgb255(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def apply_theme(theme):
    """theme: dict or path to theme.json. Call before reset(). Also picked up from env BB_THEME at import."""
    global THEME, NAVY, NAVY2, INK, MUTED, YEL, ACC_TXT
    import json as _j
    if isinstance(theme, str):
        theme = _j.load(open(theme))
    THEME = theme
    p = theme["palette"]
    C.clear(); C.update(_BASE_C)
    remap = {"white": "surface", "metal": "surface2", "dark": "deep", "navy": "secondary_dark", "blue": "secondary",
             "sky": "secondary_light", "yellow": "accent", "ground": "floor", "glass": "glass",
             "orange": "hot", "red": "alert", "green": "good"}
    for k, role in remap.items():
        if role in p:
            C[k] = p[role]
    INK = _rgb255(p.get("ink", "#F4F6FB")); YEL = _rgb255(p["accent"])
    NAVY = _rgb255(p.get("panel", p.get("deep", "#0A1E3E"))); NAVY2 = NAVY
    MUTED = _rgb255(p.get("muted", "#9AA8CC"))
    ACC_TXT = _rgb255(p.get("accent_text", p["accent"]))
    return THEME

def use_spec(spec, spec_path=None):
    """Episode hook: apply spec['theme'] (path relative to the spec file, or an inline dict) if present."""
    t = spec.get("theme") if isinstance(spec, dict) else None
    if isinstance(t, str) and spec_path and not os.path.isabs(t):
        t = os.path.join(os.path.dirname(os.path.abspath(spec_path)), t)
    if t:
        apply_theme(t)
    return THEME

def _T(section, key, default):
    if not THEME:
        return default
    return THEME.get(section, {}).get(key, default)

def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease_out(u):
    u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def back(u, s=1.7):
    u = max(0.0, min(1.0, u)) - 1; return 1 + (s + 1) * u ** 3 + s * u ** 2
def seg(t, a, b):
    return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)
def lerp(a, b, u):
    return a + (b - a) * u
def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

# =====================================================================  BLENDER SIDE
def reset(fps=FPS):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.render.resolution_x, s.render.resolution_y = RW, RH
    s.render.resolution_percentage = 100
    s.render.fps = fps
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = _T("lighting", "exposure", 0.0)
    sh = s.display.shading
    sh.light = _T("lighting", "mode", "STUDIO")
    if sh.light == "MATCAP":
        sh.studio_light = _T("lighting", "matcap", "basic_1.exr")
    elif sh.light == "STUDIO" and _T("lighting", "studio_light", None):
        sh.studio_light = _T("lighting", "studio_light", None)
    sh.color_type = "MATERIAL"
    sh.show_shadows = _T("lighting", "shadows", True)
    sh.shadow_intensity = _T("lighting", "shadow", 0.35)
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.cavity_ridge_factor = 1.0
    sh.cavity_valley_factor = 1.2
    sh.curvature_ridge_factor = 0.6
    sh.curvature_valley_factor = 0.8
    sh.show_cavity = _T("lighting", "cavity", True)
    sh.show_specular_highlight = _T("lighting", "specular", True)
    sh.show_object_outline = _T("lighting", "outline", True)
    oc = _T("lighting", "outline_color", None)
    sh.object_outline_color = hex2rgb(oc) if oc else (0.02, 0.05, 0.12)
    if _T("lighting", "dof", False):
        sh.use_dof = True
    s.display.render_aa = "8"
    s.display.light_direction = tuple(_T("lighting", "light_direction", (0.45, -0.35, 0.82)))
    s.display.shadow_shift = 0.08
    s.display.shadow_focus = 0.6
    return s

_MATS = {}
def mat(color, metallic=0.0, rough=0.45):
    import bpy
    key = (color, metallic, rough)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"m_{len(_MATS)}")
    r, g, b = hex2rgb(C.get(color, color))
    if THEME and THEME.get("linear_colors", True):
        # themed palettes are authored as sRGB hexes; Blender's diffuse_color is linear
        r, g, b = (((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in (r, g, b))
    m.diffuse_color = (r, g, b, 1)
    m.metallic, m.roughness = metallic, rough
    _MATS[key] = m
    return m

def _finish(o, color, smooth=True, bevel=0.0, metallic=0.0, rough=0.45, name=None):
    import bpy
    if name:
        o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat(color, metallic, rough))
    if bevel > 0:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
        try:
            o.modifiers.new("ws", "WEIGHTED_NORMAL")
        except Exception:
            pass
    return o

def box(size=(1, 1, 1), loc=(0, 0, 0), color="white", bevel=0.04, rot=(0, 0, 0), **kw):
    import bpy
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, color, smooth=False, bevel=bevel, **kw)

def cyl(r=0.5, depth=1, loc=(0, 0, 0), rot=(0, 0, 0), color="white", verts=48, bevel=0.02, **kw):
    import bpy
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    return _finish(bpy.context.object, color, bevel=bevel, **kw)

def cone(r1=0.5, r2=0.0, depth=1, loc=(0, 0, 0), rot=(0, 0, 0), color="white", verts=48, **kw):
    import bpy
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    return _finish(bpy.context.object, color, **kw)

def sphere(r=0.5, loc=(0, 0, 0), color="white", seg_=32, scale=(1, 1, 1), **kw):
    import bpy
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg_, ring_count=seg_ // 2)
    o = bpy.context.object; o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return _finish(o, color, **kw)

def torus(R=1, r=0.1, loc=(0, 0, 0), rot=(0, 0, 0), color="white", **kw):
    import bpy
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=64, minor_segments=16)
    return _finish(bpy.context.object, color, **kw)

def ground(r=40, z=0, color="ground"):
    """Round stage floor that catches shadows; edges fade into the backdrop because it's big."""
    import bpy
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.1, location=(0, 0, z - 0.05), vertices=96)
    return _finish(bpy.context.object, color, smooth=False, rough=0.9, name="ground")

def extrude_profile(pts2d, depth, color="white", loc=(0, 0, 0), rot=(0, 0, 0), name="profile", **kw):
    """Closed 2D profile in the XZ plane (x along chord, z up) extruded along Y by `depth` (centered)."""
    import bpy, bmesh
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    front = [bm.verts.new((x, -depth / 2, z)) for x, z in pts2d]
    back_ = [bm.verts.new((x, depth / 2, z)) for x, z in pts2d]
    n = len(pts2d)
    bm.faces.new(front[::-1]); bm.faces.new(back_)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([front[i], front[j], back_[j], back_[i]])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o.location, o.rotation_euler = loc, rot
    bpy.context.view_layer.objects.active = o
    return _finish(o, color, **kw)

def naca4(code="2412", chord=1.0, n=60):
    """NACA 4-digit airfoil outline (closed, upper TE->LE->lower TE). Exact textbook formula."""
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    xs = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    yt = 5 * t * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    yc = np.where(xs < p, m / p ** 2 * (2 * p * xs - xs ** 2), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * xs - xs ** 2)) if p else 0 * xs
    dyc = np.where(xs < p, 2 * m / p ** 2 * (p - xs), 2 * m / (1 - p) ** 2 * (p - xs)) if p else 0 * xs
    th = np.arctan(dyc)
    xu, zu = xs - yt * np.sin(th), yc + yt * np.cos(th)
    xl, zl = xs + yt * np.sin(th), yc - yt * np.cos(th)
    up = list(zip(xu[::-1] * chord, zu[::-1] * chord))
    lo = list(zip(xl[1:-1] * chord, zl[1:-1] * chord))
    return up + lo

def empty(loc=(0, 0, 0), name="empty"):
    import bpy
    o = bpy.data.objects.new(name, None); o.location = loc
    bpy.context.collection.objects.link(o)
    return o

def parent(children, par):
    for c in children:
        c.parent = par
    return par

def key(o, f, loc=None, rot=None, scale=None, interp="BEZIER"):
    """Keyframe at frame f (int or float). rot in radians. scale may be a number."""
    if loc is not None:
        o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        o.keyframe_insert("scale", frame=f)
    ad = o.animation_data
    if ad and ad.action:
        _set_interp(ad.action, interp)

def _set_interp(action, interp):
    curves = []
    try:
        curves = list(action.fcurves)
    except Exception:
        pass
    if not curves:  # Blender 5 layered actions
        try:
            for layer in action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        curves += list(bag.fcurves)
        except Exception:
            pass
    for fc in curves:
        for kp in fc.keyframe_points:
            if kp.interpolation != interp and kp.co[0] == kp.co[0]:
                kp.interpolation = interp

def pop(o, f_in, f_out=None, dur=9, final=1.0):
    """Scale-in (with overshoot feel from bezier) at f_in; optional scale-out at f_out. Hidden before."""
    key(o, max(0, f_in - 1), scale=0.0001)
    key(o, f_in + dur, scale=final)
    if f_out is not None:
        key(o, f_out, scale=final)
        key(o, f_out + dur, scale=0.0001)

def camera(lens=40, loc=(0, -10, 4), target=(0, 0, 1)):
    import bpy
    cam_data = bpy.data.cameras.new("cam"); cam_data.lens = lens; cam_data.clip_end = 500
    if _T("lighting", "dof", False):
        cam_data.dof.use_dof = True; cam_data.dof.aperture_fstop = _T("lighting", "fstop", 2.2)
    cam = bpy.data.objects.new("cam", cam_data); bpy.context.collection.objects.link(cam)
    tgt = empty(target, "cam_target")
    if _T("lighting", "dof", False):
        cam_data.dof.focus_object = tgt
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cam.location = loc
    bpy.context.scene.camera = cam
    return cam, tgt

def cam_key(cam, tgt, f, loc, target, lens=None):
    key(cam, f, loc=loc); key(tgt, f, loc=target)
    if lens is not None:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)

def orbit_point(center, radius, az_deg, el_deg):
    az, el = math.radians(az_deg), math.radians(el_deg)
    cx, cy, cz = center
    return (cx + radius * math.cos(el) * math.sin(az), cy - radius * math.cos(el) * math.cos(az), cz + radius * math.sin(el))

def project(points, frames):
    """{name: (x,y,z) or object} -> {frame: {name: (px, py, visible)}} in DELIVERY pixels (1080x1920)."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    s = bpy.context.scene; out = {}
    for f in frames:
        s.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get()
        cam = s.camera.evaluated_get(dg); row = {}
        for nm, p in points.items():
            v = p.matrix_world.translation if hasattr(p, "matrix_world") else Vector(p)
            co = world_to_camera_view(s, cam, v)
            row[nm] = (co.x * W, (1 - co.y) * H, co.z > 0)
        out[int(f)] = row
    return out

def render_range(outdir, f0, f1):
    """Render frames f0..f1 inclusive to outdir/f_####.png (RGBA, RWxRH)."""
    import bpy
    os.makedirs(outdir, exist_ok=True)
    s = bpy.context.scene
    s.frame_start, s.frame_end = int(f0), int(f1)
    s.render.filepath = os.path.join(outdir, "f_")
    s.render.use_overwrite = False     # resume: frames already on disk are skipped (a stopped render picks up where it left off)
    s.render.use_placeholder = False
    bpy.ops.render.render(animation=True)

def render_still(path, f):
    import bpy
    s = bpy.context.scene; s.frame_set(int(f)); s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def arrow(length=2.0, r=0.12, color="yellow", loc=(0, 0, 0), rot=(0, 0, 0), name="arrow"):
    """Solid arrow pointing +Z from its base (parent empty at loc). Scale the empty to grow it."""
    par = empty(loc, name)
    shaft = cyl(r=r, depth=length * 0.72, loc=(0, 0, length * 0.36), color=color, bevel=0.0)
    head = cone(r1=r * 2.4, depth=length * 0.28, loc=(0, 0, length * 0.86), color=color)
    parent([shaft, head], par)
    par.rotation_euler = rot
    return par

def tube(points, r=0.03, color="white", name="tube"):
    """Polyline tube (curve with bevel). Animate growth with grow(obj, f0, f1)."""
    import bpy
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(points) - 1)
    for i, (x, y, z) in enumerate(points):
        sp.points[i].co = (x, y, z, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat(color))
    return o

def grow(o, f0, f1, start=0.0):
    """Draw a tube on from 0 to 1 between frames f0 and f1."""
    cu = o.data
    cu.bevel_factor_end = max(start, 0.0001); cu.keyframe_insert("bevel_factor_end", frame=f0)
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=f1)

# =====================================================================  OVERLAY SIDE
_FC = {}
VOX_ASSETS = os.path.join(os.path.dirname(HERE), "vox", "assets")
FONT_FILES = {"Serif": os.path.join(VOX_ASSETS, "Serif.ttf"), "SerifItalic": os.path.join(VOX_ASSETS, "SerifItalic.ttf"),
              "Anton": os.path.join(VOX_ASSETS, "Anton.ttf"), "Mono": os.path.join(VOX_ASSETS, "MonoBold.ttf"),
              "Typewriter": os.path.join(VOX_ASSETS, "Typewriter.ttf")}
def font(weight="ExtraBold", size=60):
    k = (weight, int(size))
    if k not in _FC:
        path = FONT_FILES.get(weight) or os.path.join(ASSETS, f"Inter-{weight}.otf")
        _FC[k] = ImageFont.truetype(path, int(size))
    return _FC[k]

def role_font(role, size):
    """Typography system: Inter is the brand face; a theme may set a display face for titles/numbers only."""
    default = {"title": "Black", "number": "Black", "label": "ExtraBold", "caption": "ExtraBold", "kicker": "Bold"}[role]
    return font(_T("type", role + "_font", default), size)

def _grain(img, amount, seed=0):
    if amount <= 0:
        return img
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 255 * amount, (H // 2, W // 2, 1)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)
    a = np.asarray(img, np.float32) + n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")

def backdrop(top=(12, 34, 72), bottom=(5, 16, 36), glow=(40, 80, 150), glow_y=0.55):
    """Studio backdrop built once per episode. Default: navy gradient + glow (v1 look).
    With a theme: kind = radial | linear | paper | sky | grid | dots, palette bg_top/bg_bottom/glow, vignette, texture."""
    if THEME:
        p = THEME["palette"]; b = THEME.get("backdrop", {})
        top, bottom = _rgb255(p["bg_top"]), _rgb255(p["bg_bottom"]); glow = _rgb255(p.get("glow", p["bg_top"]))
        glow_y = b.get("glow_y", glow_y)
    kind = _T("backdrop", "kind", "radial")
    y = np.linspace(0, 1, H)[:, None, None]
    base = np.array(top)[None, None] * (1 - y) + np.array(bottom)[None, None] * y
    xx, yy = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H) * (H / W))
    r = np.sqrt(xx ** 2 + (yy - (glow_y * 2 - 1) * (H / W)) ** 2)
    g = np.clip(1 - r / _T("backdrop", "glow_size", 1.25), 0, 1) ** 2
    gs = _T("backdrop", "glow_strength", 0.6) if kind != "linear" else 0.0
    img = base * (1 - g[..., None] * gs) + np.array(glow)[None, None] * g[..., None] * gs
    img = np.broadcast_to(img, (H, W, 3)).astype(np.float32).copy()
    vig = _T("backdrop", "vignette", 0.0)
    if vig:
        rv = np.sqrt(xx ** 2 + (yy / (H / W)) ** 2)
        img *= (1 - vig * np.clip(rv - 0.55, 0, 1) ** 1.5)[..., None]
    rng = np.random.default_rng(11)
    if kind == "paper":   # fibrous paper: low-frequency blotches + fine fibre noise
        lo = rng.normal(0, 1, (H // 64 + 2, W // 64 + 2)).astype(np.float32)
        lo = np.asarray(Image.fromarray(((lo - lo.min()) / (np.ptp(lo) + 1e-6) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 - 0.5
        fi = rng.normal(0, 1, (H, W)).astype(np.float32)
        img += (lo * 14 + fi * 3)[..., None]
    elif kind == "grid":  # engineering grid
        step = _T("backdrop", "grid_step", 60); col = np.array(_rgb255(_T("backdrop", "line", "#FFFFFF")), np.float32)
        a = _T("backdrop", "line_alpha", 0.06)
        m = np.zeros((H, W), np.float32); m[::step, :] = 1; m[:, ::step] = 1
        m[::step * 5, :] = 2.2; m[:, ::step * 5] = 2.2
        img = img * (1 - (m * a)[..., None]) + col * (m * a)[..., None]
    elif kind == "dots":  # halftone dot field, fades toward the bottom
        step = _T("backdrop", "grid_step", 36); col = np.array(_rgb255(_T("backdrop", "line", "#FFFFFF")), np.float32)
        a = _T("backdrop", "line_alpha", 0.08)
        yy2, xx2 = np.mgrid[0:H, 0:W]
        m = (((yy2 % step) - step / 2) ** 2 + ((xx2 % step) - step / 2) ** 2 < 9).astype(np.float32) * (1 - yy2 / H * 0.7)
        img = img * (1 - (m * a)[..., None]) + col * (m * a)[..., None]
    elif kind == "sky":   # stars / particles for dark scientific looks
        n_ = _T("backdrop", "stars", 260)
        pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pil, "RGBA")
        for _ in range(n_):
            x_, y_ = rng.uniform(0, W), rng.uniform(0, H); rr = rng.choice([1, 1, 1, 2, 2, 3]); al = int(rng.uniform(40, 180))
            d.ellipse([x_ - rr, y_ - rr, x_ + rr, y_ + rr], fill=(255, 255, 255, al))
        img = np.asarray(pil, np.float32)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

_GRADE = {}
def _grade_lut():
    if "lut" not in _GRADE:
        tint = np.array(_rgb255(_T("grade", "tint", "#808080")), np.float32) / 255
        amt = _T("grade", "amount", 0.0); con = _T("grade", "contrast", 1.0); lift = _T("grade", "lift", 0.0)
        x = np.arange(256, dtype=np.float32) / 255
        luts = []
        for ch in range(3):
            y_ = (x - 0.5) * con + 0.5
            y_ = y_ * (1 - amt) + (y_ * tint[ch] * 2 if tint[ch] < 0.5 else 1 - (1 - y_) * (1 - tint[ch]) * 2) * amt
            y_ = lift + y_ * (1 - lift)
            luts.append(np.clip(y_ * 255, 0, 255).astype(np.uint8))
        _GRADE["lut"] = np.stack(luts, 1)
    return _GRADE["lut"]

def composite(bg, rgba_path):
    fr = Image.open(rgba_path).convert("RGBA").resize((W, H), Image.LANCZOS)
    out = bg.copy(); out.paste(fr, (0, 0), fr)
    if THEME and (_T("grade", "amount", 0) or _T("grade", "contrast", 1.0) != 1.0 or _T("grade", "lift", 0)):
        a = np.asarray(out); lut = _grade_lut()
        out = Image.fromarray(np.stack([lut[a[..., c], c] for c in range(3)], -1), "RGB")
    gr = _T("grade", "grain", 0.0)
    if gr:
        seed = abs(hash(rgba_path)) % (2 ** 31)
        out = _grain(out, gr, seed)
    return out

def _wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t.replace("*", ""), font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    lines.append(cur)
    return lines

def rich_line(d, x, y, line, f, base=None, hi=None, anchor_center=True, alpha=255):
    """Text with *starred* words in the accent color."""
    base = INK if base is None else base; hi = ACC_TXT if hi is None else hi
    parts = line.split("*")
    total = d.textlength(line.replace("*", ""), font=f)
    cx = x - total / 2 if anchor_center else x
    for k, p in enumerate(parts):
        col = hi if k % 2 else base
        d.text((cx, y), p, font=f, fill=col + (alpha,), anchor="lm")
        cx += d.textlength(p, font=f)

def title(img, text, t=99.0, t_in=0.0, y=None, size=78, maxw=940, max_lines=3, kicker=None):
    """Headline (question/beat), *word* = accent. Theme: type.title_align center|left, title_case, title_y,
    title_shadow, kicker (small label + rule above the title), title_color."""
    u = ease_out(seg(t, t_in, t_in + 0.35))
    if u <= 0:
        return img
    align = _T("type", "title_align", "center"); y = _T("type", "title_y", 300) if y is None else y
    if _T("type", "title_case", "sentence") == "upper":
        text = text.upper()
    size = int(size * _T("type", "title_scale", 1.0))
    left = 84
    if align == "left":
        maxw = min(maxw, W - 2 * left)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sz = size
    while True:
        f = role_font("title", sz); lines = _wrap(d, text, f, maxw)
        if len(lines) <= max_lines or sz <= 54:
            break
        sz -= 4
    lh = sz * _T("type", "title_leading", 1.1); y0 = y + (1 - u) * 30
    base = _rgb255(_T("type", "title_color", None)) if _T("type", "title_color", None) else INK
    k_text = kicker or (_T("type", "kicker", None) if t_in <= 0.01 or True else None)
    if k_text and _T("type", "kicker", None):
        kf_ = role_font("kicker", 30)
        kx = left if align == "left" else W / 2 - d.textlength(k_text, font=kf_) / 2
        d.text((kx, y0 - lh * 0.5 - 46), k_text, font=kf_, fill=YEL + (int(255 * u),), anchor="lm")
        if align == "left":
            d.rectangle([left, y0 - lh * 0.5 - 22, left + 120 * u, y0 - lh * 0.5 - 17], fill=YEL + (int(255 * u),))
    if _T("type", "title_shadow", True):
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for k, ln in enumerate(lines):
            rich_line(sd, left if align == "left" else W / 2, y0 + k * lh + 4, ln, f, base=(0, 0, 0), hi=(0, 0, 0),
                      anchor_center=align != "left", alpha=int(150 * u))
        lay = Image.alpha_composite(lay, sh.filter(ImageFilter.GaussianBlur(6)))
        d = ImageDraw.Draw(lay)
    for k, ln in enumerate(lines):
        rich_line(d, left if align == "left" else W / 2, y0 + k * lh, ln, f, base=base, anchor_center=align != "left",
                  alpha=int(255 * u))
    img.paste(lay, (0, 0), lay)
    return img

def label(img, x, y, text, t=99.0, t_in=0.0, dx=0, dy=-120, hi=False, size=40):
    """Label with a leader line to an anchor (x, y) in delivery pixels. Clamped inside x 60..1020.
    Theme type.label_style: pill (v1) | outline (thin keyline box, editorial) | plain (text + underline, documentary)."""
    u = ease_out(seg(t, t_in, t_in + 0.3))
    if u <= 0:
        return img
    style = _T("type", "label_style", "pill")
    d = ImageDraw.Draw(img, "RGBA"); f = role_font("label", size)
    if _T("type", "label_case", "upper") == "title":
        text = text.title()
    tw = d.textlength(text, font=f); pw, ph = tw + 44, size + 30
    lx = min(max(x + dx, 60 + pw / 2), W - 60 - pw / 2); ly = y + dy
    a = int(255 * u)
    line_col = _rgb255(_T("type", "leader_color", "#F4F6FB")) if THEME else (244, 246, 251)
    d.line([(x, y), (lx, ly + (ph / 2 if dy < 0 else -ph / 2))], fill=line_col + (a,), width=4 if style == "pill" else 3)
    d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(YEL if hi else line_col) + (a,))
    if style == "pill":
        fill = YEL + (a,) if hi else NAVY + (int(230 * u),)
        d.rounded_rectangle([lx - pw / 2, ly - ph / 2, lx + pw / 2, ly + ph / 2], radius=ph / 2, fill=fill,
                            outline=INK + (a,) if not hi else None, width=3)
        d.text((lx, ly), text, font=f, fill=(NAVY if hi else INK) + (a,), anchor="mm")
    elif style == "outline":
        bg = _rgb255(_T("type", "label_fill", "#FFFFFF"))
        d.rectangle([lx - pw / 2, ly - ph / 2, lx + pw / 2, ly + ph / 2], fill=(YEL if hi else bg) + (int(240 * u),),
                    outline=line_col + (a,), width=3)
        d.text((lx, ly), text, font=f, fill=_rgb255(_T("type", "label_ink", "#111111")) + (a,), anchor="mm")
    else:  # plain
        stc = _rgb255(_T("type", "label_stroke", None)) if _T("type", "label_stroke", None) else NAVY
        d.text((lx, ly), text, font=f, fill=(ACC_TXT if hi else INK) + (a,), anchor="mm",
               stroke_width=4, stroke_fill=stc + (int(220 * u),))
        d.line([(lx - tw / 2, ly + ph / 2 - 8), (lx - tw / 2 + tw * u, ly + ph / 2 - 8)], fill=(ACC_TXT if hi else INK) + (a,), width=3)
    return img

def big_number(img, text, cx, cy, t, t_in, size=170, sub=None):
    """The one number/phrase that matters: pops with overshoot, accent color with a panel-color stroke."""
    u = seg(t, t_in, t_in + 0.35)
    if u <= 0:
        return img
    s = back(u)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    f = role_font("number", max(10, size * s))
    stroke = _rgb255(_T("type", "number_stroke", None)) if _T("type", "number_stroke", None) else NAVY
    d.text((cx, cy), text, font=f, fill=ACC_TXT + (255,), anchor="mm", stroke_width=max(1, int(10 * s)), stroke_fill=stroke + (255,))
    if sub:
        d.text((cx, cy + size * 0.72), sub, font=font("Bold", 46), fill=INK + (int(255 * min(1, u * 2)),), anchor="mm",
               stroke_width=5, stroke_fill=stroke + (255,))
    img.paste(lay, (0, 0), lay)
    return img

def balance2(text, f, d, maxw=900):
    words = text.split()
    if d.textlength(text, font=f) <= maxw * 0.62 or len(words) < 4:
        return [text]
    best, bi = 1e9, 1
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        sc = abs(d.textlength(a, font=f) - d.textlength(b, font=f))
        if len(words[i:]) == 1 or len(words[:i]) == 1:
            sc += 400  # no orphans
        if sc < best:
            best, bi = sc, i
    return [" ".join(words[:bi]), " ".join(words[bi:])]

def caption(img, text, y=None, alpha=1.0):
    """Two balanced lines inside every platform guide. Theme type.caption_style:
    pill (v1 dark pill) | bar (full-width band) | shadow (no box, heavy shadow) | card (light card, dark ink)."""
    y = _T("type", "caption_y", 1430) if y is None else y
    style = _T("type", "caption_style", "pill")
    d = ImageDraw.Draw(img, "RGBA"); f = role_font("caption", 54)
    lines = balance2(text, f, d)
    lh = 68; w_ = max(d.textlength(l, font=f) for l in lines) + 64; h_ = lh * len(lines) + 34
    a = int(255 * alpha)
    ink = INK
    if style == "pill":
        d.rounded_rectangle([W / 2 - w_ / 2, y - h_ / 2, W / 2 + w_ / 2, y + h_ / 2], radius=26, fill=(4, 10, 24, int(200 * alpha)))
    elif style == "bar":
        bc = _rgb255(_T("type", "caption_fill", "#000000"))
        d.rectangle([0, y - h_ / 2, W, y + h_ / 2], fill=bc + (int(_T("type", "caption_alpha", 0.78) * 255 * alpha),))
        ink = _rgb255(_T("type", "caption_ink", "#FFFFFF"))
    elif style == "card":
        bc = _rgb255(_T("type", "caption_fill", "#FFFFFF"))
        d.rounded_rectangle([W / 2 - w_ / 2, y - h_ / 2, W / 2 + w_ / 2, y + h_ / 2], radius=8, fill=bc + (int(235 * alpha),))
        d.rectangle([W / 2 - w_ / 2, y - h_ / 2, W / 2 - w_ / 2 + 10, y + h_ / 2], fill=YEL + (a,))
        ink = _rgb255(_T("type", "caption_ink", "#111111"))
    for k, l in enumerate(lines):
        yy = y - (len(lines) - 1) * lh / 2 + k * lh
        if style == "shadow":
            d.text((W / 2, yy), l, font=f, fill=ink + (a,), anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0, int(190 * alpha)))
        else:
            d.text((W / 2, yy), l, font=f, fill=ink + (a,), anchor="mm")
    return img

def handle(img, alpha=0.75):
    d = ImageDraw.Draw(img, "RGBA")
    col = _rgb255(_T("type", "handle_color", None)) if _T("type", "handle_color", None) else INK
    d.text((W / 2, 1640), "@bonusbraincell", font=font("SemiBold", 30), fill=col + (int(255 * alpha * 0.8),), anchor="mm")
    return img

def tag(img, x, y, text, alpha=1.0, size=34, hi=True):
    """Small corner tag, e.g. 'ILLUSTRATIVE' or 'NOT TO SCALE' (required for illustrative visuals)."""
    d = ImageDraw.Draw(img, "RGBA"); f = font("Bold", size)
    if THEME and _T("type", "title_align", "center") == "left" and x == 60:
        x = 84
    tw = d.textlength(text, font=f); a = int(255 * alpha)
    fg = _rgb255(_T("type", "tag_ink", None)) if _T("type", "tag_ink", None) else NAVY
    d.rounded_rectangle([x, y, x + tw + 28, y + size + 18], radius=10 if _T("type", "label_style", "pill") == "pill" else 2,
                        fill=(YEL if hi else MUTED) + (a,))
    d.text((x + 14, y + (size + 18) / 2), text, font=f, fill=fg + (a,), anchor="lm")
    return img

if os.environ.get("BB_THEME"):
    apply_theme(os.environ["BB_THEME"])
