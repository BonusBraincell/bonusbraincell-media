# Pilot · 2026-12-11 · creative direction v1 + narration v3 (NOT POSTED)

Controlled comparison on BB-20261210-031 "Why do gas prices rise fast but fall slowly?" (same facts, same
sources, same narrator am_michael, same models and scene code). Nothing here is published or scheduled.

| Version | Visual | Narration | File |
|---|---|---|---|
| original | navy studio v1 | old script, sentence-by-sentence Kokoro at 1.04-1.10x | `posts/BB-20261210-031/video.mp4` |
| A | new brief: Premium 3D Editorial + `pump_amber` (cream sweep, matte objects, amber accent, shallow focus) | original | `A_visual_only.mp4` |
| B | navy studio v1 (unchanged) | v3: rewritten for the ear + normalization + passage synthesis + beat pacing + mastering | `B_narration_only.mp4` |
| C | same as A | same as B | `C_complete.mp4` |

Narration-only samples (same mastering chain on each): `voice/1_before…`, `voice/2_new-script_old-method…`,
`voice/3_after…`. Look book of six generated art directions: `look-book-6-art-directions.jpg`. Brief + theme
for A/C: `brief/`. Audit image of the last four uploads: `audit-last-4-uploads.jpg`.

## Measurements
- Look similarity to the previous upload (0-1): last four uploads 0.77-0.95; A/C vs the last three uploads: 0.03.
- Narration: pauses take up 15.1% of the track in v3, down from 20.7% before; v3 speech rate is 156 wpm.
  The v3 script has 153 words against 116 before; it lints clean, while the old one fails on its "..." holds.
  Pitch spread is about the same (8.4 vs 8.5 semitones, p10-p90), so the script and the joins changed,
  not Kokoro's intonation range.
- The v3 cut runs ~63 s (longer script). The house length is 35-50 s, so trim the script for production
  rather than speeding up the voice.

## Not done / limits
- No transcription QA: Whisper models live on huggingface.co, which is blocked from this workspace.
- No ElevenLabs/OpenAI sample: each needs an API key, network access and Rob's OK on cost. vidIQ voiceover
  credits are 0 until Dec 16.
- A/C keep the original episode's geometry and camera, so only the look changed. In production, the brief's
  composition and camera direction apply as well.
