"""Verify timed story beats and factual metadata against deterministic replays."""
import json,pathlib,subprocess
from timing import timeline,frame_count,INTRO_FRAMES,OUTRO_FRAMES,IMPACT_FRAME
from story import describe
root=pathlib.Path(__file__).resolve().parent
for seed in (0,1,2,83,535,846,1171,1998,2339,2530,2578):
    replay=json.loads(subprocess.check_output(['node',str(root/'export.mjs'),str(seed)]));beats=timeline(replay);story=describe(replay)
    assert len(beats)==len(replay['events']);start=INTRO_FRAMES
    for b in beats:
        assert b['start']==start and b['impact']==IMPACT_FRAME and b['frames']>b['impact'];start+=b['frames']
    assert frame_count(replay)==start+OUTRO_FRAMES
    assert story['winner']==replay['winner'];assert story['knockouts']==sum(u['hp']==0 for u in replay['units'])
    assert story['counter_hits']==sum(b['bonus']>0 for b in beats)
    if replay['winner']!='draw':assert story['remaining_hp']==sum(u['hp'] for u in replay['units'])
    if seed==83:assert abs(story['max_hp_deficit']-.33085896076352067)<1e-12
    if seed==2530:assert story['remaining_hp']==1 and '1 HP' in story['title']
print('PASS: 11 replay timelines, final HP, narrative metadata, knockout and counter consistency')
