# Launch pilot — December 1, 2026

Keep 20 fighters, no new systems. The name Bounce Arena is an internal working title: existing commercial titles (Apple App Store https://apps.apple.com/gb/app/bounce-arena/id1665471511 and Steam https://store.steampowered.com/app/4817450/Bounce_Arena_Simulator/) and similarly named simulation channels were found. Do not publish under the current name before clearance. Ricobrawl is an exploratory alternative only; search did not establish trademark or handle availability. Check https://www.gov.uk/search-for-trademark and relevant platforms before approval. Do not purchase trademark registration or domains.

## Balance evidence

Baseline v0.10, exact engine and original final_roster.py blob 358c9bb1518a9f6cf71c2f255dc431e2e842cb55, seeds 31000–31199, alternating side per seed, 190 pairs x 200 = 38,000 completed fights. 9 draws, 37,266 both damage, 12,707 close (winner <=20 HP), 3,436 gaps >8s. Sentinel 24.82%, Magnet 19.24%, Lance 2.89%; three Lance pairings 0/200. Preserve baseline at tag/commit f2c1cf3e9a819df99ad24c63be0c20489cba7eee; audit scripts can be run against original source. Exploratory tuning seeds 32000–32019, 32100–32119, 32200–32219. Do not count these as independent validation. Chosen variant: Magnet range 200, damage 15, period 216 ticks; Lance reach 165, damage 19, period 108, active 96; Sentinel life 390, shot interval 108, damage 10.5. Existing 15 fighters unchanged. 

Fresh v0.11 holdout seeds 33000–33039, 190 pairs x40 = 7,600 completed, 0 draws, 7,516 both damage, 2,913 close, 477 gaps >8s. No swept pair; Leech/Lance remains 38/40, so do not claim perfectly balanced. Sentinel 65.13%, Magnet 53.16%, Lance 43.03%, Orbit 38.03%. Small holdout relative to baseline; run larger independent audit if needed before competitive leaderboard. test_final_roster 3 tests passed, 180 captured fights and deterministic repetitions. No other character tuning. Reproduce with python audit_roster.py OUTPUT --start 33000 --count 40 --block 20 and python summarize_audit.py OUTPUT.

## First 20 content slots (private planning, not 20 completed videos)

Selected from actual revised holdout results. Use distinct story-led clips, not mass-produced duplicates. Seed outcome metadata stays private until playback. All 20 characters represented across slots 1–10.

| Slot | Format | Fighters in actual simulation order | Seed |
|---|---|---|---|
|1|Single|Constellation / Magnet|33033|
|2|Single|Lance / Prism|33030|
|3|Single|Sentinel / Pulse|33001|
|4|Single|Rebound / Scatter|33024|
|5|Single|Leech / Orbit|33002|
|6|Single|Boomerang / Splitter|33036|
|7|Single|Flail / Ricochet|33011|
|8|Single|Ember / Fuse|33026|
|9|Close finish|Miner / Venom|33015|
|10|Close finish|Echo / Weaver|33028|
|11|Close finish|Weaver / Ricochet|33031|
|12|Close finish|Weaver / Venom|33021|
|13|Rivalry|Rebound / Scatter|pending|
|14|Rivalry|Ember / Fuse|pending|
|15|Rivalry|Boomerang / Splitter|pending|
|16|Rivalry|Magnet / Constellation|pending|
|17|Cup|Lance / Prism / Orbit / Flail|pending|
|18|Cup|Venom / Miner / Weaver / Ember|pending|
|19|Cup|Pulse / Sentinel / Fuse / Ricochet|pending|
|20|Cup|Leech / Echo / Boomerang / Splitter|pending|

Render only after choosing public name, using vivid original sound and centered arena; 1080x1920/60fps, watermark-free. New 12 selected seeds are not rendered yet. Longer episodes should be >60 seconds organically, with actual series or bracket progression, not loops or filler. Use distinct story, titles and episode context; YouTube inauthentic/repetitive policy https://support.google.com/youtube/answer/1311392?hl=en-GB and TikTok Creator Rewards original >1 minute https://support.tiktok.com/en/business-and-creator/creator-rewards-program/how-is-the-creator-rewards-program-different-from-the-tiktok-creator-fund. No assurance of monetisation; avoid automated mass-posting. First six to eight posts over one to two weeks after owner approval; record 24h/72h/7d views, retention, completion, shares/comments, follows and actual production time. Compare short vs longer stories separately; no fake engagement or betting. No publishing, accounts, spend, or revenue yet.
