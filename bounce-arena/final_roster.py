"""Five provisional fighters; no changes to the original fifteen."""
import math
from dataclasses import dataclass,field
from advanced import segment_distance
from projectiles import launch

ROSTER={
    'Magnet':{'color':(84,232,190),'ability':'Magnetic pull'},
    'Constellation':{'color':(190,174,255),'ability':'Star links'},
    'Lance':{'color':(255,220,145),'ability':'Forward spear'},
    'Prism':{'color':(255,122,202),'ability':'Sweeping laser'},
    'Sentinel':{'color':(120,219,255),'ability':'Deployable turret'},
}
MAGNET_RANGE=200.; MAGNET_DAMAGE=15.; MAGNET_PERIOD=216
STAR_PERIOD=150; STAR_LIFE=600; STAR_DAMAGE=11.; STAR_WIDTH=5.
LANCE_REACH=165.; LANCE_WIDTH=8.; LANCE_DAMAGE=19.; LANCE_PERIOD=108; LANCE_ACTIVE=96
PRISM_REACH=220.; PRISM_WIDTH=5.; PRISM_DAMAGE=15.; PRISM_PERIOD=240; PRISM_ACTIVE=90
TURRET_PERIOD=480; TURRET_LIFE=390; TURRET_SHOT=108; TURRET_DAMAGE=10.5; TURRET_R=12.

@dataclass
class State:
    next_action:int=36
    born:int=-1000
    hit:bool=False
    angle:float=0.
    stars:list=field(default_factory=list)
    turret:tuple|None=None
    next_shot:int=0
    marks:list=field(default_factory=list)

def endpoint(p,angle,length,size):
    u=(math.cos(angle),math.sin(angle))
    for j,v in enumerate(u):
        if abs(v)>1e-9:length=min(length,((size if v>0 else 0)-p[j])/v)
    return tuple(max(0.,min(size,p[j]+u[j]*length)) for j in range(2))

def advance(a,dt):
    attacks=[]
    for i,s in a.final_roster.items():
        f,g=a.fighters[i],a.fighters[1-i];live=f.hp>0
        s.marks=[m for m in s.marks if a.step<m[5]]
        if not live:continue
        if f.role=='Magnet':
            if a.step>=s.next_action:
                s.next_action=a.step+MAGNET_PERIOD
                s.marks.append(('magnet_ring',i,tuple(f.p),MAGNET_RANGE,a.step,a.step+24));a.emit('magnet',i,f.p)
                dx,dy=f.p[0]-g.p[0],f.p[1]-g.p[1];d=math.hypot(dx,dy)
                if d<=MAGNET_RANGE+a.radius:
                    attacks.append((i,MAGNET_DAMAGE,'magnet_hit'))
                    if not a.latch and d>1e-9:
                        speed=math.hypot(*g.v);vx=g.v[0]+160*dx/d;vy=g.v[1]+160*dy/d;mag=math.hypot(vx,vy)
                        if mag>1e-9:g.v=[speed*vx/mag,speed*vy/mag]
        elif f.role=='Constellation':
            s.stars=[star for star in s.stars if a.step<star[2]]
            if a.step>=s.next_action:
                s.next_action=a.step+STAR_PERIOD
                s.stars.append((tuple(f.p),a.step,a.step+STAR_LIFE));s.stars=s.stars[-3:];a.emit('star',i,f.p)
            # A hit consumes a star; shared cooldown prevents stacking.
            for k,(p,born,expiry) in enumerate(s.stars[:-1]):
                q=s.stars[k+1][0]
                if a.step>born and a.step>=s.next_shot and segment_distance(g.p,p,q)<=a.radius+STAR_WIDTH:
                    attacks.append((i,STAR_DAMAGE,'star_hit'));s.next_shot=a.step+96
                    s.stars.pop(k);break
        elif f.role in ('Lance','Prism'):
            lance=f.role=='Lance';period=LANCE_PERIOD if lance else PRISM_PERIOD;active=LANCE_ACTIVE if lance else PRISM_ACTIVE
            if a.step>=s.next_action:
                s.next_action=a.step+period;s.born=a.step;s.hit=False
                s.angle=math.atan2(f.v[1],f.v[0]) if lance else math.atan2(g.p[1]-f.p[1],g.p[0]-f.p[0])-.85
                a.emit('thrust' if lance else 'prism',i,f.p)
            if 0<=a.step-s.born<active:
                angle=math.atan2(f.v[1],f.v[0]) if lance else s.angle+1.7*(a.step-s.born)/active
                # A latched spear fighter can brace against the holder, at reduced damage.
                held=lance and a.balance.lance_guard>0 and a.latch and a.latch[0]!=i
                if held:angle=math.atan2(g.p[1]-f.p[1],g.p[0]-f.p[0])
                p=endpoint(f.p,angle,a.radius, a.size);q=endpoint(f.p,angle,a.radius+(LANCE_REACH if lance else PRISM_REACH),a.size)
                if not s.hit and segment_distance(g.p,p,q)<=a.radius+(LANCE_WIDTH if lance else PRISM_WIDTH):
                    attacks.append((i,LANCE_DAMAGE*(a.balance.lance_guard if held else 1.) if lance else PRISM_DAMAGE,'lance_hit' if lance else 'prism_hit'));s.hit=True
                s.marks.append(('lance_beam' if lance else 'prism_beam',i,p,q,a.step,a.step+1))
        elif f.role=='Sentinel':
            if a.step>=s.next_action:
                s.next_action=a.step+a.balance.turret_period;s.born=a.step;s.turret=tuple(f.p);s.next_shot=a.step+36;a.emit('deploy',i,f.p)
            if s.turret is not None and a.step>=s.born+TURRET_LIFE:s.turret=None
            if s.turret is not None and a.step>=s.next_shot:
                s.next_shot+=TURRET_SHOT
                for p in launch(i,s.turret,g.p,TURRET_R,damage=a.balance.turret_damage,bounces=0,lifetime=240):
                    p.p=[max(p.radius,min(a.size-p.radius,z)) for z in p.p];a.projectiles.append(p)
                a.emit('turret_shot',i,s.turret)
    for i,damage,kind in attacks:a.hurt(1-i,damage,i,kind)

def snapshot(a):
    out=[]
    for i,s in a.final_roster.items():
        out.extend(m for m in s.marks if m[4]<=a.step<m[5])
        for p,born,expiry in s.stars:
            if a.step<expiry:out.append(('star_node',i,p,0,born,expiry))
        for (p,born,expiry),(q,_,other_expiry) in zip(s.stars,s.stars[1:]):
            if a.step<min(expiry,other_expiry):out.append(('star_link',i,p,q,born,min(expiry,other_expiry)))
        if s.turret is not None and a.step<s.born+TURRET_LIFE:out.append(('turret',i,s.turret,0,s.born,s.born+TURRET_LIFE))
    return tuple(out)
