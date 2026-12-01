"""Produce a ranked video batch from a reproducible, bounded seed range."""
import argparse, json, subprocess, pathlib, sys
from timing import FPS, SAMPLE_RATE, frame_count
from story import describe
root=pathlib.Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('out',type=pathlib.Path)
parser.add_argument('count',type=int,nargs='?',default=3)
parser.add_argument('--start',type=int,default=0)
parser.add_argument('--pool',type=int,default=1000)
args=parser.parse_args()
out=args.out
if not 1<=args.count<=20:parser.error('Count must be 1–20')
if not 0<=args.start or not args.count<=args.pool<=100000 or args.start+args.pool>4294967296:parser.error('Invalid seed range')
ranked=json.loads(subprocess.check_output(['node',str(root/'src/select.mjs'),str(args.count),str(args.start),str(args.pool)]))
if len(ranked)!=args.count or len({x['seed'] for x in ranked})!=args.count:raise RuntimeError('Invalid selection')
out.mkdir(parents=True,exist_ok=True)
if any(out.iterdir()):raise RuntimeError('Output directory must be empty; choose a new batch directory')
manifest=[]
for candidate in ranked:
    seed=candidate['seed']
    if not args.start<=seed<args.start+args.pool:raise RuntimeError('Selected seed outside range')
    replay=out/f'battle-{seed}.json';video=out/f'battle-{seed}.mp4'
    replay.write_bytes(subprocess.check_output(['node',str(root/'src/export.mjs'),str(seed)]))
    data=json.loads(replay.read_text())
    if (data['seed'],data['winner'],len(data['events']))!=(seed,candidate['winner'],candidate['events']):raise RuntimeError('Replay differs from selection')
    subprocess.run([sys.executable,str(root/'src/render.py'),str(replay),str(video)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]))
    stream=next(s for s in probe['streams'] if s['codec_type']=='video')
    if (stream['width'],stream['height'],stream['codec_name'])!=(720,1280,'h264'):raise RuntimeError('Unexpected video format')
    duration=float(probe['format']['duration'])
    audio=next((s for s in probe['streams'] if s['codec_type']=='audio'),None)
    if audio is None or (audio['codec_name'],int(audio['sample_rate']),audio['channels'])!=('aac',SAMPLE_RATE,2):raise RuntimeError('Unexpected audio format')
    expected=frame_count(data)/FPS
    if abs(duration-expected)>0.05 or video.stat().st_size<=0:raise RuntimeError('Unexpected video duration or size')
    story=describe(data)
    if abs(story['remaining_fraction']-candidate['remaining'])>1e-10 or abs(story['max_hp_deficit']-candidate['deficit'])>1e-10:raise RuntimeError('Narrative metadata differs from selection')
    metadata=out/f'battle-{seed}.metadata.json';metadata.write_text(json.dumps(story,indent=2))
    manifest.append(dict(seed=seed,file=video.name,duration=duration,bytes=video.stat().st_size,winner=data['winner'],selection=candidate,audio=dict(codec='aac',sample_rate=SAMPLE_RATE,channels=2),metadata=metadata.name))
    temporary=out/'manifest.tmp';temporary.write_text(json.dumps(manifest,indent=2));temporary.replace(out/'manifest.json')
print(f'Verified {len(manifest)} videos from seeds {args.start}–{args.start+args.pool-1}')
