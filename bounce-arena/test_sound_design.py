import unittest, tempfile, wave
from pathlib import Path
import numpy as np
from sound_design import RECIPES,SR,voice,mix,write_audio,event_schedule
from arena import simulate
from balance import V8
from contact import CORRECTED
from thorns import PRODUCTION

class SoundDesign(unittest.TestCase):
    def test_voices(self):
        for name,(dur,*_) in RECIPES.items():
            a=voice(name,12,np.random.default_rng(3));b=voice(name,12,np.random.default_rng(3))
            self.assertEqual(len(a),round(dur*SR));self.assertTrue(np.array_equal(a,b));self.assertTrue(np.isfinite(a).all());self.assertGreater(float(np.max(abs(a))),.02)
            self.assertEqual(a[0],0);self.assertLess(abs(a[-1]),.002)
    def test_event_priority(self):
        r={'events':[(0,'bounce',0,100,100,0),(1,'bounce',0,100,100,0),(4,'bounce',0,100,100,0),(20,'impact',0,250,250,0),(20,'ram',1,250,250,12),(20,'ram',1,250,250,12),(40,'fuse',0,250,250,0),(40,'fuse_hit',0,250,250,20),(50,'blast',1,250,250,11),(50,'explosion',1,250,250,0),(60,'silk_hit',0,250,250,10),(60,'silk_break',0,250,250,0),(70,'redirect',0,250,250,0)]}
        self.assertEqual([e[1] for e in event_schedule(r)],['bounce','bounce','ram','fuse_hit','blast','silk_hit'])
    def test_alignment_and_pan(self):
        r=dict(seed=1,events=[(60,'shot_hit',0,0,250,10)])
        a=mix(r,120,intro_frames=0);b=mix(r,210,intro_frames=90)
        self.assertFalse(np.any(a[:24000]));self.assertFalse(np.any(b[:96000]));self.assertGreater(np.max(abs(a[24000:25000])),.05)
        self.assertGreater(float(np.sum(a[:,0]**2)),3*float(np.sum(a[:,1]**2)))
    def test_real_mix(self):
        for roles,seed in [(('Ember','Scatter'),23006),(('Fuse','Rebound'),23019),(('Ricochet','Weaver'),23000),(('Leech','Orbit'),9604),(('Flail','Echo'),16008)]:
            r=simulate(seed,roles,True,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V8,motion=CORRECTED)
            n=len(r['frames'])+60;a=mix(r,n);self.assertEqual(a.shape,(n*800,2));self.assertTrue(np.array_equal(a,mix(r,n)));self.assertTrue(np.isfinite(a).all());self.assertLessEqual(np.max(abs(a)),.861);self.assertGreater(np.sqrt(np.mean(a*a)),.025)
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'audio.wav';write_audio(r,p,n)
                with wave.open(str(p),'rb') as w:self.assertEqual((w.getnchannels(),w.getframerate(),w.getnframes()),(2,SR,n*800))
    def test_knockout_and_empty(self):
        r=dict(seed=1,events=[],finished=True,winner=0,frames=[(120,((100,100),(400,400)))])
        a=mix(r,120);self.assertFalse(np.any(a[:48000]));self.assertGreater(np.max(abs(a[48000:])),.1);self.assertFalse(np.any(a[-4800:]));self.assertFalse(np.any(mix(dict(seed=1,events=[]),60)))
if __name__=='__main__':unittest.main()
