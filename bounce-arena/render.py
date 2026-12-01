"""Render deterministic physics battle, 60 fps portrait video."""
import math, sys, subprocess, tempfile, wave, pathlib
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from physics import simulate, SIZE, R, HZ
W,H=720,1280; X,Y=60,338; FPS=60
C=[(255,79,130),(165,238,80)]; DARK=[(92,23,53),(46,84,30)]
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
f18,f24,f30,f42,f56=map(font,(18,24,30,42,56))
def audio(r,path,nframes):
    sr=48000; a=np.zeros((nframes*800,2),np.float32);rng=np.random.default_rng(r['seed'])
    for st,kind,side,x,y in r['events']:
        if kind not in ('bounce','impact','latch','poison','release'):continue
        f0,f1,dur,amp,noise={'bounce':(250,100,.09,.25,.08),'impact':(145,45,.2,.6,.25),'latch':(520,110,.25,.4,.1),'poison':(770,170,.3,.4,.5),'release':(240,500,.12,.2,0)}[kind]
        t=np.arange(round(dur*sr))/sr;z=(np.sin(2*np.pi*(f0*t+(f1-f0)*t*t/(2*dur)))*(1-noise)+rng.uniform(-1,1,len(t))*noise)*np.minimum(1,t/.003)*np.exp(-5*t/dur)*amp
        pos=round((2+st/HZ)*sr);pan=(x/SIZE-.5)*1.4;n=min(len(z),len(a)-pos)
        if n>0:a[pos:pos+n]+=z[:n,None]*np.array([math.sqrt((1-pan)/2),math.sqrt((1+pan)/2)])
    a*=min(2,.84/max(.001,float(np.max(np.abs(a)))))
    with wave.open(str(path),'wb') as w:w.setparams((2,2,sr,0,'NONE','not compressed'));w.writeframes((a*32767).astype('<i2').tobytes())
def render(seed,out):
    r=simulate(seed,True);frames=r['frames'];events=r['events'];base=Image.new('RGB',(W,H),(12,15,25));d=ImageDraw.Draw(base)
    d.text((360,66),'BOUNCE ARENA',font=f24,anchor='mm',fill=(155,165,187));d.text((360,119),'LEECH  vs  VENOM',font=f42,anchor='mm',fill='white')
    d.rounded_rectangle((X-7,Y-7,X+SIZE+7,Y+SIZE+7),12,fill=(83,91,115));d.rectangle((X,Y,X+SIZE,Y+SIZE),fill=(21,26,40))
    for q in range(50,SIZE,50):d.line((X+q,Y,X+q,Y+SIZE),fill=(27,33,48));d.line((X,Y+q,X+SIZE,Y+q),fill=(27,33,48))
    for i in range(2):
        bx=60+340*i;d.text((bx,179),('LEECH','VENOM')[i],font=f30,fill=C[i]);d.text((bx,266),('Latch & drain','Wall thorns')[i],font=f18,fill=(177,187,205))
    d.text((360,1160),'PICK YOUR SIDE',font=f24,anchor='mm',fill=(145,155,179));d.text((360,1204),f'BATTLE {seed:04d}',font=f18,anchor='mm',fill=(89,101,126))
    history=[deque(maxlen=14),deque(maxlen=14)];recent=deque();ei=0
    def frame(state,phase):
        nonlocal ei
        step,p,hp,spikes,latch,poison=state;t=step/HZ;im=base.copy();d=ImageDraw.Draw(im)
        for i in range(2):
            bx=60+340*i;d.rounded_rectangle((bx,223,bx+260,245),11,fill=(41,48,66))
            if hp[i]>.15:d.rounded_rectangle((bx,223,bx+260*hp[i]/100,245),min(11,130*hp[i]/100),fill=C[i])
            d.text((bx+260,187),str(math.ceil(hp[i])),font=f30,anchor='ra',fill=C[i])
        for sx,sy,axis,expiry in spikes:
            nx,ny=(1 if sx==0 else -1,0) if axis==0 else (0,1 if sy==0 else -1);tx,ty=-ny,nx;x,y=X+sx,Y+sy
            col=tuple(round(z*min(1,max(.18,(expiry-t)/2))) for z in C[1])
            for offset in (-13,0,13):
                cx,cy=x+tx*offset,y+ty*offset;length=27 if offset==0 else 18
                d.polygon([(cx-tx*7,cy-ty*7),(cx+nx*length,cy+ny*length),(cx+tx*7,cy+ty*7)],fill=col)
        if phase=='fight':
            while ei<len(events) and events[ei][0]<=step:recent.append(events[ei]);ei+=1
            while recent and step-recent[0][0]>HZ*.4:recent.popleft()
            for i in range(2):history[i].append(p[i])
        for i in range(2):
            for j,(px,py) in enumerate(history[i]):
                frac=(j+1)/len(history[i]);rr=R*(.18+.6*frac);col=tuple(int(21+(z-21)*frac*.30) for z in C[i]);x,y=X+px,Y+py;d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=col)
        for st,kind,side,px,py in recent:
            if kind not in ('impact','poison','latch','bounce'):continue
            age=(step-st)/HZ;count=8 if kind in ('impact','poison') else 4
            for j in range(count):
                a=2*math.pi*j/count+st*.13;dist=R+age*100;x=X+px+math.cos(a)*dist;y=Y+py+math.sin(a)*dist;rad=max(1,4*(1-age*2));col=tuple(int(z*max(.18,1-age*2)) for z in C[side])
                if X<x<X+SIZE and Y<y<Y+SIZE:d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=col)
        if latch:
            a,b=p;d.line((X+a[0],Y+a[1],X+b[0],Y+b[1]),fill=(255,150,176),width=12)
        for i,(px,py) in enumerate(p):
            x,y=X+px,Y+py;col=C[i];ang=math.atan2(p[1-i][1]-py,p[1-i][0]-px)
            if i==0 and poison:d.ellipse((x-R-7,y-R-7,x+R+7,y+R+7),outline=C[1],width=3)
            if i==1:
                for j in range(8):
                    a=j*math.pi/4+t*1.9;d.polygon([(x+math.cos(a+k)*rad,y+math.sin(a+k)*rad) for k,rad in ((-.24,R-3),(0,R+9),(.24,R-3))],fill=col)
            d.ellipse((x-R,y-R,x+R,y+R),fill=DARK[i],outline=col,width=3);d.ellipse((x-12,y-15,x-3,y-6),fill=tuple(min(255,z+30) for z in col))
            if i==0:
                for sign in (-1,1):d.polygon([(x+math.cos(ang+a*sign)*rad,y+math.sin(ang+a*sign)*rad) for a,rad in ((.48,R-5),(.28,R+12),(.08,R-5))],fill=(255,233,232))
            else:d.ellipse((x-7,y-7,x+7,y+7),fill=col)
        status='WHO WINS?' if phase=='intro' else r['winner'].upper()+' WINS' if phase=='outro' else 'LIFE DRAIN' if latch else 'POISONED' if poison else 'OVERTIME' if t>=45 else ''
        d.text((360,1000),status,font=f56 if phase=='outro' else f42,anchor='mm',fill=C[0] if latch else C[1] if poison else 'white');d.text((360,1075),f'{t:04.1f}s',font=f30,anchor='mm',fill=(177,187,205))
        return im.tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        wav=pathlib.Path(tmp)/'sound.wav';audio(r,wav,len(frames)+270)
        proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-i',str(wav),'-c:v','libx264','-preset','ultrafast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',out],stdin=subprocess.PIPE)
        try:
            intro=frame(frames[0],'intro')
            for _ in range(120):proc.stdin.write(intro)
            for state in frames:proc.stdin.write(frame(state,'fight'))
            end=frame(frames[-1],'outro')
            for _ in range(150):proc.stdin.write(end)
        finally:
            proc.stdin.close();assert proc.wait()==0
    print({k:r[k] for k in ('seed','winner','hp','seconds','finished')})
if __name__=='__main__':render(int(sys.argv[1]),sys.argv[2])
