# Sources and rights · BB-20261207-026 · Why does your phone battery die in the cold?

All sources opened on 2026-12-07 (this run) with WebSearch/WebFetch (no browser). Ledger quotes are short excerpts as read.

## Sources
- S1 · Apple Support, "If your iPhone or iPad gets too hot or too cold" (article 118431, formerly HT201678) · https://support.apple.com/118431
- S2 · He L., Lee Y., Kim E., Shin K.G., "Environment-Aware Estimation of Battery State-of-Charge for Mobile Devices", ICCPS '19, Montreal, April 2019 (University of Michigan RTCL) · https://rtcl.eecs.umich.edu/rtclweb/assets/publications/2019/ICCPS-liang19.pdf
- S3 · Sun B., Qi X., Song D., Ruan H., "Review of Low-Temperature Performance, Modeling and Heating for Lithium-Ion Batteries", Energies 16(20):7142 (Oct 19, 2023), doi 10.3390/en16207142 · https://mdpi.com/1996-1073/16/20/7142
- S4 · LG Energy Solution, Battery Inside, "Questions about all batteries of the world – Do batteries die faster in cold weather?" (Aug 7, 2026) · https://inside.lgensol.com/en/2026/08/questions-about-all-batteries-of-the-world-do-batteries-die-faster-in-cold-weather/
- S5 · U.S. Department of Energy (EERE), "How Lithium-ion Batteries Work" (Feb 28, 2023) · https://www.energy.gov/eere/articles/how-does-lithium-ion-battery-work
- S6 · Argonne National Laboratory, "Science 101: Batteries" · https://www.anl.gov/science-101/batteries
- S7 · The Weather Network, Cheryl Santa Maria, "Here's why your phone shuts down in the cold" (Jan 24, 2020) · https://www.theweathernetwork.com/en/news/nature/outdoors/lithium-and-your-cell-phone-battery-cold-weather-brave-the-elements
- S8 · CBS Minnesota (WCCO), "How Does The Cold Kill Batteries?" (Jan 4, 2018; quotes Kyle Opdahl, Cell Phone Repair) · https://www.cbsnews.com/amp/minnesota/news/gq-cold-batteries

## Claim ledger
| # | Claim (script / screen / copy) | Sources | Supporting passage / figure |
|---|---|---|---|
| 1 | A phone can shut off in the cold while it still shows charge (hook "says thirty percent... and it dies", "OFF") | S2, S1 | S2 abstract: phones suffer "frequent, unexpected shutoffs"; devices shut off "even when their batteries were shown to have up to 60% remaining"; Fig. 1: a phone at −15 °C shut off while shown to "still has 30%" · S1: very cold conditions "could cause your device to turn off" |
| 2 | Hook example values 30% and −15 °C (screen "EXAMPLE", "30%", "−15 °C"; cover "It said 30%. Then it died.") | S2 | S2 Fig. 1 case: phone at −15 °C shut off showing 30%. Labeled EXAMPLE on screen; narration says "your phone says thirty percent" as a scenario |
| 3 | Most of the charge is still stored ("Most of that charge is still in there", "charge still stored", "Charge recovers when warm") | S2, S1, S4 | S2: shutoffs with remaining state of charge; fuel gauge cannot sense the environment · S1: battery life "will return to normal" at higher ambient temperatures · S4: capacity "generally recovers as temperatures rise" |
| 4 | Inside the battery, lithium ions move through a liquid (electrolyte) from one side (anode) to the other (cathode); that flow powers the phone; electrons go through the device ("ANODE", "CATHODE", "LIQUID ELECTROLYTE", "electrons →", "ion flow = power") | S5, S6 | S5: electrolyte carries "positively charged lithium ions from the anode to the cathode"; current flows "through a device being powered (cell phone, computer, etc.)" · S6: ions "move through the electrolyte from the anode to the cathode"; "As long as lithium ions shuttle... there is a constant flow of electrons" |
| 5 | Cold makes the liquid thicken and the ions slow down ("liquid thickens", "ions slow down") | S4, S7, S8, S3 | S4: "the electrolyte becomes more viscous, making it more difficult for lithium ions to move freely" · S7: "The electrolyte within the battery moves slower when temperatures are colder" · S8: the solvent thickens in the cold · S3: electrolyte conductivity reduced, solid-phase diffusion slower |
| 6 | ...and (internal) resistance climbs ("INTERNAL RESISTANCE" gauge) | S4, S2, S3 | S4: "As lithium ions move more slowly, the battery's internal resistance increases" · S2: "Cold temperature increases the internal resistance" · S3: ohmic resistance increases with decreasing temperature |
| 7 | Every time the phone asks for power, the voltage sags; below the minimum the phone needs, it shuts off (ILLUSTRATIVE chart, "phone's minimum", "OFF") | S2, S4, S1 | S2: the regulator "needs an input voltage... no less than a pre-defined level"; with higher resistance the voltage drops and the device shuts off even with charge remaining · S4: higher resistance reduces "the voltage and energy the battery can deliver" · S1: cold "could cause your device to turn off". Chart shape illustrative, no values |
| 8 | Apple designs iPhone for 0–35 °C (32–95 °F) ambient (thermometer green band "Apple's range", source line) | S1 | S1: "designed for use where the ambient temperature is between 0º and 35º C (32º to 95º F)". Apple's own spec (single authoritative source; it is Apple's published figure) |
| 9 | Warm it back up and the ions speed up again ("ions speed up") | S4, S1 | S4: recovers "as temperatures rise and lithium ions regain their normal mobility" · S1: battery life returns to normal at higher temperatures |
| 10 | "Apple says battery life returns to normal" ("battery life back to normal") | S1 | S1: battery life "will return to normal when you bring your device back to higher ambient temperatures" |
| 11 | Payoff: "Most of that charge was there the whole time... stuck in traffic" (metaphor; traffic jam of ions) | S2, S4 | Restates #3 and #6 as an image; ions shown as cars = metaphor, not literal |
| 12 | Knowledge pearl: Apple notes a very cold iPhone may also fail to charge or stop charging | S1 | S1: a cold device may fail to charge or stop charging (WebFetch summary of S1, 2026-12-07) |
| 13 | TL;DR: cold thickens the electrolyte, slowing lithium ions; voltage sags under load, so the phone shuts off with charge left | S4, S2 | as #5-#7 |

**Not used:** specific capacity percentages at 0 °C / −20 °C (S3 cites several studies with different figures); S2's "up to 60%" / "over 90%" / "≈50% average" figures (single study, abstract and body differ); lithium plating when charging cold (S3, S4; kept out to avoid advice framing); exact cut-off voltages (S2 gives none for the regulator).

**On-screen illustrative items (labeled):** "EXAMPLE" (hook phone/thermometer), "SIMPLIFIED" (scene 2 x-ray ice), "SIMPLIFIED MODEL" (cell cutaway, ion counts and speeds, resistance gauge with no values), "ILLUSTRATIVE" (voltage chart, shape only). Exact: thermometer scale −20..40 °C with Apple's 0–35 °C band.

## Fact-check
Pass 1 (desk, before scripting and on the finished script): PASS. Apple 118431 range and recovery wording; He et al. 2019 shutoff with charge left (Fig. 1: −15 °C, 30%); LG Energy Solution + Weather Network + CBS + Sun et al. 2023 for viscosity/slower ions/higher resistance; DOE + Argonne for ion flow. Cut: study percentages, lithium plating, graphite naming (not confirmed this run).
Pass 2 (independent fresh agent, WebFetch only, all 8 URLs re-opened): round 1 PASS, 24 claims, 0 required fixes. Optional applied: payoff "Your thirty percent was there..." -> "Most of that charge was there..." (He et al.: the cold gauge itself overestimates), scene 2 source line -> "Charge recovers when warm", SIMPLIFIED badge on the scene 2 ice, ledger housekeeping. Narration then trimmed for length (57.1 s first render). Round 2 (same checker, changed lines only): PASS, 0 required fixes.
Verdict PASS · rounds 2 · claims 24 · swaps none · checker: fresh general-purpose agent.

## Asset provenance
- Visuals: all code-drawn in Pillow for this episode (episodes/2026-12-07_cold-phone-battery/scenes.py); generic phone with no brand or copied UI, cell cutaway, thermometer, gauge, chart, snow, ion "cars"; no photos, logos or people.
- Environment cold_snap: new, added to templates/design-system.json.
- Fonts: Inter (SIL OFL 1.1).
- Narration: Kokoro af_alloy, Apache-2.0 (synthetic AI voice).
- Sound effects: synthesized (templates/sfx.py). Music bed: procedural, no samples.
- Mark: Bonus Braincell brand mark (own).
