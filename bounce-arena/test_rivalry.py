"""Verify independent selection and cumulative series score orientation."""
import unittest
from unittest.mock import patch
from rivalry import plan

class Rivalry(unittest.TestCase):
    def test_real_plan(self):
        p=plan(('Ember','Scatter'),24000)
        self.assertEqual(p,plan(('Ember','Scatter'),24000))
        self.assertEqual([r['seed'] for r in p['rounds']],[24039,24109,24206])
        self.assertEqual([r['score_after'] for r in p['rounds']],[[1,0],[1,1],[2,1]])
        self.assertEqual(p['winner'],'Ember')
        self.assertGreater(sum(r['seconds'] for r in p['rounds']),60)
        for r in p['rounds']:
            self.assertLessEqual(r['seed_window'][0],r['seed']);self.assertLessEqual(r['seed'],r['seed_window'][1])
            self.assertLessEqual(r['activity']['first_damage'],3.5);self.assertLessEqual(r['activity']['longest_combat_gap'],6)
    def test_no_winner_filter(self):
        calls=[]
        def fake(seed,pair,**kw):
            calls.append(seed)
            return dict(seed=seed,roles=list(pair),winner='Scatter',seconds=25,style=kw['style'])
        with patch('rivalry.candidate',fake):p=plan(('Ember','Scatter'),1,10)
        self.assertEqual(calls,[1,11,21]);self.assertEqual(p['score'],[0,3]);self.assertEqual(p['winner'],'Scatter')
    def test_duration_gate(self):
        def fake(seed,pair,**kw):return dict(seed=seed,roles=list(pair),winner=pair[0],seconds=19 if seed%2 else 20)
        with patch('rivalry.candidate',fake):p=plan(('Ember','Scatter'),1,10)
        self.assertEqual([r['seed'] for r in p['rounds']],[2,12,22])
    def test_fail_closed(self):
        with self.assertRaises(ValueError):plan(('Fuse','Fuse'),1)
        with self.assertRaises(ValueError):plan(('Fuse','Pulse'),1,styles=('classic',))
        with patch('rivalry.candidate',return_value=None):
            with self.assertRaises(RuntimeError):plan(('Fuse','Pulse'),1,2)
if __name__=='__main__':unittest.main()
