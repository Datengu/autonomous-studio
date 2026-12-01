"""Local deterministic audio regression; requires Node but no external audio assets."""
from array import array
import json, pathlib, subprocess, sys, tempfile, wave
from audio import write_soundtrack
from timing import SAMPLE_RATE,SAMPLES_PER_FRAME,frame_count
root=pathlib.Path(__file__).resolve().parent
replay=json.loads(subprocess.check_output(['node',str(root/'export.mjs'),'83']))
with tempfile.TemporaryDirectory() as directory:
    a=pathlib.Path(directory)/'a.wav';b=pathlib.Path(directory)/'b.wav'
    result=write_soundtrack(replay,a)
    assert result==write_soundtrack(replay,b)
    assert a.read_bytes()==b.read_bytes()
    with wave.open(str(a),'rb') as file:
        assert (file.getnchannels(),file.getsampwidth(),file.getframerate())==(2,2,SAMPLE_RATE)
        assert file.getnframes()==frame_count(len(replay['events']))*SAMPLES_PER_FRAME
        pcm=array('h');pcm.frombytes(file.readframes(file.getnframes()))
        if sys.byteorder!='little':pcm.byteswap()
        assert 1000<max(map(abs,pcm))<=round(.85*32767)
        assert any(pcm[i]!=pcm[i+1] for i in range(0,len(pcm),2))
print('PASS: deterministic stereo audio, duration, non-silence and clipping bounds')
print(json.dumps(result))
