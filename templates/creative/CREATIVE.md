# Creative direction + human narration v1 · 2026-12-11 (PILOT until Rob approves)

Rob, 2026-12-11: the last four videos raised the baseline (3D, depth, blue-and-yellow) but look too alike,
and the voiceovers still sound generated. Goal: **consistency of quality, not of template**, and a narrator
who sounds like a curious person explaining something to a friend. Nothing published is touched.

## Measured problem (audit)
- **Visual sameness:** every studio3d episode used the same navy gradient, round navy stage, white/metal
  materials, yellow highlight, centered top title, dark caption pill, outlined objects and a centered hero
  object. On the new similarity score (`art_direction.py`), consecutive uploads Dec 7-10 scored
  **0.77-0.95** (1.0 = identical look). The kit hardcoded all of it (`s3d.py` constants).
- **Robotic narration, from the pipeline not just the model:** (1) every sentence synthesized in its own
  Kokoro call, so each starts from a cold prosody state; (2) speed pushed to 1.04-1.10x; (3) random 0.20-0.60 s
  gaps glued between sentences plus 0.53 s at every scene join (20.7% of the track was silence); (4) scripts
  were the captions (fragments, "..." holds); (5) no normalization: Kokoro's phonemizer reads "$1" as
  "dollar one", "1997" as "nineteen hundred ninety seven", "CO2" as "co two"; (6) the 3D kit mixed by peak
  normalization only (no loudness target, no ducking).

## What runs now (per episode)
1. **Creative brief** (before any asset):
   `python3 templates/creative/art_direction.py brief --title "…" --category <lane topic> --tags a,b,c --post-id BB-… --out episodes/<D>_<slug> [--why "…"] [--narrative-opening …] [--metaphors "a;b"]`
   → `creative-brief.md/json` (style, palette, opening composition, staging, camera language, transitions,
   motion vocabulary, materials, avoid-list, diversity check) + `theme.json` (render preset).
   Fit to the subject decides first; novelty against the last 10 uploads second. You may override style or
   palette with `--style/--palette` and an editorial `--why`.
2. **Spec:** add `"theme": "theme.json"` and `"narration_engine": "v3"`; per scene `narration`, `caption`
   (subtitles, same words), `beat`, `delivery`, `on_screen`, `animation` (see `templates/prompts/script-writing-v3.md`).
3. **Lint the script:** `python3 templates/narration/script_lint.py spec.json` must pass.
4. **Build scenes** from `templates/studio3d/examples/planes.py` (now theme- and v3-aware). Follow the brief's
   composition and camera language; cue animation with phrases: `G(3, "raise prices")`, not indices.
5. **Render** as before. The voice is synthesized per passage, normalized, and its measured phrase onsets
   drive the animation. Audio is mastered (`audio_post.py`: voice EQ/de-ess/2.2:1 comp, music ducking,
   −14 LUFS / −1.5 dBTP).
6. **QA gate:** `python3 templates/creative/qa_rubric.py EPISODE RENDER --judged judged.json` (≥ 85 total,
   narration and originality floors ≥ 70). Fix only the failing component.
7. **After publishing:** `python3 templates/creative/art_direction.py record EPISODE` (diversity memory).

## Files
| File | Role |
|---|---|
| `creative/styles.json` | Style library A-G + classic navy + Vox (render presets + direction) |
| `creative/palettes.json` | 22 palettes (dominant/supporting/accent + mode); roles derived and contrast-checked |
| `creative/art_direction.py` | brief / check / record / swatch; palette engine; similarity; floor calibration |
| `creative/floor_probe.py` | Renders a floor patch so light themes get a seamless sweep |
| `creative/history.jsonl` | Visual diversity memory (backfilled with the last 13 uploads) |
| `creative/qa_rubric.py` | Weighted pre-publish rubric with floors |
| `creative/config.json` | Voice, pacing, gaps, loudness and provider settings (no code edits needed) |
| `studio3d/s3d.py` | Theme support: palette role remap, lighting/matcap/DOF/exposure, backdrops (radial, paper, grid, dots, sky), grade + grain, title/label/caption treatments |
| `narration/normalize.py` + `pronunciations.json` | Speech normalization + reusable dictionary |
| `narration/narrate.py` | Passage-level synthesis, beat pacing, measured phrase timing |
| `narration/audio_post.py` | Mastering + ducking + loudness metrics |
| `narration/script_lint.py` | Spoken-English gate |
| `prompts/script-writing-v3.md` | The scriptwriting prompt (four outputs per scene) |

## Limits (honest)
- Kokoro is still the engine. Better phrasing, pacing and joins help, but its intonation range is limited.
  The real step change needs an expressive model (ElevenLabs v3 or OpenAI gpt-4o-mini-tts), which needs an
  API key, a network allowance and Rob's OK on cost (see config.json `providers_considered`).
- No speech-to-text QA yet: Whisper models download from huggingface.co, which this workspace can't reach.
  `unspeakable_leftovers` + the lint catch most problems before synthesis; a transcription check can be
  added the day huggingface.co (or an API) is allowed.
- Themes change look, light, materials and type automatically; composition and camera variety still depend
  on the scene author following the brief (`build()` is written per episode).
- The Vox map kit keeps its own paper look (not themed).
