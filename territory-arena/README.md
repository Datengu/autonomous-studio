# Territory Duel

Independent TinkerTempo simulation. Red and blue capture opposing territory on impact, with deterministic seeded movement, live pixel ownership percentages and a 60-second timer. This is a game mechanic, not real-world material physics.

## Run
Install numpy, opencv-python-headless and Pillow; install FFmpeg and DejaVu fonts. From this directory:
```sh
python territory_arena.py --test --seed 44
python territory_arena.py --seed 45 --out renders/territory-45.mp4
```
Default output: 1080x1920, 30 fps, 60-second match plus 3-second result. Default audio is the owner-preferred original v1 deterministic event synthesis. The louder v2 module is retained for reference only. Seed 44 is the first review sample: do not treat it as unused if already published. A manifest records seed, actual scores, event counts, audio version and SHA-256. Use distinct seeds and a central publishing ledger to avoid duplicates. No changes to Bounce Arena; no external publishing initiated.
