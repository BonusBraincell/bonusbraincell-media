# BB-20261217-045 · Sources and rights · What does a leveraged buyout actually do?

All sources opened 2026-12-17 (run date). Status as of 2026-12-17.

## Claim ledger
| # | Claim (script / screen / copy) | Source (publisher, date, URL) | Support |
|---|---|---|---|
| 1 | Private equity buys companies with mostly borrowed money; buyouts typically 60-90% debt; fund covers 10-40% | Kaplan & Strömberg, Journal of Economic Perspectives 23(1), Winter 2009, pp. 121-146, https://www.hhs.se/contentassets/662e98040ed14d6c93b1119e5a9796a4/kaplanstrombergjep2009.pdf | "The buyout is typically financed with 60 to 90 percent debt" (p. 124); "the remaining 10 to 40 percent" (p. 125) |
| 1b | (second source) | Chicago Booth Review, "Going Private," Apr 1 2010, https://www.chicagobooth.edu/review/going-private | "buy a company with 60 to 90 percent debt" ; "The fund covers the remaining 10 to 40 percent." |
| 2 | The company it bought repays the loan ("the company's own cash pays that loan down") | Banque de France Bulletin No. 260 art. 4, L. Collet, Nov 21 2025, https://www.banque-france.fr/index.php/en/publications-and-statistics/publications/leveraged-buyouts-risky-financial-arrangements-or-growth-opportunities-companies | "The financial costs of the debt are repaid by the dividends paid out by the target company." (holding company borrows; target's dividends service it) |
| 2b | Regular payments pressure | Chicago Booth Review 2010 (above); Kaplan & Strömberg p. 131 | "pressure on managers to make regular interest and principal payments on debt" |
| 3 | Median hold about six years ("in that study") | Kaplan & Strömberg 2009 p. 130; Chicago Booth Review 2010 | "the median holding period is roughly six years" |
| 4 | $100M company, fund $30M, lenders $70M; paid down to $30M owed; same $100M sale -> fund's stake $70M | Labeled example (on screen "EXAMPLE NUMBERS", "SAME $100M PRICE"); 70% debt inside the 60-90% range (#1); arithmetic 100 - 30 = 70 | Interest, fees and value changes not modeled (stated in record) |
| 5 | Loan payments don't shrink when sales do | Mechanism of fixed debt service; Chicago Booth Review / Kaplan & Strömberg on regular interest and principal payments | qualitative, ILLUSTRATIVE tag on screen |
| 6 | EA went private; closed in August 2026 | EA, Aug 4 2026, https://www.ea.com/ea-studios/motive/news/ea-announces-completion-of-acquisition ; PIF newswire Aug 4 2026 | "its acquisition by PIF, Silver Lake, and Affinity Partners ... has successfully closed"; "ceased trading and will be delisted from NASDAQ" |
| 7 | $55B deal; $20B debt; $36B equity (pearl) | EA, Sept 29 2025, https://www.ea.com/news/ea-announces-agreement-to-be-acquired | "enterprise value of approximately $55 billion"; "equity investment of approximately $36 billion"; "$20 billion of debt financing fully and solely committed by JPMorgan Chase Bank, N.A." ($18B expected funded at close) |
| 7b | (second source) $55B, $20B debt, Madden maker, biggest PE-funded buyout ever | AP via ABC7, Aug 5-6 2026, https://abc7.com/post/video-game-giant-electronic-arts-closes-55-billion-go-private-sale-business/19631707/ | "$20 billion in debt financing the deal took on"; "largest-ever for a buyout funded by private equity"; "EA's 'Madden NFL'" |
| 8 | Disclaimer | house rule | "Educational only, not financial advice." on screen and in copy |

Not used / cut: Banque de France "rising interest rates could undermine the quality of existing LBOs" (cut for length); Fed Dec 9 2026 hike to 4-4.25% (federalreserve.gov, opened, not used in script).

## Fact-check
- Pass 1 (desk, before scripting): core claim (60-90% debt; repaid from the target's cash) confirmed in two sources; EA deal terms from EA's own releases + AP.
- Pass 2 (independent agent, WebFetch only, all 6 sources re-opened): round 1 FAIL, 1 must-fix: narration "went private this way ... with 20 billion dollars of debt" implied EA was mostly debt-financed (it was ~$36B equity / $20B debt on $55B). Fixed to "went private in a buyout in August: 55 billion dollars, 20 of it borrowed"; description fixed likewise. Optional applied: "A classic study says"; "$20B DEBT FINANCING" on screen; counter runs to 6; pearl says "equity investment".

## Asset provenance (studio3d)
- All 3D models code-built with templates/studio3d (Blender/bpy Workbench; GPL tool, rendered output is ours): building, bricks, coins, arrows, a generic game controller (no brand marks), to-scale columns ($55B / $20B at 0.075 units per $1B).
- Type: Inter (SIL Open Font License 1.1).
- Narration: Kokoro af_nova, Apache-2.0 (synthetic voice; AI label on every platform).
- Sound effects and music: synthesized (templates/sfx.py).
- No logos, photos, stock footage or image models.

## Fact-check verdict
PASS (round 2, same independent agent, re-checked all changed lines against EA, AP and Kaplan & Strömberg). Rounds: 2. Claims checked: 12. Swaps: none. Checker: fresh general-purpose agent (WebFetch only). Narration "20 of it borrowed" accepted: AP "$20 billion in debt financing the deal took on"; EA "$20 billion of debt financing ... committed" ($18B expected funded at close).
