"""Independent balanced-side round-robin audit, resumable in complete blocks."""
import argparse,itertools,json,hashlib,os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from arena import ROSTER,simulate
from balance import BALANCES,V12
from contact import CORRECTED
from thorns import PRODUCTION
KW=dict(size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V12,motion=CORRECTED,capture_activity=True)
FILES=('arena.py','advanced.py','balance.py','contact.py','expansion.py','projectiles.py','thorns.py','special.py','final_roster.py','audit_roster.py')
def run(job):
    pair,start,count,preset=job;wins=[0,0];draw=both=close=idle=0;seconds=0.;examples=[]
    for k in range(count):
        rev=k%2;r=simulate(start+k,pair[::-1] if rev else pair,**(KW | dict(balance=BALANCES[preset])))
        if not r['finished']:raise RuntimeError((pair,start+k,'unfinished'))
        w=r['winner'];duration=r['seconds'];seconds+=duration;both+=min(r['damage'])>0
        act=r['activity'];idle+=act['longest_combat_gap']>8
        if w is None:draw+=1;continue
        wins[w^rev]+=1;hp=r['hp'][w];close+=hp<=20
        if 8<=duration<=45 and min(r['damage'])>=15 and act['first_damage'] is not None and act['first_damage']<=4 and act['longest_combat_gap']<=6:
            examples.append(dict(seed=start+k,roles=r['roles'],winner=r['roles'][w],hp=hp,seconds=duration,gap=act['longest_combat_gap'],opening=act['first_damage']))
    return dict(pair=pair,start=start,count=count,wins=wins,draw=draw,both=both,close=close,seconds=seconds,idle=idle,examples=sorted(examples,key=lambda e:(e['hp']+abs(e['seconds']-27)*.6,e['seed']))[:6])
def main():
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--start',type=int,default=31000);p.add_argument('--count',type=int,default=200);p.add_argument('--block',type=int,default=20);p.add_argument('--workers',type=int,default=4);p.add_argument('--balance',choices=BALANCES,default='v12');a=p.parse_args()
    if a.start<0 or a.count<=0 or a.block<=0 or a.block%2 or a.count%a.block:p.error('Use positive even block and count divisible by block')
    a.output.mkdir(parents=True,exist_ok=True);meta=dict(sources={n:hashlib.sha256((Path(__file__).resolve().parent/n).read_bytes()).hexdigest() for n in FILES},roster=list(ROSTER),start=a.start,block=a.block,settings=dict(size=500,radius=42.5,balance=a.balance,motion='v8',thorns='production',anti_stagnation=True));mp=a.output/'metadata.json'
    if mp.exists() and json.loads(mp.read_text())!=meta:raise RuntimeError('Audit configuration or source changed')
    mp.write_text(json.dumps(meta,indent=2)+'\n');pairs=list(itertools.combinations(ROSTER,2))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for offset in range(0,a.count,a.block):
            path=a.output/f'block-{a.start+offset}.json'
            if path.exists():continue
            jobs=[(p,a.start+offset,a.block,a.balance) for p in pairs];rows=[]
            for f in as_completed([pool.submit(run,j) for j in jobs]):
                rows.append(f.result())
                if len(rows)%25==0:print(f'block {a.start+offset}: {len(rows)}/{len(pairs)}',flush=True)
            rows.sort(key=lambda r:pairs.index(tuple(r['pair'])));tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(rows,indent=2)+'\n');os.replace(tmp,path)
            print('COMPLETE',path,len(rows)*a.block,flush=True)
if __name__=='__main__':main()
