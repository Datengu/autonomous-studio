"""Standalone deterministic projectile mechanics; integration pending."""
import math
from dataclasses import dataclass

@dataclass
class Projectile:
    owner:int
    p:list
    v:list
    radius:float=7.
    damage:float=7.
    remaining:int=480
    bounces:int=3

def advance(p,size,dt,target,target_radius):
    """Advance one tick, reflecting at walls; return hit, alive."""
    if p.remaining<=0:return False,False
    p.remaining-=1
    for j in range(2):
        p.p[j]+=p.v[j]*dt
        if p.p[j]<p.radius or p.p[j]>size-p.radius:
            wall=p.radius if p.p[j]<p.radius else size-p.radius
            p.p[j]=2*wall-p.p[j];p.v[j]*=-1;p.bounces-=1
    if p.bounces<0:return False,False
    hit=math.dist(p.p,target)<=p.radius+target_radius
    return hit,not hit and p.remaining>0

def launch(owner,origin,target,body_radius,angles=(0.,),speed=420.,damage=7.,bounces=3,lifetime=480):
    direction=math.atan2(target[1]-origin[1],target[0]-origin[0])
    out=[]
    for offset in angles:
        a=direction+offset;u=(math.cos(a),math.sin(a))
        out.append(Projectile(owner,[origin[j]+u[j]*(body_radius+8) for j in range(2)],[speed*z for z in u],damage=damage,bounces=bounces,remaining=lifetime))
    return out
