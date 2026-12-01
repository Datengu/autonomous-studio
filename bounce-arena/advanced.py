"""Inertial tether, delayed replay and breakable short silk paths."""
from collections import deque
from dataclasses import dataclass,field
import math
ROSTER={
 'Flail':{'color':(220,170,103),'ability':'Inertial chain weapon'},
 'Echo':{'color':(123,157,255),'ability':'Delayed ghost path'},
 'Weaver':{'color':(209,240,173),'ability':'Breakable slowing silk'},
}
BALL_R=15.; TETHER=76.; ECHO_R=42.5; ECHO_DELAY=144
SILK_WIDTH=3.; SILK_DELAY=48; SILK_PERIOD=144; SILK_LIFE=500; SILK_SLOW=48
FLAIL_DAMAGE=24.; ECHO_DAMAGE=17.; SILK_DAMAGE=9.6
@dataclass
class State:
    path:deque=field(default_factory=lambda:deque(maxlen=ECHO_DELAY+1))
    ball:list|None=None
    next_hit:int=0
    angle:float|None=None
    omega:float=2.8
    prev_velocity:tuple|None=None
    ghost:tuple|None=None
    threads:list=field(default_factory=list)

def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0.
    return math.hypot(p[0]-a[0]-dx*t,p[1]-a[1]-dy*t)

def flail(a,i,s,dt):
    f=a.fighters[i];lim=a.radius+TETHER
    if s.angle is None:s.angle=math.atan2(-f.v[1],-f.v[0]);s.prev_velocity=tuple(f.v)
    # Pendulum angle responds to changes of the moving anchor's velocity.
    dv=[f.v[j]-s.prev_velocity[j] for j in range(2)];s.prev_velocity=tuple(f.v)
    torque=(dv[0]*math.sin(s.angle)-dv[1]*math.cos(s.angle))/lim
    s.omega=max(-5.,min(5.,s.omega+torque*.55))
    s.omega+=(2.8-s.omega)*dt*1.1;s.angle=(s.angle+s.omega*dt)%math.tau
    direction=(math.cos(s.angle),math.sin(s.angle))
    # Shorten the chain against a wall rather than drawing the ball through it.
    length=lim
    for j,u in enumerate(direction):
        if abs(u)>1e-9:
            bound=(a.size-BALL_R-f.p[j])/u if u>0 else (BALL_R-f.p[j])/u
            length=min(length,bound)
    s.ball=[max(BALL_R,min(a.size-BALL_R,f.p[j]+length*direction[j])) for j in range(2)]
    return math.dist(s.ball,a.fighters[1-i].p)<=a.radius+BALL_R

def advance(a,dt):
    attacks=[]
    for i,s in a.advanced.items():
        f,g=a.fighters[i],a.fighters[1-i]
        if f.role=='Flail':
            if flail(a,i,s,dt) and f.hp>0 and a.step>=s.next_hit:
                damage=a.balance.flail_damage*(.65 if a.latch and a.latch[0]!=i else 1.)
                attacks.append((i,damage,'flail_hit'));s.next_hit=a.step+66
        elif f.role=='Echo':
            s.path.append(tuple(f.p))
            if len(s.path)==ECHO_DELAY+1:
                s.ghost=s.path[0]
                if f.hp>0 and a.step>=s.next_hit and math.dist(s.ghost,g.p)<=a.radius+ECHO_R:
                    attacks.append((i,a.balance.echo_damage,'echo_hit'));s.next_hit=a.step+66
        elif f.role=='Weaver':
            s.path.append(tuple(f.p))
            if f.hp>0 and len(s.path)>SILK_DELAY and a.step%SILK_PERIOD==0:
                p,q=s.path[-1-SILK_DELAY],s.path[-1]
                if 30<=math.dist(p,q)<=160:
                    s.threads.append((p,q,a.step,a.step+SILK_LIFE));a.emit('weave',i,q)
            kept=[]
            for p,q,born,expiry in s.threads:
                if a.step>=expiry:continue
                if f.hp>0 and a.step>born and segment_distance(g.p,p,q)<=a.radius+SILK_WIDTH and a.step>=s.next_hit:
                    attacks.append((i,a.balance.silk_damage,'silk_hit'));g.silk_until=max(g.silk_until,a.step+SILK_SLOW);s.next_hit=a.step+54
                    a.emit('silk_break',i,g.p)
                else:kept.append((p,q,born,expiry))
            s.threads=kept
    for i,damage,kind in attacks:a.hurt(1-i,damage,i,kind)

def snapshot(a):
    result=[]
    for i,s in a.advanced.items():
        if s.ball is not None:result.append(('flail_ball',i,tuple(s.ball),0,a.step,a.step+1))
        if s.ghost is not None:result.append(('echo_ghost',i,s.ghost,0,a.step,a.step+1))
        result.extend(('silk',i,p,q,born,expiry) for p,q,born,expiry in s.threads if a.step<expiry)
    return tuple(result)
