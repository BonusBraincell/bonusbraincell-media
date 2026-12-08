# Vox motion kit v1 · default look from 2026-12-08

Rob approved this look on 2026-12-07 ("fold it into our workflow moving forward"). The reference is trey's Vox-style map explainer (x.com/treyscalez/status/2130053267354689982, Alaska purchase): an engraved paper map, a camera that flies between places, typed FIG cards, ransom-note numbers and grayscale paper cutouts. **Every pixel is code**: no image model, no stock, no After Effects. Reference episode: `examples/greenland.py` (a remake of BB-20261205-024; pilot render 2026-12-07).

## What it replaces and what stays
- **Replaces** the v4 look (`world.py` environments, Inter-on-navy chrome, v4 covers from `make_cover.py`, kinetic captions) for every episode.
- **Stays:** workflow v4's editorial rules (episode record, narrative structures, animation approaches, `explain` fields, fact-check, editorial gate), the house length (35-50 s, `duration_range` [30, 55]), the approved narrator roster (`voices.json`), Kokoro audio (`render_episode.tts_scene`, room tone), `sfx.py` sound effects and music bed, caption copy rules and posting.
- **Routing (Rob, 2026-12-07):** stories that move across geography → Vox **map** episode. Topics with no map → for now, still Vox: the same paper desk, FIG cards, cutouts and ransom numbers, with an inset locator map or a document/diagram cutout as the stage. A 3D Blender track (Finn Ardley's Claude + Blender approach, `bpy` 5.3 headless in the cloud workspace) is planned for non-map topics and is **not live yet**: don't use it until it lands in `templates/`.

## The look (rules)
1. **Paper:** off-white `#ECE9E1`, fibre grain that changes every 3 frames (stop-motion boil), soft vignette. Never pure white or flat color.
2. **Map** (`MapTex`, Natural Earth 1:50m, public domain): Mercator; horizontal hairlines at sea; 5 ripple contours hugging every coast; diagonal hatch on land; heavy ink coastline; dashed 10° graticule. Build a high-detail level of detail (`ppd` 16-24) for the episode's region plus the world level (`ppd` 8).
3. **One highlight color:** mustard `#E5AE26` with crosshatch, only for the thing to track (region, line, tag). Everything else is ink and paper.
4. **Type:** Source Serif 4 for headlines, captions and letter-spaced place names (italic for seas); Courier Prime Bold for FIG tabs; Special Elite for yellow place tags; Anton/serif/typewriter mix only inside ransom tiles.
5. **FIG card** top-left (x 56, y 250): torn paper, yellow "FIG. 0n" tab, short serif headline typed on (≤ 3 lines, ≤ 24 chars per line). One card per scene, numbered in order.
6. **Ransom-note tiles** for the one number or phrase per scene that matters (`ransom()`), popping in letter by letter on the word that says it. Max ~14 characters per row, max two rows.
7. **Cutouts:** grayscale paper props with a white rim and drop shadow (`cut_ship`, `cut_square`, `cutout_poly` for moved regions). No real people's likenesses: draw generic figures or objects.
8. **Camera:** one move per sentence (`cam_at` keys = lon, lat, span°). Eased, never static for more than ~3 s; push in on the payoff.
9. **Ink marks:** hand-drawn circles (`ink_circle`), dashed routes (`dashed_line`), compass rose, yellow tags for places and values.
10. **Captions:** two balanced serif lines on a cream paper strip at y 1430 (inside every platform guide), ≤ 30 characters per caption, timed to the narration phrases. These replace kinetic captions in Vox episodes.
11. **Cover = frame 0:** the hook map with highlights + a big FIG card headline (the question) + one ransom phrase; fills the 3:4 crop (y 240-1680) with no dead space. Saved as cover.png/cover.jpg by the script.
12. **True size:** whenever a region is moved, use `true_shape()` (equal-area in and out). Never scale a shape by eye.

## How a daily run uses it
1. Copy `templates/vox/examples/greenland.py` to `episodes/<D>_<slug>/vox_scenes.py`. Keep the narration, timing, caption, cover, render, audio and QA blocks; rewrite the map regions, highlights and the scene functions `s0…sN` (one per spec scene) for the new topic. Use `cue(scene, phrase)` so visuals land on the words.
2. Spec as usual (record, scenes with `tts` and `caption` phrases split by `|`, `duration_range`, `music`), plus `"workflow": "vox"` and `"scene_module": "vox_scenes.py"`.
3. Preview: `python3 vox_scenes.py spec.json OUT --stills` writes the cover plus 3 stills per scene in about a minute; read them and fix overlaps (ransom tiles vs props, tags at the frame edge, cards covering the highlighted region).
4. Render: `python3 vox_scenes.py spec.json OUT` → `video.mp4`, `cover.png/.jpg`, `captions.srt`, `qa-report.json`. The raw encode is large because of the grain: re-encode before upload with `ffmpeg -i video.mp4 -c:v libx264 -preset slow -crf 27 -pix_fmt yuv420p -c:a copy -movflags +faststart final.mp4` (about 45-50 MB per minute) and post `final.mp4` as `video.mp4`.
5. QA as in WORKFLOW-v4 §9 with the Vox rules above; `qa-report.json` must show `pass_: true` and an approved narrator.

## Assets and rights
`assets/`: Natural Earth 1:50m land and countries (public domain); Source Serif 4, Courier Prime and Anton (SIL Open Font License 1.1); Special Elite (Apache 2.0); all from github.com/google/fonts and github.com/nvkelso/natural-earth-vector. All drawings are original code. List these under asset provenance in `sources-and-rights.md`.
