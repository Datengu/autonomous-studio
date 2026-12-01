"""Draw in logical coordinates directly onto higher-resolution raster surfaces."""
from functools import lru_cache
from PIL import ImageDraw, ImageFont

@lru_cache(maxsize=64)
def scaled_font(path,size):
    return ImageFont.truetype(path,size)

class ScaledDraw:
    def __init__(self,image,scale):
        self.d=ImageDraw.Draw(image);self.scale=scale
    def coords(self,xy):
        if isinstance(xy,(tuple,list)):
            return tuple(self.coords(x) for x in xy)
        return xy*self.scale
    def draw(self,name,xy,*args,**kwargs):
        for key in ('width','stroke_width','radius'):
            if key in kwargs:kwargs[key]=max(1,round(kwargs[key]*self.scale)) if kwargs[key] else 0
        if 'font' in kwargs:
            font=kwargs['font'];kwargs['font']=scaled_font(font.path,round(font.size*self.scale))
        if name=='rounded_rectangle' and args:args=(round(args[0]*self.scale),*args[1:])
        return getattr(self.d,name)(self.coords(xy),*args,**kwargs)
    def ellipse(self,xy,*args,**kw):return self.draw('ellipse',xy,*args,**kw)
    def polygon(self,xy,*args,**kw):return self.draw('polygon',xy,*args,**kw)
    def line(self,xy,*args,**kw):return self.draw('line',xy,*args,**kw)
    def arc(self,xy,*args,**kw):return self.draw('arc',xy,*args,**kw)
    def text(self,xy,*args,**kw):return self.draw('text',xy,*args,**kw)
    def rectangle(self,xy,*args,**kw):return self.draw('rectangle',xy,*args,**kw)
    def rounded_rectangle(self,xy,*args,**kw):return self.draw('rounded_rectangle',xy,*args,**kw)
