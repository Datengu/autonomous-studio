"""Shared event timeline for deterministic replay, audio and story metadata."""
FPS=24
INTRO_FRAMES=30
ATTACK_FRAMES=8
IMPACT_FRAME=4
OUTRO_FRAMES=42
SAMPLE_RATE=48000
SAMPLES_PER_FRAME=SAMPLE_RATE//FPS
assert SAMPLE_RATE%FPS==0

def timeline(replay):
    units={f'{side}:{i}':dict(u) for side,t in enumerate(replay['teams']) for i,u in enumerate(t)}
    beats=[];start=INTRO_FRAMES
    for index,event in enumerate(replay['events']):
        attacker=units[event['from']];target=units[event['to']]
        if attacker['hp']<=0 or not 0<event['damage']<=target['hp']:raise ValueError('Invalid replay event')
        bonus=max(0,event['damage']-attacker['attack']);target['hp']-=event['damage']
        knockout=target['hp']==0
        living=sum(u['hp']>0 for key,u in units.items() if key[0]==event['to'][0])
        final=index==len(replay['events'])-1
        frames=16 if final else 12 if knockout else 10 if bonus else ATTACK_FRAMES
        cue='FINAL HIT' if final and replay['winner']!='draw' else 'LAST CREATURE' if knockout and living==1 else 'KNOCKOUT' if knockout else f'COUNTER +{bonus}' if bonus else ''
        beats.append(dict(start=start,frames=frames,impact=IMPACT_FRAME,knockout=knockout,bonus=bonus,cue=cue))
        start+=frames
    if any(units[u['id']]['hp']!=u['hp'] for u in replay['units']):raise ValueError('Replay HP mismatch')
    return beats

def frame_count(replay):
    return INTRO_FRAMES+sum(b['frames'] for b in timeline(replay))+OUTRO_FRAMES
