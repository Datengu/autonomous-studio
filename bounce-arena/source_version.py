"""Fail closed on resume if any production source has changed."""
import hashlib
from pathlib import Path
FILES=('arena.py','advanced.py','balance.py','contact.py','expansion.py','projectiles.py','thorns.py','motion_quality.py','select_arena.py','render_minimal.py','scaled_draw.py','platform_preview.py','batch_arena.py','cup.py','session.py','source_version.py','video_presentation.py','rivalry.py','special.py','final_roster.py','final_visuals.py','win_chances.py','victory_finish.py','cup_presentation.py','export_quality.py')
def fingerprint():
    root=Path(__file__).resolve().parent;h=hashlib.sha256()
    for name in FILES:
        h.update(name.encode()+b'\0');h.update(hashlib.sha256((root/name).read_bytes()).digest())
    return h.hexdigest()
