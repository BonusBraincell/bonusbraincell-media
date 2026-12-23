import json
S = []
def sc(tts, cap, speed, subject, understand, objects, change, cause, text):
    S.append({"visual": "custom", "tts": tts, "caption": cap, "speed": speed, "subject": subject,
              "explain": {"understand": understand, "objects": objects, "change": change, "cause": cause, "text": text}})
sc("Why would FedEx fly a package from Chicago to Detroit... through Memphis?",
   "Why would FedEx fly a package|from Chicago to Detroit...|through Memphis?", 1.17,
   "U.S. map: Chicago and Detroit dots with a short direct dashed line, then a long yellow route bends south to Memphis and back up",
   "the puzzle: the obvious route is short, the hub route is long", "U.S. map, CHI/DET/MEMPHIS dots, direct dashed line, yellow detour route, small plane cutout",
   "direct line draws, then the plane takes the long way via Memphis; ransom THE LONG WAY?", "EBSCO: all packages would go to a central hub (Memphis); Chicago and Detroit were among the first cities",
   ["FIG. 01 The long way?", "CHICAGO", "DETROIT", "MEMPHIS", "THE LONG WAY?", "EXAMPLE ROUTE"])
sc("Because on its first night, in 1973, all 186 packages for 25 cities went through Memphis.",
   "Because on its first night,|in 1973,|all 186 packages|for 25 cities|went through Memphis.", 1.18,
   "wide U.S. map: 25 city dots pop in east of the Rockies; each draws a spoke to Memphis; 186 PACKAGES ransom",
   "the original FedEx network was a single hub", "U.S. map, 25 dots (6 named from EBSCO, rest illustrative), spokes to Memphis, 1973 note",
   "dots pop, spokes draw one by one to Memphis", "FedEx newsroom Apr 17 2013; EBSCO Research Starters",
   ["FIG. 02 April 17, 1973", "1973", "186 PACKAGES", "25 CITIES · DOT POSITIONS ILLUSTRATIVE", "FEDEX NEWSROOM · EBSCO", "MEMPHIS"])
sc("Here's the math. Connect 25 cities directly, and you need 300 routes.",
   "Here's the math.|Connect 25 cities directly,|and you need 300 routes.", 1.17,
   "the same 25 dots; every pair links with a thin ink line until the map is a dense web; counter climbs to 300",
   "point-to-point grows with the square of cities", "25 dots, 300 ink lines, counter, formula note 25 x 24 / 2",
   "lines draw in batches, counter 0 to 300", "our calculation: n(n-1)/2 = 25*24/2 = 300; Rodrigue (transportgeography.org) point-to-point vs hub-and-spoke",
   ["FIG. 03 Point to point", "0-300 ROUTES (counter)", "300 ROUTES", "25 x 24 / 2 = 300 PAIRS"])
sc("Run everything through one hub... and you need just 25.",
   "Run everything|through one hub...|and you need just 25.", 1.12,
   "the web erases; 25 yellow spokes snap to Memphis; counter falls 300 to 25",
   "a hub needs one route per city", "25 dots, Memphis hub, 25 yellow spokes, counter",
   "web fades out, spokes snap in, counter drops", "our calculation: one route per city to the hub (25); Rodrigue",
   ["FIG. 04 Hub and spoke", "300-25 ROUTES (counter)", "JUST 25", "MEMPHIS"])
sc("Fewer routes means more flights on each, and one shared building where everything gets sorted overnight.",
   "Fewer routes means|more flights on each,|and one shared building|where everything|gets sorted overnight.", 1.18,
   "push into Memphis: planes arrive along spokes, a sort-building cutout with conveyor lanes, boxes re-sorted into outbound lanes, moon tag",
   "why the hub wins: concentration and one sort", "Memphis close-up, plane cutouts, hub building cutout with lanes, box squares, moon/OVERNIGHT tag",
   "planes converge, boxes cross the building and swap lanes, planes leave", "Rodrigue: economies of scale through high service frequency, shared transshipment facilities; EBSCO: sorted at the hub, flown out, delivered next morning",
   ["FIG. 05 The sort", "MEMPHIS HUB", "SORT", "CHI / MIA / NYC lanes", "OVERNIGHT", "SIMPLIFIED"])
sc("Today, UPS's Louisville hub can sort up to 416,000 packages an hour. FedEx's Memphis hub, 484,000.",
   "Today, UPS's Louisville hub|can sort up to|416,000 packages an hour.|FedEx's Memphis hub,|484,000.", 1.18,
   "camera between Louisville and Memphis; two to-scale bars rise: 416,000 and 484,000 per hour",
   "today's two giant hubs and their sort capacity", "map of KY/TN, LOUISVILLE and MEMPHIS tags, two to-scale bars, source notes",
   "bars grow to scale on each number", "UPS Air Operations Facts Mar 31 2026 (416,000/hour); FedEx newsroom Oct 30 2024 (484,000/hour); Reuters/AP",
   ["FIG. 06 Two giant hubs", "LOUISVILLE", "MEMPHIS", "UPS 416,000 / HR", "FEDEX 484,000 / HR", "SORT CAPACITY, 'UP TO' · UPS (MAR. 2026) · FEDEX (OCT. 2024)"])
sc("And this holiday season, ShipMatrix expects carriers to deliver about 2.4 billion packages.",
   "And this holiday season,|ShipMatrix expects carriers|to deliver about|2.4 billion packages.", 1.18,
   "wide U.S. map: packages stream along every spoke into both hubs; 2.4 BILLION ransom; forecast note",
   "the scale of peak season", "U.S. map, box streams on spokes, forecast note",
   "streams thicken, ransom pops", "FreightWaves Nov 2 2026 and Dec 15 2026 (ShipMatrix forecast)",
   ["FIG. 07 Peak season", "MEMPHIS", "LOUISVILLE", "2.4 BILLION", "FORECAST, PEAK SEASON · SHIPMATRIX VIA FREIGHTWAVES (NOV. 2026)"])
sc("The catch? When a hub stalls, the whole network feels it... and gifts can run late.",
   "The catch?|When a hub stalls,|the whole network feels it...|and gifts|can run late.", 1.17,
   "the hub turns red-stamped STALLED; spokes go dashed and dots across the map gray out one by one",
   "the hub's weakness: one disruption spreads", "U.S. map, hub, spokes, STALLED stamp, graying dots",
   "stamp lands, spokes break to dashes, dots fade outward", "Rodrigue: if a disruption occurs at the hub, the entire network is affected",
   ["FIG. 08 The catch", "STALLED", "RUN LATE", "ILLUSTRATION"])
sc("So your gift goes to the middle first. Follow for one bonus braincell per scroll.",
   "So your gift goes|to the middle first.|Follow for one|bonus braincell per scroll.", 1.14,
   "push in on the hub star: a gift-box cutout rides a spoke into Memphis; ink circle",
   "the repeatable line", "hub-and-spoke star, gift box cutout, ink circle",
   "gift rides in, circle draws, ransom", "summary of scenes 2-5",
   ["FIG. 09 The takeaway", "MEMPHIS", "MIDDLE FIRST"])
rec = {
 "question": "How do UPS and FedEx deliver millions of packages before Christmas?",
 "audience_reason": "Everyone is waiting on a package this week (Dec 23). Most people assume a package travels the shortest route; air carriers instead route through giant central hubs. So-what: it explains why a gift can fly far out of the way and still arrive overnight, and why trouble at one hub can delay packages nationwide in peak season. Repeatable insight: your gift goes to the middle first.",
 "editorial_contribution": {"type": "comparison/calculation from verified inputs + visual model",
   "statement": "We turn FedEx's verified first night (186 packages, 25 cities, all through Memphis) into a calculation viewers can see: connecting 25 cities directly needs 300 routes (25x24/2), a hub needs 25; then scale it to today's verified hub capacities (UPS Louisville 416,000/hour, FedEx Memphis 484,000/hour), the 2.4 billion-package peak forecast (attributed), and the tradeoff (one stall hits the whole network)."},
 "narrative_structure": "calculation_reveal",
 "animation_approach": "TWO_WORLDS",
 "secondary_approach": "FOLLOW_THE_JOURNEY",
 "custom_scene": "Vox map of the U.S.: 25 city dots; first every pair links into a dense ink web while a counter climbs to 300 (point to point), then the web erases and 25 yellow spokes snap to Memphis as the counter falls to 25 (hub and spoke); a push into Memphis shows planes converging on a paper sort-building where boxes swap lanes overnight; to-scale bars compare Louisville and Memphis sort capacity; a STALLED stamp grays the network to show the tradeoff.",
 "cover_composition": {"type": "map_route", "layout": "FIG card question top; U.S. map with 25 yellow spokes into a Memphis hub circled in ink, a plane cutout on the Chicago-Memphis leg; ransom THE LONG WAY? bottom",
   "environment": "vox_map", "text_amount": "question + one ransom phrase", "main_object": "hub-and-spoke map"},
 "sources_and_assumptions": "See sources-and-rights.md (claim ledger). Assumptions: route counts are our arithmetic (n(n-1)/2 vs n) for 25 cities; city dot positions are illustrative: EBSCO names nine of the 25 (Rochester, Miami, Cleveland, Chicago, Detroit, Pittsburgh, Oklahoma City, Indianapolis, New Orleans), eight of which appear; the rest are placeholders; Memphis is the hub, not one of the 25; the Chicago-Detroit example applies the 1973 'all packages to the hub' rule and is labeled an example route; sort capacities are company 'up to' figures; 2.4 billion is ShipMatrix's forecast, attributed; the sort building, planes and box streams are simplified.",
 "asset_provenance": "All visuals code-drawn with templates/vox (Natural Earth 1:50m public domain; Source Serif 4, Courier Prime, Anton SIL OFL 1.1; Special Elite Apache 2.0). Narration Kokoro af_sarah (Apache-2.0). Music bed and sound effects synthesized (templates/sfx.py). No photos, stock, logos or image models; no company logos drawn.",
 "similar_recent_episodes": ["BB-20261219-050 Why does the world use one box? (container shipping intermodal standard; this is parcel air networks and hub routing, a different mechanism)",
   "BB-20261222-054 How does a jet engine push a plane? (aircraft propulsion; planes appear here only as carriers)",
   "BB-20261221-052 How did railroads build modern business? (Vox U.S. map, but business history; this one uses the map for network geometry)"],
 "render_review_status": "draft"}
spec = {"workflow": "vox", "title": "Why do packages fly through Memphis?", "series": "How Does That Even Work?",
 "post_id": "BB-20261223-056", "slot_date": "2026-12-23", "slot": "A", "scene_module": "vox_scenes.py", "design_system": "vox",
 "environment": "vox_map", "opening": "motion", "duration_range": [30, 55], "music": {"mood": "curious", "bpm": 92, "peak_db": -30},
 "record": rec, "scenes": S}
for sc_, v_ in zip(S, [1.2,1.24,1.2,1.14,1.2,1.24,1.2,1.2,1.16]): sc_["speed"] = v_
json.dump(spec, open("spec.json", "w"), indent=1)
print(sum(len(s["tts"].split()) for s in S), "words")
