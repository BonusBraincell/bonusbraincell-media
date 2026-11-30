# Sources and rights · BB-20261130-020 · Why don't undersea cable breaks freeze your video?

All sources opened on 2026-11-30 (this run) via a fetch agent (WebFetch, no browser). Ledger quotes are short excerpts as read.

## Claim ledger
| # | Claim (script / screen / copy) | Source (publisher, date) | Supporting passage |
|---|---|---|---|
| 1 | About two hundred times a year an undersea internet cable is broken / damaged ("~200 faults a year", cover "~200 times a year") | TeleGeography, "Submarine Cable FAQs" (as of 2026) https://www2.telegeography.com/submarine-cable-faqs-frequently-asked-questions · APNIC Blog, G. Huston, "Submarine cable resilience" (Oct 14, 2026) https://blog.apnic.net/2026/10/14/submarine-cable-resilience/ | "On average, there are roughly 200 faults each year, according to data from the International Cable Protection Committee." · "Around 200 submarine cable faults are reported worldwide each year" |
| 1x | Cross-check of #1 (independent publisher, related measure) | ITU backgrounder "Submarine cable resilience" (last update Apr 2026) https://www.itu.int/en/mediacentre/backgrounders/Pages/submarine-cable-resilience.aspx | "Over 170 cable repairs were reported worldwide in 2025" (repairs, not faults; consistent order of magnitude). TeleGeography's 2017 blog "over 100 each year" is older and superseded (not used). |
| 2 | Undersea cables carry internet traffic across oceans (video crossing the ocean on a seafloor cable) | ITU backgrounder; TeleGeography FAQ | "carrying approximately 99% of the world's Internet traffic" · FAQ: satellites "0.37% of all U.S. international capacity" (cables carry the rest) |
| 3 | A cable is about as wide as a garden hose (for most of its route) | TeleGeography FAQ | "For most of its journey across the ocean, a cable is typically as wide as a garden hose." |
| 4 | Fishing gear and anchors cause most breaks ("most faults: fishing gear + anchors"; ship drags its anchor) | TeleGeography FAQ; TeleGeography "Cable Breakage" (A. Mauldin, 2017) https://resources.telegeography.com/what-happens-when-submarine-cables-break; APNIC 2026; ITU | "Accidents like fishing vessels and ships dragging anchors account for two-thirds of all cable faults." · "86% of cable faults are likely due to fishing activity or anchoring." · "mainly to accidental human activity such as fishing and anchoring" |
| 5 | Your data isn't on just one cable; the network shifts traffic onto the others; slower, but it keeps going ("slower, not stopped") | APNIC 2026; TeleGeography FAQ | "the drop in capacity would cause a drop in performance but not cause a complete shutdown" · "this failover function is readily achieved in the routing system" · "if one breaks, their network will continue to run smoothly over the other cables" |
| 6 | A repair ship drags a hook (grapnel) along the seabed, lifts the cable aboard and splices it | APNIC 2026 | "the repair vessel drags a grapnel along the seabed to hook the cable" · spliced "aboard the ship in a jointing cabin" |
| 7 | Countries lay several cables for this reason | TeleGeography FAQ | "Countries must have multiple cables to ensure reliable connectivity in the event of cable damage." |
| 8 | Knowledge pearl: over 170 undersea cable repairs were reported worldwide in 2025 (ITU) | ITU backgrounder (credits the International Cable Protection Committee) | "Over 170 cable repairs were reported worldwide in 2025" |

**Cross-checks:** fault count from two publishers (TeleGeography FAQ citing ICPC; APNIC 2026) plus ITU's 2025 repair count. Causes from three (TeleGeography ×2, APNIC, ITU; share differs: two-thirds vs 86%, so we say "most"). Rerouting from two (APNIC, TeleGeography). Repair method from one authoritative source (mechanism, APNIC). Not used: ~60 repair ships, repair times (947 days record, 49 days Luzon), USD 500k-1M repair cost (APNIC only); 99% figure kept out of narration (single source; used only as support for #2); 1.5 million km and 600 cables.

**On-screen illustrative items (labeled):** "SEAFLOOR · ILLUSTRATION" (generic ship, anchor, cable), "ACROSS THE OCEAN · NOT A REAL ROUTE" (generic coasts), cable vs garden-hose inset "simplified", "THREE CABLES · SIMPLIFIED", "REPAIR · SIMPLIFIED", payoff network of five cables (generic).

## Fact-check
Pass 1 (self, before scripting): PASS on the core claim (~200 faults/yr from TeleGeography FAQ + APNIC 2026; ITU 170+ repairs 2025 cross-check), causes, rerouting, garden-hose width, repair method. Cut: ~60 repair ships, repair durations and cost (APNIC only), 99% traffic share in narration (single source), TeleGeography 2017 "over 100 a year" (stale).
Pass 2 (independent fresh agent, WebFetch only, re-opened all 4 URLs): round 1 PASS, 20 claims checked, no blocking problems. Optional fixes applied: Knowledge pearl "The UN's telecom agency, the ITU" → "The ITU" (descriptor not in ledger); dropped the 2017 TeleGeography article from the YouTube source list (its "over 100" figure clashes with "about 200"). Kept with reasoning: "break(s)" for faults (paraphrase widely used; on-screen chip says "faults"; ~/about qualifies), garden-hose width without "for most of the way" (scene labeled simplified), "never riding just one cable" (simplified model, labeled).
Verdict PASS · rounds 1 · swaps none · checker: fresh general-purpose agent.

## Asset provenance
- Visuals: all code-drawn in Pillow for this episode (episodes/2026-11-30_undersea-cables/scenes.py); generic ships, anchor, grapnel, coasts and cables; no real routes, maps, vessels, logos, photos or people.
- Fonts: Inter (SIL OFL 1.1).
- Narration: Kokoro af_nova, Apache-2.0 (synthetic AI voice).
- Sound effects and music bed: synthesized (templates/sfx.py), no samples.
- Mark: Bonus Braincell brand mark (own).
