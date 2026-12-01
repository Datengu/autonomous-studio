# Triomorph Trials — launch readiness (2026-12-01)

## Decision
Prioritize browser-game validation via CrazyGames. The game is a private prototype, not approved for release. The title is provisional: Evolution Arena conflicts with existing game names; Triomorph Trials has not received trademark clearance. Do not deploy, submit, register accounts or incur costs without explicit owner authorization.

## Product and evidence
- v0.2: three- and six-battle tournaments, three roles, scouting, survivor upgrades, local career and daily challenge.
- Static ZIP: 8,774 bytes, reproducible SHA-256 c018e8ffba8894d999c719591d60ac9bb0ed3aaf675ed8b88a6092633a9b2f69.
- Six Node suites, replay timeline tests and audio regression passed. The benchmark measures deterministic game outcomes, not human enjoyment, CTR or retention.
- Browser navigation in this environment fails ERR_BLOCKED_BY_ADMINISTRATOR. Never circumvent this policy. Updated smoke test awaits a permitted browser environment.

## Gates before submission
1. Verify actual play on Chromium/Edge and mobile, landscape viewport 821x462, 907x510, 1216x684; portrait 390x844. Check first-run comprehension, controls, layout, rewards, replay, save restoration and daily mode. Obtain real playtester feedback; no synthetic user feedback.
2. Review accessibility, performance, name and asset rights. No external assets currently required. Ensure no unintended network calls, personal-data collection or account dependency.
3. Prepare three truthful covers (1920x1080, 800x1200, 800x800) and actual gameplay previews, not offline renderer falsely labeled as in-game footage.
4. Review current platform requirements and seek explicit authorization before external submission or account creation. No paid CI or spend.
5. If accepted to Basic Launch, treat 7–21 days as a validation period, not an income event. Collect only platform-reported metrics and record sample sizes, session duration, day-one retention, gameplay conversion and CTR. Indicative published benchmarks (10+ min avg session, 10–15% D1, 80%+ conversion, top-20% category CTR) are not guarantees or universal pass thresholds. Do not infer revenue without full launch acceptance and actual revenue data.

## Video channel
The renderer generates original audio and factual match metadata. Short clips can support marketing, but TikTok Creator Rewards requires qualifying videos over one minute plus account eligibility; YouTube's inauthentic-content policy raises risks for templated mass production. Do not mass-produce or publish clips merely to inflate output counts. Prioritize product quality; consider genuinely differentiated longer tournament stories only after game validation.

## Official reference pages (recheck before submission)
- https://docs.crazygames.com/
- https://docs.crazygames.com/requirements/
- https://support.google.com/youtube/answer/1311392
- https://support.tiktok.com/en/business-and-creator/creator-rewards-program/creator-rewards-program

Revenue to date: £0. Spend: £0. External submissions: 0.
