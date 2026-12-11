#!/usr/bin/env python3
"""Spoken-script lint v1 (2026-12-11): the automated half of the human-narration editing pass.

    python3 script_lint.py spec.json [--recent catalog/episodes.json]

Checks the `narration` (or legacy `tts`) of every scene for things that make TTS sound robotic or
make a script sound AI-written. FAIL items must be fixed before synthesis; WARN items need a look.
The other half of the pass is the author reading the script aloud in their head with the questions in
templates/prompts/script-writing-v3.md §Edit pass. This lint does not judge facts.
"""
import json, re, statistics, sys, os

BANNED_OPENERS = [r"^did you know", r"^have you ever wondered", r"here'?s the crazy part", r"here'?s where (it|things) get",
                  r"^what if i told you", r"^imagine this", r"^let'?s dive", r"^buckle up", r"you won'?t believe",
                  r"^ever wondered", r"^picture this", r"^stop scrolling", r"mind[- ]blowing", r"^so,? here'?s the thing"]
AI_TELLS = [r"\bdelve\b", r"\btapestry\b", r"\bseamless(ly)?\b", r"\bgame[- ]changer\b", r"\bin today'?s world\b",
            r"\bit'?s worth noting\b", r"\bunlock\b", r"\bnavigate the\b", r"\brealm\b", r"\bfascinating\b", r"\bincredibly\b",
            r"\bboasts?\b", r"\btestament to\b", r"\bnot just .{1,30} but\b", r"\bmoreover\b", r"\bfurthermore\b"]
FILLER = [r"\bbasically\b", r"\bliterally\b", r"\bactually\b.*\bactually\b", r"\bjust\b.*\bjust\b.*\bjust\b", r"\byou know\b",
          r"\bkind of\b", r"\bsort of\b"]
CONTRACTABLE = [r"\bit is\b", r"\bdo not\b", r"\bdoes not\b", r"\bthey are\b", r"\byou are\b", r"\bthat is\b", r"\bcannot\b",
                r"\bwe are\b", r"\bis not\b", r"\bare not\b", r"\bthere is\b", r"\bwill not\b", r"\bwould not\b"]

def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]

def lint(spec, wpm=157):
    lines = [(sc.get("narration") or sc.get("tts") or "").strip() for sc in spec["scenes"]]
    full = " ".join(lines); low = full.lower()
    S = [s for l in lines for s in sentences(l)]
    words = len(full.split())
    out = {"fail": [], "warn": [], "stats": {}}
    F, Wn = out["fail"].append, out["warn"].append
    if "..." in full or "…" in full:
        F("ellipses: they become dead-air pauses in TTS; write a connected sentence instead")
    if "—" in full or " - " in full:
        F("em dash / spaced hyphen: Rob's house style is no em dashes; use a comma or a new sentence")
    if full.count("!") > 1:
        F(f"{full.count('!')} exclamation marks: forced enthusiasm")
    first = lines[0].lower() if lines else ""
    for p in BANNED_OPENERS:
        if re.search(p, first) or re.search(p, low):
            F(f"formula hook /{p}/: open with the observation, contradiction, event or demonstration itself")
    for p in AI_TELLS:
        if re.search(p, low):
            Wn(f"AI-sounding phrase /{p}/")
    for p in FILLER:
        if re.search(p, low):
            Wn(f"filler /{p}/")
    for p in CONTRACTABLE:
        n = len(re.findall(p, low))
        if n:
            Wn(f"'{p.strip(chr(92) + 'b')}' x{n}: spoken English contracts (it's, don't, they're) unless stressing it")
    lens = [len(s.split()) for s in S]
    short = [s for s in S if len(s.split()) <= 4]
    if lens:
        out["stats"].update(sentences=len(S), mean_words=round(statistics.mean(lens), 1),
                            sd_words=round(statistics.pstdev(lens), 1), short_sentences=len(short))
        if len(short) / len(S) > 0.25:
            F(f"{len(short)}/{len(S)} sentences are 4 words or fewer: fragmented caption-speak ('Supply changes. Demand changes.')")
        if statistics.pstdev(lens) < 3.0 and len(S) >= 5:
            Wn("sentence lengths are too uniform: vary them (a long connected sentence, then a short one)")
    qs = [s for s in S if s.endswith("?")]
    if len(qs) > 2:
        F(f"{len(qs)} rhetorical questions: keep one, maybe two")
    starts = [s.split()[0].lower().strip(",") for s in S if s.split()]
    for a, b, c in zip(starts, starts[1:], starts[2:]):
        if a == b == c:
            F(f"three sentences in a row start with '{a}'"); break
    if any(re.search(r"\b[A-Z]{2,}\b", l) for l in lines):
        Wn("ALL-CAPS tokens in narration: check they are real acronyms (on-screen labels never go in narration)")
    if any(re.search(r"[:;]\s|\(|\)", l) for l in lines):
        Wn("colons, semicolons or brackets read badly aloud; rewrite as speech")
    secs = words / wpm * 60
    out["stats"].update(words=words, est_seconds=round(secs, 1), est_wpm=wpm)
    lo, hi = spec.get("duration_range", [30, 62])
    if not (lo - 3 <= secs + 1.5 <= hi + 3):
        Wn(f"estimated length {secs:.0f}s at {wpm} wpm is outside {lo}-{hi}s: cut words, never speed the voice up")
    for i, sc in enumerate(spec["scenes"]):
        cap = (sc.get("caption") or "").replace("|", " ").split()
        nar = (sc.get("narration") or sc.get("tts") or "").split()
        if cap and [w.strip(".,?!").lower() for w in cap] != [w.strip(".,?!").lower() for w in nar]:
            F(f"scene {i}: caption words don't match the narration (captions are subtitles of what is said)")
    out["pass"] = not out["fail"]
    return out

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    r = lint(spec)
    print(json.dumps(r, indent=1)); sys.exit(0 if r["pass"] else 1)
