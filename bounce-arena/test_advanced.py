"""Tests for new mechanics, independent holdout and captured replay parity."""
import itertools,json,math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from arena import Arena,simulate,ROSTER,DT
from balance import V6
from thorns import PRODUCTION
from advanced import BALL_R,TETHER,ECHO_DELAY,SILK_SLOW,SILK_DAMAGE,segment_distance,advance,flail
from motion_quality import metrics
from select_arena import candidate
from audit_new import run
OLD=('Leech','Venom','Orbit','Pulse','Ember','Ricochet','Miner','Rebound','Scatter','Fuse')
NEW=('Flail','Echo','Weaver')
KW=dict(size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V6)
def direct():
    assert segment_distance((0,5),(0,0),(10,0))==5
    assert segment_distance((15,0),(0,0),(10,0))==5
    assert segment_distance((3,4),(0,0),(0,0))==5
    a=Arena(42,('Flail','Pulse'),500,42.5,PRODUCTION,balance=V6);f,g=a.fighters;s=a.advanced[0]
    for corner,angle in itertools.product(itertools.product((42.5,457.5),repeat=2),(0,math.pi/2,math.pi,3*math.pi/2)):
        f.p=list(corner);s.angle=angle;s.prev_velocity=tuple(f.v);flail(a,0,s,DT)
        assert all(BALL_R<=z<=500-BALL_R for z in s.ball) and math.dist(s.ball,f.p)<=42.5+TETHER+1e-8
    # Exact delayed position, not a predictive or homing ghost.
    a=Arena(42,('Echo','Pulse'),500,42.5,PRODUCTION,balance=V6);f,g=a.fighters;s=a.advanced[0];g.p=[450,450]
    for step in range(ECHO_DELAY+10):
        a.step=step;f.p=[80+step*.7,120];advance(a,DT)
        if step<ECHO_DELAY:assert s.ghost is None
        else:assert s.ghost==(80+(step-ECHO_DELAY)*.7,120)
    # Silk damages once, removes the trap and applies timed drag.
    a=Arena(42,('Weaver','Pulse'),500,42.5,PRODUCTION,balance=V6);f,g=a.fighters;s=a.advanced[0];f.p=[400,400];g.p=[200,200];a.step=10;s.threads=[((150,200),(250,200),0,99)]
    advance(a,DT);assert not s.threads and g.hp==100-SILK_DAMAGE and g.silk_until==a.step+SILK_SLOW
    hp=g.hp;a.step+=1;advance(a,DT);assert g.hp==hp
    g.v=[310,0];before=g.p.copy();a.step=20;a.advance();assert math.isclose(g.p[0]-before[0],310*DT*.75)
    g.p=before.copy();a.step=g.silk_until;a.advance();assert math.isclose(g.p[0]-before[0],310*DT)
    # Expired thread cannot deal damage; damage to own fighter is impossible.
    a=Arena(42,('Weaver','Pulse'),500,42.5,PRODUCTION,balance=V6);f,g=a.fighters;f.p=[200,200];g.p=[250,200];s=a.advanced[0];s.threads=[((100,200),(300,200),0,5)];a.step=5;advance(a,DT);assert f.hp==g.hp==100 and not s.threads
    bad=simulate(16001,('Flail','Echo'),True,**KW)
    assert metrics(bad)['max_impact_burst']>8 and candidate(16001,('Flail','Echo'),motion='v7',balance=V6) is None
    print('PASS direct segment, corner, exact echo delay, one-use silk, drag and expiry checks',flush=True)

def captured(job):
    pair,seed=job;r=simulate(seed,pair,True,**KW,capture_activity=True);assert r==simulate(seed,pair,True,**KW,capture_activity=True)
    assert r['finished'] and r['frames'][-1][2]==tuple(r['hp'])
    for step,p,hp,hazards,*_ in r['frames']:
        assert all(42.5-1e-6<=z<=457.5+1e-6 for q in p for z in q) and math.dist(*p)>=85-1e-6 and all(0<=x<=100 for x in hp)
        for kind,owner,pos,axis,born,expiry in hazards:
            assert born<=step<expiry
            if kind=='flail_ball':assert all(BALL_R-1e-6<=z<=500-BALL_R+1e-6 for z in pos) and math.dist(pos,p[owner])<=42.5+TETHER+1e-6
            if kind=='echo_ghost':assert all(42.5-1e-6<=z<=457.5+1e-6 for z in pos)
            if kind=='silk':assert 30<=math.dist(pos,axis)<=160 and all(42.5-1e-6<=z<=457.5+1e-6 for q in (pos,axis) for z in q)
    return metrics(r,42.5)

if __name__=='__main__':
    direct();pairs=list(itertools.combinations_with_replacement(ROSTER,2))
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(run,[(p,12600,40,V6) for p in pairs if set(p)&set(NEW)]))
        caps=list(pool.map(captured,itertools.product(pairs,(12700,12701))))
    print('PASS',len(rows)*40,'new-matchup battles and',len(caps),'capture/replay comparisons; worst axis',max(x['near_axis'] for x in caps),flush=True)
    Path('advanced-validation.json').write_text(json.dumps(dict(rows=rows,motion=caps),indent=2)+'\n')
    for f in NEW:
        wins=sum(r['wins'][r['pair'].index(f)] for r in rows if f in r['pair'] and r['pair'][0]!=r['pair'][1]);print(f,wins,'/ 480',flush=True)
    print('both damage',sum(r['both'] for r in rows),'out of',len(rows)*40,'draws',sum(r['draws'] for r in rows),'outliers',[(r['pair'],r['wins']) for r in rows if max(r['wins'])>=32],flush=True)
