"""Deterministic 120 Hz two-fighter physics arena, independent of rendering."""
import math, random
SIZE=600; R=25; HZ=120; DT=1/HZ; MAX_TIME=65

def simulate(seed, capture=False):
    rng=random.Random(seed)
    speed=310
    p=[[140.,170.],[460.,430.]]
    angles=[rng.uniform(-math.pi/3,math.pi/3),rng.uniform(2*math.pi/3,4*math.pi/3)]
    v=[[speed*math.cos(a),speed*math.sin(a)] for a in angles]
    hp=[100.,100.]; spikes=[]; events=[]; frames=[]; latch=0; cooldown=0; poison=0; hit_cd=0; turn=0; drain=0; death=None
    def emit(kind,side,x,y):events.append((step,kind,side,round(x,2),round(y,2)))
    for step in range(MAX_TIME*HZ):
        t=step*DT
        cooldown=max(0,cooldown-DT); hit_cd=max(0,hit_cd-DT)
        if poison>0:
            hp[0]=max(0,hp[0]-7*DT);poison=max(0,poison-DT)
        spikes=[s for s in spikes if s[3]>t]
        if latch>0:
            latch=max(0,latch-DT); dmg=min(hp[1],19*DT);hp[1]-=dmg;hp[0]=min(100,hp[0]+dmg*.28);drain+=dmg
            # Coupled pair translates as one, keeping fixed contact distance.
            for i in range(2):
                for j in range(2):p[i][j]+=v[0][j]*DT
            for j in range(2):
                lo=min(p[0][j],p[1][j]);hi=max(p[0][j],p[1][j]);shift=max(0,R-lo)-max(0,hi-(SIZE-R))
                if shift:
                    for i in range(2):p[i][j]+=shift
                    v[0][j]*=-1
            if latch==0:
                dx=p[1][0]-p[0][0];dy=p[1][1]-p[0][1];d=math.hypot(dx,dy);nx,ny=dx/d,dy/d
                v=[[-nx*speed,-ny*speed],[nx*speed,ny*speed]];cooldown=1.0
                emit('release',0,*p[0])
        else:
            for i in range(2):
                for j in range(2):
                    p[i][j]+=v[i][j]*DT
                    if p[i][j]<R or p[i][j]>SIZE-R:
                        wall=0 if p[i][j]<R else SIZE
                        p[i][j]=2*(R if wall==0 else SIZE-R)-p[i][j];v[i][j]*=-1
                        emit('bounce',i,*p[i])
                        if i==1:
                            q=p[i].copy();q[j]=wall
                            # Keep separated thorn clusters, avoid an unlimited trap carpet.
                            if all(math.hypot(q[0]-s[0],q[1]-s[1])>48 for s in spikes):
                                spikes.append((q[0],q[1],j,t+12));emit('thorn',1,*q)
            dx=p[1][0]-p[0][0];dy=p[1][1]-p[0][1];d=math.hypot(dx,dy)
            if d<2*R:
                nx,ny=(dx/d,dy/d) if d>1e-9 else (1,0)
                overlap=2*R-d
                for j,n in enumerate((nx,ny)):
                    p[0][j]-=n*overlap/2;p[1][j]+=n*overlap/2
                    shift=max(0,R-min(p[0][j],p[1][j]))-max(0,max(p[0][j],p[1][j])-(SIZE-R))
                    p[0][j]+=shift;p[1][j]+=shift
                relative=(v[0][0]-v[1][0])*nx+(v[0][1]-v[1][1])*ny
                if relative>0:
                    for j,n in enumerate((nx,ny)):v[0][j]-=relative*n;v[1][j]+=relative*n
                    for i in range(2):
                        mag=math.hypot(*v[i]);v[i]=[z*speed/max(mag,1e-9) for z in v[i]]
                    emit('impact',0,(p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2)
                    if cooldown==0:
                        latch=1.05;v[0]=[v[0][0]*.53,v[0][1]*.53];emit('latch',0,*p[0])
        if hit_cd==0:
            for s in spikes:
                if math.hypot(p[0][0]-s[0],p[0][1]-s[1])<R+23:
                    hp[0]=max(0,hp[0]-6);poison=2.0;hit_cd=.8;emit('poison',1,*p[0]);break
        # After 45 seconds, shrinking safe area imposes equal escalating overtime damage.
        if t>=45:
            damage=(2+(t-45)*.5)*DT
            hp=[max(0,h-damage) for h in hp]
        if capture and step%2==0:frames.append((step,tuple(tuple(q) for q in p),tuple(hp),tuple(spikes),latch,poison))
        if min(hp)<=1e-7:
            death=step;break
    winner='Leech' if hp[0]>hp[1] else 'Venom' if hp[1]>hp[0] else 'Draw'
    if capture:frames.append((step,tuple(tuple(q) for q in p),tuple(hp),tuple(spikes),latch,poison))
    return dict(seed=seed,winner=winner,hp=hp,seconds=(step+1)*DT,events=events,frames=frames,drain=drain,finished=death is not None)
