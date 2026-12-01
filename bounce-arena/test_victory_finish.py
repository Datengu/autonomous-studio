import copy,math,tempfile,unittest,wave
from pathlib import Path
import numpy as np
from arena import simulate,ROSTER
from balance import V12
from contact import CORRECTED
from thorns import PRODUCTION
from victory_finish import terminal_velocity,advance_free,ending
from render_minimal import audio
from video_presentation import timing
KW=dict(size=500,radius=42.5,thorn_rules=PRODUCTION,anti_stagnation=True,balance=V12,motion=CORRECTED)

class VictoryFinish(unittest.TestCase):
    def test_wall_reflections(self):
        p,v,hit=advance_free((455,45),(300,-300),500,42.5,1/60)
        self.assertEqual(p,(455,45));self.assertEqual(v,(-300,300));self.assertTrue(hit)
    def test_actual_replays(self):
        for pair in [('Pulse','Venom'),('Leech','Lance'),('Ricochet','Sentinel'),('Weaver','Leech'),('Fuse','Fuse')]:
            r=simulate(35031,pair,True,**KW);self.assertTrue(r['finished'])
            if r['winner'] is None:continue
            before=copy.deepcopy(r);v=terminal_velocity(r,**KW);frames,cues=ending(r,v,500,42.5,135,60,True)
            self.assertEqual(len(frames),135);self.assertEqual(r,before);self.assertGreater(math.hypot(*v),0)
            for state,age,velocity in frames:
                self.assertEqual(state[2],r['frames'][-1][2]);self.assertEqual(state[3],());self.assertIsNone(state[4]);self.assertAlmostEqual(math.hypot(*velocity),math.hypot(*v));self.assertTrue(all(42.5<=z<=457.5 for z in state[1][r['winner']]))
            self.assertNotEqual(frames[-1][0][1][r['winner']],r['frames'][-1][1][r['winner']]);self.assertEqual(cues[0][0],0)
            self.assertTrue(any(c[1]=='finish_upset' for c in cues))
    def test_audio_isolation(self):
        r=simulate(35031,('Pulse','Venom'),True,**KW);n=len(r['frames']);v=terminal_velocity(r,**KW);_,cues=ending(r,v,500,42.5,135,60,True)
        with tempfile.TemporaryDirectory() as d:
            p,q=Path(d)/'a.wav',Path(d)/'b.wav';audio(r,p,n+135,500,intro_frames=0);audio(r,q,n+135,500,intro_frames=0,finish_cues=[(n+i,k,x) for i,k,x in cues])
            with wave.open(str(p),'rb') as f:a=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)
            with wave.open(str(q),'rb') as f:b=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)
            np.testing.assert_array_equal(a[:n*800],b[:n*800]);self.assertGreater(np.max(np.abs((a[n*800:].astype(int)-b[n*800:]))),1000);self.assertLessEqual(np.max(np.abs(b.astype(int))),30146)
    def test_timing(self):self.assertEqual(timing('vivid'),(0,135))
if __name__=='__main__':unittest.main()
