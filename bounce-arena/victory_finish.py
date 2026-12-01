"""Presentation-only knockout continuation; never changes a combat result."""
import math
from arena import Arena,HZ,MAX_TIME
from contact import effective
from video_presentation import bright


def terminal_velocity(result, *, size,radius,thorn_rules,anti_stagnation,balance,motion):
    """Replay to exact terminal state, not a noisy estimate from sampled positions."""
    a=Arena(result['seed'],tuple(result['roles']),size,radius,thorn_rules,anti_stagnation,balance,motion)
    for step in range(MAX_TIME*HZ):
        a.step=step;a.advance()
        if a.finished:break
    if a.snapshot()!=result['frames'][-1]:raise RuntimeError('Terminal replay differs')
    w=result['winner'];f=a.fighters[w]
    # During a latch both bodies travel with the holder, not the held body's stored velocity.
    if a.latch:return tuple(a.fighters[a.latch[0]].v)
    return tuple(z*effective(f,a.step) for z in f.v)


def advance_free(p,v,size,radius,dt):
    """Reflect the surviving body off walls, preserving speed exactly."""
    q=[p[j]+v[j]*dt for j in range(2)];vel=list(v);hits=[]
    for j in range(2):
        while q[j]<radius or q[j]>size-radius:
            wall=radius if q[j]<radius else size-radius
            q[j]=2*wall-q[j];vel[j]*=-1;hits.append(j)
    return tuple(q),tuple(vel),bool(hits)


def ending(result,velocity,size,radius,nframes,fps,upset=False):
    """Return new presentation frames and cue offsets in video-frame units."""
    state=result['frames'][-1];w=result['winner'];step,pos,hp,_,_,_,angles=state
    p=pos[w];v=velocity;frames=[]
    cues=[(0,'finish_burst',pos[1-w][0]),(round(.10*fps),'finish_win',p[0]),(round(.24*fps),'finish_upset' if upset else 'finish_tail',p[0])]
    for i in range(nframes):
        p,v,bounced=advance_free(p,v,size,radius,1/fps)
        if bounced:cues.append((i,'finish_bounce',p[0]))
        ps=list(pos);ps[w]=p;age=(i+1)/fps
        ang=list(angles);ang[w]=(ang[w]+3.8*age)%math.tau
        frames.append(((step+round(age*HZ),tuple(ps),hp,(),None,(0.,0.),tuple(ang)),age,v))
    return frames,sorted(cues)


def draw_burst(g,p,col,age,radius,seed,upset=False):
    if age>.48:return
    x,y=p;fade=max(0.,1-age/.48);bg=(12,15,22)
    def tint(c,f):return tuple(round(a+(b-a)*f) for a,b in zip(bg,c))
    rr=radius*(1+2.1*age);g.ellipse((x-rr,y-rr,x+rr,y+rr),outline=tint(bright(col,.55),fade),width=max(1,round(4*fade)))
    for k in range(28 if upset else 20):
        a=k*math.tau/(28 if upset else 20)+seed*.17;speed=100+((k*73+seed)%130)
        dist=radius*.32+age*speed;px=x+math.cos(a)*dist;py=y+math.sin(a)*dist
        rad=max(1.,(3+(k%3))*fade);g.ellipse((px-rad,py-rad,px+rad,py+rad),fill=tint(bright(col,.45 if k%3==0 else .05),fade))
    if age<.12:
        rr=radius*max(0.,1-age/.12);g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=tint(bright(col,.7),max(0.,1-age/.12)))
