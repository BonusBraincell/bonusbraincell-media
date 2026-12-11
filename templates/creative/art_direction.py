#!/usr/bin/env python3
"""Dynamic art direction v1 (2026-12-11): creative brief + theme + visual diversity memory.

Every episode gets its own art direction before any asset is built:

    python3 art_direction.py brief --title "Why do gas prices rise fast but fall slowly?" \
        --category money --tags energy,oil,consumer --post-id BB-20261210-031 --out EPISODE_DIR \
        [--style D_editorial_infographic] [--palette pump_amber] [--why "editorial reason for an override"]

writes EPISODE_DIR/creative-brief.json + creative-brief.md (direction for the author) and theme.json
(render preset for templates/studio3d; the spec points to it with "theme": "theme.json").

    python3 art_direction.py check EPISODE_DIR     # similarity vs the last 10 uploads (exit 1 if too similar)
    python3 art_direction.py record EPISODE_DIR    # after publishing: append the final decisions to history.jsonl
    python3 art_direction.py swatch EPISODE_DIR    # palette + type swatch PNG for review

Selection = topic fit first, then novelty. Hard rules (from Rob's creative direction, 2026-12-11):
  * no identical dominant palette in consecutive uploads (dominant dE < 12 and accent dE < 25) unless --why justifies it
  * the same style at most twice in a row
  * no opening composition reused from the last 5 uploads
  * flag anything with similarity >= 0.62 to one of the last 3, or mean >= 0.45 over the last 10
Diversity must come from a reason (the subject), never from random colors: fit always outranks novelty.
"""
import argparse, colorsys, json, math, os, sys, hashlib, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
STYLES = json.load(open(os.path.join(HERE, "styles.json")))["styles"]
PALETTES = json.load(open(os.path.join(HERE, "palettes.json")))["palettes"]
HISTORY = os.path.join(HERE, "history.jsonl")

# ------------------------------------------------------------------ color math
def h2r(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def r2h(r):
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02X}" for c in r)
def _lin(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
def _gam(c):
    c = max(0.0, min(1.0, c)); return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c
def oklab(h):
    r, g, b = (_lin(c) for c in h2r(h))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)
def from_oklab(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return r2h((_gam(r), _gam(g), _gam(bb)))
def dE(h1, h2):
    a, b = oklab(h1), oklab(h2); return 100 * math.dist(a, b)
def chroma(h):
    _, a, b = oklab(h); return math.hypot(a, b)
def lightness(h, dL):
    L, a, b = oklab(h); return from_oklab(max(0, min(1, L + dL)), a, b)
def set_L(h, L, cscale=1.0):
    _, a, b = oklab(h); return from_oklab(L, a * cscale, b * cscale)
def mix(h1, h2, t):
    a, b = oklab(h1), oklab(h2); return from_oklab(*(x + (y - x) * t for x, y in zip(a, b)))
def lum(h):
    r, g, b = (_lin(c) for c in h2r(h)); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def contrast(h1, h2):
    a, b = sorted((lum(h1), lum(h2)), reverse=True); return (a + 0.05) / (b + 0.05)
def hue_deg(h):
    _, a, b = oklab(h); return math.degrees(math.atan2(b, a)) % 360

def derive_roles(p):
    """Expand dominant/supporting/accent into every render role, then fix contrast for mobile."""
    D, S, A, mode = p["dominant"], p["supporting"], p["accent"], p["mode"]
    if mode == "light":
        r = {"bg_top": lightness(D, 0.025), "bg_bottom": lightness(D, -0.05), "glow": lightness(D, 0.05),
             "surface": lightness(mix(D, S, 0.10), 0.01), "surface2": mix(lightness(D, -0.12), S, 0.15),
             "secondary_dark": S, "secondary": lightness(S, 0.12), "secondary_light": mix(S, "#FFFFFF", 0.55),
             "deep": set_L(S, 0.25, 0.8), "floor": mix(D, "#FFFFFF", 0.35), "ink": set_L(S, 0.2, 0.5),
             "glass": mix(mix(S, "#FFFFFF", 0.7), D, 0.2)}
        r["panel"] = r["ink"]; r["muted"] = mix(r["ink"], D, 0.5)
    else:
        r = {"bg_top": lightness(D, 0.05), "bg_bottom": lightness(D, -0.03), "glow": mix(D, S, 0.45),
             "surface": mix(S, "#FFFFFF", 0.6), "surface2": mix(S, "#FFFFFF", 0.3),
             "secondary_dark": mix(D, S, 0.55), "secondary": S, "secondary_light": mix(S, "#FFFFFF", 0.45),
             "deep": lightness(D, 0.06), "floor": lightness(mix(D, S, 0.25), 0.06), "ink": mix("#F5F6F8", S, 0.06),
             "glass": mix(S, "#FFFFFF", 0.5)}
        r["panel"] = lightness(D, -0.02); r["muted"] = mix(r["ink"], D, 0.45)
    r["accent"] = A
    # accent for TEXT: on light backdrops darken it until it reads at 3.2:1 (large type)
    bg0 = mix(r["bg_top"], r["bg_bottom"], 0.5); at = A
    for _ in range(25):
        if contrast(at, bg0) >= 3.2:
            break
        at = lightness(at, -0.025 if mode == "light" else 0.025)
    r["accent_text"] = at
    r["hot"] = mix("#D9553B", A, 0.25); r["alert"] = "#C8372D"; r["good"] = mix("#2F9E63", S, 0.2)
    # mobile readability: ink on the backdrop must reach 7:1, else push ink lightness
    bg = mix(r["bg_top"], r["bg_bottom"], 0.5)
    for _ in range(20):
        if contrast(r["ink"], bg) >= 7:
            break
        r["ink"] = lightness(r["ink"], -0.03 if mode == "light" else 0.03)
    if mode == "light":
        r["panel"] = r["ink"]
    return r

def palette_checks(roles, mode):
    bg = mix(roles["bg_top"], roles["bg_bottom"], 0.5)
    out = {"ink_on_bg": round(contrast(roles["ink"], bg), 2), "accent_on_bg": round(contrast(roles["accent"], bg), 2),
           "bg_chroma": round(chroma(bg), 3), "accent_chroma": round(chroma(roles["accent"]), 3)}
    out["ok"] = out["ink_on_bg"] >= 7 and out["bg_chroma"] <= 0.07 and out["accent_chroma"] <= 0.22
    out["notes"] = []
    if out["accent_on_bg"] < 2.0:
        out["notes"].append("accent is close to the backdrop in lightness: give accent text a stroke (number_stroke) and keep accent objects off same-value floors")
    if out["bg_chroma"] > 0.07:
        out["notes"].append("backdrop too saturated for long viewing")
    return out

# ------------------------------------------------------------------ theme
# measured top-face brightness (linear) of a white floor under each Workbench light (2026-12-11 calibration)
LIGHT_K = {"basic.sl": 0.283, "paint.sl": 0.533, "studio.sl": 0.198, "outdoor.sl": 0.41, "rim.sl": 0.08,
           "clay_studio.exr": 0.347, "clay_warm.exr": 0.36, "clay_brown.exr": 0.30, "default": 0.283}

def calibrate_floor(th):
    """Light themes: pick floor color + exposure so the rendered floor melts into the backdrop (seamless sweep)."""
    from math import log2
    L = th["lighting"]; p = th["palette"]
    key = L.get("matcap") if L.get("mode") == "MATCAP" else L.get("studio_light", "default")
    k = LIGHT_K.get(key, 0.3)
    target = mix(p["bg_top"], p["bg_bottom"], 0.65)
    t_lin = [_lin(c) for c in h2r(target)]
    need = max(t_lin) / k                      # exposure multiplier for a white-ish floor
    e = max(L.get("exposure", 0.0), round(log2(need / 0.97), 2))
    L["exposure"] = min(e, 1.6)
    m = k * 2 ** L["exposure"]
    p["floor"] = r2h(tuple(_gam(min(1.0, c / m)) for c in t_lin))
    return th

def calibrate_floor_render(th, iters=3):
    """Same goal as calibrate_floor(), measured: render a floor patch under the theme's own light (3 camera
    elevations) and correct floor color/exposure until it lands within ~4% of the backdrop. ~3 s per pass."""
    import subprocess, tempfile
    from math import log2
    p = th["palette"]; L = th["lighting"]
    target = mix(p["bg_top"], p["bg_bottom"], 0.65); t_lin = [_lin(c) for c in h2r(target)]
    tf = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(th, tf); tf.close()
    probe = os.path.join(HERE, "floor_probe.py")
    def meas(col, e):
        r = subprocess.run([sys.executable, probe, tf.name, col, str(e)], capture_output=True, text=True)
        return [_lin(v / 255) for v in json.loads(r.stdout.strip().splitlines()[-1])]
    e = L.get("exposure", 0.0)
    m = meas("#FFFFFF", e)                      # white floor response per channel
    need = max(t / max(mm, 1e-4) for t, mm in zip(t_lin, m))
    if need > 0.97:                             # can't reach the backdrop: open the exposure
        e = min(1.8, round(e + log2(need / 0.97), 2)); m = meas("#FFFFFF", e)
    col = r2h(tuple(_gam(min(1.0, t / max(mm, 1e-4))) for t, mm in zip(t_lin, m)))
    for _ in range(iters - 1):
        got = meas(col, e)
        err = max(abs(g - t) / max(t, 1e-3) for g, t in zip(got, t_lin))
        if err < 0.04:
            break
        col = r2h(tuple(_gam(min(1.0, _lin(c) * t / max(g, 1e-4))) for c, t, g in zip(h2r(col), t_lin, got)))
    L["exposure"] = e; p["floor"] = col
    os.unlink(tf.name)
    return th

def build_theme(style_id, palette, overrides=None):
    st = STYLES[style_id]; pal = PALETTES[palette] if isinstance(palette, str) else palette
    roles = derive_roles(pal); mode = pal["mode"]
    th = {"id": f"{style_id}+{palette if isinstance(palette, str) else pal.get('id', 'custom')}", "style": style_id,
          "palette_id": palette if isinstance(palette, str) else pal.get("id", "custom"), "mode": mode,
          "palette": roles, "linear_colors": True}
    for sec in ("lighting", "backdrop", "type", "grade"):
        th[sec] = json.loads(json.dumps(st.get("render", {}).get(sec, {})))
    t = th["type"]
    if mode == "light":
        t.setdefault("label_fill", roles["surface"]); t.setdefault("label_ink", roles["ink"]); t.setdefault("leader_color", roles["ink"])
        t.setdefault("caption_fill", roles["surface"] if t.get("caption_style") == "card" else roles["ink"])
        t.setdefault("caption_ink", roles["ink"] if t.get("caption_style") == "card" else roles["surface"])
        t.setdefault("number_stroke", roles["bg_top"]); t.setdefault("handle_color", roles["ink"]); t.setdefault("tag_ink", roles["ink"])
        t.setdefault("label_stroke", roles["bg_top"])
        if th["lighting"].get("mode", "STUDIO") == "STUDIO":
            th["lighting"].setdefault("studio_light", "paint.sl")
        if t.get("caption_style") == "shadow":
            t["caption_style"] = "card"   # shadowed white text fails on light backdrops
        th["lighting"].setdefault("outline_color", roles["ink"])
        if th["backdrop"].get("kind") in ("grid", "dots"):
            th["backdrop"].setdefault("line", roles["ink"])
    else:
        t.setdefault("label_fill", roles["panel"]); t.setdefault("label_ink", roles["ink"]); t.setdefault("leader_color", roles["ink"])
        t.setdefault("caption_fill", roles["panel"]); t.setdefault("caption_ink", roles["ink"])
        t.setdefault("number_stroke", roles["panel"]); t.setdefault("tag_ink", roles["panel"])
        if th["backdrop"].get("kind") in ("grid", "dots"):
            th["backdrop"].setdefault("line", roles["secondary_light"])
    for sec, vals in (overrides or {}).items():
        if isinstance(vals, dict):
            th.setdefault(sec, {}).update(vals)
        else:
            th[sec] = vals
    if mode == "light" and th["lighting"].get("floor_match", True):
        calibrate_floor(th)
        try:
            calibrate_floor_render(th)          # measured correction (needs bpy; falls back to the table)
            th["lighting"]["floor_calibrated"] = "rendered"
        except Exception as ex:
            th["lighting"]["floor_calibrated"] = f"table only ({type(ex).__name__})"
    th["checks"] = palette_checks(roles, mode)
    return th

# ------------------------------------------------------------------ history + similarity
def load_history():
    if not os.path.exists(HISTORY):
        return []
    return [json.loads(l) for l in open(HISTORY) if l.strip()]

def _jac(a, b):
    a, b = set(a or []), set(b or [])
    return len(a & b) / len(a | b) if a | b else 0.0

def similarity(a, b):
    """0 = nothing shared, 1 = same look. Weighted over the tracked creative decisions."""
    parts = {
        "style": 1.0 if a.get("style") == b.get("style") else 0.0,
        "palette": max(0.0, 1 - dE(a["palette"]["dominant"], b["palette"]["dominant"]) / 30) * 0.6
                   + max(0.0, 1 - dE(a["palette"]["accent"], b["palette"]["accent"]) / 30) * 0.4,
        "background": 1.0 if a.get("background") == b.get("background") else 0.0,
        "lighting": 1.0 if a.get("lighting") == b.get("lighting") else 0.0,
        "opening": 1.0 if a.get("opening_composition") == b.get("opening_composition") else 0.0,
        "camera": _jac(a.get("camera_moves"), b.get("camera_moves")),
        "transitions": _jac(a.get("transitions"), b.get("transitions")),
        "typography": 1.0 if a.get("typography") == b.get("typography") else 0.0,
        "staging": 1.0 if a.get("staging") == b.get("staging") else 0.0,
        "narrative_opening": 1.0 if a.get("narrative_opening") == b.get("narrative_opening") else 0.0,
    }
    W = {"style": 0.16, "palette": 0.22, "background": 0.1, "lighting": 0.08, "opening": 0.1, "camera": 0.08,
         "transitions": 0.05, "typography": 0.08, "staging": 0.08, "narrative_opening": 0.05}
    return round(sum(parts[k] * W[k] for k in W), 3), parts

def diversity_report(entry, hist, n=10):
    recent = hist[-n:]
    rows = []
    for h in recent:
        s, parts = similarity(entry, h)
        rows.append({"post_id": h.get("post_id"), "title": h.get("title"), "similarity": s,
                     "shared": [k for k, v in parts.items() if v >= 0.8]})
    last3 = [r["similarity"] for r in rows[-3:]]
    mean = round(sum(r["similarity"] for r in rows) / len(rows), 3) if rows else 0.0
    flags = []
    if last3 and max(last3) >= 0.62:
        flags.append(f"too close to a recent upload (max {max(last3)})")
    if mean >= 0.45:
        flags.append(f"channel drifting uniform (mean {mean} over last {len(rows)})")
    if (recent and dE(entry["palette"]["dominant"], recent[-1]["palette"]["dominant"]) < 12
            and dE(entry["palette"]["accent"], recent[-1]["palette"]["accent"]) < 25 and not entry.get("why_override")):
        flags.append("same dominant palette as the previous upload")
    if len(recent) >= 2 and all(h.get("style") == entry.get("style") for h in recent[-2:]):
        flags.append("third consecutive use of the same style")
    if entry.get("opening_composition") in [h.get("opening_composition") for h in recent[-5:]]:
        flags.append("opening composition used in the last 5 uploads")
    if entry.get("staging") == "single_centered_object" and sum(h.get("staging") == "single_centered_object" for h in recent[-3:]) >= 1:
        flags.append("single centered object staging again")
    return {"rows": rows, "max_last3": max(last3) if last3 else 0.0, "mean_last10": mean, "flags": flags,
            "pass": not flags or bool(entry.get("why_override"))}

# ------------------------------------------------------------------ choice
OPENINGS = ["macro_detail_pullback", "object_in_context_wide", "split_two_worlds", "big_number_card", "overhead_still_life",
            "scale_contrast", "cutaway_reveal", "map_or_diagram_hero", "silhouette_against_light", "everyday_moment_pov",
            "exploded_view", "document_or_artifact"]
STAGING = ["single_centered_object", "off_center_hero_negative_space", "diorama_world", "pair_in_dialogue", "layered_depth_fg_mg_bg",
           "chart_as_object", "cross_section_fill"]
CAMERA = ["slow_dolly_in", "orbit", "rack_focus", "crane_up", "lateral_track", "top_down_to_three_quarter", "locked_off",
          "dive_through", "long_lens_float", "scale_jump"]
TRANSITIONS = ["hard_cut_stage", "match_cut_shape", "object_morph", "camera_pass_through", "slide_page", "dissolve_texture",
               "zoom_into_component", "whip_pan"]

def _rng(seed):
    import random
    return random.Random(int(hashlib.sha1(seed.encode()).hexdigest()[:8], 16))

def choose(title, category, tags, hist, style=None, palette=None, seed=None):
    tags = set([category] + list(tags or []))
    R = _rng(seed or title)
    recent = hist[-10:]
    last_styles = [h.get("style") for h in recent]
    # styles: fit (tag overlap) first, then novelty; skip vox unless map tags
    st_scores = {}
    for sid, st in STYLES.items():
        if st["engine"] != "studio3d" and not style:
            continue
        fit = len(tags & set(st["fits"])) * 2.0 + (0.4 if "any" in st["fits"] else 0)
        used = last_styles.count(sid)
        pen = used * 0.6 + (5 if len(recent) >= 2 and last_styles[-2:] == [sid, sid] else 0) + (1.2 if last_styles[-1:] == [sid] else 0)
        st_scores[sid] = fit - pen
    sid = style or max(st_scores, key=lambda k: (st_scores[k], R.random()))
    modes = STYLES[sid]["mode"]
    # palettes: tag fit, mode compatible with style, far from recent dominants/accents
    pscores = {}
    for pid, p in PALETTES.items():
        if p["mode"] not in modes:
            continue
        fit = len(tags & set(p["tags"])) * 2.0 + (0.3 if "any" in p["tags"] else 0)
        if not recent:
            pscores[pid] = fit; continue
        d_prev = dE(p["dominant"], recent[-1]["palette"]["dominant"])
        near = min(dE(p["dominant"], h["palette"]["dominant"]) for h in recent)
        acc = min(dE(p["accent"], h["palette"]["accent"]) for h in recent[-3:])
        a_prev = dE(p["accent"], recent[-1]["palette"]["accent"])
        pen = (6 if d_prev < 12 and a_prev < 25 else 0) + (1.5 if d_prev < 12 else 0) + max(0, 15 - near) * 0.12 + max(0, 12 - acc) * 0.08
        pscores[pid] = fit - pen
    pid = palette or max(pscores, key=lambda k: (pscores[k], R.random()))
    used_open = [h.get("opening_composition") for h in recent[-5:]]
    opening = R.choice([o for o in OPENINGS if o not in used_open] or OPENINGS)
    used_st = [h.get("staging") for h in recent[-3:]]
    staging = R.choice([s for s in STAGING if s not in used_st and s != "single_centered_object"])
    cam_recent = [c for h in recent[-3:] for c in h.get("camera_moves", [])]
    cams = R.sample([c for c in CAMERA if c not in cam_recent] or CAMERA, 3)
    tr_recent = [c for h in recent[-2:] for c in h.get("transitions", [])]
    trs = R.sample([t for t in TRANSITIONS if t not in tr_recent] or TRANSITIONS, 2)
    return sid, pid, opening, staging, cams, trs, st_scores, pscores

def typography_key(th):
    t = th.get("type", {})
    return f"{t.get('title_font', 'Inter')}/{t.get('title_align', 'center')}/{t.get('caption_style', 'pill')}/{t.get('label_style', 'pill')}"

def make_entry(brief, th):
    pal = PALETTES.get(th["palette_id"], {}) if th["palette_id"] in PALETTES else brief.get("palette_inline", {})
    return {"post_id": brief.get("post_id"), "date": brief.get("date"), "title": brief["title"], "category": brief["category"],
            "style": th["style"], "palette_id": th["palette_id"],
            "palette": {"dominant": pal.get("dominant", th["palette"]["bg_top"]), "supporting": pal.get("supporting", th["palette"]["secondary"]),
                        "accent": th["palette"]["accent"]},
            "background": th["backdrop"].get("kind", "radial") + ("-" + th["mode"]),
            "lighting": th["lighting"].get("mode", "STUDIO") + ("+dof" if th["lighting"].get("dof") else "") + ("+outline" if th["lighting"].get("outline") else ""),
            "materials": STYLES[th["style"]]["direction"].get("materials"),
            "opening_composition": brief["opening_composition"], "staging": brief["staging"],
            "camera_moves": brief["camera_moves"], "transitions": brief["transitions"],
            "typography": typography_key(th), "visual_metaphors": brief.get("visual_metaphors", []),
            "narrative_opening": brief.get("narrative_opening"), "why_override": brief.get("why_override")}

def brief_md(b, th, rep):
    st = STYLES[th["style"]]; d = st["direction"]; p = th["palette"]
    L = [f"# Creative brief · {b['post_id'] or ''} · {b['title']}", "",
         f"**Style:** {st['name']} (`{th['style']}`) · **Palette:** `{th['palette_id']}` ({th['mode']}) · **Engine:** {st['engine']}", "",
         "## Why this look", b.get("why") or "Topic fit from the style/palette tags, then the most novel option against the last 10 uploads.", "",
         "## Palette (dominant / supporting / accent)",
         f"- backdrop {p['bg_top']} → {p['bg_bottom']} · surfaces {p['surface']} / {p['surface2']} · supporting {p['secondary']} · accent **{p['accent']}** (only for the thing to track) · ink {p['ink']}",
         f"- checks: ink on backdrop {th['checks']['ink_on_bg']}:1, accent on backdrop {th['checks']['accent_on_bg']}:1, backdrop chroma {th['checks']['bg_chroma']} {'OK' if th['checks']['ok'] else 'REVIEW'}",
         *[f"- note: {n}" for n in th["checks"]["notes"]], "",
         "## Direction for the scene author",
         f"- **Opening composition:** `{b['opening_composition']}` (not used in the last 5 uploads)",
         f"- **Staging:** `{b['staging']}`; never a single centered object on a plain floor in every scene",
         f"- **Camera language:** {', '.join(b['camera_moves'])}",
         f"- **Transitions:** {', '.join(b['transitions'])}",
         f"- **Materials:** {d['materials']}",
         f"- **Motion vocabulary:** {'; '.join(d['motion'])}",
         f"- **Composition ideas:** {'; '.join(d['composition'])}",
         f"- **Avoid:** {'; '.join(d['avoid'])}",
         "- **Every important animation must show something the narration alone can't** (cause → effect in motion, scale, a cross-section).", "",
         "## Typography (brand system: Inter + one display face per style)",
         f"- `{typography_key(th)}`; titles ≤ 3 lines; one accent phrase per title; captions are subtitles of the narration", "",
         "## Diversity check (last 10 uploads)",
         f"- max similarity vs last 3: {rep['max_last3']} · mean vs last 10: {rep['mean_last10']} · {'PASS' if rep['pass'] else 'FLAGGED'}",
         *[f"- flag: {f}" for f in rep["flags"]], ""]
    return "\n".join(L)

def cmd_brief(a):
    hist = load_history()
    sid, pid, opening, staging, cams, trs, sts, pss = choose(a.title, a.category, (a.tags or "").split(",") if a.tags else [],
                                                             hist, a.style, a.palette, a.post_id)
    overrides = json.loads(a.overrides) if a.overrides else None
    th = build_theme(sid, pid, overrides)
    b = {"post_id": a.post_id, "date": a.date or dt.date.today().isoformat(), "title": a.title, "category": a.category,
         "tags": a.tags, "style": sid, "palette_id": pid, "opening_composition": a.opening or opening, "staging": a.staging or staging,
         "camera_moves": cams, "transitions": trs, "why": a.why, "why_override": a.why if (a.style or a.palette) else None,
         "narrative_opening": a.narrative_opening, "visual_metaphors": (a.metaphors or "").split(";") if a.metaphors else [],
         "candidates": {"styles": dict(sorted(sts.items(), key=lambda x: -x[1])[:4]), "palettes": dict(sorted(pss.items(), key=lambda x: -x[1])[:4])}}
    entry = make_entry(b, th); rep = diversity_report(entry, hist)
    b["diversity"] = rep; b["history_entry"] = entry
    os.makedirs(a.out, exist_ok=True)
    json.dump(th, open(os.path.join(a.out, "theme.json"), "w"), indent=2)
    json.dump(b, open(os.path.join(a.out, "creative-brief.json"), "w"), indent=2)
    open(os.path.join(a.out, "creative-brief.md"), "w").write(brief_md(b, th, rep))
    print(json.dumps({"style": sid, "palette": pid, "opening": b["opening_composition"], "staging": b["staging"],
                      "checks": th["checks"], "diversity": {k: rep[k] for k in ("max_last3", "mean_last10", "flags", "pass")}}, indent=1))

def cmd_check(a):
    b = json.load(open(os.path.join(a.dir, "creative-brief.json"))); th = json.load(open(os.path.join(a.dir, "theme.json")))
    hist = [h for h in load_history() if h.get("post_id") != b.get("post_id")]
    rep = diversity_report(make_entry(b, th), hist)
    print(json.dumps(rep, indent=1)); sys.exit(0 if rep["pass"] else 1)

def cmd_record(a):
    b = json.load(open(os.path.join(a.dir, "creative-brief.json"))); th = json.load(open(os.path.join(a.dir, "theme.json")))
    e = make_entry(b, th)
    hist = [h for h in load_history() if h.get("post_id") != e.get("post_id")] + [e]
    with open(HISTORY, "w") as f:
        for h in hist:
            f.write(json.dumps(h) + "\n")
    print("recorded", e["post_id"], e["style"], e["palette_id"])

def cmd_swatch(a):
    from PIL import Image, ImageDraw, ImageFont
    th = json.load(open(os.path.join(a.dir, "theme.json"))); p = th["palette"]
    keys = ["bg_top", "bg_bottom", "surface", "surface2", "secondary_dark", "secondary", "secondary_light", "accent", "ink", "floor"]
    im = Image.new("RGB", (1000, 260), p["bg_top"]); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(os.path.dirname(HERE), "studio3d", "assets", "Inter-Bold.otf"), 16)
    for i, k in enumerate(keys):
        d.rectangle([20 + i * 96, 20, 106 + i * 96, 180], fill=p[k], outline=p["ink"])
        d.text((24 + i * 96, 190), k, font=f, fill=p["ink"]); d.text((24 + i * 96, 212), p[k], font=f, fill=p["ink"])
    im.save(os.path.join(a.dir, "palette-swatch.png")); print("swatch saved")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("brief")
    for k in ("title", "category", "out"):
        b.add_argument("--" + k, required=True)
    for k in ("tags", "post_id", "date", "style", "palette", "why", "overrides", "opening", "staging", "narrative_opening", "metaphors"):
        b.add_argument("--" + k.replace("_", "-"), dest=k)
    for n in ("check", "record", "swatch"):
        sp.add_parser(n).add_argument("dir")
    a = ap.parse_args()
    {"brief": cmd_brief, "check": cmd_check, "record": cmd_record, "swatch": cmd_swatch}[a.cmd](a)
