# BB-20261211-034 · Sources and rights

**Question:** Why does a hybrid get better gas mileage in city traffic than on the highway, when regular cars are the other way around?
**Status as of:** Dec 11, 2026. Evergreen mechanism; ratings are for the 2024 model year (on screen: "EPA MPG · 2024 RAV4 AWD"). All sources below were opened in this run (2026-12-11).

## Claim ledger
| # | Claim (where used) | Source (publisher, date, URL) | Support (figure or short passage) |
|---|---|---|---|
| 1 | The 2024 RAV4 Hybrid is rated 41 mpg city, 38 highway (S0 hook, S1, on-screen "HYBRID · 41 CITY", "HYBRID · 38 HWY", captions, description) | U.S. DOE/EPA fueleconomy.gov, "2024 Toyota RAV4", https://www.fueleconomy.gov/feg/bymodel/2024_Toyota_RAV4.shtml ; second: Toyota, 2024 RAV4 eBrochure, https://www.toyota.com/content/dam/toyota/brochures/pdf/2024/rav4_ebrochure.pdf ; also fueleconomy.gov 2023 page (same 41/38) and Edmunds 2025 RAV4 Hybrid LE AWD (41/38/39) | fueleconomy.gov: "2024 RAV4 Hybrid AWD: City 41, Highway 38, Combined 39"; Toyota footnote: "EPA-estimated 41 city/38 highway/39 combined mpg rating for 2024 RAV4 Hybrid LE" |
| 2 | The gas version flips it: 27 city, 34 highway (S1, on-screen "GAS · 27 CITY", "GAS · 34 HWY") | fueleconomy.gov 2024 RAV4 page (row 1); second: Toyota 2024 eBrochure; third: DriveClean (California Air Resources Board), https://driveclean.ca.gov/taxonomy/term/41772 | fueleconomy.gov: "2024 RAV4 AWD LE: City 27, Highway 34, Combined 30"; Toyota: "EPA-estimated 27 city/34 highway/30 combined mpg rating for 2024 RAV4 LE AWD"; DriveClean: city08 27, highway08 34 |
| 3 | +14 city vs +4 highway mpg gained, hybrid vs gas (S6 big number) | Arithmetic on rows 1-2 | 41 − 27 = 14; 38 − 34 = 4 |
| 4 | A normal car's brakes turn that motion into heat (S2) | Mazda USA, "What Is Regenerative Braking?", https://www.mazdausa.com/resource-center/what-is-regenerative-braking ; second: DOE/AFDC full-hybrid braking animation, https://www.afdc.energy.gov/fueleconomy/animations/hybrids/fullhybrid/fullhybridbraking.html | Mazda: friction from brake pads produces heat and slows the car; with regen the power goes to the battery "instead of being lost as heat"; DOE: regenerative braking "converts otherwise wasted energy from braking into electricity" |
| 5 | Wasted (S2) | DOE/AFDC animation (row 4); fueleconomy.gov "How Hybrids Work", https://fueleconomy.gov/feg/hybridtech.shtml | "otherwise wasted energy from braking"; "Regenerative braking recaptures energy normally lost during coasting or braking" |
| 6 | A hybrid brakes partly with its electric motor, working as a generator; slowing down charges the battery (S3) | DOE AFDC, "How Do Hybrid Electric Cars Work?", https://afdc.energy.gov/vehicles/how-do-hybrid-electric-cars-work ; DOE animation (row 4); Mazda (row 4) | AFDC: the generator "Generates electricity from the rotating wheels while braking, transferring that energy back to the traction battery pack"; DOE animation: the wheels turn the motor, which creates electricity and slows the vehicle; Mazda: "the motor becomes a generator" |
| 7 | Pulling away, that battery helps push (S4, on-screen ASSIST) | fueleconomy.gov "How Hybrids Work" (row 5); AFDC (row 6) | "The electric motor provides power to assist the engine in accelerating, passing, or hill climbing" |
| 8 | Stopped at a red, the engine can switch off (S4, on-screen ENGINE OFF) | fueleconomy.gov "How Hybrids Work" (row 5); AFDC (row 6) | "Automatically shuts off the engine when the vehicle comes to a stop and restarts it when the accelerator is pressed"; AFDC: battery can "reduce engine idling when stopped" ("can", because it doesn't always) |
| 9 | City driving is stop and go, so braking energy keeps coming back; on the highway you barely brake, little to recover, the advantage shrinks (S5, S6, S7) | DOE/EPA fueleconomy.gov, "Where the Energy Goes: Hybrids", https://fueleconomy.gov/feg/atv-hev.shtml | Braking takes 13-20% of the power to the wheels in the city vs 3-4% on the highway; hybrids are "more efficient than comparable conventional vehicles, especially in stop-and-go driving"; on the highway they offer "little advantage over conventional vehicles" |
| 10 | A hybrid's edge depends on how often you stop (S7) | Row 9 + rows 1-3 | "especially in stop-and-go driving"; +14 city vs +4 highway |
| 11 | Knowledge pearl: a regular hybrid can't be plugged in; its battery charges from braking and the gas engine | DOE AFDC (row 6) | "A hybrid electric vehicle cannot be plugged in to charge the battery. Instead, the battery is charged through regenerative braking and by the internal combustion engine." |

**Cut / not used:** DOE energy-loss percentages on screen (single DOE table; kept in the ledger as support only); "the motor alone drives at low speeds" (DOE says "in some hybrids"; dropped for length); plug-in hybrids and EVs (different systems).

**Assumptions:** the comparison pairs the 2024 RAV4 LE AWD (gas) with the 2024 RAV4 Hybrid AWD (LE); +14 / +4 are our arithmetic. The SUV, chassis layout, energy beads, battery cells and city/highway stages are illustrative (labeled ILLUSTRATIVE); the mpg columns are to scale (0.12 units per mpg, labeled TO SCALE). The SUV model is generic, not a likeness of a Toyota. Hybrid designs differ.

## Fact-check
- Pass 1 (desk, before scripting): PASS. Core claim (hybrid city > highway, gas the reverse) confirmed on fueleconomy.gov, Toyota's 2024 eBrochure and DriveClean; mechanism on DOE fueleconomy.gov/AFDC pages plus Mazda.
- Pass 2 (fresh agent, WebFetch only, all 8 URLs re-opened): PASS in round 1, 11 claims, 0 required fixes. Optional applied: on-screen source tags now say "2024 RAV4 LE AWD" (several gas AWD trims exist); YouTube description first line now names both causes ("mainly because braking recharges... and the engine can shut off at stops") and says "(most trims)" for 41/38 (the Woodland Edition is 38/35). Swaps: none.

## Asset provenance and rights
- Look: 3D studio (templates/studio3d): every model code-built in Blender/bpy Workbench (GPL tool; rendered output is ours). The SUV and buildings are generic shapes; no logos, photos, stock or image models.
- Type: Inter (SIL Open Font License 1.1).
- Narration: Kokoro am_fenrir, Apache-2.0 (synthetic AI voice; disclosed on every platform).
- Sound effects and music: synthesized (templates/sfx.py).
