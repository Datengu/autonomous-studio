import itertools,json,sys,collections
from concurrent.futures import ProcessPoolExecutor
from arena import ROSTER
from advanced import ROSTER as NEW
from audit_new import run
from balance import V6
if __name__=='__main__':
 start,count=map(int,sys.argv[1:]);pairs=[p for p in itertools.combinations_with_replacement(ROSTER,2) if set(p)&set(NEW)]
 with ProcessPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,[(p,start,count,V6) for p in pairs]))
 for r in rows:print(r)
 for f in NEW:
  wins=sum(r['wins'][r['pair'].index(f)] for r in rows if f in r['pair'] and r['pair'][0]!=r['pair'][1]);print(f,wins,count*(len(ROSTER)-1))
 json.dump(rows,open(f'advanced-{start}.json','w'),indent=2)
