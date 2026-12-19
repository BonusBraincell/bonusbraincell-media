# BB-20261219-049 · Sources and rights · Why is a $60M jackpot only $25.3M in cash?

All sources opened 2026-12-19 (run date). Status as of 2026-12-19 (the Dec 19 drawing is at 10:59 p.m. ET, after posting).

## Claim ledger
| # | Claim (script / screen / copy) | Source (publisher, date, URL) | Support |
|---|---|---|---|
| 1 | Tonight's (Dec 19, 2026) Powerball jackpot is an estimated $60M; cash $25.3M | Powerball.com home page, opened 2026-12-19, https://www.powerball.com/ | "Sat, Dec 19, 2026" · "Estimated Jackpot $60 Million" · "Cash Value $25.3 Million" |
| 1b | (second source) | USAMega, Powerball jackpot Dec 19 2026, https://www.usamega.com/powerball/jackpot/2026/12/19 | "$60,000,000 annuity" ... "$25,300,000 cash value". (LotteryValley's Dec 16 recap says $25.7M cash; official Powerball figure used.) |
| 2 | The cash is what the lottery needs on hand (in the prize pool) tonight | Powerball FAQs, https://powerball.com/faqs | "the amount of money required to be in the jackpot prize pool, on the day of the drawing, to fund the estimated jackpot annuity prize" |
| 3 | Pick the annuity, and that cash buys interest-paying securities | Powerball FAQs | "The annuity factor is made up of interest rates for securities purchased to fund prize payments" |
| 4 | 30 payments over 29 years, each 5% bigger | Powerball FAQs; Powerball Dec 10 2026 release (https://www.powerball.com/powerball-celebrates-9th-jackpot-win-of-2026-in-oregon) | "one immediate payment followed by 29 annual payments that increase by 5% each year"; "30 increasing payments over 29 years" |
| 5 | Total $60M; first payment ~$0.90M (year 0), last ~$3.72M (year 29); columns to scale | Our arithmetic from #1 and #4: 60 / sum(1.05^k, k=0..29) = 60 / 66.439 = 0.903; x 1.05^29 = 3.717 | labeled "TO SCALE · OUR MATH FROM POWERBALL'S RULES" |
| 6 | Estimated (figures change) | Powerball FAQs | "The advertised jackpot annuity and cash value are estimates until ticket sales are final" |
| 7 | Both figures before taxes (screen, copy) | Powerball FAQs | "Both advertised prize options are prior to federal and jurisdictional taxes." |
| 8 | Time value of money: cash in hand can earn interest right away | OpenStax, Principles of Finance 2e, ch. 7 "Why It Matters" (Rice University), https://openstax.org/books/principles-finance-2e/pages/7-why-it-matters | "money received now can be saved or invested now and earn interest or a return, resulting in more money in the future" |
| 9 | Example: at 4%, $100 today is $104 next year; so $104 next year is worth $100 now | Labeled example ("EXAMPLE NUMBERS"); arithmetic 100 x 1.04 = 104; OpenStax 7.4, https://openstax.org/books/principles-finance-2e/pages/7-4-applications-of-tvm-in-finance | "To find a present value, we reverse the growth concept and lower or discount the future value back to the current period." |
| 10 | If interest rates rise, the same cash supports a bigger advertised jackpot | Powerball FAQs | "The higher the interest rates, the higher the advertised Grand Prize." |
| 10b | (second source) | CNN Business, Nov 5 2022 (date from URL), https://amp.cnn.com/cnn/2022/11/05/investing/powerball-record-prize-fed-interest-rates-ctrp | rising rates "opened the door to ever-larger annuity payments" |
| 11 | Savings and bonds run on the same math | OpenStax ch. 7 "Why It Matters" (savings earning interest, above) and 7.4 | 7.4: a 30-year $1,000 savings bond at 5% costs about $231.38 today (present value) |
| 12 | Pearl: $128M jackpot won in Oregon, Dec 9 2026 drawing, cash value $53.9M | Powerball, Dec 10 2026 release (above) | "has a cash value of $53.9 million"; won in "last night's drawing" (Dec 9, 2026) |
| 13 | Disclaimer | house rule | "Educational only, not financial advice." on screen and in copy |

Not used / cut: implied interest rate (~5%, our solve; depends on Powerball's securities bids, not shown); "no Powerball winner since 2014 has chosen the annuity" (CNN 2022, dated); Fed Dec 9 2026 hike (federalreserve.gov search result; no direct link to the securities rates Powerball uses, not claimed); inflation (not needed for the mechanism).

## Fact-check
- Pass 1 (desk, before scripting): core mechanism confirmed in Powerball's own FAQ (cash value = money needed in the prize pool to fund the annuity; annuity factor = interest rates on securities; higher rates, higher advertised prize); tonight's figures from Powerball.com ($60M / $25.3M) with USAMega as second source; a conflicting $25.7M (LotteryValley Dec 16 recap) rejected in favor of the official figure. Topic angle swapped within the row (time value of money via tonight's Powerball cash option instead of a car-loan/mortgage example, which the Dec 23 mortgage row covers).
- Pass 2 (independent general-purpose agent, WebFetch only, 7 sources re-opened, arithmetic re-run): round 1 FAIL on 2 placeholders only (Key moments not yet filled; f-string in the packet, verified as real totals in the render), 0 factual errors in 26 claims. Optional applied: narration line 8 -> "And if interest rates rise, the same cash supports a bigger advertised jackpot."; "estimate" in the scene-1 source line; pinned comment reworded away from "which would you pick"; ledger #11 corrected (OpenStax 7.4 has the savings-bond PV example, not a 4% savings example). Round 2 PASS (7 changed items, 0 problems).
- Verdict: PASS (2 rounds, 33 claim checks).

## Asset provenance (studio3d)
- All 3D models code-built with templates/studio3d (Blender/bpy Workbench; GPL tool, rendered output is ours): generic money bundles ($1M each, to scale: 60 vs 25.3), securities box, 30 payment columns (to scale at 1.15 units per $1M), coins, piggy bank, bond certificate. No lottery logos, marks or ticket designs.
- Type: Inter (SIL Open Font License 1.1).
- Narration: Kokoro af_sarah, Apache-2.0 (synthetic voice; AI label on every platform).
- Sound effects and music: synthesized (templates/sfx.py).
