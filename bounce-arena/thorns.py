"""Shared single-thorn shape and contact geometry for simulation and rendering."""
from dataclasses import dataclass, replace
import math

@dataclass(frozen=True)
class ThornRules:
    shape: str = 'legacy'
    lifetime: float | None = 12.
    spacing: float = 48.
    length: float = 40.
    half_width: float = 16.
    direct: float = 6.
    poison_rate: float = 7.
    poison_seconds: float = 2.
    hit_cooldown: float = .8
    def __post_init__(self):
        if self.shape not in ('legacy','single') or (self.lifetime is not None and self.lifetime<=0): raise ValueError('invalid thorn rules')
        if min(self.spacing,self.length,self.half_width,self.direct,self.poison_rate,self.poison_seconds,self.hit_cooldown)<0 or self.length==0 or self.half_width==0: raise ValueError('invalid thorn dimensions or damage')

LEGACY=ThornRules()
TEMPORARY=ThornRules(shape='single')
PERMANENT=ThornRules(shape='single',lifetime=None,spacing=0)
SPACED=ThornRules(shape='single',lifetime=None,spacing=38)
PRODUCTION=replace(SPACED,direct=4,poison_rate=6,poison_seconds=1.75)

def triangle(p,axis,length=40.,half_width=16.):
    x,y=p
    nx,ny=(1 if x==0 else -1,0) if axis==0 else (0,1 if y==0 else -1)
    tx,ty=-ny,nx
    return ((x-tx*half_width,y-ty*half_width),(x+nx*length,y+ny*length),(x+tx*half_width,y+ty*half_width))

def distance_to_triangle(p,vertices):
    # Exact Euclidean distance to a closed triangle, including interior.
    ds=[]; crosses=[]
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1];px,py=p[0]-a[0],p[1]-a[1]
        crosses.append(dx*py-dy*px)
        t=max(0.,min(1.,(px*dx+py*dy)/(dx*dx+dy*dy)))
        ds.append((px-t*dx)**2+(py-t*dy)**2)
    if all(x>=0 for x in crosses) or all(x<=0 for x in crosses):return 0.
    return math.sqrt(min(ds))

def touches(p,r,h,rules):
    if rules.shape=='legacy':return math.dist(h['p'],p)<r+23
    # Broad-phase bound avoids unnecessary exact segment checks.
    if math.dist(h['p'],p)>r+max(rules.length,rules.half_width):return False
    return distance_to_triangle(p,h['vertices'])<=r
