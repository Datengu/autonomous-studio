"""Mobile framing regression: test actual production renderer first frames."""
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from render_minimal import render, safe_geometry, SAFE_DISPLAY, Y
from thorns import PRODUCTION

class CapturedFrame(Exception):
    pass

class FrameSink:
    def __init__(self):
        self.stdin=self
        self.data=None
    def write(self,data):
        self.data=data
        raise CapturedFrame
    def close(self): pass
    def wait(self): return 0

class MobileLayout(unittest.TestCase):
    def test_safe_default_and_legacy_rejection(self):
        self.assertEqual(safe_geometry(),(540,90,360))
        for display,left in [(600,28),(600,None),(540,28),(660,None)]:
            with self.subTest(display=display,left=left):
                with self.assertRaises(ValueError): safe_geometry(display,left)
        display,x,_=safe_geometry()
        for aspect in (9/19.5,9/20):
            crop=(720-1280*aspect)/2
            self.assertGreater(x-3,crop)
            self.assertLess(x+display+3,720-crop)

    def capture(self,roles,seed,cup=None):
        sink=FrameSink()
        with tempfile.TemporaryDirectory() as tmp, patch('render_minimal.audio'), patch('render_minimal.subprocess.Popen',return_value=sink):
            with self.assertRaises(CapturedFrame):
                render(seed,roles,str(Path(tmp)/'unused.mp4'),500,42.5,
                       thorn_rules=PRODUCTION,quality='upload',presentation='vivid',
                       chapter='MOBILE SAFE TEST',win_chances=True,cup=cup)
        self.assertIsNotNone(sink.data)
        return Image.frombytes('RGB',(1080,1920),sink.data)

    def check_border(self,im,name):
        display,x,_=safe_geometry()
        left=round((x-2)*1.5)
        right=round((x+display+1)*1.5)
        y=round((Y+display/2)*1.5)
        for px in (left,right):
            self.assertGreater(min(im.getpixel((px,y))),180)
        for label,aspect in [('19_5',9/19.5),('20',9/20)]:
            width=round(1920*aspect)
            start=(1080-width)//2
            crop=im.crop((start,0,start+width,1920))
            self.assertGreater(left-start,0)
            self.assertLess(right-start,width)
            for px in (left-start,right-start):
                self.assertGreater(min(crop.getpixel((px,y))),180)
            if os.environ.get('LAYOUT_PREVIEWS'):
                dest=Path(os.environ['LAYOUT_PREVIEWS']);dest.mkdir(parents=True,exist_ok=True)
                crop.save(dest/f'{name}-{label}.png')
                im.save(dest/f'{name}-full.png')

    def test_duel_mobile_crop(self):
        self.check_border(self.capture(('Leech','Orbit'),35060),'duel')

    def test_cup_mobile_crop(self):
        entrants=('Rebound','Scatter','Splitter','Boomerang')
        self.check_border(self.capture(entrants[:2],37900,cup=(entrants,())),'cup')

if __name__=='__main__': unittest.main()
