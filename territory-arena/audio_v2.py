"""Original event-driven sound design for Territory Arena."""
import wave
import numpy as np

VERSION = 'territory-audio-v2'

def audio(events,out,seconds):
    sr=48000
    mix=np.zeros((round(seconds*sr),2),np.float32)
    rng=np.random.default_rng(812)
    def add(t,y,pan=0):
        start=round(t*sr)
        n=min(len(y),len(mix)-start)
        if n>0:
            mix[start:start+n]+=y[:n,None]*np.sqrt(np.array([1-pan,1+pan],np.float32))[None,:]
    for t,i,kind,changed in events:
        capture=kind=='capture'
        x=np.arange(round(sr*(.14 if capture else .065)))/sr
        attack=np.minimum(1,x/.0015)
        noise=rng.standard_normal(len(x))
        noise=np.r_[0,np.diff(noise)]*.5
        if capture:
            f=480 if i==0 else 640
            strength=.23+.13*min(1,changed/1600)
            y=strength*(.65*np.sin(2*np.pi*(f*x+450*x*x))*np.exp(-x*27)+.22*np.sin(2*np.pi*f*2.01*x)*np.exp(-x*47)+.20*noise*np.exp(-x*180))*attack
        else:
            f=280 if kind=='ball' else 380
            y=.19*(.78*np.sin(2*np.pi*f*x)*np.exp(-x*65)+.26*noise*np.exp(-x*210))*attack
        add(t,y,(-.25 if i==0 else .25) if kind!='ball' else 0)
    for j,f in enumerate((523.25,659.25,783.99)):
        x=np.arange(round(sr*.46))/sr
        y=.17*(np.sin(2*np.pi*f*x)+.18*np.sin(2*np.pi*f*2*x))*np.minimum(1,x/.004)*np.exp(-x*8)
        add(seconds-3+j*.095,y)
    # Consistent peak headroom across seeds; no hard clipping.
    peak=float(np.max(np.abs(mix)))
    if peak>0: mix*=min(3.0,.72/peak)
    with wave.open(str(out),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes((mix*32767).astype('<i2').tobytes())
