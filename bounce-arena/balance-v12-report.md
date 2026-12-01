# v0.12 balance validation

20 fighters, 190 distinct pairs. v0.11 reference holdout (33000–33039, 40/pair): Orbit 38.03%, Sentinel 65.13%, Lance 43.03%, Leech/Lance 38/40. Exploratory paired tests 34000–34019 and 34400–34499, 37 pairs involving Orbit or Sentinel, baseline and two variants. In larger sample (3700 per variant), base Orbit 33.63%, Sentinel 63.79%; selected orbit damage 20 (was 18), Sentinel deploy period 540 ticks (was 480) gave 49.89%, 52.68%; rejected damage19/cooldown .58 and Sentinel damage10/period510 gave 35.42%,56.37%. Leech/Lance 100-seed tuning 34200–34299: baseline 88–12, guard .25 74–26, .30 70–30, .35 61–39, .40 44–56. Chose .30; the spear can brace toward the holder during a latch at 30% damage, still once per normal activation. Earlier 34100–34199 guards .50/.65/.8 overcorrected. Do not treat tuning sets as independent evidence.

Final independent holdout: seeds 35000–35099, alternating sides, 100 per matchup = 19000. All completed, 4 draws, 18811 both deal damage, 7004 close (winner HP<=20), 1150 gaps>8s, mean 20.89878859649123s. Every distinct pairing wins on both sides, one >=80% (Pulse/Venom 82/18), Leech/Lance 55/45. Overall win rates (1900 battles per fighter, draws counted as no win):

| Fighter | Win rate |
|---|---:|
| Fuse | 60.21% |
| Constellation | 57.32% |
| Magnet | 56.11% |
| Ember | 52.58% |
| Echo | 52.42% |
| Orbit | 52.37% |
| Lance | 52.05% |
| Sentinel | 51.95% |
| Prism | 51.16% |
| Venom | 50.79% |
| Miner | 50.79% |
| Leech | 49.05% |
| Scatter | 48.47% |
| Ricochet | 47.74% |
| Weaver | 46.53% |
| Pulse | 46.21% |
| Boomerang | 45.58% |
| Rebound | 44.11% |
| Flail | 43.79% |
| Splitter | 40.58% |

Reproduce with python audit_roster.py OUTPUT --start 35000 --count 100 --block 20 --balance v12; python summarize_audit.py OUTPUT. Local complete blocks, metadata, summary and CSV in /mnt/data/bounce-arena-v12/holdout. Preserve v8 preset for historical selection, v0.10 source still needs its exact commit. 210 full captured replay digests at seed35600 with V8 identical before/after, incl all mirrors. Exact test_final_roster.py 3 cases PASS (180 captured battles and repeats); test_balance_v12.py 4 direct cases PASS. No full production format regression or new full video export this turn. New production default v12 selection/render/batch/cup/session/rivalry; historical video style fixtures explicitly V8. Re-select or revalidate v0.11 pilot seeds under v12 before publishing. No other character tuning, no spend or public posting. Recommend stop balance tuning for initial video-first pilot; Pulse/Venom is a clear mechanic-driven counter, Fuse/Splitter are only marginal global outliers.
