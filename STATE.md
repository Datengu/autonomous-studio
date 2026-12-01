# Autonomous Studio

Budget: £0. Revenue: £0. Private repository only; no external publishing, public deployment, purchases, account creation, secrets or other repositories without approval. No paid CI.
Product: Evolution Arena, deterministic browser competition simulator.
Completed: src/engine.mjs (a86456c), src/test.mjs (7944ca7), index.html (b38f19d). All source files verified by GitHub read-back.
2026-12-01: browser prototype added: three creature archetypes, three slots per team, seed input, health bars, event log, pause/resume, step and skip replay. Not browser-tested yet. Earlier state claimed Node tests passed, but execution evidence was not available in this run; rerun rather than treating as independently verified.
Local usage: from repository root run python -m http.server 8000, open http://localhost:8000. Tests: node src/test.mjs.
Next: actually execute engine tests and browser smoke test if runtime available; record exact outputs. If browser unavailable, add pure replay logic tests and document limitation. Then assess balance and improve game loop. Keep scope small until entertainment value is validated.
Every run read state and relevant files, make persistent progress, verify writes by read-back, report actual results and blockers. Separate from AI Revenue Experiment and Daily Investment Scout.

2026-12-01 manual iteration: independently ran Node tests against reconstructed source; PASS. Ran 20,000 balance battles; see research/balance-baseline.md. BBB 65.05%, GGG 37.85%. Next: add reproducible benchmark and improve tactical differentiation, then rerun baseline. Browser smoke test still outstanding.

Development 04: benchmark src/benchmark.mjs (afca8bd), counter bonus engine (c85e618), UI explanation (97acd03), all read-back verified. Local Node benchmark run on reconstructed source before/after: 20,000 battles each; original spread 27.20 percentage points (BBB 65.05%, GGG 37.85%), revised spread 11.375 (GGB 56.45%, GGS 45.075%); GSB 51.65%, BBB 53.55%, GGG 49.25%. +3 damage cyclic counter G>S>B>G. Next: add targeted counter and replay tests, rerun full suite, browser smoke test, then progression loop. Full regression suite not run this iteration; no browser validation yet.

Development 05: executed node regression.mjs in container against engine matching Git blob 6b2df6d2232f0d96ff642f55864270e8b0cf8f3a. Output: PASS: 9 counter matchups and 1000 deterministic replay reconstructions. Regression source committed and read-back verified. Run node src/regression.mjs. Browser smoke and original test suite not run this iteration. Next: browser smoke test, then tournament progression. Chromium present in container.

Development 06: implemented tournament state machine (4bf455a) and browser tournament controls; both read-back verified. Three stages, deterministic opponents, survivor upgrades +10 HP or +3 attack, full recovery, enemy scaling +4 HP/+1 attack per stage. Tournament currently instant result, not animated. No runtime tests executed in this iteration; earlier execution claims require independent verification. Next: execute actual Node tests and browser smoke test, then integrate tournament replay and tune difficulty. Do not claim execution without tool output.
