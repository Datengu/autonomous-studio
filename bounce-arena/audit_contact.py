"""Paired collision audit; same seeds and balance for both motion versions."""
import itertools,json,statistics,sys,math
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from arena import Arena,ROSTER,HZ,MAX_TIME
from balance import V6,BALANCES
from thorns import PRODUCTION
import contact

def run(job):
    pair,seed,mode,*presets=job;balance=presets[0] if presets else V6
    a=Arena(seed,pair,500,42.5,PRODUCTION,balance=balance,motion=mode);last=0;impacts=deque();burst=0;count=0;near=[0,0];worst=0;touch=0;max_touch=0
    for step in range(MAX_TIME*HZ):
        a.step=step;a.advance()
        for _,kind,*_ in a.events[last:]:
            if kind=='impact':
                while impacts and step-impacts[0]>=HZ*.25:impacts.popleft()
                impacts.append(step);burst=max(burst,len(impacts));count+=1
        last=len(a.events)
        d=math.dist(*(f.p for f in a.fighters));touch=touch+1 if not a.latch and d<85.5 else 0;max_touch=max(touch,max_touch)
        for i,f in enumerate(a.fighters):
            speed=math.hypot(*f.v);near[i]=near[i]+1 if not a.latch and speed and min(map(abs,f.v))/speed<.06 else 0;worst=max(worst,near[i])
            assert all(42.5-1e-6<=z<=457.5+1e-6 for z in f.p)
        assert d>=85-1e-6
        if a.finished:break
    assert a.finished
    hp=[f.hp for f in a.fighters];winner=None if abs(hp[0]-hp[1])<1e-7 else int(hp[1]>hp[0])
    return dict(pair=pair,seed=seed,mode=mode,burst=burst,impacts=count,contact_seconds=max_touch/HZ,near_axis=worst/HZ,winner=winner,both=min(f.damage for f in a.fighters)>0,gap=max(a.max_damage_gap,step-a.last_damage_step)/HZ,seconds=(step+1)/HZ)

def summarize(rows):
    for mode in contact.MOTIONS:
        r=[x for x in rows if x['mode']==mode]
        if not r:continue
        print(mode,len(r),'burst>8',sum(x['burst']>8 for x in r),'max burst',max(x['burst'] for x in r),'contact worst',max(x['contact_seconds'] for x in r),'contact>0.25s',sum(x['contact_seconds']>.25 for x in r),'near-axis worst',max(x['near_axis'] for x in r),'gap>8',sum(x['gap']>8 for x in r),'worst gap',max(x['gap'] for x in r),'both',sum(x['both'] for x in r),'draws',sum(x['winner'] is None for x in r),'mean duration',statistics.mean(x['seconds'] for x in r),flush=True)
        print('worst burst',sorted(r,key=lambda x:-x['burst'])[:2],flush=True)
        for role in ROSTER:
            matches=[x for x in r if role in x['pair'] and x['pair'][0]!=x['pair'][1]]
            print(role,sum(x['winner'] is not None and x['pair'][x['winner']]==role for x in matches),len(matches),end='; ')
        print(flush=True)
if __name__=='__main__':
    start,count=map(int,sys.argv[1:3]);modes=contact.MOTIONS if len(sys.argv)<4 else (sys.argv[3],)
    jobs=list(itertools.product(itertools.combinations_with_replacement(ROSTER,2),range(start,start+count),modes));preset=BALANCES[sys.argv[4]] if len(sys.argv)>4 else V6; jobs=[(p[::-1] if (seed-start)%2 else p,seed,m,preset) for p,seed,m in jobs]
    with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,jobs,chunksize=4))
    summarize(rows);json.dump(rows,open(f'contact-{start}-{count}-{preset.name}.json','w'),indent=2)
