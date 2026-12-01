"""Integration smoke tests, not a balance audit."""
import itertools,math,unittest
from concurrent.futures import ProcessPoolExecutor
from arena import ROSTER,simulate
from balance import V12
from contact import CORRECTED
from thorns import PRODUCTION
from final_roster import ROSTER as NEW,endpoint
KW=dict(size=500,radius=42.5,balance=V12,motion=CORRECTED,thorn_rules=PRODUCTION)

def check(job):
    pair,seed=job;r=simulate(seed,pair,True,**KW)
    assert r['finished'] and r==simulate(seed,pair,True,**KW)
    for step,p,hp,hazards,*_ in r['frames']:
        assert math.dist(*p)>=85-1e-6
        assert all(42.5-1e-6<=z<=457.5+1e-6 for q in p for z in q)
        assert all(0<=h<=100 for h in hp)
        for kind,owner,pos,axis,born,expiry in hazards:
            assert born<=step<expiry
            if kind in ('star_link','lance_beam','prism_beam'):
                assert all(0<=z<=500 for q in (pos,axis) for z in q)
        for i in range(2):
            assert sum(h[0]=='star_node' and h[1]==i for h in hazards)<=3
            assert sum(h[0]=='turret' and h[1]==i for h in hazards)<=1
    return pair,r['damage'],r['seconds']

class FinalRoster(unittest.TestCase):
    def test_roster(self):self.assertEqual(len(ROSTER),20)
    def test_endpoint(self):
        self.assertEqual(endpoint((480,250),0,150,500),(500,250))
        self.assertEqual(endpoint((20,250),math.pi,150,500)[0],0)
    def test_all_new_pairs(self):
        pairs=[p for p in itertools.combinations_with_replacement(ROSTER,2) if set(p)&set(NEW)]
        self.assertEqual(len(pairs),90)
        jobs=[(p if k==0 else p[::-1],30000+k) for p in pairs for k in range(2)]
        with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(check,jobs))
        for name in NEW:
            self.assertTrue(any(pair[i]==name and dmg[i]>0 for pair,dmg,_ in rows for i in range(2)),name)
        print('Completed 180 fights; deterministic replays, bounds and hazard lifetimes passed.')

if __name__=='__main__':unittest.main()
