"""Narration v3 (2026-12-11): passage-level synthesis with Kokoro, timed for the animation.

Why: the old path (render_episode.tts_scene) synthesized every SENTENCE on its own, at 1.04-1.10x speed,
and glued them with random silences. Each sentence started from a "cold" prosody state, so every line
sounded like a fresh announcement, and the joins had identical-sounding resets. v3 instead:

  1. reads each scene's spoken line (`narration`, falling back to `tts`), normalizes it (normalize.py),
  2. groups consecutive scenes into PASSAGES at natural narrative boundaries (a spec `beat` change, a
     question, or ~45 words), and synthesizes each passage in ONE Kokoro call so intonation runs across
     sentences the way a person reading a paragraph does,
  3. sets speed per beat, never above 1.0 by default (opening 1.00, context 1.00, explanation 0.95,
     reveal 0.96, conclusion 0.97): the narrator slows for the mechanism, not for everything,
  4. finds the scene boundaries inside a passage at the model's own pauses (nearest quiet run to the
     phoneme-proportional estimate), so the animation follows the voice and not the other way round,
  5. puts a beat-aware gap between passages (longer before a reveal, shorter in a run of context),
  6. writes vo_<i>.wav per scene (speech + its share of the following pause) plus narration.wav and
     narration.json (timings, normalized text, checks).

The episode then uses LEAD = TAIL = 0 for its scene clock (the pauses already live in the wavs).
Never stretch or speed up the voice to fit a timeline: retime the animation instead.
"""
import json, os, re, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, HERE)
from normalize import normalize, leftovers  # noqa: E402

SR = 24000
CFG_PATH = os.path.join(os.path.dirname(HERE), "creative", "config.json")
DEFAULTS = {
    "engine": "kokoro-v1.0",
    "model": "/home/claude/tts/kokoro.onnx",
    "voices": "/home/claude/tts/voices.bin",
    "base_speed": 1.0,
    "beat_speed": {"opening": 1.0, "context": 1.0, "explanation": 0.95, "reveal": 0.96, "conclusion": 0.97},
    "passage_max_words": 62,
    "gap_s": {"default": 0.34, "after_question": 0.42, "before_reveal": 0.52, "before_conclusion": 0.44, "same_beat": 0.30},
    "first_lead_s": 0.12,
    "final_tail_s": 0.45,
}

def config():
    c = dict(DEFAULTS)
    if os.path.exists(CFG_PATH):
        c.update(json.load(open(CFG_PATH)).get("narration", {}))
    return c

def spoken_line(sc):
    return (sc.get("narration") or sc.get("tts") or "").strip()

def beat_of(sc, i, n):
    d = sc.get("delivery")
    b = sc.get("beat") or (d.get("beat") if isinstance(d, dict) else None)
    if b:
        return b
    if i == 0:
        return "opening"
    if i == n - 1:
        return "conclusion"
    return "explanation"

def passages(spec, max_words):
    """Group scene indices. A new passage starts on a beat change, after a question, or past max_words."""
    sc = spec["scenes"]; n = len(sc); groups, cur, words = [], [], 0
    for i, s in enumerate(sc):
        w = len(spoken_line(s).split())
        forced = s.get("passage_break")
        if cur:
            prev = sc[cur[-1]]
            new = (forced is True or beat_of(s, i, n) != beat_of(prev, cur[-1], n)
                   or spoken_line(prev).endswith("?") or words + w > max_words)
            if forced is False:
                new = False
            if new:
                groups.append(cur); cur, words = [], 0
        cur.append(i); words += w
    if cur:
        groups.append(cur)
    return groups

def _rms_frames(a, fr):
    m = len(a) // fr * fr
    return np.sqrt((a[:m].reshape(-1, fr) ** 2).mean(1) + 1e-12)

def find_split(audio, est_s, window=0.9, quiet_db=-32):
    """Center of the best quiet run near est_s (seconds). Falls back to est_s."""
    fr = int(0.01 * SR); r = _rms_frames(audio, fr)
    q = r <= r.max() * 10 ** (quiet_db / 20)
    c = int(est_s / 0.01); lo, hi = max(0, c - int(window / 0.01)), min(len(q), c + int(window / 0.01))
    best, bs = None, -1e9
    i = lo
    while i < hi:
        if q[i]:
            j = i
            while j < len(q) and q[j]:
                j += 1
            ln = j - i
            if ln >= 4:  # >= 40 ms of quiet
                mid = (i + j) / 2
                score = ln * 1.0 - abs(mid - c) * 0.25
                if score > bs:
                    bs, best = score, (i, j)
            i = j
        else:
            i += 1
    if best is None:
        return est_s, 0.0
    i, j = best
    return ((i + j) / 2) * 0.01, (j - i) * 0.01

def _write(path, a):
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype("int16").tobytes())

def narrate(spec, out, voice, kokoro=None, force=False):
    """Returns dict(durations=[per-scene seconds incl. trailing pause], lead=first_lead_s, track=path, ...)."""
    c = config(); os.makedirs(out, exist_ok=True)
    meta_p = os.path.join(out, "narration.json")
    sc = spec["scenes"]; n = len(sc)
    if not force and os.path.exists(meta_p) and all(os.path.exists(os.path.join(out, f"vo_{i}.wav")) for i in range(n)):
        m = json.load(open(meta_p))
        if m.get("voice") == voice and m.get("lines") == [spoken_line(s) for s in sc]:
            return m
    if kokoro is None:
        from kokoro_onnx import Kokoro
        kokoro = Kokoro(c["model"], c["voices"])
    norm, changes, bad = [], [], []
    for s in sc:
        t, ch = normalize(spoken_line(s)); norm.append(t); changes.append(ch); bad += leftovers(t)
    groups = passages(spec, c["passage_max_words"])
    seg_audio = [None] * n; info = []
    for gi, g in enumerate(groups):
        b = beat_of(sc[g[0]], g[0], n)
        spd = round(c["base_speed"] * c["beat_speed"].get(b, 1.0), 3)
        if sc[g[0]].get("speed_hint"):
            spd = round(spd * float(sc[g[0]]["speed_hint"]), 3)
        text = " ".join(norm[i] for i in g)
        audio, _ = kokoro.create(text, voice=voice, speed=spd, lang="en-us", trim=True,
                                 sentence_pause=0.0, clause_pause=0.0)
        audio = np.asarray(audio, np.float32)
        # phoneme-proportional estimate of where each scene ends, snapped to the model's own pause
        ph = [max(1, len(kokoro.tokenizer.phonemize(norm[i], "en-us").replace(" ", ""))) for i in g]
        cuts, acc, tot, dur = [0], 0, sum(ph), len(audio) / SR
        for k in range(len(g) - 1):
            acc += ph[k]
            at, ql = find_split(audio, dur * acc / tot)
            cuts.append(int(at * SR))
        cuts.append(len(audio))
        for k, i in enumerate(g):
            seg_audio[i] = audio[cuts[k]:cuts[k + 1]]
        info.append({"scenes": g, "beat": b, "speed": spd, "seconds": round(dur, 2), "words": len(text.split()),
                     "wpm": round(len(text.split()) / dur * 60, 1)})
    # inter-passage gaps, by what comes next
    G = c["gap_s"]
    for gi, g in enumerate(groups[:-1]):
        last, nxt = g[-1], groups[gi + 1][0]
        b_next = beat_of(sc[nxt], nxt, n); b_cur = beat_of(sc[last], last, n)
        if spoken_line(sc[last]).endswith("?"):
            gap = G["after_question"]
        elif b_next == "reveal":
            gap = G["before_reveal"]
        elif b_next == "conclusion":
            gap = G["before_conclusion"]
        elif b_next == b_cur:
            gap = G["same_beat"]
        else:
            gap = G["default"]
        if sc[last].get("hold_after"):
            gap += float(sc[last]["hold_after"])
        seg_audio[last] = np.concatenate([seg_audio[last], np.zeros(int(gap * SR), np.float32)])
    seg_audio[-1] = np.concatenate([seg_audio[-1], np.zeros(int(c["final_tail_s"] * SR), np.float32)])
    lead = c["first_lead_s"]
    seg_audio[0] = np.concatenate([np.zeros(int(lead * SR), np.float32), seg_audio[0]])
    # caption-phrase timing inside each scene (so animation lands on the words, not on a character estimate)
    chunk_times = []
    for i, a in enumerate(seg_audio):
        parts = [p.strip() for p in (sc[i].get("caption") or spoken_line(sc[i])).split("|") if p.strip()]
        fr = int(0.01 * SR); r = _rms_frames(a, fr); loud = np.flatnonzero(r > r.max() * 10 ** (-30 / 20))
        on, off = (loud[0] * 0.01, (loud[-1] + 1) * 0.01) if len(loud) else (0.0, len(a) / SR)
        ph = [max(1, len(kokoro.tokenizer.phonemize(normalize(p_)[0], "en-us").replace(" ", ""))) for p_ in parts]
        ts, acc = [round(on, 3)], 0
        for k in range(len(parts) - 1):
            acc += ph[k]
            est = on + (off - on) * acc / sum(ph)
            at, _ = find_split(a, est, window=0.3, quiet_db=-28)
            ts.append(round(max(ts[-1] + 0.15, at), 3))
        chunk_times.append(ts)
    durs = []
    for i, a in enumerate(seg_audio):
        _write(os.path.join(out, f"vo_{i}.wav"), a); durs.append(len(a) / SR)
    track = np.concatenate(seg_audio)
    _write(os.path.join(out, "narration.wav"), track)
    words = sum(len(t.split()) for t in norm)
    speech = sum(p["seconds"] for p in info)
    meta = {"engine": c["engine"], "voice": voice, "lines": [spoken_line(s) for s in sc], "spoken": norm,
            "normalized_changes": [[list(x) for x in ch] for ch in changes], "unspeakable_leftovers": bad,
            "passages": info, "durations": [round(d, 3) for d in durs], "lead": c["first_lead_s"], "chunk_times": chunk_times,
            "total_s": round(len(track) / SR, 2), "words": words, "wpm_speech": round(words / speech * 60, 1),
            "wpm_overall": round(words / (len(track) / SR) * 60, 1)}
    json.dump(meta, open(meta_p, "w"), indent=2)
    return meta

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); out = sys.argv[2]; voice = sys.argv[3] if len(sys.argv) > 3 else "af_sarah"
    m = narrate(spec, out, voice, force=True)
    print(json.dumps({k: m[k] for k in ("total_s", "words", "wpm_speech", "wpm_overall", "passages", "unspeakable_leftovers")}, indent=1))
