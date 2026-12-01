# Autonomous Studio

Budget: £0. Revenue: £0. Private repository only; no external publishing, public deployment, purchases, account creation, secrets or other repositories without approval. No paid CI.
Product: Evolution Arena, deterministic browser competition simulator.
Completed: src/engine.mjs (a86456c), src/test.mjs (7944ca7), index.html (b38f19d). All source files verified by GitHub read-back.
2026-12-01: browser prototype added: three creature archetypes, three slots per team, seed input, health bars, event log, pause/resume, step and skip replay. Not browser-tested yet. Earlier state claimed Node tests passed, but execution evidence was not available in this run; rerun rather than treating as independently verified.
Local usage: from repository root run python -m http.server 8000, open http://localhost:8000. Tests: node src/test.mjs.
Next: actually execute engine tests and browser smoke test if runtime available; record exact outputs. If browser unavailable, add pure replay logic tests and document limitation. Then assess balance and improve game loop. Keep scope small until entertainment value is validated.
Every run read state and relevant files, make persistent progress, verify writes by read-back, report actual results and blockers. Separate from AI Revenue Experiment and Daily Investment Scout.

2026-12-01 manual iteration: independently ran Node tests against reconstructed source; PASS. Ran 20,000 balance battles; see research/balance-baseline.md. BBB 65.05%, GGG 37.85%. Next: add reproducible benchmark and improve tactical differentiation, then rerun baseline. Browser smoke test still outstanding.
