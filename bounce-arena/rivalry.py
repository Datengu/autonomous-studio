"""Three independent, curated matches between the same fighters, not a fair sample.
Duration is earned through real combat, never slow motion, padding, or repeated clips.
"""
import argparse,pathlib,json
from arena import ROSTER,simulate
from contact import CORRECTED
from balance import BALANCES,V12
from thorns import PRODUCTION
from select_arena import candidate,STYLES
from render_minimal import render,FPS
from video_presentation import timing
from batch_arena import verify_video
from cup import concat,write_json
from source_version import fingerprint

PROFILES=('comeback','nail-biter','back-and-forth')

def plan(roles,start,count=100,styles=PROFILES,*,balance=V12):
    roles=tuple(roles)
    if len(roles)!=2 or len(set(roles))!=2 or any(r not in ROSTER for r in roles):raise ValueError('choose two distinct fighters')
    if not isinstance(start,int) or start<0 or not isinstance(count,int) or not 1<=count<=1000:raise ValueError('invalid seed windows')
    if len(styles)!=3 or any(s not in STYLES for s in styles):raise ValueError('three valid styles required')
    scores=[0,0];rounds=[]
    for i,style in enumerate(styles):
        lo=start+i*count;pair=roles if i%2==0 else roles[::-1]
        for seed in range(lo,lo+count):
            c=candidate(seed,pair,balance=balance,style=style,max_combat_gap=6.,max_opening=3.5)
            if c and 20<=c['seconds']<=36:break
        else:raise RuntimeError(f'no qualified {style} battle in round {i+1}; choose a new independent window')
        before=scores.copy();scores[roles.index(c['winner'])]+=1
        after=scores.copy();rounds.append(dict(c,round=i+1,score_before=before,score_after=after,seed_window=[lo,lo+count-1],attempts=seed-lo+1))
    return dict(format='curated three-fight rivalry',selection_policy='First genuine fight meeting each story and duration gate, no desired winner filter. Curated outcomes are not unbiased competitive samples.',roles=list(roles),rounds=rounds,score=scores,winner=roles[int(scores[1]>scores[0])],presentation='vivid')

def build(out,roles,start,count=100,styles=PROFILES,quality='production',*,balance=V12):
    out=pathlib.Path(out)
    if out.exists() and any(out.iterdir()):raise FileExistsError('choose an empty output directory')
    m=plan(roles,start,count,styles,balance=balance);out.mkdir(parents=True,exist_ok=True)
    m.update(source_fingerprint=fingerprint(),quality=quality,status='planned');write_json(out/'manifest.json',m)
    paths=[];frames=0;intro,outro=timing('vivid')
    for i,c in enumerate(m['rounds']):
        pair=tuple(c['roles']);r=simulate(c['seed'],pair,True,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=balance,motion=CORRECTED,capture_activity=True)
        assert r['winner']==c['winner_side'] and r['hp'][r['winner']]==c['remaining_hp'] and r['activity']==c['activity']
        p=out/f'round-{i+1}.mp4';before=[c['score_before'][m['roles'].index(x)] for x in pair];after=[c['score_after'][m['roles'].index(x)] for x in pair]
        label=f'RIVALRY  /  ROUND {i+1} OF 3  /  {before[0]}-{before[1]}'
        footer=f'SERIES SCORE  {after[0]}-{after[1]}' if i<2 else f'SERIES: {m["winner"].upper()} WINS {max(m["score"])}-{min(m["score"])}'
        render(c['seed'],pair,str(p),500,42.5,thorn_rules=PRODUCTION,balance=balance,motion=CORRECTED,quality=quality,presentation='vivid',chapter=label,outro_label=footer)
        n=len(r['frames'])+intro+outro;frames+=n;paths.append(p);c.update(video=p.name,frames=n,technical=verify_video(p,n/FPS,quality));write_json(out/'manifest.json',m)
    final=out/'rivalry.mp4';m['technical']=concat(paths,final,frames,quality);assert m['technical']['seconds']>60
    m.update(video=final.name,status='complete');write_json(out/'manifest.json',m)
    print('PASS rivalry',m['winner'],m['score'],m['technical'],flush=True);return m

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('first',choices=ROSTER);p.add_argument('second',choices=ROSTER);p.add_argument('out',type=pathlib.Path);p.add_argument('--start',type=int,default=24000);p.add_argument('--count',type=int,default=100);p.add_argument('--styles',choices=STYLES,nargs=3,default=PROFILES);p.add_argument('--quality',choices=('draft','production'),default='production');p.add_argument('--balance',choices=BALANCES,default='v12');p.add_argument('--plan-only',action='store_true');a=p.parse_args()
    if a.plan_only:print(json.dumps(plan((a.first,a.second),a.start,a.count,a.styles,balance=BALANCES[a.balance]),indent=2))
    else:build(a.out,(a.first,a.second),a.start,a.count,a.styles,a.quality,balance=BALANCES[a.balance])
