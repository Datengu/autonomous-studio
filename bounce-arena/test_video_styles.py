"""Video-first selection: genuine health histories, not edited outcomes."""
import unittest
from select_arena import candidate,rank,story_features,story_score,STYLES
from arena import simulate
from balance import V8
from contact import CORRECTED
from thorns import PRODUCTION

class VideoStyles(unittest.TestCase):
    def test_lead_hysteresis(self):
        hp=[(100,100),(90,98),(91,90),(90,89),(87,80),(79,80),(70,78),(8,10),(0,4)]
        f=story_features(dict(frames=[(i,None,h) for i,h in enumerate(hp)]))
        self.assertEqual(f,dict(lead_changes=2,both_lowest_live_hp=10))
    def test_thresholds(self):
        features=dict(lead_changes=0,both_lowest_live_hp=80)
        self.assertIsNotNone(story_score('demolition',80,0,features,10,22))
        self.assertIsNone(story_score('demolition',64,0,features,10,22))
        self.assertIsNone(story_score('demolition',80,10,features,10,22))
        self.assertIsNone(story_score('comeback',5,29,features,10,22))
        self.assertIsNone(story_score('nail-biter',5,0,features,10,22))
        self.assertIsNone(story_score('back-and-forth',10,40,features,10,22))
        for style in STYLES[1:]:self.assertIsNone(story_score(style,80,0,features,10,51))
    def test_real_examples(self):
        for roles,style,seed in [(('Ricochet','Weaver'),'comeback',23000),(('Fuse','Rebound'),'demolition',23019),(('Flail','Echo'),'nail-biter',23014),(('Ember','Scatter'),'back-and-forth',23006)]:
            c=candidate(seed,roles,style=style,balance=V8);self.assertIsNotNone(c)
            r=simulate(seed,roles,True,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V8,motion=CORRECTED,capture_activity=True)
            self.assertEqual(c['winner_side'],r['winner']);self.assertEqual(c['remaining_hp'],r['hp'][r['winner']]);self.assertEqual(c['story'],story_features(r))
            self.assertLessEqual(c['activity']['first_damage'],3.5);self.assertLessEqual(c['activity']['longest_combat_gap'],6)
            self.assertEqual(c,candidate(seed,roles,style=style,balance=V8))
    def test_invalid_style(self):
        with self.assertRaises(ValueError):rank(('Fuse','Rebound'),0,1,style='unknown')
    def test_classic_compatible(self):
        c=candidate(22004,('Ricochet','Weaver'),balance=V8)
        self.assertEqual(c,candidate(22004,('Ricochet','Weaver'),style='classic',balance=V8))
        self.assertNotIn('story',c)

if __name__=='__main__':unittest.main()
