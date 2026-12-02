import unittest
from PIL import Image
from export_quality import layout, compose_frame, encoding_args

class ExportQuality(unittest.TestCase):
    def test_legacy_geometry(self):
        p, out, canvas, board, raster = layout('production',720,1280,600,500)
        self.assertEqual((out,canvas,board,raster),((1080,1920),(1080,1920),900,1800))
        self.assertEqual((p.crf,p.preset,p.audio_kbps),(16,'fast',128))
        _,out,canvas,board,raster=layout('draft',720,1280,600,500)
        self.assertEqual((out,canvas,board,raster),((720,1280),(720,1280),600,500))
    def test_master_geometry(self):
        p,out,canvas,board,raster=layout('master',720,1280,600,500)
        self.assertEqual((out,canvas,board,raster),((1080,1920),(2160,3840),900,2700))
        self.assertEqual((p.crf,p.preset,p.audio_kbps),(11,'slow',256))
        self.assertEqual((round(28*p.output_scale),round(310*p.output_scale)),(42,465))
    def test_composition(self):
        canvas=Image.new('RGB',(2160,3840),(5,7,11)); arena=Image.new('RGB',(2700,2700),(20,240,50))
        out=compose_frame(canvas,arena,(1080,1920),900,(42,465))
        self.assertEqual(out.size,(1080,1920))
        self.assertEqual(out.getpixel((41,465)),(5,7,11))
        self.assertEqual(out.getpixel((42,465)),(20,240,50))
        self.assertEqual(out.getpixel((941,1364)),(20,240,50))
        self.assertEqual(out.getpixel((942,1364)),(5,7,11))
    def test_encoding(self):
        p,*_=layout('master',720,1280,600,500)
        args=encoding_args(p,True)
        self.assertIn('bt709',args);self.assertIn('256k',args);self.assertIn('yuv420p',args)
        p,*_=layout('production',720,1280,600,500)
        self.assertNotIn('-vf',encoding_args(p));self.assertIn('128k',encoding_args(p))

if __name__=='__main__':unittest.main()
