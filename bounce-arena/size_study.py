"""Paired-seed factorial geometry study, unchanged damage and speed."""
import itertools, json, statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from arena import ROSTER, simulate, HZ
WIDTHS=(500,600,700)
RATIOS=(1/12,.11,.14,.17)
SEEDS=range(1000,1040)
PAIRS=tuple(itertools.combinations(ROSTER,2))
HITS={'latch','poison','blade','shock','clash'}

def study_pair(args):
    size,ratio,pair=args
    rows=[]
    for seed in SEEDS:
        roles=pair if seed%2==0 else pair[::-1]
        r=simulate(seed,roles,size=size,radius=size*ratio/2)
        events=r['events']; hits=[e[0]/HZ for e in events if e[1] in HITS]
        rows.append(dict(seed=seed,winner=None if r['winner'] is None else roles[r['winner']],finished=r['finished'],seconds=r['seconds'],remaining=max(r['hp']),impacts=sum(e[1]=='impact' for e in events),hits=len(hits),first_hit=hits[0] if hits else r['seconds'],longest_gap=max(b-a for a,b in zip([0]+hits,hits+[r['seconds']])),both_damage=min(r['damage'])>0))
    return dict(size=size,ratio=ratio,pair=pair,rows=rows)

def summarize(results):
    summaries=[]
    for size,ratio in itertools.product(WIDTHS,RATIOS):
        selected=[r for r in results if (r['size'],r['ratio'])==(size,ratio)]
        rows=[b for r in selected for b in r['rows']]; n=len(rows)
        pair_rates={ '/'.join(r['pair']):sum(b['winner']==r['pair'][0] for b in r['rows'])/len(r['rows']) for r in selected }
        summaries.append(dict(size=size,diameter_ratio=ratio,radius=size*ratio/2,n=n,mean_seconds=st.mean(r['seconds'] for r in rows),median_seconds=st.median(r['seconds'] for r in rows),impacts_per_10s=10*sum(r['impacts'] for r in rows)/sum(r['seconds'] for r in rows),hits_per_10s=10*sum(r['hits'] for r in rows)/sum(r['seconds'] for r in rows),median_first_hit=st.median(r['first_hit'] for r in rows),mean_longest_gap=st.mean(r['longest_gap'] for r in rows),close_pct=100*sum(r['winner'] is not None and r['remaining']<=20 for r in rows)/n,overtime_pct=100*sum(r['seconds']>=50 for r in rows)/n,finished=sum(r['finished'] for r in rows),both_damage_pct=100*sum(r['both_damage'] for r in rows)/n,draws=sum(r['winner'] is None for r in rows),mean_pair_imbalance=st.mean(abs(v-.5) for v in pair_rates.values()),pair_rates=pair_rates))
    return summaries

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(study_pair,itertools.product(WIDTHS,RATIOS,PAIRS)))
    summaries=summarize(results)
    Path('geometry-results.json').write_text(json.dumps({'seeds':list(SEEDS),'summaries':summaries,'results':results},indent=2)+'\n')
    for s in summaries:
        print(f"{s['size']:3} {s['diameter_ratio']*100:5.1f}% | {s['mean_seconds']:4.1f}s | impact {s['impacts_per_10s']:4.2f} | hits {s['hits_per_10s']:4.2f} | first {s['median_first_hit']:4.1f}s | close {s['close_pct']:4.1f}% | OT {s['overtime_pct']:4.1f}% | imbalance {s['mean_pair_imbalance']*100:4.1f}pp | finished {s['finished']}/{s['n']}",flush=True)
