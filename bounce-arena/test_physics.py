"""Fixed-seed regression checks for physics and complete captured replays."""
import math
from collections import Counter
from physics import simulate, R, SIZE
wins=Counter()
for seed in range(100):
    r=simulate(seed,True)
    assert r['finished']
    wins[r['winner']]+=1
    for step,p,hp,spikes,latch,poison in r['frames']:
        assert all(R-1e-6<=q<=SIZE-R+1e-6 for point in p for q in point),(seed,step,p)
        assert all(0<=h<=100 for h in hp)
        assert math.dist(*p)>=2*R-1e-6,(seed,step,p)
    assert r['frames'][-1][2]==tuple(r['hp'])
assert wins=={'Leech':52,'Venom':48},wins
assert simulate(76,True)==simulate(76,True)
print('PASS: 100 complete replays; bounds, nonpenetration, health, deterministic replay',dict(wins))
