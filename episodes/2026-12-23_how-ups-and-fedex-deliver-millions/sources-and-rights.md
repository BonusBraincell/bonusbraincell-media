# Sources and rights · BB-20261223-056 · Why do packages fly through Memphis?

Slot 2026-12-23 A · series How Does That Even Work? · lane built · look Vox map. Every source below was opened in this run (2026-12-23).

## Claim ledger
| # | Claim (as used) | Source (publisher, date, URL) | Supporting figure / passage |
|---|---|---|---|
| 1 | FedEx began operations on April 17, 1973, at Memphis, delivering 186 packages to 25 U.S. cities | FedEx Newsroom, "FedEx marks 40th anniversary…", Apr 17 2013, https://newsroom.fedex.com/newsroom/global-english/fedex-marks-40th-anniversary-with-community-service-eye-to-the-future | "began operations at the Memphis International Airport with the delivery of 186 packages to 25 U.S. cities" |
| 1b | (second source) same night, 186 packages, 25 cities | EBSCO Research Starters, "Federal Express Begins Operations", https://ebsco.com/research-starters/history/federal-express-begins-operations | "delivered 186 packages overnight to twenty-five U.S. cities" |
| 2 | In that network every package went through the central hub (Memphis); sorted, flown out, delivered next morning | EBSCO (as above) | "All packages would go to a central hub to be sorted" |
| 3 | Chicago and Detroit were among the first 25 cities | EBSCO (as above) | network ran "from Rochester, New York, to Miami"; named cities include Cleveland, Chicago, Detroit, Pittsburgh, Oklahoma City, Indianapolis, New Orleans |
| 4 | Chicago-to-Detroit via Memphis = example route applying claim 2 (labeled EXAMPLE ROUTE) | derived from 2 + 3 | assumption, labeled on screen |
| 5 | 25 cities linked directly need 300 routes; through one hub, 25 | our arithmetic: pairs = n(n-1)/2 = 25×24/2 = 300; hub = one route per city = 25. Concept: J.-P. Rodrigue, The Geography of Transport Systems, "Point-to-Point versus Hub-and-Spoke Networks", Oct 30 2017, https://transportgeography.org/contents/chapter2/geography-of-transportation-networks/point-to-point-versus-hub-and-spoke-network/ | Rodrigue example: 16 point-to-point connections vs "only 8" with hub-and-spoke |
| 6 | Fewer routes means more flights on each, and one shared building where everything is sorted | Rodrigue (as above) + EBSCO | "Economies of scale in connections through high service frequency"; "Economies of scope in the use of shared transshipment facilities" |
| 7 | Overnight sort at the hub | EBSCO (as above) | sorted at the hub, outgoing flights, delivered "the next morning" |
| 8 | UPS's Louisville hub can sort up to 416,000 packages an hour | UPS Air Operations Facts, updated Mar 31 2026, https://about.ups.com/content/dam/upsstories/assets/fact-sheets/airlines-fact-sheets/Air-Operations-Facts-03312026.pdf | "416,000 packages/documents per hour" (Louisville Main Air Hub) |
| 8b | (second source) | AP via WUKY, Nov 4 2025, https://www.wuky.org/text/wuky-news/2025-11-04/ups-distribution-hub-in-louisville-has-300-flights-per-day-what-to-know | "the capacity for 416,000 packages and documents per hour" |
| 9 | FedEx says its Memphis hub can process 484,000 packages an hour | FedEx Newsroom, Oct 30 2024, https://newsroom.fedex.com/newsroom/global-english/fedex-unveils-new-automated-sorting-facility-at-memphis-world-hub | "The hub has the capability to process 484,000 packages per hour." |
| 9b | (second source) | Logistics Management, "FedEx opens up new automated facility at its Memphis World Hub", https://www.logisticsmgmt.com/article/fedex_opens_up_new_automated_facility_at_its_memphis_world_hub | World Hub 484,000 packages per hour |
| 10 | ShipMatrix expects carriers to deliver about 2.4 billion packages this holiday (peak) season (forecast, attributed) | FreightWaves (E. Kulisch), Nov 2 2026, https://www.freightwaves.com/news/parcel-shipping-demand-to-increase-4-during-holidays-shipmatrix-says | "about 2.4 billion packages during the current peak shipping season", up 4% |
| 10b | (restated as of Dec 15 2026) | FreightWaves, Dec 15 2026, https://www.freightwaves.com/news/large-parcel-carriers-hit-cyber-week-record-for-on-time-delivery | "projects carriers will collectively handle 2.4 billion packages during the period" |
| 11 | When a hub stalls the whole network feels it (gifts can run late) | Rodrigue (as above) | "if a disruption occurs at the hub, the entire network is affected" |
| 12 | Knowledge pearl: Louisville is within four hours' flight time of 95% of the U.S. population | AP via WUKY, Nov 4 2025 (as above) | "within four hours of flight time to 95% of the U.S. population" |
| 13 | Description: UPS Louisville ~360 daily flights (not in video) | not used | n/a |

On-screen labels: EXAMPLE ROUTE (scene 1), DOT POSITIONS ILLUSTRATIVE (EBSCO names nine of the 25: Rochester, Miami, Cleveland, Chicago, Detroit, Pittsburgh, Oklahoma City, Indianapolis, New Orleans; our map shows eight of them plus placeholder dots; Memphis is the hub, not one of the 25 dots, so 25 spokes), SIMPLIFIED (sort building), ILLUSTRATION (stall), FORECAST (2.4 billion), SORT CAPACITY 'UP TO' (bars drawn to scale: 416/484).

## Fact-check
Pass 1 (desk, core claim, before scripting): PASS. Pass 2 (fresh general-purpose agent, WebFetch only, 10 sources re-opened): PASS, no blocking errors, round 1. Fixed: ledger city list (EBSCO names nine cities, not six). Confirmed: Memphis is not one of the 25 dots (25 spokes, 300 pairs). Kept (checker: reasonable): "went through Memphis" (FedEx: operations began at Memphis; EBSCO: all packages to the central hub); "Today" over FedEx Oct 2024 figure with the date on screen.

## Asset provenance (Vox look)
All visuals drawn in code with templates/vox: Natural Earth 1:50m land (public domain); Source Serif 4, Courier Prime, Anton (SIL OFL 1.1); Special Elite (Apache 2.0). Planes, sort building, boxes and gift are generic code-drawn cutouts; no logos, liveries, photos, stock or image models.
Narration: Kokoro af_sarah, Apache-2.0 (synthetic voice).
Sound effects and music: synthesized (templates/sfx.py).
