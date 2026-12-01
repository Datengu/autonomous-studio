"""Produce a bounded, independently validated set of private battle clips."""
import argparse, hashlib, json, pathlib, subprocess
from contact import MOTIONS,CORRECTED
from source_version import fingerprint
from arena import ROSTER, simulate
from render_minimal import render, FPS, INTRO, OUTRO
from video_presentation import PRESENTATIONS,timing
from select_arena import rank, STYLES
from thorns import LEGACY, PRODUCTION
from platform_preview import preview
from balance import BALANCES,V8

def verify_video(path,expected,quality="production"):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    v=next(s for s in info['streams'] if s['codec_type']=='video');a=next(s for s in info['streams'] if s['codec_type']=='audio')
    assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'])==('h264',*((1080,1920) if quality=='production' else (720,1280)),'60/1')
    assert (a['codec_name'],a['channels'],int(a['sample_rate']))==('aac',2,48000)
    duration=float(info['format']['duration']);assert abs(duration-expected)<=1/FPS+.01,(duration,expected)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    return dict(seconds=duration,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def batch(out,roles,start,count,top,*,size=500,radius=42.5,thorn_rules=PRODUCTION,anti_stagnation=True,display=600,left=28,mock=False,quality="production",balance=V8,motion=CORRECTED,style="classic",presentation="classic"):
    intro_frames,outro_frames=timing(presentation)
    if not 1<=top<=5:raise ValueError('top must be 1–5')
    selected=rank(roles,start,count,size=size,radius=radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,balance=balance,motion=motion,style=style)[:top]
    if len(selected)!=top:raise RuntimeError('Not enough qualifying fights')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise RuntimeError('Choose an empty output directory')
    manifest=[]
    for choice in selected:
        seed=choice['seed'];r=simulate(seed,roles,True,size=size,radius=radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,balance=balance,motion=motion)
        assert r['winner']==choice['winner_side'] and abs(r['hp'][r['winner']]-choice['remaining_hp'])<1e-8
        name=f'{roles[0].lower()}-{roles[1].lower()}-{seed}.mp4';path=out/name
        render(seed,roles,str(path),size,radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,display=display,left=left,quality=quality,balance=balance,motion=motion,presentation=presentation);technical=verify_video(path,(len(r['frames'])+intro_frames+outro_frames)/FPS,quality)
        entry=dict(sound_design="tactile-v1" if presentation=="vivid" else "classic",presentation=presentation,source_fingerprint=fingerprint(),quality=quality,selection=choice,video=name,technical=technical,layout=dict(display=display,left=(720-display)//2 if left is None else left))
        if mock:
            mockpath=out/f"{path.stem}-mock.mp4";preview(path,mockpath);entry["mock_preview"]=dict(video=mockpath.name,technical=verify_video(mockpath,(len(r["frames"])+intro_frames+outro_frames)/FPS,quality))
        manifest.append(entry)
        tmp=out/'manifest.tmp';tmp.write_text(json.dumps(manifest,indent=2)+'\n');tmp.replace(out/'manifest.json')
    print(f'PASS: {len(manifest)} videos, full decode and deterministic replay verification')
    return manifest
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('first',choices=ROSTER);p.add_argument('second',choices=ROSTER);p.add_argument('out',type=pathlib.Path);p.add_argument('--start',type=int,default=300);p.add_argument('--count',type=int,default=100);p.add_argument('--top',type=int,default=1);p.add_argument('--size',type=float,default=500);p.add_argument('--radius',type=float,default=42.5);p.add_argument('--legacy',action='store_true');p.add_argument('--display',type=int,default=600);p.add_argument('--left',type=int);p.add_argument('--mock',action='store_true');p.add_argument('--original-motion',action='store_true');p.add_argument('--quality',choices=('draft','production'),default='production');p.add_argument('--balance',choices=BALANCES,default='v8');p.add_argument('--motion',choices=MOTIONS,default=CORRECTED);p.add_argument('--style',choices=STYLES,default='classic');p.add_argument('--presentation',choices=PRESENTATIONS,default='classic');a=p.parse_args()
    batch(a.out,(a.first,a.second),a.start,a.count,a.top,size=a.size,radius=a.radius,thorn_rules=LEGACY if a.legacy else PRODUCTION,anti_stagnation=not a.original_motion,display=a.display,left=(28 if a.display==600 else None) if a.left is None else a.left,mock=a.mock,quality=a.quality,balance=BALANCES[a.balance],motion=a.motion,style=a.style,presentation=a.presentation)
