"""Fresh per-matchup activity audit. No changes to the simulator."""
import itertools,json,statistics,sys
from concurrent.futures import ProcessPoolExecutor
from arena import Arena,HZ,MAX_TIME,ROSTER
from thorns import PRODUCTION
from balance import BALANCES,V5

def run(job):
    pair,seed,*presets=job; a=Arena(seed,pair,500,42.5,PRODUCTION,balance=presets[0] if presets else V5); maxgap=0; last_hit=-1; interval=(0,0); first=None; prev=(0.,0.); final=None
    for step in range(MAX_TIME*HZ):
        a.step=step; a.advance(); damage=tuple(f.damage for f in a.fighters)
        if damage!=prev:
            if first is None:first=step
            if step-last_hit>maxgap:maxgap=step-last_hit;interval=(last_hit+1,step)
            last_hit=step;prev=damage
        if a.finished:break
    if step-last_hit>maxgap:maxgap=step-last_hit;interval=(last_hit+1,step)
    assert a.finished
    return dict(pair=pair,seed=seed,duration=(step+1)/HZ,first_hit=None if first is None else first/HZ,longest_gap=maxgap/HZ,gap_start=interval[0]/HZ,gap_end=interval[1]/HZ,damage=list(prev),hp=[f.hp for f in a.fighters])

if __name__=='__main__':
    start,count=map(int,sys.argv[1:3]); preset=BALANCES[sys.argv[3]] if len(sys.argv)>3 else V5; jobs=list(itertools.product(itertools.combinations_with_replacement(ROSTER,2),range(start,start+count),(preset,)))
    with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,jobs))
    print('total',len(rows),'mean longest gap',statistics.mean(x['longest_gap'] for x in rows),'median',statistics.median(x['longest_gap'] for x in rows),'worst',max(x['longest_gap'] for x in rows))
    for cutoff in (5,6,8,10,15):print('over',cutoff,sum(x['longest_gap']>cutoff for x in rows))
    groups={p:[x for x in rows if tuple(x['pair'])==p] for p in itertools.combinations_with_replacement(ROSTER,2)}
    print('worst pairings:')
    for p,r in sorted(groups.items(),key=lambda pr:-statistics.mean(x['longest_gap'] for x in pr[1]))[:10]:print(p,round(statistics.mean(x['longest_gap'] for x in r),2),max(x['longest_gap'] for x in r),sum(x['longest_gap']>8 for x in r))
    print('worst battles:', sorted(rows,key=lambda x:-x['longest_gap'])[:5]);
    with open(f'activity-{preset.name}-{start}.json','w') as f:json.dump(rows,f,indent=2)
