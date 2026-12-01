"""Regression checks for every studied geometry and distinct fighter pairing."""
import itertools, math
from arena import simulate, ROSTER
from size_study import WIDTHS, RATIOS
for size,ratio,roles,seed in itertools.product(WIDTHS,RATIOS,itertools.combinations(ROSTER,2),(76,77)):
    radius=size*ratio/2
    r=simulate(seed,roles,True,size=size,radius=radius)
    assert r['finished'],(size,ratio,roles,seed)
    assert r['frames'][-1][2]==tuple(r['hp'])
    for step,p,hp,*rest in r['frames']:
        assert all(radius-1e-6<=z<=size-radius+1e-6 for point in p for z in point),(size,ratio,roles,seed,step,p)
        assert math.dist(*p)>=2*radius-1e-6,(size,ratio,roles,seed,step,p)
        assert all(0<=h<=100 for h in hp)
for roles in itertools.combinations(ROSTER,2):
    assert simulate(76,roles,True)==simulate(76,roles,True,size=600,radius=25)
    assert simulate(77,roles,True,size=500,radius=42.5)==simulate(77,roles,True,size=500,radius=42.5)
print('PASS: 144 complete captured battles, bounds, separation, health, baseline defaults, deterministic compact replay')
