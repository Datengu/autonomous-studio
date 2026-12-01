"""Constant-speed contact repair and contact-episode accounting.
Legacy motion remains selectable for exact historical replays.
"""
import math
LEGACY='v7'; CORRECTED='v8'; MOTIONS=(LEGACY,CORRECTED)
REARM_GAP=4.; MIN_SEPARATION=62.

def effective(f,step):
    return .75 if step<f.silk_until else 1.

def separating_speed(fs,n,step):
    return sum((fs[1].v[j]*effective(fs[1],step)-fs[0].v[j]*effective(fs[0],step))*n[j] for j in range(2))

def repair(fs,n,step):
    """Preserve individual speed; minimally rotate toward separation when needed."""
    if separating_speed(fs,n,step)>=MIN_SEPARATION:return False
    speeds=[math.hypot(*f.v) for f in fs]
    directions=[tuple(z/speed for z in f.v) if speed else (0.,0.) for f,speed in zip(fs,speeds)]
    def trial(t):
        result=[]
        for i,(u,speed) in enumerate(zip(directions,speeds)):
            target=tuple(z*(1 if i else -1) for z in n)
            # Interpolate shortest angular arc, rather than blending opposite vectors to zero.
            angle=math.atan2(u[1],u[0]);dest=math.atan2(target[1],target[0]);delta=(dest-angle+math.pi)%math.tau-math.pi
            result.append([speed*math.cos(angle+t*delta),speed*math.sin(angle+t*delta)])
        return result
    lo,hi=0.,1.
    for _ in range(16):
        mid=(lo+hi)/2;v=trial(mid)
        sep=sum((v[1][j]*effective(fs[1],step)-v[0][j]*effective(fs[0],step))*n[j] for j in range(2))
        if sep>=MIN_SEPARATION:hi=mid
        else:lo=mid
    for f,v in zip(fs,trial(hi)):f.v=v
    return True
