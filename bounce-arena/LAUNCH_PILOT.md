# Launch pilot — v0.17

The objective is audience validation, not more mechanics or balance work. No accounts, payments, posts, or ad spend have been authorized. Public brand is still undecided. Use neutral Arena Duel / Cup headings in candidate exports.

## First two weeks (ten distinct posts)

- Days 1, 3, 5, 8, 12: sequential four-fighter cups, with individual semifinals and a final. Three 20–40 s qualifying fights with 2.25 s semifinal and 3 s championship endings.
- Days 2, 6, 10: individual duels, using especially close/active selected fights. Start with Magnet/Constellation (seed 35048), then Pulse/Venom (35031), and Leech/Orbit (35060).
- Days 9, 14: experiments only once a genuinely distinct format is ready (stacked tournament or rivalry); replace with a fresh sequential cup if needed rather than delay.
- No outcome spoilers in caption, first frame, or filename shown publicly. No false LIVE claim, fake engagement, third-party music or copied gameplay.
- Caption templates (adapt to actual entrants): “Four fighters. One champion. Who are you backing?” / “Magnet vs Constellation — which ability takes it?” / “Pick your finalist before the fight starts.” Keep the call to action relevant; do not ask for artificial engagement.
- Cross-platform adaptation: keep clean 9:16 master, original sounds, platform-native captions; no reposted watermarks. Start with TikTok and YouTube Shorts if owner creates/connects appropriate accounts. No assumption of monetization eligibility.

## Measure at 24 h and 7 d

Record post ID, platform, date/time, format, duration, entrants/seed, probability overlay, hook/caption, views, average watch time, completion percentage, shares, comments, follows/subscribers, and actual revenue if eligible. Leave unknown metrics blank; don't equate missing data with zero. Compare within platform, using average watch time AND percentage viewed; use follows per 1,000 views only where reported. Ten posts are exploratory, not statistically conclusive. Keep winner-selection and probability provenance separate; curated fights are not an unbiased sample.

## Release gate

Verify full decode, 1080x1920 at 60 fps, original sound, correct labels/results, no spoiler bracket states, and readable text with real platform UI. 600-unit arena left=28 keeps the board right edge at 628 against approximate right controls beginning at 632. UI varies by device; a mock is not an official guarantee. Listen to actual exported audio before publishing. Check public name/handle availability and relevant trademark registers before committing to brand. Owner must approve account setup and first publication. No spending until audience evidence. No monetization promises.

## Validated cup slate

All five groups passed the production long-form selector with V12, 100-seed disjoint windows per round, 20–40 seconds of genuine combat each. These are internal plans, not five finished videos. Each fighter appears in one starting bracket.

| Cup | Entrants in bracket order | Starting seed | Selected round seeds |
|---|---|---:|---|
| 01 | Lance, Prism, Orbit, Flail | 36000 | 36000, 36100, 36203 |
| 02 | Magnet, Constellation, Pulse, Venom | 37300 | 37300, 37402, 37500 |
| 03 | Leech, Miner, Echo, Weaver | 37600 | 37600, 37700, 37800 |
| 04 | Rebound, Scatter, Splitter, Boomerang | 37900 | 37900, 38000, 38101 |
| 05 | Ember, Fuse, Ricochet, Sentinel | 38200 | 38201, 38300, 38402 |

Reproduce with `python cup.py <four names> <empty output directory> --start <starting seed> --count 100 --quality production`. The first cup uses the same outcomes as the previous draft preview; do not publish both versions as separate videos.
