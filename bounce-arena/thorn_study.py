"""Paired-seed Venom study at production geometry; independent validation split."""
import argparse, json, statistics as st
from dataclasses import replace, asdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from arena import simulate
from thorns import LEGACY,TEMPORARY,PERMANENT,SPACED
CONFIGS={'legacy':LEGACY,'temporary':TEMPORARY,'permanent_all':PERMANENT,'permanent_spaced':SPACED,
         'spaced_low':replace(SPACED,direct=3,poison_rate=5,poison_seconds=1.5),
         'spaced_mid':replace(SPACED,direct=4,poison_rate=6,poison_seconds=1.75),
         'spaced_wide':replace(SPACED,spacing=55)}
OPPONENTS=('Leech','Orbit','Pulse')
def task(args):
    name,opp,start,count=args;rules=CONFIGS[name];rows=[]
    for seed in range(start,start+count):
        roles=('Venom',opp) if seed%2==0 else (opp,'Venom');ven=roles.index('Venom')
        r=simulate(seed,roles,size=500,radius=42.5,thorn_rules=rules)
        events=r['events'];placed=sum(e[1]=='thorn' for e in events);destroyed=sum(e[1] in ('cut','shatter') for e in events)
        rows.append(dict(seed=seed,win=None if r['winner'] is None else r['winner']==ven,finished=r['finished'],seconds=r['seconds'],remaining=max(r['hp']),damage=r['damage'][ven],other_damage=r['damage'][1-ven],placed=placed,destroyed=destroyed,hits=sum(e[1]=='poison' for e in events)))
    return dict(config=name,opponent=opp,rows=rows)
def summarize(result):
    rows=result['rows'];n=len(rows)
    return dict(config=result['config'],opponent=result['opponent'],n=n,wins=sum(r['win'] is True for r in rows),draws=sum(r['win'] is None for r in rows),finished=sum(r['finished'] for r in rows),mean_seconds=round(st.mean(r['seconds'] for r in rows),2),close_pct=round(100*sum(r['win'] is not None and r['remaining']<=20 for r in rows)/n,1),mean_placed=round(st.mean(r['placed'] for r in rows),2),mean_destroyed=round(st.mean(r['destroyed'] for r in rows),2),mean_poison_hits=round(st.mean(r['hits'] for r in rows),2),both_damage_pct=round(100*sum(min(r['damage'],r['other_damage'])>0 for r in rows)/n,1))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--start',type=int,default=4000);p.add_argument('--count',type=int,default=60);p.add_argument('--configs',nargs='+',choices=CONFIGS,default=list(CONFIGS));p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(task,[(n,o,a.start,a.count) for n in a.configs for o in OPPONENTS]))
    summaries=[summarize(r) for r in results]
    a.out.write_text(json.dumps(dict(start=a.start,count=a.count,configs={n:asdict(CONFIGS[n]) for n in a.configs},summaries=summaries,results=results),indent=2)+'\n')
    for s in summaries:print(s,flush=True)
