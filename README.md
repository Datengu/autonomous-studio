# Autonomous Studio — Triomorph Trials

Private prototype for a deterministic creature auto-battler and an offline simulation-video production pipeline. No public release, accounts, external publishing or paid services are authorised by this repository.

## Play locally

From the repository root, run `python -m http.server 8000` and open `http://localhost:8000` in a browser on your own development machine. Choose a seed and draft three creatures per side, or scout the opening opponent and attempt the three-stage Trial or six-stage Endurance tournament. After a win, upgrade a survivor's health or attack. Career progress is stored locally. The daily challenge uses the same UTC-date seed for all players; the best score is stored only in that browser.

Guardians counter Strikers, Strikers counter Brawlers, and Brawlers counter Guardians. Counter attacks deal 3 additional damage. A seed and draft reproduce the same battle. The name Triomorph Trials is provisional, not trademark-cleared. This is a private playtest, not a launch-ready product.

## Development

- Node.js 20+ for deterministic simulation tests. No npm install required.
- Python 3.10+ for packaging and video production; Pillow, FFmpeg and FFprobe for rendering. The renderer uses DejaVu Sans fonts available on typical Linux systems.
- Optional Playwright and Chromium for browser smoke testing.

Run `npm test` for simulation, counter, tournament, selection, daily-challenge and endurance tests. Run `npm run benchmark` for the fixed-seed strategy comparison.

Run `python tools/package.py dist/triomorph-trials-playtest.zip` to create a deterministic static-game archive containing only the browser entry point and runtime modules. The archive is not a public release. Serve the extracted folder through a local static HTTP server.

To produce new ranked vertical videos, run `python src/batch.py output/batch-0 3 --start 0 --pool 1000`. Use a different non-overlapping seed range and empty directory for the next batch. The manifest records selection scores, seeds and technical checks. Example: `python src/batch.py output/batch-1 3 --start 1000 --pool 1000`.

## Verification status

Node regression suites and video production have been executed locally. The current execution environment blocks Chromium navigation to localhost with `ERR_BLOCKED_BY_ADMINISTRATOR`; browser interaction tests must be completed in a permitted environment before release. Static checks are not substitutes for browser tests or audience validation. See `STATE.md` for exact results and remaining work.
