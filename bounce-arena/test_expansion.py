"""Fresh-seed roster validation and captured replay invariants."""
import itertools, math, statistics, json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from arena import simulate, ROSTER, HZ, MAX_TIME
from thorns import PRODUCTION
NEW=('Ember','Ricochet','Miner')
HITS={'Ember':'burn','Ricochet':'ram','Miner':'blast'}

def matchup(pair):
    wins=[0,0];draws=0;seconds=[];both=0;damage=[0.,0.];close=0;active=Counter()
    for seed in range(7100,7140):
        roles=pair if seed%2==0 else pair[::-1]
        r=simulate(seed,roles,size=500,radius=42.5,thorn_rules=PRODUCTION)
        assert r['finished'] and min(r['hp'])<=1e-7,(pair,seed)
        assert 0<r['seconds']<=MAX_TIME
        if r['winner'] is None:draws+=1
        else:
            w=r['winner'] if seed%2==0 else 1-r['winner'];wins[w]+=1
            close+=max(r['hp'])<=20
        seconds.append(r['seconds']);both+=min(r['damage'])>0
        for i in range(2):damage[i]+=r['damage'][i if seed%2==0 else 1-i]
        for event in r['events']:
            if event[1] in HITS.values():active[roles[event[2]]]+=1
    assert all(d>0 for d in damage)
    if pair[0]!=pair[1]:assert all(wins), (pair,wins,draws)
    for role in pair:
        if role in NEW:assert active[role]>0
    return dict(pair=pair,wins=wins,draws=draws,mean_seconds=round(statistics.mean(seconds),2),both_damage=both,close=close,mean_damage=[round(x/40,2) for x in damage],ability_hits=dict(active))

def captured():
    for pair in itertools.combinations_with_replacement(ROSTER,2):
        for seed in (7000,7001):
            r=simulate(seed,pair,True,size=500,radius=42.5,thorn_rules=PRODUCTION)
            assert r['finished'] and r['frames'][-1][2]==tuple(r['hp'])
            for step,p,hp,hazards,*_ in r['frames']:
                assert all(42.5-1e-6<=v<=457.5+1e-6 for point in p for v in point),(pair,seed,step,p)
                assert math.dist(*p)>=85-1e-6,(pair,seed,step,p)
                assert all(0<=h<=100 for h in hp)
                assert all(h[4]<=step<h[5] for h in hazards)
            assert r==simulate(seed,pair,True,size=500,radius=42.5,thorn_rules=PRODUCTION)
    print('PASS: 56 captured replays and 56 repeatability comparisons',flush=True)

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(matchup,itertools.combinations_with_replacement(ROSTER,2)))
    for row in rows:print(row,flush=True)
    Path('expansion-validation.json').write_text(json.dumps(rows,indent=2)+'\n')
    captured();print('PASS: 1120 completed validation fights across all 28 pairings',flush=True)
