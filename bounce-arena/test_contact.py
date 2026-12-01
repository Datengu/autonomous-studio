"""Regression for constant-speed contact repair and fresh contact episodes."""
import itertools,math,random,unittest
from arena import Arena,simulate,ROSTER,DT
from balance import V6
from thorns import PRODUCTION
from motion_quality import metrics
import contact
from expansion import speed_for

KW=dict(size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V6)
class Contact(unittest.TestCase):
    def test_repair(self):
        rng=random.Random(1731);repaired=0
        for roles in (('Pulse','Pulse'),('Ricochet','Weaver'),('Weaver','Ricochet')):
            a=Arena(1,roles,500,42.5,PRODUCTION,balance=V6,motion=contact.CORRECTED)
            for _ in range(1000):
                theta=rng.uniform(0,math.tau);n=(math.cos(theta),math.sin(theta))
                for f in a.fighters:
                    f.charge=rng.uniform(0,5);s=speed_for(f,310);ang=rng.uniform(0,math.tau);f.v=[s*math.cos(ang),s*math.sin(ang)];f.silk_until=rng.choice((0,1))
                before=[tuple(f.v) for f in a.fighters];speeds=[math.hypot(*v) for v in before]
                changed=contact.repair(a.fighters,n,0);repaired+=changed
                self.assertGreaterEqual(contact.separating_speed(a.fighters,n,0),contact.MIN_SEPARATION-1e-8)
                for i,f in enumerate(a.fighters):self.assertAlmostEqual(math.hypot(*f.v),speeds[i],places=8)
                if not changed:self.assertEqual(before,[tuple(f.v) for f in a.fighters])
        self.assertGreater(repaired,0)
    def test_known_chatter(self):
        for mode,count,burst in ((contact.LEGACY,130,30),(contact.CORRECTED,4,1)):
            r=simulate(16001,('Flail','Echo'),True,**KW,motion=mode)
            self.assertEqual(sum(e[1]=='impact' for e in r['events']),count)
            self.assertEqual(metrics(r)['max_impact_burst'],burst)
            self.assertEqual(r,simulate(16001,('Flail','Echo'),True,**KW,motion=mode))
    def test_no_repeated_ram(self):
        a=Arena(1,('Ricochet','Pulse'),500,42.5,PRODUCTION,balance=V6,motion=contact.CORRECTED);f,g=a.fighters
        def place():
            f.p=[180,250];g.p=[265,250];f.v=[310,0];g.v=[-310,0]
        place();a.advance();hp=g.hp;self.assertLess(hp,100);self.assertFalse(a.contact_armed)
        a.step=1;place();a.advance();self.assertEqual(g.hp,hp)
        a.step=2;f.p=[100,250];g.p=[400,250];f.v=[0,310];g.v=[0,-310];a.advance();self.assertTrue(a.contact_armed)
        a.step=3;place();a.advance();self.assertLess(g.hp,hp)
    def test_drag_relative_contact(self):
        a=Arena(1,('Ricochet','Pulse'),500,42.5,PRODUCTION,balance=V6,motion=contact.CORRECTED);f,g=a.fighters
        f.p=[180,250];g.p=[265,250];f.v=[310,0];g.v=[310,0];g.silk_until=48
        a.advance();self.assertLess(g.hp,100);self.assertFalse(a.contact_armed)
        self.assertTrue(any(e[1]=='impact' for e in a.events))
        n,d=a.separate();self.assertGreaterEqual(contact.separating_speed(a.fighters,n,a.step),contact.MIN_SEPARATION-1e-8)
    def test_invalid_motion(self):
        with self.assertRaises(ValueError):simulate(1,('Pulse','Pulse'),motion='unknown')
if __name__=='__main__':unittest.main()
