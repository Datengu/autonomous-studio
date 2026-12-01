"""Shared frame and audio timing for deterministic replay rendering."""
FPS=24
INTRO_FRAMES=30
ATTACK_FRAMES=8
IMPACT_FRAME=4
OUTRO_FRAMES=42
SAMPLE_RATE=48000
SAMPLES_PER_FRAME=SAMPLE_RATE//FPS
assert SAMPLE_RATE%FPS==0

def frame_count(events):
    return INTRO_FRAMES+ATTACK_FRAMES*events+OUTRO_FRAMES
