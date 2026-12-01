"""Exercise every pairing in both orientations, including mirror fights."""
import itertools, math
from collections import Counter
from arena import ROSTER, simulate, SIZE, R, MAX_TIME
for roles in itertools.combinations_with_replacement(ROSTER,2):
    wins=Counter();damage=[0.,0.];duration=0.
    for seed in range(30):
        order=roles if seed%2==0 else roles[::-1]
        r=simulate(seed,order,capture=True)
        assert r['finished'] and 0<r['seconds']<=MAX_TIME,(seed,order)
        assert min(r['hp'])<=1e-7
        assert r['frames'][-1][2]==tuple(r['hp'])
        for step,p,hp,hazards,latch,poison,angles in r['frames']:
            assert all(R-1e-6<=z<=SIZE-R+1e-6 for point in p for z in point),(seed,order,step,p)
            assert math.dist(*p)>=2*R-1e-6,(seed,order,step,p)
            assert all(0<=h<=100 for h in hp)
            assert all(h[1] in (0,1) and h[4]<=step<h[5] for h in hazards)
        assert all(math.isfinite(z) and z>=0 for z in r['damage'])
        wins[order[r['winner']] if r['winner'] is not None else 'draw']+=1
        for i,name in enumerate(roles):damage[i]+=r['damage'][order.index(name)] if roles[0]!=roles[1] else r['damage'][i]
        duration+=r['seconds']
    assert all(d>0 for d in damage)
    if roles[0]!=roles[1]:assert all(wins[n]>0 for n in roles),(roles,wins)
    print(roles,dict(wins),'mean_seconds',round(duration/30,2),'mean_damage',[round(d/30,2) for d in damage],flush=True)
for roles in [('Leech','Venom'),('Orbit','Pulse'),('Venom','Orbit'),('Leech','Leech')]:
    assert simulate(76,roles,True)==simulate(76,roles,True)
print('PASS: 300 complete captured battles; bounds, collision separation, health, hazards, damage and determinism')
