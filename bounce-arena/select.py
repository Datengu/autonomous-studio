"""Rank actual battles for short-form viewing, without altering outcomes."""
import argparse, json
from physics import simulate

def rank(start=0, count=200):
    if start<0 or not 1<=count<=10000: raise ValueError('Invalid seed range')
    candidates=[]
    for seed in range(start,start+count):
        r=simulate(seed)
        if not r['finished'] or r['winner']=='Draw': continue
        events=r['events']; duration=r['seconds']; remaining=max(r['hp'])
        latches=sum(e[1]=='latch' for e in events); poison=sum(e[1]=='poison' for e in events)
        if not latches or not poison: continue
        score=(1-remaining/100)+min(latches,poison,5)*.12-abs(duration-35)/60
        candidates.append(dict(seed=seed,winner=r['winner'],seconds=duration,remaining=remaining,latches=latches,poison=poison,score=score))
    return sorted(candidates,key=lambda c:(-c['score'],c['seed']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--start',type=int,default=100);p.add_argument('--count',type=int,default=200);a=p.parse_args();print(json.dumps(rank(a.start,a.count)[:5],indent=2))
