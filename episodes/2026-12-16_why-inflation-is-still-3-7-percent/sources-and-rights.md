# BB-20261216-044 · Prices fell in November. So why is inflation still 3.7%? · sources and rights

## Claim ledger (all sources opened 2026-12-16 in this run)
| # | Claim (as used) | Source | Publisher / date | Supporting figure or passage |
|---|---|---|---|---|
| 1 | In November, consumer prices fell 0.1% (seasonally adjusted) | https://www.bls.gov/news.release/cpi.nr0.htm | BLS, CPI news release, Dec 10 2026 (Nov 2026 data) | "decreased 0.1 percent on a seasonally adjusted basis in November" |
| 1b | (second source) | https://keyt.com/news/money-and-business/cnn-business-consumer/2026/12/10/consumer-prices-fell-in-november-for-first-time-in-five-months-as-gas-prices-tumbled/ | CNN (Alicia Wallace) via KEYT; Dec 10 2026 per URL (page says Thursday) | "The Consumer Price Index fell 0.1% from the month before." |
| 2 | Inflation rate (all items, 12 months) 3.7% | BLS release (as 1) | BLS, Dec 10 2026 | "increased 3.7 percent over the last 12 months" (not seasonally adjusted); CNN: "On an annual basis, inflation is 3.7%." |
| 3 | Headline rate compares a typical basket with a year earlier; CPI = average change in prices for a market basket of goods and services | https://www.bls.gov/cpi/questions-and-answers.htm | BLS CPI Q&A | CPI measures average change over time in prices paid for a market basket of consumer goods and services; 12-month changes commonly reported |
| 4 | $100 basket → about $103.70 (labeled example; exact 103.68, on screen ≈$103.70) | https://www.bls.gov/news.release/pdf/cpi.pdf | BLS release PDF, Table 1 | All items unadjusted index Nov 2025 324.122, Nov 2026 336.040; 336.040/324.122 = 1.0368 (computed) |
| 5 | Gasoline fell 8.6% in November (SA) | BLS release (as 1) + PDF Table 1 | BLS, Dec 10 2026 | "fell 8.6 percent in November"; Table 1 Oct-Nov SA -8.6; CNN: "Gas prices, which fell 8.6% in November" |
| 6 | Gasoline up 22% over the year (22.2%) | BLS release Table A + PDF Table 1 | BLS, Dec 10 2026 | Gasoline 12-month 22.2; index 276.152 → 337.531 (ratio 1.2223, computed) |
| 7 | Slower inflation still means rising prices; only deflation, a lasting fall, brings the overall level down | https://www.stlouisfed.org/open-vault/2023/august/explaining-inflation-disinflation-deflation | St. Louis Fed Open Vault (Cassandra Marks), Aug 23 2023 | Disinflation: "Prices are still increasing, but more slowly than before." Deflation: "a sustained decrease in the price level" |
| 8 | Next CPI release Jan 13 2027 (on screen, as of Dec 16 2026) | BLS release (as 1) | BLS | December 2026 CPI scheduled "Wednesday, January 13, 2027, at 8:30 a.m. (ET)" |
| 9 | Knowledge pearl: core CPI +2.9% over 12 months | BLS release (as 1) | BLS, Dec 10 2026 | All items less food and energy 12-month 2.9; CNN: "annual rate to 2.9%" |
| 10 | November dip = "one small step down... on a long climb" | BLS (1, 2) | | Framing: -0.1% in one month vs +3.7% over 12 months; staircase heights illustrative, tagged |

Freshness check (news lane): the Dec 10 2026 release is the latest CPI as of Dec 16 2026 (next Jan 13 2027); story still current. The release says October 2026 12-month changes are not available due to the 2025 lapse in appropriations; the script doesn't mention October (September was also 3.7%).
Dropped: "first time in five months" (CNN headline only; not needed); groceries +0.6% m/m (CNN only, not in BLS text opened); Fed hike link (covered in BB-20261211-033).

## Fact-check
Pass 1 (desk, 2026-12-16): core claim verified on the BLS release (HTML + PDF Table 1) and CNN; dropped 'first time in five months', grocery +0.6% (CNN only) and the October caveat.
Pass 2 (fresh general-purpose agent, WebFetch only; 5 URLs attempted, 4 opened; BLS HTML blocked by a permission timeout, its claims checked against the PDF of the same release; ~18 claims):
- Round 1 FAIL, 1 must-fix: scene 7 "Only deflation pulls them down" contradicted the November dip -> "Only deflation, a lasting fall, brings the overall level down." Optional fixes applied: "The inflation rate measures a year", "a typical basket of goods", on-screen "≈$103.70", scene 2 note "not seasonally adjusted", ledger October/KEYT-date notes.
- Round 2 PASS. Swaps: none. Optional not applied: scene 3 on-screen title "Same basket, a year apart" (checker: not misleading).
Verdict: PASS.

## Asset provenance (3D studio)
- All 3D models (staircase, shopping carts, gas pump, arrows) code-built with templates/studio3d (Blender/bpy Workbench; GPL tool, output ours).
- Type: Inter (SIL Open Font License 1.1).
- Narration: Kokoro af_nova, Apache-2.0.
- Sound effects and music: synthesized (templates/sfx.py).
- No photos, logos, stock, image models or third-party assets.
