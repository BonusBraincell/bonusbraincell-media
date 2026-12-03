# Sources and rights · BB-20261203-021 · Why are clocks dropping the leap second? (2026-12-03, slot A)
All sources opened on 2026-12-03 (America/New_York). Fact-check verdict: **PASS** (pass 1 self on core claim; pass 2 independent fresh agent, WebFetch only, round 1 PASS, 16 claims, 0 required fixes; optional "spin wobbles" -> "spin speeds up and slows down" applied).

## Claim ledger
| # | Claim (where) | Source (publisher, date, URL) | Support |
|---|---|---|---|
| 1 | Earth's spin speeds up and slows down; recently it sped up (shortest days since atomic timekeeping began) (S2, S4) | National Geographic, Jul 21, 2025 (re-opened by the checker); Euronews, Oct 16, 2026 https://www.euronews.com/next/2026/10/16/global-timekeeping-rules-change-leap-second-scrapped-from-2027 | Euronews: "in recent years it has at times been spinning slightly faster" |
| 2 | A leap second was added when the gap neared 0.9 s; clock reads 23:59:60 (S2, gauge) | BIPM CGPM 2022 Resolution 4 (re-opened by checker); lilting.ch https://lilting.ch/en/articles/leap-second-abolition-adopted-cgpm | "to keep it within 0.9 seconds of UT1"; Res. 4: "predicted to approach 0.9 seconds, a leap second is applied" |
| 3 | 27 leap seconds since 1972; last one Dec 31, 2016 (S3, chart) | IERS Bulletin C table via IANA tzdata https://raw.githubusercontent.com/eggert/tz/main/leap-seconds.list (28 rows, TAI-UTC 10 s 1 Jan 1972 -> 37 s 1 Jan 2017; file expires 28 June 2027); Euronews (above) | "27 leap seconds have been added since 1972"; most recent at the end of 2016 |
| 4 | 9 in the 1970s (chart band) | leap-seconds.list: insertions effective 1 Jul 1972 ... 1 Jan 1980 = offsets 11-19 = 9 (the 1 Jan 1980 one inserted Dec 31, 1979) | counted twice (self + checker) |
| 5 | A negative leap second has never been applied (S4 "first-ever", "never done before") | BIPM CGPM 2026 draft resolutions https://www.bipm.org/documents/d/guest/cgpm-2026-draft-resolutions ; xenospectrum https://xenospectrum.com/en/leap-seconds-end-continuous-utc/ ; Nature World News Oct 16, 2026 https://www.natureworldnews.com/articles/73572/20261016/earths-faster-spin-raised-risk-first-negative-leap-second-so-timekeepers-voted-retire-leap.htm | "a negative leap second has not previously been applied"; "has never once been applied" |
| 6 | 30% chance by 2035 (CCTF/IERS) (S4 chip) | BIPM draft (above): March 2025 CCTF/IERS workshop "reaching a 30 % probability by 2035"; xenospectrum: "Resolution 5 likewise puts the probability ... by 2035 at 30%" | probability, not a forecast |
| 7 | Voted in October (Oct 15, 2026, 28th CGPM, Resolution 5); continuous UTC from 20 May 2027; no more leap seconds (S5, cover, captions) | Euronews (above): "decided to end the practice on Thursday 15 October 2026", "from 20 May 2027 ... UTC will run continuously"; lilting.ch: "Continuous UTC takes effect on May 20, 2027"; BIPM draft: "continuous UTC will become effective on 20 May 2027" | |
| 8 | Gap can grow to one hour (S5, TL;DR) | BIPM draft: "maximum value for the difference \|UT1-UTC\| will be 3 600 seconds (1 hour)"; Euronews: "potentially reaching 3,600 seconds, or one hour" | |
| 9 | Pearl: TAI 37 s ahead of UTC = 10 s (1972) + 27 leap seconds; stays fixed without leap seconds | leap-seconds.list (rows 10 -> 37) + arithmetic 10 + 27 = 37; continuous UTC (claim 7) | |
| 10 | Cover "Why minutes will stop getting 61 seconds" | follows from 2 (23:59:60 = a 61-second minute) and 7 | |
| 11 | Pinned comment "Part 2 of our time-zones episode" | in-house: BB-20261118-004 Why does the U.S. have time zones? (published) | |

## Assumptions and simplifications
- "Your phone keeps time with atoms": phones sync to UTC, which is atomic time (with leap seconds until 2027).
- Earth panels are schematic (continents are blobs). The staircase is drawn from the exact table dates. The log axis is labeled.

## Asset provenance
All visuals drawn in code (templates/world.py + episode scenes.py); leap-second dates from IANA tzdata (public-domain IERS data). Fonts: Inter (OFL), DejaVu Sans Mono. Narration: Kokoro af_kore, Apache-2.0 (synthetic voice, disclosed). Sound effects: synthesized (templates/sfx.py). Music bed: synthesized by the renderer.
