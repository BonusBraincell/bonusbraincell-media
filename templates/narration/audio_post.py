"""Audio post-production v1 (2026-12-11): restrained mastering for narration + music + sound effects.

    master(voice, music, sfx, sr, silent_mp4, out_mp4, room=None) -> dict(metrics)

voice/music/sfx/room are float32 mono numpy arrays at `sr` (same length or shorter; padded).
Chain (ffmpeg):
  voice : high-pass 70 Hz -> -2 dB at 250 Hz (mud) -> +1.5 dB at 3.2 kHz (presence, phone speakers)
          -> de-esser -> 2.2:1 compressor (slow-ish, keeps dynamics) -> nothing else
  music : ducked under the voice with a sidechain compressor (about -6 to -9 dB while speaking,
          recovers in ~0.35 s in pauses), so the bed breathes with the narration
  sfx   : untouched (already placed at modest gains)
  mix   : two-pass loudnorm to -14 LUFS integrated, -1.5 dBTP, then a true-peak limiter
No silence removal here: the pauses written by narrate.py are part of the performance.
"""
import json, os, subprocess, tempfile
import numpy as np

VOICE_CHAIN = ("highpass=f=70,equalizer=f=250:t=q:w=1.1:g=-2,equalizer=f=3200:t=q:w=1.0:g=1.5,"
               "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-21dB:ratio=2.2:attack=12:release=160:makeup=1.6")
DUCK = "sidechaincompress=threshold=0.025:ratio=5:attack=40:release=350:makeup=1"
TARGET = {"I": -14.0, "TP": -1.5, "LRA": 11.0}

def _w(path, a):
    np.asarray(a, np.float32).tofile(path)

def _band_db(a, sr, lo=1000, hi=4000):
    if len(a) < sr:
        return -120.0
    n = len(a) // 4096 * 4096
    F = np.abs(np.fft.rfft(a[:n].reshape(-1, 4096) * np.hanning(4096), axis=1)) ** 2
    f = np.fft.rfftfreq(4096, 1 / sr)
    return float(10 * np.log10(F[:, (f >= lo) & (f <= hi)].sum(1).mean() + 1e-20))

def master(voice, music, sfx, sr, silent_mp4, out_mp4, room=None, workdir=None):
    wd = workdir or tempfile.mkdtemp()
    n = max(len(voice), len(music) if music is not None else 0, len(sfx) if sfx is not None else 0)
    pad = lambda a: np.zeros(n, np.float32) if a is None else np.pad(np.asarray(a, np.float32), (0, n - len(a)))
    v, m, s = pad(voice), pad(music), pad(sfx) + (pad(room) if room is not None else 0)
    for k, a in (("v", v), ("m", m), ("s", s)):
        _w(os.path.join(wd, f"{k}.f32"), a)
    inp = []
    for k in ("v", "m", "s"):
        inp += ["-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", os.path.join(wd, f"{k}.f32")]
    graph = (f"[0:a]{VOICE_CHAIN},asplit=2[vo][key];[1:a][key]{DUCK}[md];"
             f"[vo][md][2:a]amix=inputs=3:normalize=0:duration=longest[mix]")
    pre = os.path.join(wd, "premix.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-filter_complex", graph, "-map", "[mix]",
                    "-ar", str(sr), "-c:a", "pcm_f32le", pre], check=True)
    # loudnorm pass 1 (measure)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", pre, "-af",
                        f"loudnorm=I={TARGET['I']}:TP={TARGET['TP']}:LRA={TARGET['LRA']}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = r.stderr[r.stderr.rindex("{"): r.stderr.rindex("}") + 1]; meas = json.loads(js)
    ln = (f"loudnorm=I={TARGET['I']}:TP={TARGET['TP']}:LRA={TARGET['LRA']}:measured_I={meas['input_i']}:"
          f"measured_TP={meas['input_tp']}:measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:"
          f"offset={meas['target_offset']}:linear=true,alimiter=limit=0.84:level=false")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent_mp4, "-i", pre, "-af", ln + ",aresample=48000",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out_mp4], check=True)
    # metrics: final loudness, speech-band voice/bed separation (phone speakers live in 1-4 kHz)
    r2 = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out_mp4, "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    def grab(tag):
        i = r2.rfind(tag)
        return float(r2[i:].split()[1]) if i >= 0 else None
    speaking = np.abs(v) > 0.02
    voice_band = _band_db(v, sr); bed_band = _band_db(m * 0.4 + s, sr)
    return {"integrated_lufs": grab("I:"), "true_peak_dbfs": grab("Peak:"), "lra_lu": grab("LRA:"),
            "voice_minus_bed_1to4k_db": round(voice_band - bed_band, 1), "target": TARGET,
            "voice_chain": VOICE_CHAIN, "ducking": DUCK}
