"""Original deterministic, event-synchronous tactile sound design (no samples/music)."""
import math,wave
from collections import defaultdict
import numpy as np

SR=48000; FPS=60; HZ=120
# duration, amplitude, base pitch, pitch sweep, noise amount, material
RECIPES={
    'bounce':(.105,.19,390,.72,.10,'rubber'),
    'impact':(.19,.38,175,.56,.23,'wood'),
    'thorn':(.075,.075,950,1.15,.16,'glass'),
    'poison':(.28,.33,290,.58,.48,'liquid'),
    'latch':(.36,.30,340,.50,.24,'liquid'),
    'release':(.16,.15,360,1.65,.13,'rubber'),
    'clash':(.21,.40,180,.48,.36,'wood'),
    'blade':(.17,.36,680,.74,.33,'metal'),
    'cut':(.09,.17,1100,.68,.34,'metal'),
    'shatter':(.24,.36,890,.81,.46,'glass'),
    'wave':(.22,.16,210,1.30,.24,'air'),
    'shock':(.26,.44,165,.53,.30,'wood'),
    'burn':(.24,.29,410,.68,.72,'fire'),
    'mine':(.10,.13,520,1.35,.10,'glass'),
    'blast':(.39,.49,125,.48,.60,'blast'),
    'explosion':(.39,.38,125,.48,.60,'blast'),
    'ram':(.29,.49,145,.48,.26,'wood'),
    'charge':(.10,.10,480,1.38,.10,'glass'),
    'discharge':(.18,.25,720,.48,.40,'metal'),
    'shot':(.085,.12,850,.65,.20,'rubber'),
    'shot_bounce':(.07,.095,950,.80,.13,'glass'),
    'shot_hit':(.135,.31,420,.58,.21,'wood'),
    'fuse':(.40,.39,100,.52,.55,'blast'),
    'fuse_hit':(.44,.54,110,.48,.59,'blast'),
    'flail_hit':(.26,.46,240,.67,.30,'metal'),
    'echo_hit':(.32,.34,520,.86,.08,'echo'),
    'weave':(.13,.10,720,1.34,.08,'glass'),
    'silk_break':(.17,.23,1020,.55,.35,'snap'),
    'silk_hit':(.18,.34,440,.62,.28,'snap'),
}
MODES={
    'rubber':((1,1,5),(2.03,.23,9),(3.11,.12,14)),
    'wood':((1,1,5),(2.41,.40,10),(4.12,.22,15)),
    'glass':((1,1,4),(2.76,.29,6),(4.19,.14,10)),
    'metal':((1,.78,5),(1.47,.42,7),(2.91,.32,9),(4.31,.15,14)),
    'liquid':((1,1,4),(1.51,.33,6),(2.12,.16,8)),
    'air':((1,.75,5),(2.01,.24,8)),
    'fire':((1,.32,6),(2.7,.20,11)),
    'blast':((1,1,4),(2.04,.46,7),(3.13,.23,12)),
    'echo':((1,1,4),(1.5,.35,5),(2.01,.18,6)),
    'snap':((1,.80,7),(2.8,.25,13)),
}

def envelope(t,dur):
    return np.minimum(1,t/.0018)*np.minimum(1,np.maximum(0,(dur-t)/.015))

def texture(rng,n,material):
    w=rng.uniform(-1,1,n);slow=np.convolve(w,np.ones(18)/18,mode='same')
    fast=w-np.convolve(w,np.ones(5)/5,mode='same')
    if material=='blast':return .8*slow+.16*fast
    if material=='fire':return (.4*slow+.25*fast)*(0.25+.75*np.sin(np.arange(n)*.003)**6)
    if material in ('metal','glass','snap'):return .45*fast+.13*slow
    return .33*fast+.4*slow

def voice(kind,amount,rng):
    dur,amp,pitch,sweep,noise,material=RECIPES[kind]
    t=np.arange(round(dur*SR))/SR;pitch*=rng.uniform(.94,1.06)
    if kind=='charge':pitch*=max(.8,min(1.45,amount/310))
    phase=2*np.pi*pitch*(t+(sweep-1)*t*t/(2*dur))
    modes=sum(g*np.sin(phase*ratio)*np.exp(-decay*t/dur) for ratio,g,decay in MODES[material])
    transient=texture(rng,len(t),material)*np.exp(-t/(dur*(.36 if material in ('blast','fire','air','liquid') else .16)))
    # Short pitched attack adds a tangible click, even on small phone speakers.
    click=np.sin(2*np.pi*1550*t)*np.exp(-t/.005)*.12
    y=(modes*(1-noise*.55)+transient*noise*2.4+click)*envelope(t,dur)
    if material=='echo':
        for delay,g in ((.055,.32),(.11,.13)):
            d=round(delay*SR);y[d:]+=y[:-d].copy()*g
        y*=np.minimum(1,np.maximum(0,(dur-t)/.015))
    if kind in ('ram','blade','shot_hit','burn','fuse_hit','flail_hit','silk_hit','shock','blast','echo_hit','poison','clash'):
        amp*=.78+.28*min(1,max(0,amount)/20)
    return y.astype(np.float32)*amp

def event_schedule(r):
    # Merge simultaneous duplicate hit events and avoid double-playing a single blast/ram.
    groups=defaultdict(list)
    for event in r['events']:
        if event[1] in RECIPES:groups[event[0]].append(event)
    last={}
    for step,items in sorted(groups.items()):
        kinds={e[1] for e in items};used=set()
        for st,kind,side,x,y,amount in items:
            if kind=='impact' and 'ram' in kinds:continue
            if kind=='explosion' and any(e[1]=='blast' and e[2]==side for e in items):continue
            if kind=='fuse' and any(e[1]=='fuse_hit' and e[2]==side for e in items):continue
            if kind=='silk_break' and any(e[1]=='silk_hit' and e[2]==side for e in items):continue
            key=kind,side
            if key in used:continue
            # De-clutter short decorative effects without dropping real damage hits.
            if kind in ('bounce','shot_bounce','thorn','charge','shot','weave') and st-last.get(key,-1000)<4:continue
            used.add(key);last[key]=st
            yield st,kind,side,x,y,amount

def mix(r,nframes,size=500,*,intro_frames=0):
    a=np.zeros((nframes*800,2),np.float32);rng=np.random.default_rng(r['seed']^0x5A17)
    def add(z,pos,x):
        pan=max(-.7,min(.7,(x/size-.5)*1.4));n=min(len(z),len(a)-pos)
        if n>0 and pos>=0:a[pos:pos+n]+=z[:n,None]*np.array([math.sqrt((1-pan)/2),math.sqrt((1+pan)/2)])
    for st,kind,side,x,y,amount in event_schedule(r):
        add(voice(kind,amount,rng),intro_frames*800+st*400,x)
    if r.get('finished') and r.get('winner') is not None and r.get('frames'):
        # Distinct short two-layer knockout resonance, synchronized to terminal state.
        st=r['frames'][-1][0];winner=r['winner'];x=r['frames'][-1][1][1-winner][0]
        t=np.arange(round(.43*SR))/SR
        z=(np.sin(2*np.pi*(220*t-90*t*t))*.40+np.sin(2*np.pi*440*t)*.24+np.sin(2*np.pi*660*t)*.12)*np.exp(-10*t)*envelope(t,.43)
        add(z.astype(np.float32),intro_frames*800+st*400,x)
    # Gentle bus saturation controls stacked events; target useful audible level without hard clipping.
    rms=float(np.sqrt(np.mean(a*a))) if a.size else 0.
    gain=min(4.0,max(1.0,.105/max(.001,rms)))
    a=(.86*np.tanh(a*gain/.86)).astype(np.float32)
    if len(a):a[-min(480,len(a)):]*=np.linspace(1,0,min(480,len(a)))[:,None]
    return a

def write_audio(r,path,nframes,size=500,*,intro_frames=0):
    a=mix(r,nframes,size,intro_frames=intro_frames)
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,SR,0,'NONE','not compressed'));w.writeframes((a*32767).astype('<i2').tobytes())
