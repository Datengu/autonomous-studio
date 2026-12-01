import itertools,json,collections,sys
from concurrent.futures import ProcessPoolExecutor
from audit_new import run
from arena import ROSTER
from balance import BALANCES,V5
if __name__=='__main__':
    start,count=map(int,sys.argv[1:3]);preset=BALANCES[sys.argv[3]] if len(sys.argv)>3 else V5;pairs=list(itertools.combinations(ROSTER,2))
    with ProcessPoolExecutor(max_workers=4) as p:rows=list(p.map(run,[(pair,start,count,preset) for pair in pairs]))
    totals=collections.defaultdict(lambda:[0,0])
    for row in rows:
        for i,k in enumerate(row['pair']):totals[k][0]+=row['wins'][i];totals[k][1]+=count
    for k,(w,n) in sorted(totals.items(),key=lambda x:-x[1][0]):print(k,w,n,round(w/n,3))
    print('worst matchup',max(max(x['wins'])/count for x in rows),'80%+ matchups',sum(max(x['wins'])/count>=.8 for x in rows))
    print('both damage',sum(x['both'] for x in rows),'of',len(rows)*count)
    json.dump(rows,open(f'balance-{preset.name}-{start}.json','w'),indent=2)
