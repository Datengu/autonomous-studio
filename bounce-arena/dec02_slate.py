"""Bounded Dec 2 launch slate: native upload profile, no publishing."""
import argparse, json, pathlib, subprocess
from arena import simulate
from balance import V12
from contact import CORRECTED
from thorns import PRODUCTION
from select_arena import rank
from render_minimal import render, FPS
from video_presentation import timing
from batch_arena import verify_video
from cup import build
from source_version import fingerprint

SLATE = {
    'duel-03': dict(time='02:00', roles=('Leech','Orbit'), seed=35060, title='Leech vs Orbit'),
    'duel-04': dict(time='08:00', roles=('Rebound','Fuse'), start=38500, title='Rebound vs Fuse'),
    'cup-02': dict(time='14:00', roles=('Magnet','Constellation','Pulse','Venom'), start=37300, seeds=[37300,37402,37500], title='Tournament 02'),
    'cup-03': dict(time='18:00', roles=('Leech','Miner','Echo','Weaver'), start=37600, seeds=[37600,37700,37800], title='Tournament 03'),
    'duel-05': dict(time='21:00', roles=('Lance','Weaver'), start=38600, title='Lance vs Weaver'),
}
def main(key, dest):
    item=SLATE[key]; out=pathlib.Path(dest)
    if out.exists(): raise FileExistsError(out)
    if key.startswith('cup'):
        result=build(out,item['roles'],item['start'],count=100,quality='upload')
        assert [r['seed'] for r in result['rounds']]==item['seeds']
        video=out/'cup.mp4'
    else:
        out.mkdir(parents=True)
        seed=item.get('seed')
        if seed is None:
            choices=rank(item['roles'],item['start'],100,max_opening=1.5,max_combat_gap=6.)
            choices=[r for r in choices if 15<=r['seconds']<=40]
            if not choices: raise RuntimeError('No qualifying fast-opening battle; do not loosen the gate silently')
            selection=choices[0];seed=selection['seed']
        else: selection=None
        r=simulate(seed,item['roles'],True,size=500,radius=42.5,thorn_rules=PRODUCTION,balance=V12,motion=CORRECTED)
        assert r['finished'] and r['winner'] is not None
        if selection is not None: assert r['winner']==selection['winner_side']
        video=out/'duel.mp4'
        render(seed,item['roles'],str(video),500,42.5,thorn_rules=PRODUCTION,balance=V12,motion=CORRECTED,quality='upload',chapter='ARENA DUEL / '+key[-2:],presentation='vivid',left=None,win_chances=True)
        intro,outro=timing('vivid')
        frames=len(r['frames'])+intro+outro
        technical=verify_video(video,frames/FPS,'upload')
        result=dict(status='complete',seed=seed,roles=item['roles'],winner=item['roles'][r['winner']],selection=selection,technical=technical,frames=frames,source_fingerprint=fingerprint())
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(video)]))
    v=next(s for s in probe['streams'] if s['codec_type']=='video')
    a=next(s for s in probe['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'],v['r_frame_rate'],v['codec_name'])==(1080,1920,'60/1','h264')
    assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
    expected_frames=result['technical']['frames'] if key.startswith('cup') else result['frames']
    assert int(v['nb_frames'])==expected_frames
    result.update(slot=key,planned_local_time='2026-12-02T'+item['time']+':00+00:00',quality='upload',video=video.name,video_bitrate=int(v['bit_rate']),audio_bitrate=int(a['bit_rate']))
    (out/'release.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS release',key,v['bit_rate'],probe['format']['duration'],video.stat().st_size,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('key',choices=SLATE);p.add_argument('out');a=p.parse_args();main(a.key,a.out)
