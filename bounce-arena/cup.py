"""Private, curated four-fighter cup. No outcome-based seed picking or publishing.
First qualifying battle per round (chronological seed order). Screening is disclosed
because it can bias outcomes. Rendering never changes a battle's result.
"""
import argparse, json, subprocess, pathlib
from contact import MOTIONS,CORRECTED
from source_version import fingerprint
from arena import ROSTER, simulate
from balance import BALANCES, V12
from thorns import PRODUCTION
from select_arena import candidate
from render_minimal import render, FPS
from video_presentation import timing
from cup_presentation import cup_context
from batch_arena import verify_video
from platform_preview import preview

LABELS=('CUP / SEMI-FINAL 1 OF 2','CUP / SEMI-FINAL 2 OF 2','CUP / GRAND FINAL')

def plan(fighters,start,*,count=40,balance=V12,motion=CORRECTED,long_form=False):
    if len(fighters)!=4 or len(set(fighters))!=4 or any(f not in ROSTER for f in fighters):
        raise ValueError('choose four distinct roster fighters')
    if not isinstance(start,int) or start<0 or not 1<=count<=1000:
        raise ValueError('invalid seed window')
    matches=[]
    for i in range(3):
        roles=tuple(fighters[i*2:i*2+2]) if i<2 else tuple(x['winner'] for x in matches[:2])
        lo=start+i*count
        for seed in range(lo,lo+count):
            choice=candidate(seed,roles,balance=balance,motion=motion)
            if choice is not None and (not long_form or 20<=choice['seconds']<=40):break
        else:raise RuntimeError(f'no qualifying fight in chapter {i+1}')
        matches.append(dict(choice,chapter=i+1,label=LABELS[i],seed_window=[lo,lo+count-1],attempts=seed-lo+1))
    return dict(format='curated four-fighter cup',selection_policy='First quality-qualified non-draw in each disjoint seed window; no desired winner filter. Screening can bias results. Long form requires 20–40 seconds of genuine combat per round.',entrants=list(fighters),balance=balance.name,motion_version=motion,long_form=long_form,rounds=matches,champion=matches[-1]['winner'])

def write_json(path,data):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(path)

def concat(paths,out,expected_frames,quality):
    # All source clips have identical encoding geometry; no second video encode.
    listing=out.parent/'concat.txt'
    if any(p.parent!=out.parent for p in paths):raise ValueError('clips must share output directory')
    listing.write_text(''.join(f"file '{p.name}'\n" for p in paths))
    subprocess.run(['ffmpeg','-v','error','-f','concat','-safe','1','-i',str(listing),'-map','0:v:0','-map','0:a:0','-c','copy','-movflags','+faststart',str(out)],check=True)
    technical=verify_video(out,expected_frames/FPS,quality)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','json',str(out)]))
    actual=int(probe['streams'][0]['nb_frames']);assert actual==expected_frames,(actual,expected_frames)
    return dict(technical,frames=actual)

def build(out,fighters,start,*,count=40,balance=V12,motion=CORRECTED,quality='production',mock=False):
    out=pathlib.Path(out)
    if out.exists() and any(out.iterdir()):raise FileExistsError('choose an empty output directory')
    manifest=plan(fighters,start,count=count,balance=balance,motion=motion,long_form=True)
    out.mkdir(parents=True,exist_ok=True);manifest['quality']=quality;manifest['presentation']='vivid';manifest['win_chances']=balance==V12 and motion==CORRECTED;manifest['source_fingerprint']=fingerprint();manifest['status']='planned';write_json(out/'manifest.json',manifest)
    paths=[];nframes=0
    for i,m in enumerate(manifest['rounds']):
        roles=tuple(m['roles']);r=simulate(m['seed'],roles,True,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=balance,capture_activity=True,motion=motion)
        assert r['winner']==m['winner_side'] and r['activity']==m['activity'] and abs(r['hp'][r['winner']]-m['remaining_hp'])<1e-8
        path=out/f'round-{i+1}.mp4';ctx=cup_context(fighters,[x['winner'] for x in manifest['rounds'][:i]])
        render(m['seed'],roles,str(path),500,42.5,thorn_rules=PRODUCTION,balance=balance,motion=motion,quality=quality,chapter=m['label'],final_chapter=i==2,presentation='vivid',left=None,win_chances=manifest['win_chances'],cup=ctx,outro_label='ADVANCES TO FINAL' if i<2 else None)
        intro,outro=timing('vivid');frames=len(r['frames'])+intro+(180 if i==2 else outro);nframes+=frames;paths.append(path)
        m['video']=path.name;m['technical']=verify_video(path,frames/FPS,quality);m['frames']=frames
        write_json(out/'manifest.json',manifest)
    final=out/'cup.mp4';manifest['technical']=concat(paths,final,nframes,quality);manifest['video']=final.name;assert manifest['technical']['seconds']>60
    if mock:
        mp=out/'cup-mock.mp4';preview(final,mp);manifest['mock_preview']=dict(video=mp.name,technical=verify_video(mp,nframes/FPS,quality))
    manifest['status']='complete';write_json(out/'manifest.json',manifest)
    print('PASS cup',manifest['champion'],manifest['technical'],flush=True);return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fighters',choices=ROSTER,nargs=4);p.add_argument('out',type=pathlib.Path);p.add_argument('--start',type=int,default=9700);p.add_argument('--count',type=int,default=40);p.add_argument('--balance',choices=BALANCES,default='v12');p.add_argument('--motion',choices=MOTIONS,default=CORRECTED);p.add_argument('--quality',choices=('draft','production','master','upload'),default='production');p.add_argument('--mock',action='store_true');p.add_argument('--plan-only',action='store_true');a=p.parse_args()
    if a.plan_only:print(json.dumps(plan(a.fighters,a.start,count=a.count,balance=BALANCES[a.balance],motion=a.motion,long_form=True),indent=2))
    else:build(a.out,a.fighters,a.start,count=a.count,balance=BALANCES[a.balance],motion=a.motion,quality=a.quality,mock=a.mock)
