"""Expandable deterministic spectator arena, fixed 120 Hz timestep."""
import math
import random
from dataclasses import dataclass, field
from thorns import LEGACY, ThornRules, triangle, touches
import expansion as extra
import advanced as adv
import special as sp
import final_roster as fr
import contact
import projectiles as shots
from balance import Balance, V5
SIZE=600; R=25; HZ=120; DT=1/HZ; MAX_TIME=75
ROSTER={
    'Leech': {'color':(255,79,130),'ability':'Latch & drain'},
    'Venom': {'color':(165,238,80),'ability':'Poison thorns'},
    'Orbit': {'color':(169,132,255),'ability':'Rotating blades'},
    'Pulse': {'color':(65,196,255),'ability':'Wall shockwaves'},
    **extra.NEW_ROSTER,
    'Rebound': {'color':(190,232,255),'ability':'Bouncing shots'},
    'Scatter': {'color':(232,120,224),'ability':'Wall-triggered spread'},
    'Fuse': {'color':(255,85,85),'ability':'Timed blast'},
    **adv.ROSTER,
    **sp.ROSTER,
    **fr.ROSTER,
}
SPEED=310
FUSE_PERIOD=270; FUSE_RADIUS=195.; FUSE_DAMAGE=22.
@dataclass
class Fighter:
    role:str
    p:list
    v:list
    hp:float=100.
    poison:float=0.
    cooldown:float=0.
    hazard_cd:float=0.
    angle:float=0.
    damage:float=0.
    charge:float=0.
    ember_cd:float=0.
    last_wall:dict=field(default_factory=dict)
    fuse_due:int=FUSE_PERIOD
    fuse_born:int=0
    last_shot:int=-10000
    silk_until:int=0

@dataclass
class Arena:
    seed:int
    roles:tuple
    size:float=SIZE
    radius:float=R
    thorn_rules:ThornRules=LEGACY
    anti_stagnation:bool=True
    balance:Balance=V5
    motion:str=contact.LEGACY
    contact_armed:bool=True
    fighters:list=field(init=False)
    hazards:list=field(default_factory=list)
    projectiles:list=field(default_factory=list)
    advanced:dict=field(default_factory=dict)
    special:dict=field(default_factory=dict)
    final_roster:dict=field(default_factory=dict)
    events:list=field(default_factory=list)
    step:int=0
    latch:tuple|None=None
    finished:bool=False
    first_damage_step:int|None=None
    last_damage_step:int=-1
    max_damage_gap:int=0
    def __post_init__(self):
        if self.motion not in contact.MOTIONS:raise ValueError("Invalid motion version")
        if len(self.roles)!=2 or any(r not in ROSTER for r in self.roles):raise ValueError('Invalid fighters')
        if not (400 <= self.size <= 1000 and 15 <= self.radius <= self.size*.1):raise ValueError('Invalid arena geometry')
        rng=random.Random(self.seed)
        angles=[rng.uniform(-math.pi/3,math.pi/3),rng.uniform(2*math.pi/3,4*math.pi/3)]
        self.fighters=[Fighter(role,[z*(self.size/SIZE) for z in p],[SPEED*math.cos(a),SPEED*math.sin(a)],angle=rng.uniform(0,math.tau)) for role,p,a in zip(self.roles,((140.,170.),(460.,430.)),angles)]
        for f in self.fighters:
            if f.role=='Fuse':f.fuse_due=rng.randint(220,300)
        self.advanced={i:adv.State() for i,f in enumerate(self.fighters) if f.role in adv.ROSTER}
        self.special={i:sp.State() for i,f in enumerate(self.fighters) if f.role in sp.ROSTER}
        self.final_roster={i:fr.State() for i,f in enumerate(self.fighters) if f.role in fr.ROSTER}
    def emit(self,kind,side,p,amount=0):
        self.events.append((self.step,kind,side,round(p[0],3),round(p[1],3),round(amount,4)))
    def hurt(self,target,amount,owner,kind=None):
        f=self.fighters[target]; actual=min(f.hp,amount);f.hp-=actual
        if owner is not None:
            self.fighters[owner].damage+=actual
            if actual>0 and self.last_damage_step!=self.step:
                if self.first_damage_step is None:self.first_damage_step=self.step
                self.max_damage_gap=max(self.max_damage_gap,self.step-self.last_damage_step)
                self.last_damage_step=self.step
        if kind:self.emit(kind,owner if owner is not None else target,f.p,actual)
        return actual
    def wall(self,i,axis,wall):
        f=self.fighters[i];f.charge=min(5,f.charge+.5+abs(f.v[axis])/SPEED);p=f.p.copy();p[axis]=wall;self.emit('bounce',i,p)
        extra.on_wall(self,i,axis,wall,SPEED,HZ)
        if f.role=='Scatter' and self.step-f.last_shot>=30:self.fire(i,(-.36,0,.36),self.balance.scatter_damage,0,240)
        if self.anti_stagnation:
            speed=math.hypot(*f.v); tangent=1-axis
            previous=f.last_wall.get((axis,wall)); f.last_wall[(axis,wall)]=p[tangent]
            if speed and (abs(f.v[tangent])/speed<.16 or (previous is not None and abs(previous-p[tangent])<self.radius*.45)):
                sign=1 if f.v[tangent]>0 else -1 if f.v[tangent]<0 else (1 if p[tangent]<self.size/2 else -1)
                fraction=max(.23,min(.88,abs(f.v[tangent])/speed+.14))
                f.v[tangent]=sign*speed*fraction
                f.v[axis]=math.copysign(speed*math.sqrt(1-fraction*fraction),f.v[axis])
                self.emit('redirect',i,p)
        if f.role=='Venom' and all(h['owner']!=i or h['kind']!='thorn' or math.dist(p,h['p'])>self.thorn_rules.spacing or self.thorn_rules.spacing==0 for h in self.hazards):
            rules=self.thorn_rules
            expiry=MAX_TIME*HZ+1 if rules.lifetime is None else self.step+round(rules.lifetime*HZ)
            self.hazards.append(dict(kind='thorn',owner=i,p=p,axis=axis,born=self.step,expiry=expiry,hit=False,vertices=triangle(p,axis,rules.length,rules.half_width)));self.emit('thorn',i,p)
        elif f.role=='Pulse':
            self.hazards.append(dict(kind='wave',owner=i,p=p,axis=axis,born=self.step,expiry=self.step+round(self.balance.pulse_range/330*HZ),hit=False));self.emit('wave',i,p)
    def fire(self,i,angles,damage,bounces,lifetime):
        f=self.fighters[i]
        for p in shots.launch(i,f.p,self.fighters[1-i].p,self.radius,angles,damage=damage,bounces=bounces,lifetime=lifetime):
            p.p=[max(p.radius,min(self.size-p.radius,z)) for z in p.p]
            self.projectiles.append(p)
        f.last_shot=self.step
        self.emit('shot',i,f.p)
    def ranged(self):
        # Collect attacks before applying damage so simultaneous lethal hits trade fairly.
        attacks=[]
        for i,f in enumerate(self.fighters):
            if f.hp<=0:continue
            if f.role=='Rebound' and self.step%180==0:self.fire(i,(0.,),self.balance.rebound_damage,3,480)
            if f.role=='Fuse' and self.step>=f.fuse_due:
                self.emit('fuse',i,f.p)
                f.fuse_born=self.step;f.fuse_due=self.step+FUSE_PERIOD
                if math.dist(f.p,self.fighters[1-i].p)<=FUSE_RADIUS+self.radius:attacks.append((i,self.balance.fuse_damage,'fuse_hit'))
        kept=[]
        for p in self.projectiles:
            prior=p.bounces
            hit,alive=shots.advance(p,self.size,DT,self.fighters[1-p.owner].p,self.radius)
            if prior>p.bounces>=0:self.emit('shot_bounce',p.owner,p.p)
            if hit:attacks.append((p.owner,p.damage,'shot_hit'))
            if alive:kept.append(p)
        self.projectiles=kept
        for owner,damage,kind in attacks:self.hurt(1-owner,damage,owner,kind)
    def separate(self):
        a,b=self.fighters;dx=b.p[0]-a.p[0];dy=b.p[1]-a.p[1];d=math.hypot(dx,dy)
        n=(dx/d,dy/d) if d>1e-9 else (1.,0.)
        if d<2*self.radius:
            for j in range(2):
                a.p[j]-=n[j]*(2*self.radius-d)/2;b.p[j]+=n[j]*(2*self.radius-d)/2
                shift=max(0,self.radius-min(a.p[j],b.p[j]))-max(0,max(a.p[j],b.p[j])-(self.size-self.radius))
                a.p[j]+=shift;b.p[j]+=shift
        return n,d
    def advance(self):
        fs=self.fighters
        for i,f in enumerate(fs):
            f.cooldown=max(0,f.cooldown-DT);f.hazard_cd=max(0,f.hazard_cd-DT);f.angle=(f.angle+3.8*DT)%math.tau;f.ember_cd=max(0,f.ember_cd-DT)
            if f.poison>0:self.hurt(i,self.thorn_rules.poison_rate*self.balance.venom_poison_multiplier*min(DT,f.poison),1-i);f.poison=max(0,f.poison-DT)
        if min(f.hp for f in fs)<=0:self.finished=True;return
        self.hazards=[h for h in self.hazards if h['expiry']>self.step]
        if self.latch:
            owner,ticks=self.latch;f=fs[owner];g=fs[1-owner]
            actual=self.hurt(1-owner,21*DT,owner);f.hp=min(100,f.hp+actual*.28)
            for x in fs:
                for j in range(2):x.p[j]+=f.v[j]*DT
            for j in range(2):
                shift=max(0,self.radius-min(x.p[j] for x in fs))-max(0,max(x.p[j] for x in fs)-(self.size-self.radius))
                if shift:
                    for x in fs:x.p[j]+=shift
                    f.v[j]*=-1
            if ticks<=1:
                n,_=self.separate()
                for i,x in enumerate(fs):x.v=[z*extra.speed_for(x,SPEED)*(1 if i else -1) for z in n]
                f.cooldown=1.;self.latch=None;self.emit('release',owner,f.p)
            else:self.latch=(owner,ticks-1)
        else:
            for i,f in enumerate(fs):
                for j in range(2):
                    f.p[j]+=f.v[j]*DT*(.75 if self.step<f.silk_until else 1.)
                    if f.p[j]<self.radius or f.p[j]>self.size-self.radius:
                        wall=0 if f.p[j]<self.radius else self.size;f.p[j]=2*(self.radius if wall==0 else self.size-self.radius)-f.p[j];f.v[j]*=-1;self.wall(i,j,wall)
            n,d=self.separate()
            if self.motion==contact.CORRECTED and d>=2*self.radius+contact.REARM_GAP:self.contact_armed=True
            if d<2*self.radius:
                drag=[contact.effective(f,self.step) for f in fs] if self.motion==contact.CORRECTED else (1.,1.)
                rel=sum((fs[0].v[j]*drag[0]-fs[1].v[j]*drag[1])*n[j] for j in range(2))
                if rel>0:
                    approach=[max(0,sum(f.v[j]*drag[i]*n[j]*(1 if i==0 else -1) for j in range(2))/SPEED) for i,f in enumerate(fs)]
                    for j in range(2):fs[0].v[j]-=rel*n[j]/drag[0];fs[1].v[j]+=rel*n[j]/drag[1]
                    fresh=self.motion==contact.LEGACY or self.contact_armed
                    blocked=extra.on_impact(self,SPEED,approach) if fresh else set()
                    for f in fs:
                        extra.normalize(f,SPEED)
                    if self.motion==contact.CORRECTED:
                        contact.repair(fs,n,self.step);self.contact_armed=False
                    if fresh:self.emit('impact',0,[(fs[0].p[j]+fs[1].p[j])/2 for j in range(2)])
                    eligible=[i for i,f in enumerate(fs) if fresh and f.role=='Leech' and f.cooldown<=0 and i not in blocked]
                    if len(eligible)==2:
                        # The stronger approach and accumulated wall-impact charge win a latch contest.
                        power=[f.charge+2*approach[i] for i,f in enumerate(fs)]
                        for f in fs:f.charge=0.
                        if abs(power[0]-power[1])>.05:
                            eligible=[int(power[1]>power[0])]
                            fs[1-eligible[0]].cooldown=1.5
                        else:
                            for i in eligible:
                                self.hurt(1-i,12,i,'clash');fs[i].cooldown=1.
                            eligible=[]
                    if eligible:
                        i=eligible[0];self.latch=(i,round(1.05*HZ));fs[i].v=[z*.53 for z in fs[i].v];self.emit('latch',i,fs[i].p)
        extra.leave_trails(self,HZ)
        for i,f in enumerate(fs):
            if f.role=='Orbit' and f.cooldown<=0:
                for k in (0,math.pi):
                    p=[f.p[0]+(self.radius+31)*math.cos(f.angle+k),f.p[1]+(self.radius+31)*math.sin(f.angle+k)]
                    if math.dist(p,fs[1-i].p)<=self.radius+9:
                        damage=self.balance.orbit_damage
                        if self.latch and self.latch[0]!=i and self.balance.orbit_latched_multiplier!=1:damage*=self.balance.orbit_latched_multiplier
                        self.hurt(1-i,damage,i,'blade');f.cooldown=self.balance.orbit_cooldown
                        if fs[1-i].role=='Ricochet' and not self.latch:
                            fs[1-i].charge=max(0.,fs[1-i].charge-2.);extra.normalize(fs[1-i],SPEED)
                            self.emit('discharge',1-i,fs[1-i].p)
                        break
        # Orbit's blades physically cut hostile wall thorns they touch.
        for i,f in enumerate(fs):
            if f.role=='Orbit':
                blades=[[f.p[0]+(self.radius+31)*math.cos(f.angle+k),f.p[1]+(self.radius+31)*math.sin(f.angle+k)] for k in (0,math.pi)]
                kept=[]
                for h in self.hazards:
                    if h['kind']=='thorn' and h['owner']!=i and any((math.dist(b,h['p'])<=28 if self.thorn_rules.shape=='legacy' else touches(b,9,h,self.thorn_rules)) for b in blades):self.emit('cut',i,h['p'])
                    else:kept.append(h)
                self.hazards=kept
        # A strong shockwave can also clear nearby opposing thorns as its front passes.
        waves=[h for h in self.hazards if h['kind']=='wave']
        kept=[]
        for h in self.hazards:
            cutter=None
            if h['kind']=='thorn':
                for w in waves:
                    radius=(self.step-w['born'])*DT*330
                    if w['owner']!=h['owner'] and radius<=140 and abs(math.dist(w['p'],h['p'])-radius)<=12:
                        cutter=w['owner'];break
            if cutter is None:kept.append(h)
            else:self.emit('shatter',cutter,h['p'])
        self.hazards=kept
        for h in self.hazards:
            owner=h['owner'];target=1-owner;g=fs[target];dist=math.dist(h['p'],g.p)
            if h['kind'] in ('ember','mine'):
                extra.touch(self,h,dist,HZ)
            elif h['kind']=='thorn' and g.hazard_cd<=0 and touches(g.p,self.radius,h,self.thorn_rules):
                rules=self.thorn_rules
                self.hurt(target,rules.direct,owner,'poison');g.poison=rules.poison_seconds;g.hazard_cd=rules.hit_cooldown
            elif h['kind']=='wave' and not h['hit']:
                radius=(self.step-h['born'])*DT*330
                if abs(dist-radius)<=self.radius+4:
                    self.hurt(target,self.balance.pulse_damage,owner,'shock');h['hit']=True
        self.hazards=[h for h in self.hazards if h['expiry']>self.step]
        self.ranged()
        if self.advanced:adv.advance(self,DT)
        if self.special:sp.advance(self,DT)
        if self.final_roster:fr.advance(self,DT)
        # Explicit symmetric overtime, not a fictitious shrinking arena.
        t=self.step*DT
        if t>=50:
            for i in range(2):self.hurt(i,(2+(t-50)*.65)*DT,None)
        if min(f.hp for f in fs)<=1e-8:self.finished=True
    def snapshot(self):
        return (self.step,tuple(tuple(f.p) for f in self.fighters),tuple(f.hp for f in self.fighters),tuple((h['kind'],h['owner'],tuple(h['p']),h['axis'],h['born'],h['expiry']) for h in self.hazards)+tuple(('projectile',p.owner,tuple(p.p),0,self.step,self.step+p.remaining) for p in self.projectiles)+tuple(('fuse_charge',i,tuple(f.p),0,f.fuse_born,f.fuse_due) for i,f in enumerate(self.fighters) if f.role=='Fuse')+adv.snapshot(self)+sp.snapshot(self)+fr.snapshot(self)+tuple(('silk_slow',i,tuple(f.p),0,self.step,f.silk_until) for i,f in enumerate(self.fighters) if self.step<f.silk_until),self.latch,tuple(f.poison for f in self.fighters),tuple(f.angle for f in self.fighters))

def simulate(seed,roles=('Leech','Venom'),capture=False,*,size=SIZE,radius=R,thorn_rules=LEGACY,anti_stagnation=True,balance=V5,capture_activity=False,motion=contact.LEGACY):
    a=Arena(seed,tuple(roles),size,radius,thorn_rules,anti_stagnation,balance,motion);frames=[]
    for step in range(MAX_TIME*HZ):
        a.step=step;a.advance()
        if capture and (step%2==0 or a.finished):frames.append(a.snapshot())
        if a.finished:break
    hp=[f.hp for f in a.fighters];winner=None if abs(hp[0]-hp[1])<1e-7 else int(hp[1]>hp[0])
    result=dict(seed=seed,roles=a.roles,winner=winner,hp=hp,seconds=(step+1)*DT,events=a.events,frames=frames,damage=[f.damage for f in a.fighters],finished=a.finished)
    if capture_activity:
        result['activity']=dict(first_damage=None if a.first_damage_step is None else a.first_damage_step/HZ,longest_combat_gap=max(a.max_damage_gap,step-a.last_damage_step)/HZ)
    return result
