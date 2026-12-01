"""Ranged fighter regression, projectile geometry, corner handling and fresh balance audit."""
import itertools,math,json,statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from arena import Arena,simulate,ROSTER,HZ,DT,FUSE_RADIUS,FUSE_DAMAGE,FUSE_PERIOD
from projectiles import Projectile,advance,launch
from thorns import PRODUCTION
from motion_quality import metrics
from audit_new import run
OLD=('Leech','Venom','Orbit','Pulse','Ember','Ricochet','Miner')
NEW=('Rebound','Scatter','Fuse')

def direct():
    checks=0
    for axis,wall in itertools.product(range(2),(0,500)):
        p=Projectile(0,[250.,250.],[0.,0.],bounces=1)
        p.p[axis]=p.radius+.1 if wall==0 else 500-p.radius-.1
        p.v[axis]=-420 if wall==0 else 420
        hit,alive=advance(p,500,DT,(250,250),42.5)
        assert not hit and alive and p.bounces==0 and math.isclose(math.hypot(*p.v),420)
        assert p.radius<=p.p[axis]<=500-p.radius and p.v[axis]*(1 if wall==0 else -1)>0
        p.v[axis]*=-1
        p.p[axis]=p.radius+.1 if wall==0 else 500-p.radius-.1
        assert advance(p,500,DT,(250,250),42.5)==(False,False);checks+=2
    p=Projectile(0,[100.,100.],[420.,0.]);assert advance(p,500,DT,(110,100),42.5)==(True,False);checks+=1
    p=Projectile(0,[100.,100.],[420.,0.],remaining=1);assert advance(p,500,DT,(250,250),42.5)==(False,False);checks+=1
    for offset,p in zip((-.36,0,.36),launch(0,(100,100),(300,100),42.5,(-.36,0,.36))):
        assert abs(math.atan2(p.v[1],p.v[0])-offset)<1e-9;checks+=1
    # Simultaneous lethal Fuse attacks do not privilege whichever fighter updates first.
    a=Arena(42,('Fuse','Fuse'),500,42.5,PRODUCTION)
    for i,f in enumerate(a.fighters):f.p=[150+100*i,250];f.fuse_due=0;f.hp=10
    a.ranged();assert [f.hp for f in a.fighters]==[0,0];checks+=1
    # Exact radius: opponent body may intersect the blast even when its centre is outside.
    for delta in (-.01,.01):
        a=Arena(42,('Fuse','Pulse'),500,42.5,PRODUCTION);f,g=a.fighters;f.p=[80,250];g.p=[80+FUSE_RADIUS+a.radius+delta,250];f.fuse_due=0
        a.ranged();assert g.hp==(100-FUSE_DAMAGE if delta<0 else 100);checks+=1
    # Corner effects: no double Scatter burst on the same tick.
    a=Arena(12,('Scatter','Pulse'),500,42.5,PRODUCTION);a.wall(0,0,0);a.wall(0,1,0);assert len(a.projectiles)==3;checks+=1
    for role,corner in itertools.product(ROSTER,itertools.product((42.5,457.5),repeat=2)):
        a=Arena(7,(role,'Pulse'),500,42.5,PRODUCTION);f,g=a.fighters
        f.p=list(corner);f.v=[310/math.sqrt(2)*(1 if z>250 else -1) for z in corner];g.p=[250,250]
        for step in range(120):
            a.step=step;a.advance()
            assert all(a.radius-1e-6<=z<=a.size-a.radius+1e-6 for x in a.fighters for z in x.p)
            assert all(p.radius<=z<=a.size-p.radius for p in a.projectiles for z in p.p)
            if a.finished:break
        checks+=1
    print('PASS direct projectile, fuse, scatter and corner checks:',checks,flush=True)

def captured(job):
    pair,seed=job
    kw=dict(size=500,radius=42.5,thorn_rules=PRODUCTION)
    r=simulate(seed,pair,True,**kw);assert r==simulate(seed,pair,True,**kw)
    assert r['finished'] and r['frames'][-1][2]==tuple(r['hp'])
    for step,p,hp,hazards,*_ in r['frames']:
        assert all(42.5-1e-6<=z<=457.5+1e-6 for q in p for z in q),(pair,seed,step,p)
        assert math.dist(*p)>=85-1e-6,(pair,seed,step,p)
        assert all(0<=x<=100 for x in hp)
        assert all(h[4]<=step<h[5] for h in hazards),(pair,seed,step,hazards)
        assert all(7-1e-6<=z<=493+1e-6 for h in hazards if h[0]=='projectile' for z in h[2])
    return metrics(r,42.5)

if __name__=='__main__':
    direct();pairs=list(itertools.combinations_with_replacement(ROSTER,2))
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(run,[(p,8600,40) for p in pairs]))
        caps=list(pool.map(captured,[(p,s) for p in pairs for s in (8700,8701)]))
    print('PASS',len(rows)*40,'complete battles;',len(caps),'captured and deterministic repeat checks',flush=True)
    print('Worst near-axis',max(x['near_axis'] for x in caps),'over 3s',sum(x['near_axis']>3 for x in caps),'worst idle',max(x['longest_idle'] for x in caps),flush=True)
    for row in rows:print(row,flush=True)
    Path('ranged-validation.json').write_text(json.dumps(dict(rows=rows,motion=caps),indent=2)+'\n')
