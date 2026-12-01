"""Paired motion audit and direct wall correction invariants."""
import math,itertools,statistics
from concurrent.futures import ProcessPoolExecutor
from arena import Arena,ROSTER,HZ,MAX_TIME
from thorns import PRODUCTION

def direct():
    for role,axis,wall,ratio in itertools.product(ROSTER,range(2),(0,500),(0,.01,.1,.5,.707,.99)):
        a=Arena(1,(role,'Pulse'),500,42.5,PRODUCTION);f=a.fighters[0];f.v=[0.,0.];f.v[axis]=(1 if wall==0 else -1)*310*math.sqrt(1-ratio**2);f.v[1-axis]=310*ratio
        a.wall(0,axis,wall)
        expected=min(490,310+36*f.charge) if role=='Ricochet' else 310
        assert abs(math.hypot(*f.v)-expected)<1e-8
        assert f.v[axis]*(1 if wall==0 else -1)>0
        if ratio<.16:assert abs(f.v[1-axis])/expected>=.23-1e-9
        if ratio>=.16:assert not any(e[1]=='redirect' for e in a.events)
    print('PASS 168 direct wall cases',flush=True)

def run(args):
    roles,seed,enabled=args;a=Arena(seed,roles,500,42.5,PRODUCTION,enabled);streak=[0,0];longest=0;gap=0;maxgap=0;last=[100,100]
    for step in range(MAX_TIME*HZ):
        a.step=step;a.advance()
        for i,f in enumerate(a.fighters):
            speed=math.hypot(*f.v);near=not a.latch and speed>0 and min(map(abs,f.v))/speed<.06
            streak[i]=streak[i]+1 if near else 0;longest=max(longest,streak[i]);assert all(42.5-1e-6<=p<=457.5+1e-6 for p in f.p)
        hp=[f.hp for f in a.fighters];gap=gap+1 if hp==last else 0;maxgap=max(gap,maxgap);last=hp
        if a.finished:break
    assert a.finished
    return enabled,longest/HZ,maxgap/HZ,sum(e[1]=='redirect' for e in a.events),sum(e[1]=='bounce' for e in a.events)
if __name__=='__main__':
    direct();jobs=list(itertools.product(itertools.combinations_with_replacement(ROSTER,2),range(8100,8104),(False,True)))
    with ProcessPoolExecutor(max_workers=4) as pool: rows=list(pool.map(run,jobs))
    for flag in (False,True):
        r=[x for x in rows if x[0]==flag];print(flag,len(r),'mean longest',statistics.mean(x[1] for x in r),'worst',max(x[1] for x in r),'over 3s',sum(x[1]>3 for x in r),'mean idle',statistics.mean(x[2] for x in r),'redirects/bounces',sum(x[3] for x in r),sum(x[4] for x in r))
