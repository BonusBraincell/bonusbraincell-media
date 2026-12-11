"""Narration-only A/B samples for the gas-prices pilot (2026-12-11). Same mastering chain on every sample."""
import json, os, subprocess, sys, wave, copy
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "templates")); sys.path.insert(0, os.path.join(ROOT, "templates", "narration"))
import render_episode as RE, narrate as N, audio_post as AP
from kokoro_onnx import Kokoro
K = Kokoro("/home/claude/tts/kokoro.onnx", "/home/claude/tts/voices.bin")
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 24000
old = json.load(open(os.path.join(HERE, "..", "original", "spec.json")))
new = json.load(open(os.path.join(HERE, "..", "B_narration", "spec.json")))

def old_method(spec, voice, out):
    """Production path until today: sentence-by-sentence, per-scene speed 1.04-1.10, lead 0.15 / tail 0.38."""
    parts = []
    for i, sc in enumerate(spec["scenes"]):
        text = sc.get("tts") or sc["narration"]; spd = float(sc.get("speed", 1.07))
        p = f"/tmp/old_{i}.wav"
        RE.tts_scene(RE.clean_tts(text), voice, spd, p, K, np.random.default_rng(1000 + i), {})
        with wave.open(p) as w:
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
        parts += [np.zeros(int(0.15 * SR), np.float32), a, np.zeros(int(0.38 * SR), np.float32)]
    return np.concatenate(parts)

def v3(spec, voice, out, base=None):
    if base:
        cfg = N.config(); N.DEFAULTS["base_speed"] = base
    d = os.path.join("/tmp", out); m = N.narrate(spec, d, voice, kokoro=K, force=True)
    N.DEFAULTS["base_speed"] = 1.0
    with wave.open(os.path.join(d, "narration.wav")) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
    return a, m

def master_mp3(a, name):
    raw = f"/tmp/{name}.f32"; a.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", raw, "-af",
                    AP.VOICE_CHAIN + ",loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100", "-b:a", "160k", os.path.join(HERE, name + ".mp3")], check=True)
    return round(len(a) / SR, 1)

rows = []
which = sys.argv[1:] or ["1", "2", "3", "4"]
if "1" in which:
    rows.append(("1_before_old-script_old-method_am_michael", master_mp3(old_method(old, "am_michael", "o1"), "1_before_old-script_old-method_am_michael")))
if "2" in which:
    nn = copy.deepcopy(new)
    for sc in nn["scenes"]:
        sc["tts"] = sc["narration"]; sc["speed"] = 1.07
    rows.append(("2_new-script_old-method_am_michael", master_mp3(old_method(nn, "am_michael", "o2"), "2_new-script_old-method_am_michael")))
if "3" in which:
    a, m = v3(new, "am_michael", "v3m"); rows.append(("3_after_new-script_v3_am_michael", master_mp3(a, "3_after_new-script_v3_am_michael"), m["wpm_speech"]))
if "4" in which:
    for v in ("af_sarah", "am_fenrir", "af_nova"):
        a, m = v3(new, v, "v3" + v); nm = f"4_after_v3_{v}"; rows.append((nm, master_mp3(a, nm), m["wpm_speech"]))
print(json.dumps(rows, indent=1))
