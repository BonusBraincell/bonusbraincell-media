# BB-20261217-046 · sources and rights · How does the power grid keep your lights on?

All sources opened in this run (2026-12-17) via WebFetch/WebSearch. No browser used.

## Claim ledger
| # | Claim (as used) | Where | Source (publisher, date) | Supporting figure / passage |
|---|---|---|---|---|
| 1 | Supply must be matched to demand constantly; operators (balancing authorities) do this | S0, S3, description | U.S. EIA, "Electricity explained: delivery to consumers" | balancing authorities ensure supply "constantly matches power demand" |
| 1b | (second source) | | U.S. DOE, "How it Works: The Role of a Balancing Authority" | "A balancing authority ensures that power system demand and supply are always balanced." |
| 2 | U.S. grid frequency is 60 Hz (60 cycles a second); generators spin in lockstep | S1 narration, on-screen "60", "CYCLES A SECOND · 60 Hz", "GENERATORS SPIN IN SYNC" | NREL TP-6A20-73856, Denholm et al., May 2020 | generators "rotating in lock step at the same frequency"; U.S. frequency 60 Hz, 60 cycles per second |
| 2b | (second source, frequency falls when supply < demand) | S2 | U.S. DOE BA backgrounder | "If supply falls below demand, it can cause a drop in frequency below the stable system frequency." |
| 3 | When demand exceeds supply, the gap is drawn from the generators' stored spinning energy; they slow and frequency dips | S2 | NREL 2020 | remaining generators draw on stored rotational energy and slow; "the grid slowing down and the frequency starting a steady decline" |
| 4 | Operators add power or cut demand to restore balance | S3 | DOE BA backgrounder; EIA | BAs keep demand and supply balanced; load shedding as last resort (FERC, row 7) |
| 5 | More than 60 balancing authorities in the U.S. | S3 on-screen note, Knowledge pearl | U.S. DOE BA backgrounder (no date on page) | "more than 60 balancing authorities in the U.S." |
| 6 | Feb 2021 winter storm forced almost half of Texas's (ERCOT) generation offline | S4 narration + label | Utility Dive, Catherine Morehouse, Feb 25 2021 | "Almost half of the Electric Reliability Council of Texas' generation was forced offline at its peak" |
| 6b | (second source) | | S&P Global Commodity Insights, Feb 24 2021 | headline "ERCOT lost almost half of generation capacity in storm, causing 20-GW load shed"; 52.3 GW forced out at peak |
| 7 | Frequency fell; within minutes more plants would have tripped offline | S5 | ERCOT CEO Bill Magness, written testimony, House E&C, Mar 24 2021 | generators could trip offline "to avoid damage due to the low frequency on the system"; "4 minutes and 37 seconds ... time that ERCOT grid operators had to correct a frequency deviation" |
| 7b | (second sources) | | Utility Dive Feb 25 2021; S&P Global Feb 24 2021; Texas Tribune Jan 29 2026 | below 59.4 Hz for nine minutes or more, generation trips (Utility Dive, S&P); operators "had only minutes to act" (Texas Tribune). Exact seconds differ between sources (4:37 vs 4:23), so the script says only "within minutes". |
| 8 | Operators cut power on purpose: rolling blackouts, 20,000 MW, the largest controlled load shed in U.S. history | S6 narration, "20,000 MW", note | FERC news release, Nov 16 2021 (FERC-NERC final report) | "ordered a total of 20,000 MW of rolling blackouts in an effort to prevent grid collapse"; "the largest manually controlled load shedding event in U.S. history" |
| 8b | (second sources) | | S&P Global Feb 24 2021 (max load shed requested 20.0 GW); Texas Tribune Jan 29 2026 ("about 20,000 megawatts of electric demand was taken offline"); American City & County (quotes the same federal report) | |
| 9 | Millions went dark, some for days; 4.5 million+ people | S7 narration, label, note | FERC Nov 16 2021 | "More than 4.5 million people in Texas lost power – some for as long as four days." |
| 9b | (second source) | | The Texas Tribune, Jan 29 2026 | "More than 4.5 million Texans lost electricity, many for multiple days in subfreezing temperatures." |
| 10 | A full collapse is far harder to restart | S7 narration + quote note | ERCOT CEO Magness, Feb 24 2021 board meeting, via Community Impact (Feb 25 2021) | a full blackout would leave the system out for an "indeterminate amount of time", "extraordinarily difficult to bring back" |
| 10b | (supporting) | | Texas Comptroller Fiscal Notes, Oct 2021 | grid "narrowly missed a catastrophic failure"; blackouts the "last line of defense" (Dr. Joshua Rhodes) |
| 11 | Rolling blackouts protect the 60 (load shedding restores the supply-demand balance and frequency) | S8 | FERC (rows 8); Magness testimony ("This controlled curtailment of load was necessary because the generation supply had been severely impacted") | |

Not used (unconfirmed or inconsistent): exact low-frequency value (59.302 Hz in Utility Dive only), exact seconds from collapse (4:37 vs 4:23), "could have lasted months".

## Illustrative elements (labeled ILLUSTRATIVE on screen)
Balance scale (plants vs homes), generator wheel speed, gauge needle deflection, plant/house counts ("almost half" shown as 2 of 5 plants), snow. The only number on the gauge is 60.

## Fact-check
Pass 1 (desk, this run): every number with two sources; dropped exact low-frequency value and exact seconds (sources disagree 4:37 vs 4:23), and 'months'. Swapped topic from the jet-engine row (aviation spacing) before scripting.
Pass 2 (fresh fact-checker agent, WebFetch only, 22 claims, 9 sources opened): round 1 **PASS**, 0 must-fix. Optional applied: 'then-ERCOT CEO' on the two quote notes; YouTube description says 'the Texas grid's (ERCOT) generation'; Community Impact link added. Optional not applied: narration 'the biggest in U.S. history' kept (on-screen note 'Largest controlled load shed in U.S. history · FERC' fixes the meaning; changing it would need a full re-render). Agent also confirmed the Magness quote via Fort Worth Star-Telegram (Yahoo News): https://www.yahoo.com/news/ve-really-got-roll-sleeves-230903809.html
Verdict: PASS · rounds 1 · claims 22 · swaps 0 (topic swap before scripting, see run log).

## Asset provenance and rights
- All visuals code-built with templates/studio3d (Blender/bpy 5.x Workbench; Blender is GPL, rendered output is ours) and Inter (SIL Open Font License 1.1). Generic plants and houses, no logos, no real company marks.
- Narration: Kokoro am_michael, Apache-2.0 (synthetic AI voice; disclosed on every platform).
- Sound effects and music: synthesized (templates/sfx.py).
- No photos, stock footage, image models, lyrics or third-party artwork.
