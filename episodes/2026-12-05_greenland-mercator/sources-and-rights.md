# Sources and rights · BB-20261205-024 · Why does Greenland look as big as Africa?

All sources opened in this run (2026-12-05, WebFetch / curl; no browser).

## Claim ledger
| # | Claim (where used) | Source (publisher, date) | Supporting figure / passage |
|---|---|---|---|
| 1 | Africa's area ≈ 30.37 million km² (scene 2 source line, payoff source, caption) | Britannica, "Africa" https://www.britannica.com/place/Africa (no date shown) | "Africa's total land area is approximately 11,724,000 square miles (30,365,000 square km)" |
| 2 | Greenland's area ≈ 2.17 million km² (scene 2/7 source line) | Britannica, "Greenland: Facts & Stats" https://www.britannica.com/facts/Greenland | total area 2,166,086 km² (836,326 sq mi) |
| 2b | Greenland area, second source | Mental Floss, Eden Gordon, "5 Things the Mercator Map Gets Wrong", Sep 9, 2026 https://www.mentalfloss.com/geography/maps/things-mercator-map-gets-wrong | "Africa has a surface area of 11.7 million square miles compared to Greenland's 836,330 square miles" |
| 3 | Africa ≈ 14x Greenland ("about fourteen Greenlands", "Africa = 14 Greenlands", TL;DR, one-liner) | Arithmetic: 30,365,000 / 2,166,086 = 14.02 (rows 1-2). Also Mental Floss (above): Africa "about 14 times" Greenland; NPR/OPB, Joe Hernandez, Jan 7-8, 2026 https://www.opb.org/article/2026/01/07/how-large-is-greenland-really-your-map-may-be-deceiving-you/ : Africa "about 14 times larger"; Wikipedia "Mercator projection" https://en.wikipedia.org/wiki/Mercator_projection : "Greenland appears the same size as Africa, when in reality Africa's area is 14 times as large." Cross-check from our Natural Earth 1:110m outlines (spherical area): 13.7x | |
| 4 | On a Mercator map Greenland looks about as big as Africa (hook, cover) | OPB/NPR (above): Greenland "appears roughly the same size" as Africa; Wikipedia (above). Our own projection of Natural Earth outlines: Greenland's drawn area = 1.08x Africa's | |
| 5 | Mercator's map is from 1569, made for navigation (scene 3, badge) | Britannica, "Mercator projection" https://www.britannica.com/science/Mercator-projection : "introduced in 1569 by Gerardus Mercator"; Mental Floss (above): "created by Flemish cartographer Gerardus Mercator in 1569 ... developed primarily for navigation"; Wikipedia (above): "In 1569, Mercator announced a new projection ... intended the projection to aid navigation" | |
| 6 | A straight line on it is one steady compass heading (scene 3) | Britannica (above): "any straight line on a Mercator projection map is a line of constant true bearing"; Snyder, Map Projections: A Working Manual (USGS PP 1395) excerpt https://www.oc.nps.edu/oc2902w/maps/synder.pdf p. 5: "On the Mercator projection, all rhumb lines, or lines of constant direction, are shown as straight lines."; USGS FAQ https://usgs.gov/faqs/how-are-different-map-projections-used : "a straight line drawn anywhere within its bounds shows a true direction" | |
| 7 | Meridians meet at the poles; on the map they stay parallel, so the north is stretched sideways and vertically by the same amount (scene 4) | Wikipedia (above): parallel "stretched by a factor of 1/cos φ = sec φ"; Mercator alone "balances this East–West stretching by a precisely corresponding North–South stretching"; UBC math (J. Israel) https://personal.math.ubc.ca/~israel/m103/mercator/mercator.html : parallel "stretched by a factor 1/cos(θ) = sec(θ)"; height "must also be" h·sec(θ), image "must be a square" | |
| 8 | 1x / 1.15x / 2x across at 0/30/60° (scene 4 labels) | Formula in row 7; arithmetic: sec 0° = 1, sec 30° = 1.155, sec 60° = 2. Wikipedia: "at latitude 60° the scale factor is k = sec 60° = 2" | |
| 9 | At 60°N twice as wide and tall, four times the area; 70° ×8.5, 80° ×33 (scene 5) | Wikipedia (above): "The area scale factor is the product of the parallel and meridian scales hk = sec²φ"; arithmetic: sec²60 = 4.00, sec²70 = 8.55, sec²80 = 33.2 | |
| 10 | Nearly all of Greenland lies north of 60°N (scene 5 narration, bracket 60-84°N); north coast past 83°N (pearl) | Wikipedia, "Cape Farewell, Greenland" https://en.wikipedia.org/wiki/Cape_Farewell,_Greenland : "59°46′23″N", "the southernmost point of the country"; NASA Earth Observatory/JSC: Kap Farvel = "the southernmost tip of Greenland" https://eol.jsc.nasa.gov/Collections/EarthObservatory/articles/CapeFarewellGreenland.htm ; Natural Earth 1:110m Greenland outline: latitude 60.04°N to 83.65°N; Britannica "Cape Morris Jesup" https://www.britannica.com/place/Cape-Morris-Jesup : "at the northernmost extremity of Greenland", "440 miles (710 km) from the North Pole" (90° − 710/111.2 ≈ 83.6°N) | |
| 11 | Pearl: at Greenland's southern tip (near 60°N) Mercator already doubles every length | rows 8 and 10 (sec 59.8° = 1.99) | |
| 12 | No flat map can keep both shapes and sizes right (payoff) | Snyder excerpt (above) p. 5: "No map can be both equal-area and conformal."; USGS FAQ (above): "A flat map can show one or more--but never all--of the following" | |
| 13 | The slide: Greenland moved to the equator shrinks on the map (scene 6-7) | Exact re-projection in code: outline rotated on the sphere (shape and size kept) to 2°N 20°E and drawn in the same Mercator projection | |

Removed/not used: CIA World Factbook (discontinued Feb 4, 2026; current page has no data); any claim about Google Maps / web maps (single source); Greenland vs South America / Arabian Peninsula comparisons (second source not opened).

## Fact-check
Pass 1 (desk, before scripting): core claim PASS (rows 1-4, 14.02x), mechanism PASS (rows 5-9).
Pass 2 (fresh agent, WebFetch/WebSearch only, all ledger URLs re-opened): round 1 PASS, 26 claims, 0 required fixes. Optional applied: Cape Morris Jesup source added (row 10); spec slide assumption synced with the rotation code; "14 times larger" -> "14 times as big" in TL;DR and YouTube description; spec explain text synced ("drawn up here").

## Asset provenance
- Map outlines: Natural Earth 1:110m Admin 0 Countries (public domain, naturalearthdata.com, via github.com/nvkelso/natural-earth-vector), projected and drawn in code (geo110.json in the episode folder, rounded to 0.01°).
- All other visuals (ship, compass, circles, squares, chips) code-drawn with Pillow for this episode.
- Fonts: Inter (SIL OFL).
- Narration: Kokoro af_sarah, Apache-2.0 (synthetic voice; AI label on every platform).
- Sound effects and music bed: synthesized (templates/sfx.py).
