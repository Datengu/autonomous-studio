import unittest
from arena import Arena,DT
from balance import V8,V12
from contact import CORRECTED
from thorns import PRODUCTION
import final_roster as fr

class BalanceV12(unittest.TestCase):
    def test_lance_guard_is_once_per_activation(self):
        a=Arena(1,('Leech','Lance'),500,42.5,PRODUCTION,balance=V12,motion=CORRECTED)
        leech,lance=a.fighters;leech.p=[100.,250.];lance.p=[185.,250.];lance.v=[310.,0.];a.latch=(0,126);a.step=36
        fr.advance(a,DT);self.assertAlmostEqual(leech.hp,100-fr.LANCE_DAMAGE*V12.lance_guard)
        hp=leech.hp;a.step+=1;fr.advance(a,DT);self.assertEqual(leech.hp,hp)
    def test_legacy_lance_has_no_guard(self):
        a=Arena(1,('Leech','Lance'),500,42.5,PRODUCTION,balance=V8,motion=CORRECTED)
        leech,lance=a.fighters;leech.p=[100.,250.];lance.p=[185.,250.];lance.v=[310.,0.];a.latch=(0,126);a.step=36
        fr.advance(a,DT);self.assertEqual(leech.hp,100.)
    def test_sentinel_deployment_period(self):
        for bal in (V8,V12):
            a=Arena(1,('Sentinel','Pulse'),500,42.5,PRODUCTION,balance=bal,motion=CORRECTED);a.step=36;fr.advance(a,DT)
            self.assertEqual(a.final_roster[0].next_action,36+bal.turret_period)
            a.step=35+bal.turret_period;fr.advance(a,DT);self.assertIsNone(a.final_roster[0].turret)
            a.step+=1;fr.advance(a,DT);self.assertEqual(a.final_roster[0].born,a.step)
    def test_legacy_orbit_values_preserved(self):
        self.assertEqual(V8.orbit_damage,18.);self.assertEqual(V12.orbit_damage,20.)
        self.assertEqual(V8.orbit_cooldown,V12.orbit_cooldown)
if __name__=='__main__':unittest.main()
