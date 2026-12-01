"""Returning curved blade and independently bouncing temporary offspring."""
import math
from dataclasses import dataclass,field
ROSTER={
    'Boomerang':{'color':(58,225,208),'ability':'Returning blade'},
    'Splitter':{'color':(255,183,68),'ability':'Bouncing mini-balls'},
}
BOOM_R=13.; MINI_R=15.
BOOM_DAMAGE=14.; MINI_DAMAGE=8.5
BOOM_OUT=78; BOOM_LIFE=300; BOOM_RECOVERY=90
MINI_LIFE=360; MINI_PERIOD=360; MINI_COOLDOWN=72
@dataclass
class Weapon:
    p:list
    v:list
    born:int
    expiry:int
    returning:bool=False
    hit:bool=False
    next_hit:int=0
    touching:bool=False
@dataclass
class State:
    weapons:list=field(default_factory=list)
    next_spawn:int=36

def launch(a,i,offset,radius,speed,life):
    f,g=a.fighters[i],a.fighters[1-i];angle=math.atan2(g.p[1]-f.p[1],g.p[0]-f.p[0])+offset
    u=(math.cos(angle),math.sin(angle));p=[max(radius,min(a.size-radius,f.p[j]+u[j]*(a.radius+radius+1))) for j in range(2)]
    return Weapon(p,[speed*z for z in u],a.step,a.step+life)

def bounce(w,size,radius,dt):
    hit=False
    for j in range(2):
        w.p[j]+=w.v[j]*dt
        if not radius<=w.p[j]<=size-radius:
            wall=radius if w.p[j]<radius else size-radius
            w.p[j]=2*wall-w.p[j];w.v[j]*=-1;hit=True
    return hit

def advance(a,dt):
    attacks=[]
    for i,s in a.special.items():
        f,g=a.fighters[i],a.fighters[1-i];live=f.hp>0;kept=[]
        if f.role=='Boomerang':
            if live and not s.weapons and a.step>=s.next_spawn:
                s.weapons=[launch(a,i,-.40,BOOM_R,440,BOOM_LIFE)];a.emit('throw',i,f.p)
            for w in s.weapons:
                if a.step>=w.expiry:s.next_spawn=a.step+BOOM_RECOVERY;continue
                if not w.returning and a.step-w.born>=BOOM_OUT:
                    w.returning=True;w.hit=False;a.emit('return',i,w.p)
                if w.returning:
                    dx,dy=f.p[0]-w.p[0],f.p[1]-w.p[1];d=math.hypot(dx,dy)
                    if d<=a.radius+BOOM_R:s.next_spawn=a.step+BOOM_RECOVERY;a.emit('catch',i,f.p);continue
                    w.v=[510*dx/d,510*dy/d]
                else:
                    ang=math.atan2(w.v[1],w.v[0])+1.3*dt;w.v=[440*math.cos(ang),440*math.sin(ang)]
                wall=bounce(w,a.size,BOOM_R,dt)
                touching=math.dist(w.p,g.p)<=a.radius+BOOM_R
                if live and touching and not w.touching and not w.hit:
                    attacks.append((i,BOOM_DAMAGE*(.55 if a.latch and a.latch[0]!=i else 1.),'boom_hit'));w.hit=True
                w.touching=touching
                if wall and not w.returning:w.returning=True;w.hit=False;a.emit('return',i,w.p)
                kept.append(w)
        else:
            if live and a.step>=s.next_spawn:
                s.weapons.extend(launch(a,i,off,MINI_R,355,MINI_LIFE) for off in (-.75,.75));s.next_spawn=a.step+MINI_PERIOD;a.emit('split',i,f.p)
            for w in s.weapons:
                if a.step>=w.expiry:continue
                bounce(w,a.size,MINI_R,dt)
                dx,dy=w.p[0]-g.p[0],w.p[1]-g.p[1];d=math.hypot(dx,dy)
                if d<a.radius+MINI_R:
                    n=(dx/d,dy/d) if d>1e-9 else (1.,0.)
                    rel=sum(w.v[j]*n[j] for j in range(2))
                    if rel<0:w.v=[w.v[j]-2*rel*n[j] for j in range(2)]
                    w.p=[max(MINI_R,min(a.size-MINI_R,g.p[j]+n[j]*(a.radius+MINI_R))) for j in range(2)]
                    if live and not w.touching and a.step>=w.next_hit:
                        attacks.append((i,MINI_DAMAGE,'mini_hit'));w.next_hit=a.step+MINI_COOLDOWN
                    w.touching=True
                else:w.touching=False
                kept.append(w)
        s.weapons=kept
    for i,damage,kind in attacks:a.hurt(1-i,damage,i,kind)

def snapshot(a):
    return tuple((('boomerang' if a.fighters[i].role=='Boomerang' else 'mini_ball'),i,tuple(w.p),math.atan2(w.v[1],w.v[0]),w.born,w.expiry) for i,s in a.special.items() for w in s.weapons if a.step<w.expiry)
