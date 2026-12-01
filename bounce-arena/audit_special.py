import itertools,sys,json
from concurrent.futures import ProcessPoolExecutor
from arena import ROSTER,simulate
from balance import V8
from special import ROSTER as NEW
from thorns import PRODUCTION
from contact import CORRECTED

def run(job):
    pair,start,count=job;wins=[0,0];draw=0;both=0
    for k in range(count):
        rev=k%2;r=simulate(start+k,pair[::-1] if rev else pair,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V8,motion=CORRECTED)
        assert r['finished']
        if r['winner'] is None:draw+=1
        else:wins[r['winner']^rev]+=1
        both+=min(r['damage'])>0
    return dict(pair=pair,wins=wins,draws=draw,both=both)
if __name__=='__main__':
    start,count=map(int,sys.argv[1:]);pairs=[p for p in itertools.combinations_with_replacement(ROSTER,2) if set(p)&set(NEW)]
    with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,[(p,start,count) for p in pairs]))
    for row in rows:print(row,flush=True)
    for f in NEW:print(f,sum(r['wins'][r['pair'].index(f)] for r in rows if f in r['pair'] and r['pair'][0]!=r['pair'][1]),'/',count*(len(ROSTER)-1))
    json.dump(rows,open(f'special-{start}.json','w'),indent=2)
