"""Original fighter extensions. Shared constants for simulation and rendering."""
import math
NEW_ROSTER={
    'Ember': {'color':(255,146,54),'ability':'Burning trail'},
    'Ricochet': {'color':(255,212,72),'ability':'Accelerating impacts'},
    'Miner': {'color':(45,224,177),'ability':'Proximity mines'},
}
EMBER_RADIUS=18.; EMBER_LIFE=3.2; EMBER_INTERVAL=.25; EMBER_DAMAGE=5.; EMBER_COOLDOWN=.65
MINE_RADIUS=16.; MINE_ARM=.4; MINE_LIFE=12.; MINE_SPACING=80.; MINE_DAMAGE=12.
RICO_STEP=36.; RICO_MAX=490.; RICO_BASE=8.; RICO_SCALE=.04

def speed_for(f,base):
    return min(RICO_MAX,base+RICO_STEP*f.charge) if f.role=='Ricochet' else base

def normalize(f,base):
    speed=speed_for(f,base);mag=math.hypot(*f.v)
    f.v=[x*speed/mag for x in f.v] if mag>1e-9 else [speed,0.]

def on_wall(a,i,axis,wall,base,hz):
    f=a.fighters[i]
    if f.role=='Ricochet':
        normalize(f,base);a.emit('charge',i,f.p,math.hypot(*f.v))
    elif f.role=='Miner':
        p=f.p.copy();p[axis]=a.radius+MINE_RADIUS if wall==0 else a.size-a.radius-MINE_RADIUS
        if all(h['kind']!='mine' or h['owner']!=i or math.dist(p,h['p'])>MINE_SPACING for h in a.hazards):
            a.hazards.append(dict(kind='mine',owner=i,p=p,axis=axis,born=a.step,expiry=a.step+round(MINE_LIFE*hz),hit=False));a.emit('mine',i,p)

def on_impact(a,base,approach):
    attacks=[]; blocked=set()
    for i,f in enumerate(a.fighters):
        if f.role=='Ricochet':
            speed=speed_for(f,base)
            if speed>=430 and approach[i]>=.6:blocked.add(1-i)
            attacks.append((i,(a.balance.rico_base+(speed-base)*a.balance.rico_scale)*(.65+.35*min(1.,approach[i]))))
    for i,dmg in attacks:
        a.hurt(1-i,dmg,i,'ram');a.fighters[i].charge=0.
    return blocked

def leave_trails(a,hz):
    if a.step%round(EMBER_INTERVAL*hz):return
    for i,f in enumerate(a.fighters):
        if f.role=='Ember':
            a.hazards.append(dict(kind='ember',owner=i,p=f.p.copy(),axis=0,born=a.step,expiry=a.step+round(EMBER_LIFE*hz),hit=False))

def touch(a,h,dist,hz):
    target=1-h['owner'];f=a.fighters[target]
    if h['kind']=='ember' and f.ember_cd<=0 and dist<=a.radius+EMBER_RADIUS:
        a.hurt(target,a.balance.ember_damage,h['owner'],'burn');f.ember_cd=EMBER_COOLDOWN
    elif h['kind']=='mine' and a.step-h['born']>=round(MINE_ARM*hz) and dist<=a.radius+MINE_RADIUS:
        a.hurt(target,a.balance.mine_damage,h['owner'],'blast');a.emit('explosion',h['owner'],h['p']);h['expiry']=a.step
