# BB-20261215-042 · How does a Formula 1 car stick to the track? · sources and rights

Slot B, 2026-12-15. Lane: built. Series: How Does That Even Work? Look: 3D studio. Every source below was opened in this run (2026-12-15).

## Claim ledger
| # | Claim (as used) | Where used | Source (publisher, date) | Supporting figure / passage (≤15 words) |
|---|---|---|---|---|
| 1 | An F1 car's wings are airplane wings flipped upside down | narration S1, caption, one-liner, description | Racer, "How do wings on race cars work?" (racer.com/racerpedia, undated); F1.com "F1 EXPLAINS: Downforce and why F1 cars have wings" (Oct 11 2024, McLaren's Emel Cankaya) | Racer: "A race car wing is essentially an aircraft wing turned upside down." F1.com: wings "turned upside down, to generate downforce instead of lift" |
| 2 | Air speeds up under the (inverted) wing, so pressure there drops; higher pressure on top pushes it down = downforce | narration S2, labels FASTER AIR / LOW / HIGH PRESSURE | Racer (wings explainer); USC Illumin, Sean Cheng, "The Ground Effect…" (May 15 2026) | Racer: "low pressure is now created underneath the wing, and higher pressure sits above it"; air "moves faster over the top (curved) surface" of an aircraft wing (inverted: the curved surface faces down). USC: "This difference in airflow speeds above and beneath the car changes air pressure." |
| 3 | Downforce = an aerodynamic force pushing the car down onto the track (growth with speed: Mercedes only, row 6) | S2, TL;DR, description | Racer, "What is downforce?"; Mercedes-AMG F1 "Feature: Downforce in Formula One explained" (undated) | Racer: "the aerodynamic force that pushes a race car down onto the track" |
| 4 | The floor works the same way: air sped up in the gap under the car makes low pressure that pulls the car toward the track | narration S3, label FAST AIR UNDER THE FLOOR, PULLED DOWN | Racer, "What is ground effect?"; USC Illumin (May 15 2026) | Racer: "air passing through that gap speeds up"; USC: "The increase in speed beneath the car decreases the pressure beneath it" |
| 5 | That push presses the tires into the track → more grip → faster corners | narration S4, labels | Racer, "What is downforce?"; F1.com (McLaren, Oct 11 2024); Mercedes-AMG F1 (grip and traction on corner entry/exit; no mention of tires) | Racer: "increases the tires' contact patch load, which increases the maximum grip available for cornering"; F1.com: "to generate more grip and go faster through corners" |
| 6 | Downforce grows with speed; on Mercedes' pre-2026 car, at about 150 km/h (≈93 mph) downforce roughly matched the car's weight | narration S5, on-screen 93 MPH, "≈ CAR'S WEIGHT", note line | Mercedes-AMG F1 "Feature: Downforce in Formula One explained" (mercedesamgf1.com, undated; image files dated 2022-10-26) | "At around 150 km/h the car makes as much downforce as it weighs"; at top speed "probably three or four times" the weight. Single source, and the page states a 795 kg minimum weight (pre-2026 rules): attributed and dated on screen and in narration ("On Mercedes' pre-2026 car"). The Race reports 2026 cars have less downforce, so no 2026 figure is claimed. 150 km/h ÷ 1.609 = 93.2 mph (conversion run in code). |
| 7 | The catch is drag, which slows the car on straights | narration S6 | Racer, "What is downforce?"; Mercedes-AMG F1; USC Illumin | Racer: "also creates aerodynamic drag, which slows the car down on straights" |
| 8 | 2026 F1 cars have movable front and rear wing elements: opened on straights (in set activation zones, per The Race) (Straight Mode, less drag and downforce), closed for corners (Corner Mode) | narration S6, labels STRAIGHT MODE / CORNER MODE, note "2026 F1 rules" | F1.com, Matt Youson, "2026 REGULATIONS EXPLAINED: … new aerodynamics" (Jan 27 2026) | "Both the front and rear wings have active – i.e. moveable – elements"; open: "both drag and downforce are reduced"; "(Corner Mode)" / "(Straight Mode)" |
| 9 | A large, blunt roof box can cut fuel economy by up to a quarter (10%-25%) at interstate speeds (65-75 mph) | narration S7, "up to 25%" + sub-line, pearl-free | fueleconomy.gov (DOE/EPA) "Driving More Efficiently"; second: ORNL news release, Apr 9 2014 | fueleconomy.gov: "10% to 25% at Interstate speeds (65 mph to 75 mph)"; ORNL: Corolla "from 42.5 mpg at 60 mph to 33 mpg, or 22 percent" |
| 10 | Knowledge pearl: teams pick rear-wing size per track: small where straight-line speed matters, large at slow, twisty Monaco | IG/TikTok Knowledge pearl, pinned comment | F1.com (McLaren's Emel Cankaya, Oct 11 2024) | "Drag slows you down, so you want a small rear wing"; at Monaco "you would want a large rear wing" |

Not used (unconfirmed or single-source risk): "drive upside down" claims; share of downforce from the floor (Mercedes page undated, may not reflect 2026 cars); FIA downforce/drag percentage targets; 2026 minimum weight.

## Assumptions and labels
- Wing, flow lines, beads, pressure zones and arrows are qualitative illustrations (tagged ILLUSTRATIVE / ILLUSTRATIVE FLOW), not CFD.
- Car and SUV are generic toy models with no team livery or brand (tagged GENERIC CAR / GENERIC SUV). The 2026 movable rear-wing flap is shown simplified (rear wing only; the note says front and rear).
- Columns in S5 show the Mercedes ratio qualitatively (tagged NOT TO SCALE); the speed counter runs to the 93 mph conversion of Mercedes' 150 km/h.

## Fact-check
- Pass 1 (desk, before scripting): core claim (inverted wing + floor make downforce that adds tire grip, at the cost of drag) confirmed by Racer, F1.com, Mercedes-AMG F1, USC Illumin. Dropped floor-share and upside-down claims.
- Pass 2 (fresh agent, WebFetch only, 10 URLs, ~22 claims): round 1 FAIL, 1 must-fix applied: the Mercedes 150 km/h = car weight figure is for its pre-2026 car (795 kg era) and is now dated in narration, on screen and in the description. Optional applied: 'flatten/tilt back' -> 'open/close' (source wording); pearl dated (2024); ledger row 5 corrected and row 3 noted (growth with speed rests on Mercedes only). 'Set activation zones' (The Race, opened by the checker) kept in the ledger only, not published. Round 2: PASS (0 must-fix).

## Asset provenance and rights
- All visuals code-built with templates/studio3d (Blender/bpy Workbench; Blender is a GPL tool, the rendered output is ours). Models are original code (primitives). No photos, stock footage, logos, liveries or image models.
- Fonts: Inter (SIL Open Font License 1.1).
- Narration: Kokoro am_fenrir, Apache-2.0 (synthetic AI voice; AI label on every platform).
- Sound effects and music: synthesized (templates/sfx.py).
