import json, subprocess, pathlib, sys
root=pathlib.Path(__file__).resolve().parent.parent
out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
count=int(sys.argv[2]) if len(sys.argv)>2 else 3
if not 1<=count<=20: raise ValueError("Count must be 1–20")
ranked=json.loads(subprocess.check_output(["node",str(root/"src/select.mjs"),str(count)]))
if len(ranked)!=count or len({x["seed"] for x in ranked})!=count: raise RuntimeError("Invalid selection")
manifest=[]
for candidate in ranked:
    seed=candidate["seed"]
    replay=out/f"battle-{seed}.json"
    video=out/f"battle-{seed}.mp4"
    replay.write_bytes(subprocess.check_output(["node",str(root/"src/export.mjs"),str(seed)]))
    subprocess.run([sys.executable,str(root/"src/render.py"),str(replay),str(video)],check=True)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)]))
    stream=next(s for s in probe["streams"] if s["codec_type"]=="video")
    assert (stream["width"],stream["height"],stream["codec_name"])==(720,1280,"h264")
    duration=float(probe["format"]["duration"])
    assert duration>0 and video.stat().st_size>0
    manifest.append(dict(seed=seed,file=video.name,duration=duration,bytes=video.stat().st_size,winner=json.loads(replay.read_text())["winner"],selection=candidate))
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
print(f"Verified {len(manifest)} videos")
