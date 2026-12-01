"""Returning blade / mini-ball lifecycle and captured replay checks."""
import itertools,math,unittest
from concurrent.futures import ProcessPoolExecutor
from arena import Arena,ROSTER,simulate,DT
from balance import V8
from thorns import PRODUCTION
from contact import CORRECTED
from special import BOOM_R,MINI_R,BOOM_OUT,MINI_LIFE,MINI_PERIOD,BOOM_DAMAGE,MINI_DAMAGE,Weapon,advance,bounce
from motion_quality import metrics
KW=dict(size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V8,motion=CORRECTED)
def captured(job):
    pair,seed=job;r=simulate(seed,pair,True,**KW);assert r==simulate(seed,pair,True,**KW) and r['finished']
    for step,p,hp,hazards,*_ in r['frames']:
        assert math.dist(*p)>=85-1e-6 and all(42.5-1e-6<=z<=457.5+1e-6 for q in p for z in q) and all(0<=h<=100 for h in hp)
        for owner in range(2):
            assert sum(h[0]=='mini_ball' and h[1]==owner for h in hazards)<=2
            assert sum(h[0]=='boomerang' and h[1]==owner for h in hazards)<=1
        for kind,owner,pos,axis,born,expiry in hazards:
            assert born<=step<expiry
            if kind in ('boomerang','mini_ball'):
                radius=BOOM_R if kind=='boomerang' else MINI_R
                assert all(radius<=z<=500-radius for z in pos)
    return metrics(r)['max_impact_burst']
class Special(unittest.TestCase):
    def test_wall(self):
        w=Weapon([MINI_R+.1,250],[-355,0],0,360)
        self.assertTrue(bounce(w,500,MINI_R,DT));self.assertEqual(w.v,[355,0]);self.assertGreaterEqual(w.p[0],MINI_R)
    def test_return_and_catch(self):
        a=Arena(1,('Boomerang','Pulse'),500,42.5,PRODUCTION,balance=V8,motion=CORRECTED);f,g=a.fighters;f.p=[100,250];g.p=[400,400];s=a.special[0]
        a.step=36;advance(a,DT);self.assertEqual(len(s.weapons),1);w=s.weapons[0]
        a.step=w.born+BOOM_OUT;advance(a,DT);self.assertTrue(w.returning)
        w.p=f.p.copy();a.step+=1;advance(a,DT);self.assertFalse(s.weapons);self.assertTrue(any(e[1]=='catch' for e in a.events))
    def test_no_double_hit_at_turn(self):
        a=Arena(1,('Boomerang','Pulse'),500,42.5,PRODUCTION,balance=V8,motion=CORRECTED);f,g=a.fighters;f.p=[100,250];g.p=[300,250];s=a.special[0]
        w=Weapon([300,250],[440,0],0,300,False,True,touching=True);s.weapons=[w];a.step=BOOM_OUT;advance(a,DT);self.assertEqual(g.hp,100)
        w.p=[400,250];a.step+=1;advance(a,DT);self.assertFalse(w.touching)
        w.p=g.p.copy();a.step+=1;advance(a,DT);self.assertEqual(g.hp,100-BOOM_DAMAGE)
        a.step+=1;advance(a,DT);self.assertEqual(g.hp,100-BOOM_DAMAGE)
    def test_mini_expiry_and_contact(self):
        a=Arena(1,('Splitter','Pulse'),500,42.5,PRODUCTION,balance=V8,motion=CORRECTED);f,g=a.fighters;f.p=[100,100];g.p=[300,300];s=a.special[0];a.step=36;advance(a,DT);self.assertEqual(len(s.weapons),2)
        w=s.weapons[0];w.p=[300,300];a.step+=1;advance(a,DT);self.assertEqual(g.hp,100-MINI_DAMAGE)
        w.p=[300,300];a.step+=1;advance(a,DT);self.assertEqual(g.hp,100-MINI_DAMAGE)
        a.step=36+MINI_LIFE;advance(a,DT);self.assertEqual(len(s.weapons),2);self.assertTrue(all(w.born==a.step for w in s.weapons))
    def test_capture(self):
        pairs=[p for p in itertools.combinations_with_replacement(ROSTER,2) if 'Boomerang' in p or 'Splitter' in p]
        with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(captured,itertools.product(pairs,(25500,25501))))
        self.assertEqual(len(rows),2*(2*len(ROSTER)-1));self.assertLessEqual(max(rows),8)
if __name__=='__main__':unittest.main()
