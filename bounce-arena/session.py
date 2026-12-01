"""Plan and render a private precomputed spectator playlist; never call it live gameplay."""
import argparse, itertools, json, pathlib, random
from contact import MOTIONS,CORRECTED
from source_version import fingerprint
from arena import ROSTER,simulate
from balance import BALANCES,V12
from thorns import PRODUCTION
from select_arena import candidate
from render_minimal import render,FPS,INTRO,OUTRO
from batch_arena import verify_video
from cup import write_json


def schedule(order,seed):
    """Circle-method schedule: each pair once, no consecutive repeated fighter."""
    if len(order)<6 or len(set(order))!=len(order) or any(x not in ROSTER for x in order):
        raise ValueError('at least six distinct roster fighters')
    ring=list(order);rng=random.Random(seed);rng.shuffle(ring);rounds=[];prev=set()
    odd=len(ring)%2;order_index={role:i for i,role in enumerate(ring)}
    if odd:ring.append(None)
    # Alternating home/away orientation in circle method.
    for j in range(len(ring)-1):
        pairs=[(ring[k],ring[-1-k]) if (k==0 and j%2==0) or (k>0 and k%2==0) else (ring[-1-k],ring[k]) for k in range(len(ring)//2)]
        # The fixed player alternates sides. Other positions rotate through the ring.
        pairs=[p for p in pairs if None not in p]
        if odd:
            n=len(order_index);pairs=[(a,b) if (order_index[b]-order_index[a])%n<=n//2 else (b,a) for a,b in pairs]
        rng.shuffle(pairs)
        if prev:
            idx=next((i for i,p in enumerate(pairs) if not prev.intersection(p)),None)
            if idx is None:raise RuntimeError('cannot avoid consecutive fighters')
            pairs[0],pairs[idx]=pairs[idx],pairs[0]
        rounds.append(pairs);prev=set(pairs[-1]);ring=[ring[0],ring[-1],*ring[1:-1]]
    return rounds


def plan(order,start,*,schedule_seed=1,count=40,limit=None,balance=V12,motion=CORRECTED):
    if not isinstance(start,int) or start<0 or not 1<=count<=1000:raise ValueError('invalid seed window')
    pairs=[(n,p) for n,round_pairs in enumerate(schedule(order,schedule_seed),1) for p in round_pairs]
    if limit is None:limit=len(pairs)
    if not 1<=limit<=len(pairs):raise ValueError('invalid match limit')
    items=[]
    for i,(round_no,roles) in enumerate(pairs[:limit]):
        lo=start+i*count
        for seed in range(lo,lo+count):
            c=candidate(seed,roles,balance=balance,motion=motion)
            if c is not None:break
        else:raise RuntimeError(f'no qualifying battle for {roles} in {lo}–{lo+count-1}')
        items.append(dict(c,index=i+1,round=round_no,seed_window=[lo,lo+count-1],attempts=seed-lo+1,video=f'match-{i+1:03d}.mp4'))
    return dict(format='prerecorded spectator playlist',selection_policy='First quality-qualified non-draw per disjoint seed window; screening may bias outcomes.',schedule_seed=schedule_seed,entrants=list(order),balance=balance.name,motion_version=motion,start=start,count=count,limit=limit,matches=items)


def build(out,order,start,*,schedule_seed=1,count=40,limit=None,balance=V12,motion=CORRECTED,quality='production',render_limit=None):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);path=out/'manifest.json'
    if path.exists():
        m=json.loads(path.read_text());spec=(list(order),start,schedule_seed,count,limit,balance.name,motion,quality)
        expected=(m['entrants'],m['start'],m['schedule_seed'],m['count'],m['requested_limit'],m['balance'],m.get('motion_version'),m['quality'])
        if m.get('source_fingerprint')!=fingerprint():raise ValueError('production source changed; use a new output directory or restore exact source version')
        if spec!=expected:raise ValueError('resume parameters do not match existing playlist')
    else:
        if any(out.iterdir()):raise FileExistsError('choose a new or resumable directory')
        m=plan(order,start,schedule_seed=schedule_seed,count=count,limit=limit,balance=balance,motion=motion);m.update(source_fingerprint=fingerprint(),quality=quality,requested_limit=limit,status='planned');write_json(path,m)
    if render_limit is not None and render_limit<1:raise ValueError('render limit must be positive')
    new=0
    for item in m['matches']:
        p=out/item['video'];roles=tuple(item['roles'])
        if 'technical' in item:
            if not p.exists():raise FileNotFoundError(p)
            actual=verify_video(p,item['frames']/FPS,quality)
            if actual!=item['technical']:raise ValueError(f'completed video integrity mismatch: {p}')
            continue
        if render_limit is not None and new>=render_limit:break
        if p.exists():raise FileExistsError(f'unrecorded output {p}; inspect and remove before resuming')
        r=simulate(item['seed'],roles,True,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=balance,capture_activity=True,motion=motion)
        assert r['winner']==item['winner_side'] and r['activity']==item['activity'] and abs(r['hp'][r['winner']]-item['remaining_hp'])<1e-8
        # Temporary files are not promoted until decoding and replay verification pass.
        tmp=out/f"{p.stem}.partial.mp4"
        if tmp.exists():raise FileExistsError(f'inspect interrupted render {tmp} before retry')
        render(item['seed'],roles,str(tmp),500,42.5,thorn_rules=PRODUCTION,balance=balance,motion=motion,quality=quality,chapter=f'BOUNCE ARENA  /  MATCH {item["index"]:02d}')
        frames=len(r['frames'])+INTRO+OUTRO;technical=verify_video(tmp,frames/FPS,quality)
        tmp.rename(p);item.update(frames=frames,technical=technical);new+=1;write_json(path,m)
    done=[x for x in m['matches'] if 'technical' in x]
    m['status']='complete' if len(done)==len(m['matches']) else 'partial';write_json(path,m)
    listing=out/'playlist.m3u';listing.write_text('#EXTM3U\n'+''.join(f"#EXTINF:{x['frames']/FPS:.6f},{' vs '.join(x['roles'])}\n{x['video']}\n" for x in done))
    print(f"PASS {len(done)}/{len(m['matches'])} verified clips; {sum(x['frames'] for x in done)/FPS:.2f}s; prerecorded",flush=True)
    return m

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=pathlib.Path);p.add_argument('--start',type=int,default=10000);p.add_argument('--schedule-seed',type=int,default=1);p.add_argument('--count',type=int,default=40);p.add_argument('--limit',type=int);p.add_argument('--render-limit',type=int);p.add_argument('--balance',choices=BALANCES,default='v12');p.add_argument('--motion',choices=MOTIONS,default=CORRECTED);p.add_argument('--quality',choices=('draft','production'),default='production');p.add_argument('--plan-only',action='store_true');a=p.parse_args()
    if a.plan_only:print(json.dumps(plan(tuple(ROSTER),a.start,schedule_seed=a.schedule_seed,count=a.count,limit=a.limit,balance=BALANCES[a.balance],motion=a.motion),indent=2))
    else:build(a.out,tuple(ROSTER),a.start,schedule_seed=a.schedule_seed,count=a.count,limit=a.limit,balance=BALANCES[a.balance],motion=a.motion,quality=a.quality,render_limit=a.render_limit)
