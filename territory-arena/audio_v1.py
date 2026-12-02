import wave
import numpy as np
VERSION = 'territory-audio-v1'

def audio(events,out,seconds):
    sr=48000; a=np.zeros((int(seconds*sr),2),np.float32)
    for t,i,kind,changed in events:
        n=int((.09 if kind=='capture' else .045)*sr); x=np.arange(n)/sr; freq=(520 if i==0 else 690) if kind=='capture' else (250 if kind=='ball' else 340)
        e=np.exp(-x*(36 if kind=='capture' else 75)); y=(np.sin(2*np.pi*freq*x)+.28*np.sin(2*np.pi*freq*2.06*x))*e*min(.12,.055+changed/35000)
        k=int(t*sr); n=min(n,len(a)-k)
        if n>0:a[k:k+n]+=y[:n,None]*np.array([1,.72] if i==0 else [.72,1])
    # Brief original finish chord.
    k=int((seconds-3)*sr); x=np.arange(int(.6*sr))/sr; y=sum(np.sin(2*np.pi*f*x) for f in [523.25,659.25,783.99])*.035*np.exp(-x*6); a[k:k+len(x)]+=y[:,None]
    with wave.open(str(out),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
