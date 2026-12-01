"""Check timing, readability geometry, and sound placement for both presentations."""
import itertools,math,tempfile,unittest,wave
from pathlib import Path
import numpy as np
from arena import ROSTER
from render_minimal import FONT,audio,FPS,INTRO,OUTRO
from video_presentation import palette,fit_font,timing

class Presentation(unittest.TestCase):
    def test_timing(self):
        self.assertEqual(timing('classic'),(INTRO,OUTRO))
        self.assertEqual(timing('vivid'),(0,FPS))
        with self.assertRaises(ValueError):timing('invalid')
    def test_palette(self):
        for a,b in itertools.combinations_with_replacement(ROSTER,2):
            colors=palette((a,b),[ROSTER[x]['color'] for x in (a,b)])
            self.assertGreaterEqual(math.dist(*colors),85)
            self.assertTrue(all(0<=v<=255 for c in colors for v in c))
    def test_title_fit(self):
        for role,info in ROSTER.items():
            for width in (400,600,660):
                for label,fraction,size in ((role.upper(),.43,57),(info['ability'],.44,22)):
                    self.assertLessEqual(fit_font(FONT,label,width*fraction,start=size).getlength(label),width*fraction)
    def test_audio_alignment(self):
        # First sound must move with the intro; not be delayed by an old constant.
        r=dict(seed=42,events=[(60,'impact',0,250,250,0)])
        with tempfile.TemporaryDirectory() as d:
            for mode in ('classic','vivid'):
                intro,outro=timing(mode);n=120+intro+outro;p=Path(d)/'test.wav'
                audio(r,p,n,500,intro_frames=intro)
                with wave.open(str(p),'rb') as w:
                    self.assertEqual(w.getnframes(),n*800);self.assertEqual(w.getnchannels(),2)
                    data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2)
                audible=np.flatnonzero(np.max(np.abs(data.astype(np.int32)),axis=1)>10)
                self.assertLess(abs(audible[0]-(intro*800+24000)),240)
                self.assertLessEqual(np.max(np.abs(data.astype(np.int32))),27526)
if __name__=='__main__':unittest.main()
