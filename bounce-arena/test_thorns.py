"""Exact shape, persistence, geometry, replay and selection regression checks."""
import math
from dataclasses import asdict
from arena import simulate, Arena, HZ
from thorns import triangle,distance_to_triangle,LEGACY,PRODUCTION,TEMPORARY
from select_arena import candidate
assert triangle((0,100),0)==((0,84),(40,100),(0,116))
assert distance_to_triangle((20,100),triangle((0,100),0))==0
assert distance_to_triangle((50,100),triangle((0,100),0))==10
assert distance_to_triangle((460,100),triangle((500,100),0))==0
assert distance_to_triangle((100,40),triangle((100,0),1))==0
# Without a destroyer, every placed permanent thorn persists through the fight.
for seed in range(12):
    for roles in [('Leech','Venom'),('Venom','Orbit'),('Venom','Pulse'),('Venom','Venom')]:
        r=simulate(seed,roles,True,size=500,radius=42.5,thorn_rules=PRODUCTION)
        assert r['finished'] and min(r['hp'])<=1e-7
        prev=set()
        for step,p,hp,hazards,*_ in r['frames']:
            assert math.dist(*p)>=85-1e-6
            assert all(42.5-1e-6<=z<=457.5+1e-6 for q in p for z in q)
            assert all(0<=h<=100 for h in hp)
            th={h for h in hazards if h[0]=='thorn'}
            assert all(h[5]>75*HZ for h in th)
            if roles==('Leech','Venom'):assert prev<=th
            for h in th:
                assert all(h[1]!=g[1] or h==g or math.dist(h[2],g[2])>PRODUCTION.spacing for g in th)
            prev=th
        assert r['frames'][-1][2]==tuple(r['hp'])
assert simulate(6043,('Leech','Venom'),True,size=500,radius=42.5,thorn_rules=PRODUCTION)==simulate(6043,('Leech','Venom'),True,size=500,radius=42.5,thorn_rules=PRODUCTION)
assert candidate(6043,('Leech','Venom'))['thorn_rules']==asdict(PRODUCTION)
assert candidate(6043,('Leech','Venom'))['remaining_hp']==max(simulate(6043,('Leech','Venom'),size=500,radius=42.5,thorn_rules=PRODUCTION)['hp'])
print('PASS: 48 captured thorn replays, exact geometry, persistence, spacing, bounds, determinism, selection metadata')
