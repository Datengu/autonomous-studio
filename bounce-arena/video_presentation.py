"""Optional video-first styling; no combat or replay changes."""
import math
from PIL import ImageFont
PRESENTATIONS=('classic','vivid')
VIVID_COLORS={'Leech':(255,65,135),'Venom':(132,255,58),'Orbit':(176,120,255),'Pulse':(27,200,255),'Ember':(255,128,27),'Ricochet':(255,215,34),'Miner':(12,245,169),'Rebound':(186,230,255),'Scatter':(246,71,224),'Fuse':(255,55,62),'Flail':(242,171,87),'Echo':(104,132,255),'Weaver':(213,248,152)}
def timing(presentation):
    if presentation=='classic':return 90,150
    if presentation=='vivid':return 0,135
    raise ValueError('invalid presentation')
def palette(roles,original):
    if roles[0]==roles[1]:return [(255,72,130),(31,213,255)]
    colors=[VIVID_COLORS.get(role,c) for role,c in zip(roles,original)]
    if math.dist(*colors)<85:return [colors[0],(41,210,255) if math.dist(colors[0],(41,210,255))>=120 else (255,146,28)]
    return colors
def fit_font(path,text,max_width,start=58,min_size=10):
    for size in range(start,min_size-1,-1):
        f=ImageFont.truetype(path,size)
        if f.getlength(text)<=max_width:return f
    raise ValueError('text cannot fit')
def bright(col,amount=.32):return tuple(round(v+(255-v)*amount) for v in col)
def body_color(col):return tuple(round(v*.87) for v in col)
def flame(g,x,y,r,step,born,fade):
    # Decorative flickering tongues stay inside the actual hazard circle.
    w=.52*r;rise=math.sin(step*.16+born)*.18*r
    # Tapered, asymmetric flame silhouette, nested hot core; all points within r.
    g.polygon([(x-w,y+.43*r),(x-.62*r,y-.05*r),(x-.32*r,y-.45*r),(x-.08*r,y-.18*r),(x+rise,y-.95*r),(x+.42*r,y-.37*r),(x+.63*r,y+.10*r),(x+.43*r,y+.55*r),(x,y+.70*r)],fill=(255,round(87+63*fade),20))
    g.polygon([(x-.29*r,y+.4*r),(x-.32*r,y+.06*r),(x-.08*r,y-.28*r),(x+rise*.45,y-.57*r),(x+.30*r,y+.11*r),(x+.21*r,y+.48*r),(x,y+.56*r)],fill=(255,round(174+64*fade),95))
    g.ellipse((x-.12*r,y+.13*r,x+.12*r,y+.37*r),fill=(255,243,185))

def hit_sparks(g,px,py,col,age,step,amount):
    if age<0 or age>.23:return
    fade=1-age/.23;count=8 if amount<15 else 14
    for i in range(count):
        a=i*math.tau/count+step*.31;dist=10+age*235
        x=px+math.cos(a)*dist;y=py+math.sin(a)*dist
        inner=max(0,dist-8*fade);c=tuple(round(v*fade) for v in bright(col,.5))
        g.line((px+math.cos(a)*inner,py+math.sin(a)*inner,x,y),fill=c,width=max(1,round(3*fade)))
