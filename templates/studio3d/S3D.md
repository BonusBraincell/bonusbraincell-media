# 3D studio kit v1 · live from 2026-12-08

Rob, 2026-12-08: "it shouldn't always be vox, but when the topic is applicable and maps/movements are relevant you should use vox." The 2026-12-08 snail episode would have done better in 3D. This kit is the 3D track for everything that isn't a map story. Reference episode: `examples/planes.py` + `examples/planes.spec.json` ("How do planes actually fly?", rendered 2026-12-08, not posted).

## Style routing (decide per episode, record it in the run log)
| The story is mostly about… | Look |
|---|---|
| Places, borders, routes, things moving across geography, where something is or spreads (shipping lanes, pipelines, migrations, map distortions, territory) | **Vox map** (`templates/vox/`) |
| How a machine, vehicle, device or natural mechanism works inside; forces, flows, scale, parts (planes, rockets, submarines, centrifuges, engines, reactors, elevators, the body) | **3D studio** (this kit) |
| Business, law or money with no map (mergers, ownership, rules) | **3D studio** by default (objects as metaphors: company blocks, stacks, valves, scales); Vox desk only if the story really is a paper trail |
| A topic that has both (submarine hiding in the ocean = 3D sub + Vox ocean map) | Pick the look of the **central sequence**; one look per episode |

## Art direction v1 (2026-12-11, pilot): every episode gets its own look
The navy + yellow studio below is now ONE style (`H_classic_navy`), not the default. Before building, run
`templates/creative/art_direction.py brief` (see `templates/creative/CREATIVE.md`); put `"theme": "theme.json"`
in the spec and call `S.use_spec(SPEC, SPEC_PATH)` right after loading the spec (planes.py does). The theme
remaps the named colors (`white`, `metal`, `navy`, `blue`, `sky`, `yellow`, `ground`, `dark`...) to the
episode's palette roles, and sets lighting (studio light / matcap / outline / depth of field / exposure),
backdrop (radial, paper, grid, dots, sky), grade + grain, and title/label/caption treatments. Keep using the
color NAMES in episode code so a theme can re-skin it; use hexes only for truly fixed colors. Follow the
brief's opening composition, staging and camera language. Rules 3, 6 and 7 below read "accent" for yellow.
With no theme, output is pixel-identical to v1.

## The look (rules)
1. **Engine:** Blender Workbench via `bpy` (pip). EEVEE and Cycles are far too slow on the 2-CPU workspace (EEVEE ~12 s/frame, Cycles ~25 s/frame); Workbench is ~1 s/frame at 720x1280, upscaled to 1080x1920. Studio light, soft shadows, cavity edges, dark object outlines, transparent film over a navy studio gradient (`backdrop()`).
2. **Models:** built from primitives in code (`box`, `cyl`, `cone`, `sphere`, `torus`, `extrude_profile`, `naca4`, `arrow`, `tube`). Simple, clean, toy-model proportions; no imported meshes, no image model, no stock. Recognizable silhouette first, detail second.
3. **One highlight color:** brand yellow `#F8D607` only for the thing to track (the wing, the lift arrow, the U-235). Everything else white/metal/navy/blue; orange/blue only to show a contrast (high/low, hot/cold).
4. **Camera:** one move per sentence (`cam_key`), eased. Hard cuts between "stages" (hero shot → cutaway → hero) are fine; keep each stage far apart and hide the other with keyframed `clip_end` (see planes.py).
5. **Mechanism visible:** the central sequence must show cause → effect in motion (flow lines drawing on with `grow()`, parts moving, arrows popping with `pop()`). Anything not to scale or qualitative gets an on-screen `tag()` ("ILLUSTRATIVE", "NOT TO SCALE").
6. **Type (overlay, Pillow):** Inter Black titles with one *yellow* phrase at top (y ≈ 300), pill `label()`s with leader lines to projected 3D anchors (`project()`), one `big_number()` per scene for the number/word that matters, `caption()` two balanced lines at y 1430, `handle()`. Titles ≤ 3 lines; labels never cover the highlighted object or the caption.
7. **Cover = frame 0:** the hero model large in the frame + the question in big Inter Black (`cover_title` in the spec, *starred* word in yellow); fills the 3:4 crop with no dead space.
8. **Sensitive mechanisms** (nuclear, weapons, explosives, drugs): show the principle at encyclopedia level only (e.g. "spinning makes heavier molecules drift outward"). Never real dimensions, speeds, materials, quantities, cascade layouts or process parameters.

## How a daily run uses it
1. Copy `templates/studio3d/examples/planes.py` to `episodes/<D>_<slug>/scenes3d.py`. Keep the narration/timing, worker, overlay plumbing, audio and QA blocks; rewrite `build()` (models, keyframes, camera), `anchors` and `overlays()` for the topic. Use `G(scene, phrase)` so motion lands on the words.
2. Spec as usual (record, scenes with `tts` and `|`-split `caption`, `duration_range` [30, 55], `music`) plus `"workflow": "studio3d"`, `"scene_module": "scenes3d.py"`, `"cover_title"`.
3. Preview: `python3 scenes3d.py spec.json OUT --stills` (~2 min) writes `cover.jpg` and 3 stills per scene. Read them; fix framing (model cut off, too small), labels colliding, anything under the caption.
4. Render: `python3 scenes3d.py spec.json OUT` (~25-35 min for 45 s: two Blender workers, then overlay + encode). Then `ffmpeg -i OUT/video.mp4 -c:v libx264 -preset slow -crf 24 -pix_fmt yuv420p -c:a copy -movflags +faststart OUT/final.mp4` and post `final.mp4`.
5. QA: `qa-report.json` `pass_: true`, approved narrator, plus WORKFLOW-v4 §9 frame checks with the rules above.
6. If the 3D render fails and can't be fixed in the run, fall back to Vox desk and say so in the run log.

## Assets and rights
`assets/`: Inter (SIL Open Font License 1.1, github.com/rsms/inter). Blender/bpy is GPL; rendered output is ours. All models are original code. Narration Kokoro (Apache-2.0), sound effects and music synthesized (`templates/sfx.py`).
