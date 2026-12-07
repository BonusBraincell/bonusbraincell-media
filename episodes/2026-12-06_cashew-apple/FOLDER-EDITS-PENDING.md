# Folder edits still needed (Mac unreachable during the 2026-12-06 slot B run)

**Status: APPLIED 2026-12-07 by the slot A run (Mac reachable).**

The Mac bridge went offline at the start of this run (after the preflight reads), so the OneDrive folder was not touched. The episode was made in the cloud, posted from the repo, and everything below should be applied to the BonusBraincell folder by the next run that can reach it (or by Rob).

1. **Package:** copy this whole folder to `Published/2026-12-06_BB-20261206-025_why-dont-you-see-cashew-fruit-in-stores/` (all three platforms are published, so it skips Ready to Upload).
2. **Calendar/content-log.csv**, row `TBD-20261206-B` (TREND-CASHEW): post_id `BB-20261206-025`, post_time_et `~23:05`, first line `This is a cashew on the tree. The nut is the little hook at the bottom. So why don't stores sell the fruit?`, status/IG/TikTok/YouTube `published`, URLs https://www.instagram.com/reel/DgoelqPB1z4/ · https://www.youtube.com/watch?v=WJUhpqfQ5b0 · https://www.tiktok.com/@bonusbraincell/video/7716400787089280270, external ids `18155715775550163`, `WJUhpqfQ5b0`, `7716400787089280270`, package folder above; prepend notes: `slot B | posted 2026-12-06 ~23:05 ET (run fired 22:11 ET, scheduled 17:47) | narrator: am_michael; v4: build_up_from_parts/SYSTEM_CUTAWAY (+TWO_WORLDS); 52.4 s; fact-check PASS (fresh agent, 2 rounds, 41 claims, 1 fix); editorial gate PASS | Mac offline: made + posted from the cloud`.
3. **Calendar/content-log.csv**, row `TBD-20261206` (slot A, submarines air): leave status `verified`; add note `slot A never ran on 2026-12-06 (no run-log entry, no vidIQ post); not made by the slot B run`. Same for `TBD-20261205-B` (11-foot-8 bridge): `slot B never ran on 2026-12-05`.
4. **Calendar/playlist-backlog.csv:** append
   `2026-12-06,BB-20261206-025,How Does That Even Work?,PLU-eG_SEs3ZY,https://www.youtube.com/watch?v=WJUhpqfQ5b0,needs_rob`
   plus TikTok and Instagram rows with status `waiting_feature`.
5. **Published/INDEX.md**, under How Does That Even Work?: `| 2026-12-06 | Why don't you see cashew fruit in stores? | https://www.instagram.com/reel/DgoelqPB1z4/ | https://www.tiktok.com/@bonusbraincell/video/7716400787089280270 | https://www.youtube.com/watch?v=WJUhpqfQ5b0 |` (repo root INDEX.md already updated).
6. **Growth/trend-bank.md:** mark candidate 9 `USED 2026-12-06 (BB-20261206-025)` and move it to the Used section.
7. **Production/templates/design-system.json:** mirror the repo master (new environment `roast_grove`).
8. **Strategy/identity-log.md:** `2026-12-06 B · BB-20261206-025 cashew fruit: first food/botany episode; new warm-brown roast_grove world; build_up_from_parts + SYSTEM_CUTAWAY with a TWO_WORLDS ending; narrator am_michael; 52.4 s.`
9. **Calendar/run-log.md:** append the entry in `run-log-entry.md` (next to this file).
