#!/usr/bin/env python3
"""Pre-publish quality rubric v1 (2026-12-11). Screening heuristic, not an objective quality measure.

    python3 qa_rubric.py EPISODE_DIR RENDER_DIR [--judged judged.json]

Automatic criteria come from files the pipeline already writes:
  visual originality  <- creative-brief.json diversity (1 - max similarity vs last 3, mean vs last 10)
  narration naturalness <- script_lint + narration.json (leftovers, wpm, passage synthesis) + mastering
  sync                <- measured phrase onsets used (narration.json chunk_times) + duration
  mobile readability  <- theme.json contrast checks
  brand consistency   <- handle on every frame, Inter type system, AI label in post copy (checked by the run)
Judged criteria (the run scores them 0-100 after reading the stills/frames, with one line of reason each):
  visual_aesthetic, animation_relevance, educational_clarity, narrative_engagement
Floors: narration and originality must each be >= 70 regardless of the total (so a high aggregate
can't hide a robotic voice or a look-alike video). Target total >= 85.
If it fails: fix only the deficient component (palette, a scene, the script, the mix), re-check, keep the rest.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "narration"))

WEIGHTS = {"visual_aesthetic": 15, "visual_originality": 15, "narration_naturalness": 20, "animation_relevance": 15,
           "educational_clarity": 10, "narrative_engagement": 10, "av_sync": 5, "brand_consistency": 5, "mobile_readability": 5}
FLOORS = {"narration_naturalness": 70, "visual_originality": 70}

def auto_scores(ep, rd):
    out, why = {}, {}
    b = json.load(open(os.path.join(ep, "creative-brief.json"))) if os.path.exists(os.path.join(ep, "creative-brief.json")) else None
    th = json.load(open(os.path.join(ep, "theme.json"))) if os.path.exists(os.path.join(ep, "theme.json")) else None
    if b:
        d = b["diversity"]; s = 100 * (1 - 0.7 * d["max_last3"] - 0.3 * d["mean_last10"]) - 15 * len(d["flags"])
        out["visual_originality"] = max(0, round(s)); why["visual_originality"] = f"max sim {d['max_last3']}, mean {d['mean_last10']}, flags {d['flags']}"
    else:
        out["visual_originality"] = 40; why["visual_originality"] = "no creative brief: default look"
    nm_p = os.path.join(rd, "narration.json")
    spec = json.load(open(os.path.join(ep, "spec.json")))
    import script_lint
    L = script_lint.lint(spec)
    n = 100 - 25 * len(L["fail"]) - 4 * len(L["warn"])
    if os.path.exists(nm_p):
        nm = json.load(open(nm_p))
        if nm["unspeakable_leftovers"]:
            n -= 30
        if not 145 <= nm["wpm_speech"] <= 175:
            n -= 10
        if len(nm["passages"]) >= len(spec["scenes"]):
            n -= 5   # every scene synthesized alone: little cross-sentence prosody
        why["narration_naturalness"] = f"lint fail {len(L['fail'])} warn {len(L['warn'])}; wpm {nm['wpm_speech']}; passages {len(nm['passages'])}"
    else:
        n -= 35; why["narration_naturalness"] = "legacy sentence-by-sentence synthesis (no narration.json)"
    qa_p = os.path.join(rd, "qa-report.json")
    qa = json.load(open(qa_p)) if os.path.exists(qa_p) else {}
    m = qa.get("mastering")
    if m:
        if m.get("voice_minus_bed_1to4k_db", 0) < 12:
            n -= 10
        why["narration_naturalness"] += f"; voice over bed {m.get('voice_minus_bed_1to4k_db')} dB, {m.get('integrated_lufs')} LUFS"
    # proxies can't hear: without a transcription check or a listen, the score is capped
    out["narration_naturalness"] = min(max(0, n), 85)
    why["narration_naturalness"] += "; capped at 85 until heard (listen or transcription)"
    out["av_sync"] = 95 if os.path.exists(nm_p) else 75
    why["av_sync"] = "phrase onsets measured from the audio" if os.path.exists(nm_p) else "character-proportional cue estimate"
    if qa and not qa.get("duration_ok", True):
        out["av_sync"] -= 20
    if th:
        c = th["checks"]; out["mobile_readability"] = 100 if c["ok"] else 70
        why["mobile_readability"] = f"ink {c['ink_on_bg']}:1, accent {c['accent_on_bg']}:1"
    else:
        out["mobile_readability"] = 85; why["mobile_readability"] = "v1 navy look (known readable)"
    out["brand_consistency"] = 90; why["brand_consistency"] = "handle + Inter system + lockup (verify on frames)"
    return out, why

def score(ep, rd, judged=None):
    a, why = auto_scores(ep, rd)
    j = judged or {}
    s = {k: (j[k]["score"] if isinstance(j.get(k), dict) else j.get(k)) for k in WEIGHTS if k in j}
    s.update({k: v for k, v in a.items() if k not in s})
    if isinstance(j.get("narration_listened"), (int, float)):
        s["narration_naturalness"] = j["narration_listened"]
    missing = [k for k in WEIGHTS if k not in s]
    total = round(sum(s.get(k, 0) * w for k, w in WEIGHTS.items()) / 100, 1)
    floors = [f"{k} {s.get(k)} < {v}" for k, v in FLOORS.items() if s.get(k, 0) < v]
    return {"scores": s, "why": {**why, **{k: (j[k].get("why") if isinstance(j.get(k), dict) else "") for k in j}},
            "missing_judged": missing, "total": total, "floors_failed": floors,
            "pass": total >= 85 and not floors and not missing}

if __name__ == "__main__":
    ep, rd = sys.argv[1], sys.argv[2]
    j = json.load(open(sys.argv[sys.argv.index("--judged") + 1])) if "--judged" in sys.argv else None
    r = score(ep, rd, j); print(json.dumps(r, indent=1))
