"""Regression for versioned balance, combat-only activity and preview scaling."""
import itertools,json,math,tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from arena import Arena,ROSTER,simulate,HZ
from balance import V5,V6
from thorns import PRODUCTION
from select_arena import candidate
from audit_activity import run
from motion_quality import metrics
from platform_preview import overlay

KW=dict(size=500,radius=42.5,thorn_rules=PRODUCTION)

def direct():
    a=Arena(1,('Pulse','Pulse'),500,42.5,PRODUCTION,balance=V6)
    a.step=10;a.hurt(0,3,None);assert a.first_damage_step is None
    a.step=20;a.hurt(0,4,1);assert a.first_damage_step==20 and a.last_damage_step==20 and a.max_damage_gap==21
    a.step=30;a.hurt(0,0,1);assert a.last_damage_step==20
    a.step=40;a.hurt(1,4,0);a.hurt(0,3,1);assert a.last_damage_step==40 and a.max_damage_gap==21
    bad=simulate(9019,('Pulse','Pulse'),True,**KW,balance=V5,capture_activity=True)
    assert bad['activity']['first_damage'] is None and bad['activity']['longest_combat_gap']>60
    assert candidate(9019,('Pulse','Pulse'),balance=V5) is None
    for preset in (V5,V6):
        a=Arena(1,('Pulse','Pulse'),500,42.5,PRODUCTION,balance=preset);a.wall(0,0,0)
        assert a.hazards[0]['expiry']==round(preset.pulse_range/330*HZ)
    with tempfile.TemporaryDirectory() as d:
        for scale in (1,1.5):
            p=Path(d)/'overlay.png';overlay(p,scale)
            im=Image.open(p)
            assert im.size==(round(720*scale),round(1280*scale))
            # A filled profile icon must occupy the right control column, not the board.
            assert im.getpixel((round(674*scale),round(600*scale)))[3]>0
            assert im.getpixel((round(450*scale),round(600*scale)))[3]==0
            assert im.getpixel((round(50*scale),round(1260*scale)))[3]>0
    print('PASS combat-only tracker, known bad seed rejection, balance range and overlay coordinates',flush=True)

def check(job):
    pair,seed=job
    a=simulate(seed,pair,True,**KW,balance=V6,capture_activity=True)
    independent=run((pair,seed,V6))
    assert a['activity']['first_damage']==independent['first_hit']
    assert a['activity']['longest_combat_gap']==independent['longest_gap']
    assert a['finished'] and a==simulate(seed,pair,True,**KW,balance=V6,capture_activity=True)
    for step,p,hp,hazards,*_ in a['frames']:
        assert all(42.5-1e-6<=z<=457.5+1e-6 for q in p for z in q)
        assert math.dist(*p)>=85-1e-6
        assert all(0<=x<=100 for x in hp)
        assert all(h[4]<=step<h[5] for h in hazards)
        assert all(7-1e-6<=z<=493+1e-6 for h in hazards if h[0]=='projectile' for z in h[2])
    return metrics(a,42.5)

def screening(job):
    pair,seed=job; c=candidate(seed,pair,balance=V6)
    if c is not None:
        assert c['balance']=='v6' and c['activity']['first_damage']<=5 and c['activity']['longest_combat_gap']<=8 and c['motion']['near_axis']<=3
    return pair,seed,c is not None

if __name__=='__main__':
    direct();pairs=list(itertools.combinations_with_replacement(ROSTER,2))
    with ProcessPoolExecutor(max_workers=4) as pool:
        checks=list(pool.map(check,itertools.product(pairs,(9400,9401))))
        results=list(pool.map(screening,itertools.product(pairs,range(9500,9520))))
    counts={p:sum(ok for q,_,ok in results if q==p) for p in pairs}
    print('PASS',len(checks),'captured, deterministic, independently audited activity checks; worst sampled axis',max(x['near_axis'] for x in checks))
    print('qualified',sum(counts.values()),'of',len(results),'minimum per pairing',min(counts.values()),'worst groups',sorted(counts.items(),key=lambda x:x[1])[:5])
    Path('quality-validation.json').write_text(json.dumps(dict(qualified=sum(counts.values()),total=len(results),counts=[dict(pair=p,count=c) for p,c in counts.items()],motion=checks),indent=2)+'\n')
