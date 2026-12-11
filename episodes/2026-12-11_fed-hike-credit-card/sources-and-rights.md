# BB-20261211-033 · Sources and rights

**Question:** The Fed raised rates on Dec 9, 2026. How does that reach my credit card?
**Status as of:** Dec 11, 2026 (on screen: "AS OF DEC 11, 2026"). All sources below were opened in this run (2026-12-11).

## Claim ledger
| # | Claim (where used) | Source (publisher, date, URL) | Support (figure or short passage) |
|---|---|---|---|
| 1 | The Fed raised rates on Wednesday, Dec 9, 2026, by a quarter point (S1, S2, cover, captions, description) | Federal Reserve, FOMC statement, Dec 9, 2026, https://federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm | "decided to raise the target range for the federal funds rate by 1/4 percentage point" (released 2:00 p.m. EST, Dec 9, 2026; vote 12-0) |
| 2 | The target is now 4 to 4.25 percent (S2 "4.00–4.25%") | Same FOMC statement; second report: FOX Local (Chris Williams), Dec 9, 2026, https://www.fox9.com/news/fed-rate-decision-interest-hike | "to 4 to 4-1/4 percent" (range rests on the FOMC statement); Fox confirms only the quarter-point move on Wednesday (its text says "about 4.1%", no range) |
| 3 | The federal funds rate is the rate banks charge each other to borrow overnight (S2) | Federal Reserve, "Economy at a Glance: Policy Rate", https://federalreserve.gov/economy-at-a-glance-policy-rate.htm | "the interest rate charged by banks to borrow from each other overnight" |
| 4 | Banks pass it on to their prime rate; Wells Fargo moved prime from 7 to 7.25 percent, effective Dec 10, 2026 (S3, on-screen "7.00% → 7.25%", "Wells Fargo, effective Dec 10, 2026") | Wells Fargo release via Finviz, Dec 9, 2026, https://finviz.com/news/431993/wells-fargo-bank-increases-prime-rate-to-725-percent ; second source: Ascensus, Dec 9, 2026, https://www.ascensus.com/resources/industry-regulatory-news/prime-interest-rate-increased-to-725-percent/ ; mechanism context: primerates.com, Dec 4, 2026 | "increasing its prime rate to 7.25 percent from 7.00 percent ... effective tomorrow, Dec. 10, 2026"; Ascensus: prime increased from 7.00 to 7.25 percent (Ascensus gives effective Dec 9; the on-screen Dec 10 date is Wells Fargo's own), "largely determined by the federal funds rate" |
| 5 | Prime is the rate banks charge their best customers; most cards have variable rates that track prime (S4, description) | AP (Paul Wiseman) via PBS NewsHour, Sept 16, 2026, https://www.pbs.org/newshour/economy/what-the-fed-rate-hike-likely-means-for-you | "Most credit cards have variable interest rates that track the prime rate banks charge their best customers" |
| 6 | Most card rates are prime plus a margin the bank sets (S4, S7, on-screen PRIME / MARGIN (BANK SETS)) | CFPB, "Credit card interest rate margins at all-time high", Feb 22, 2024 (page modified Jun 25, 2026), https://www.consumerfinance.gov/archive/blog/credit-card-interest-rate-margins-at-all-time-high/ | "The APR on most credit card accounts can be viewed as being composed of the prime rate and the APR margin"; "card issuers set an APR margin" |
| 7 | Example: on a $5,000 balance, a quarter point is about $12.50 a year (S5; labeled EXAMPLE) | Arithmetic (labeled hypothetical) | 5,000 × 0.0025 = 12.50 (simple yearly interest; "about") |
| 8 | The average card charging interest was about 22 percent; on screen 22.36%, accounts charged interest, Q3 2026 (S6) | Federal Reserve, G.19 Consumer Credit, released Dec 7, 2026, https://www.federalreserve.gov/releases/g19/20261207/g19.pdf | Credit card plans, commercial banks, accounts assessed interest: 22.36 (2026 Q3); all accounts 21.19 |
| 9 | Prime is under a third of it (S6; to-scale bar) | Rows 4 + 8 | 7.25 / 22.36 = 0.324 (under 1/3 = 0.333); Q3 prime was at most 7.00 (Wells Fargo/Ascensus: 7.00 before Dec 10), also under a third |
| 10 | The rest is the bank's margin; your bank sets most of the rate (S7) | Row 6 (CFPB decomposition: prime + issuer-set margin) + rows 8-9 | Margin = APR − prime; issuer sets it (CFPB) |
| 11 | Knowledge pearl: CFPB found nearly half the rise in average APR from 2013 to 2023 came from issuers widening margins | CFPB, Feb 22, 2024 (row 6) | "Nearly half of the increase in average APR over the last 10 years has been driven by issuers raising their APR margin" |
| 12 | Savers may see higher yields, but the Fed doesn't set them (description only) | AP via PBS, Sept 16, 2026 (row 5) | rates on savings and CDs "headed higher"; the Fed doesn't set them directly |

**Cut / not used:** "prime = top of the Fed range + 3 points" (single source: primerates.com); how many billing cycles before a card adjusts (AP gives "within a month" for prime and an analyst's "couple of months"; not stated); savings and mortgages kept out of narration for length.

**Assumptions:** the APR stack beside the card is illustrative (labeled ILLUSTRATIVE); the rate columns (1 unit = 1 point) and the 22.36% bar are to scale (labeled TO SCALE); the $5,000 balance is a labeled example using simple yearly interest. Educational only, not financial advice.

## Fact-check
- Pass 1 (desk, before scripting): PASS. Core claim confirmed from the FOMC statement, a bank's own prime notice and the Fed's G.19.
- Pass 2 (fresh agent, WebFetch only, 8 URLs re-opened): PASS in round 1, 12 claims, 0 blocking problems. Applied: ledger notes on rows 2 and 4; pinned comment says "the average card rate"; description says "average bank card account" and "Savers often see higher yields after hikes". Not applied (would need re-render; on-screen text already accurate with "Most card rates" and the average framing): "typically sets most", "if it's variable".

## Asset provenance and rights
- Look: 3D studio (templates/studio3d): every model code-built in Blender/bpy Workbench (GPL tool; rendered output is ours). The columned building is a generic shape, not a likeness. No photos, stock, logos or image models.
- Type: Inter (SIL Open Font License 1.1).
- Narration: Kokoro af_sarah, Apache-2.0 (synthetic AI voice; disclosed on every platform).
- Sound effects and music: synthesized (templates/sfx.py).
