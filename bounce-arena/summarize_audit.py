"""Aggregate only completed audit blocks; preserve draws and equal opponent weighting."""
import argparse,csv,itertools,json
from pathlib import Path

def aggregate(directory):
    meta=json.loads((directory/'metadata.json').read_text());roles=meta['roster'];pairs=list(itertools.combinations(roles,2));acc={p:dict(pair=list(p),count=0,wins=[0,0],draw=0,both=0,close=0,idle=0,seconds=0.,examples=[]) for p in pairs};blocks=sorted(directory.glob('block-*.json'))
    if not blocks:raise ValueError('No complete blocks')
    starts=[]
    for path in blocks:
        start=int(path.stem.split('-')[1]);starts.append(start);rows=json.loads(path.read_text())
        if [tuple(r['pair']) for r in rows]!=pairs:raise ValueError('Invalid pairing coverage')
        for r in rows:
            if r['count']!=meta['block'] or r['start']!=start or sum(r['wins'])+r['draw']!=r['count']:raise ValueError('Invalid block counts')
            a=acc[tuple(r['pair'])]
            for k in ('count','draw','both','close','idle','seconds'):a[k]+=r[k]
            for i in range(2):a['wins'][i]+=r['wins'][i]
            a['examples']+=r['examples']
    if starts!=list(range(meta['start'],meta['start']+len(starts)*meta['block'],meta['block'])):raise ValueError('Gap in seed ranges')
    roster={r:dict(name=r,wins=0,losses=0,draws=0,battles=0) for r in roles};matrix={a:{b:None for b in roles} for a in roles}
    for (a,b),r in acc.items():
        for i,name in enumerate((a,b)):
            t=roster[name];t['wins']+=r['wins'][i];t['losses']+=r['wins'][1-i];t['draws']+=r['draw'];t['battles']+=r['count'];matrix[name][(a,b)[1-i]]=100*r['wins'][i]/r['count']
        r['mean_seconds']=r['seconds']/r['count'];r['examples']=sorted(r['examples'],key=lambda e:(e['hp']+abs(e['seconds']-27)*.6,e['seed']))[:8]
    for t in roster.values():t['winrate']=100*t['wins']/t['battles']
    rows=list(acc.values());total=sum(r['count'] for r in rows);result=dict(metadata=meta,seed_blocks=starts,fights=total,draws=sum(r['draw'] for r in rows),both_damage=sum(r['both'] for r in rows),close=sum(r['close'] for r in rows),idle=sum(r['idle'] for r in rows),mean_seconds=sum(r['seconds'] for r in rows)/total,roster=sorted(roster.values(),key=lambda r:-r['winrate']),matrix=matrix,matchups=rows)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();r=aggregate(a.directory)
    (a.directory/'summary.json').write_text(json.dumps(r,indent=2)+'\n')
    with (a.directory/'winrates.csv').open('w',newline='') as f:
        w=csv.writer(f);names=r['metadata']['roster'];w.writerow(['Fighter',*names,'Overall win rate']);stats={x['name']:x['winrate'] for x in r['roster']}
        for name in names:w.writerow([name,*[f'{r["matrix"][name][b]:.2f}%' if name!=b else '' for b in names],f'{stats[name]:.2f}%'])
    print('Fights',r['fights'],'draws',r['draws'],'both damage',r['both_damage'],'close',r['close'],'idle',r['idle'])
    for t in r['roster']:print(t['name'],round(t['winrate'],2))
