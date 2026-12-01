"""Create factual clip metadata and measurable narrative features from replays."""
from timing import timeline,frame_count,FPS

def describe(replay):
    winner=replay['winner'];seed=replay['seed'];beats=timeline(replay)
    teams=[[u['name'] for u in t] for t in replay['teams']]
    initial=[sum(u['hp'] for u in t) for t in replay['teams']];hp=initial.copy();deficit=0
    win_side=0 if winner=='blue' else 1
    for e in replay['events']:
        hp[int(e['to'][0])]-=e['damage']
        if winner!='draw':deficit=max(deficit,hp[1-win_side]/initial[1-win_side]-hp[win_side]/initial[win_side])
    remaining=hp[win_side] if winner!='draw' else None
    fraction=remaining/initial[win_side] if remaining is not None else None
    if winner=='draw':title=f'Neither team backs down | Triomorph Trials #{seed}'
    elif remaining<=3:title=f'Only {remaining} HP left | Triomorph Trials #{seed}'
    elif deficit>=.30:title=f'Can a team recover from a {round(100*deficit)}-point HP deficit? | Triomorph Trials #{seed}'
    else:title=f'Battle to the last creature | Triomorph Trials #{seed}'
    description=f"Blue: {', '.join(teams[0])}. Red: {', '.join(teams[1])}. {replay['rounds']} rounds, {len(replay['events'])} attacks."
    if winner!='draw':description+=f' {winner.title()} wins with {remaining} combined HP remaining.'
    else:description+=' Draw.'
    return dict(seed=seed,title=title,description=description,winner=winner,remaining_hp=remaining,remaining_fraction=fraction,max_hp_deficit=deficit,knockouts=sum(b['knockout'] for b in beats),counter_hits=sum(b['bonus']>0 for b in beats),seconds=frame_count(replay)/FPS)
