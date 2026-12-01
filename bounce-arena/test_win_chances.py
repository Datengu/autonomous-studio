import unittest
from dataclasses import replace
from unittest.mock import patch
from arena import ROSTER
from balance import V8,V12
from contact import CORRECTED
from thorns import PRODUCTION,LEGACY
from win_chances import chances,verified_table,upset_label

KW=dict(size=500,radius=42.5,balance=V12,motion=CORRECTED,thorn_rules=PRODUCTION,anti_stagnation=True)
class WinChances(unittest.TestCase):
    def test_all_pairs_and_orientation(self):
        table=verified_table();self.assertEqual(len(table),380)
        for (a,b),(x,y,d) in table.items():
            self.assertEqual(x+y+d,100);self.assertEqual(table[b,a],(y,x,d));self.assertNotEqual(a,b)
        self.assertEqual(sum(t[2] for t in table.values()),8)
        self.assertEqual(chances(('Pulse','Venom'),**KW),(82,18,0))
    def test_stale_settings(self):
        for k,v in [('balance',V8),('balance',replace(V12,orbit_damage=100)),('size',510),('radius',40),('thorn_rules',LEGACY),('anti_stagnation',False)]:
            with self.assertRaises(ValueError):chances(('Pulse','Venom'),**(KW | {k:v}))
        with self.assertRaises(ValueError):chances(('Pulse','Pulse'),**KW)
    def test_stale_sources(self):
        verified_table.cache_clear()
        try:
            with patch('win_chances.SOURCES',{'arena.py':'invalid'}):
                with self.assertRaises(ValueError):verified_table()
        finally:verified_table.cache_clear()
    def test_upset_only_for_real_underdog_winner(self):
        self.assertEqual(upset_label((82,18,0),1),'UPSET  /  18% WIN CHANCE')
        self.assertIsNone(upset_label((82,18,0),0));self.assertIsNone(upset_label((82,18,0),None));self.assertIsNone(upset_label((50,50,0),1))
if __name__=='__main__':unittest.main()
