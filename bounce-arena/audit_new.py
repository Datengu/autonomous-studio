import itertools,statistics,json,sys
from concurrent.futures import ProcessPoolExecutor
from arena import simulate,ROSTER
from thorns import PRODUCTION
from balance import V5
NEW={'Rebound','Scatter','Fuse'}
def run(job):
 pair,start,count,*presets=job; balance=presets[0] if presets else V5; wins=[0,0]; draws=0; damages=[0,0]; duration=[]; active=[0,0]; both=0
 for k in range(count):
  seed=start+k; rev=k%2; roles=pair[::-1] if rev else pair
  r=simulate(seed,roles,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=balance)
  assert r['finished'],(pair,seed)
  if r['winner'] is None:draws+=1
  else:wins[r['winner']^rev]+=1
  both+=min(r['damage'])>0;duration.append(r['seconds'])
  for i in range(2):damages[i]+=r['damage'][i^rev];active[i]+=sum(e[2]==(i^rev) and e[1] in ('shot_hit','fuse_hit','flail_hit','echo_hit','silk_hit') for e in r['events'])
 return dict(pair=pair,wins=wins,draws=draws,mean_hp_damage=[round(x/count,2) for x in damages],mean_seconds=round(statistics.mean(duration),2),both=both,ability_hits=active)
if __name__=='__main__':
 start=int(sys.argv[1]);count=int(sys.argv[2]);pairs=[p for p in itertools.combinations_with_replacement(ROSTER,2) if NEW.intersection(p)]
 with ProcessPoolExecutor(max_workers=4) as pool:
  rows=list(pool.map(run,[(p,start,count) for p in pairs]))
 for row in rows:print(row)
 print('TOTAL',len(rows)*count,'fights')
 json.dump(rows,open(f'audit-{start}.json','w'),indent=2)
