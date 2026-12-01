"""Portrait replay renderer for the expandable physics arena."""
import math, sys, subprocess, tempfile, wave, pathlib
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from arena import simulate, ROSTER, SIZE, R, HZ
W,H=720,1280; X,Y=60,310; FPS=60; INTRO=90; OUTRO=150
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f18,f24,f30,f42,f56=[ImageFont.truetype(FONT,n) for n in (18,24,30,42,56)]
SOUNDS={'bounce':(270,120,.08,.22,.08),'impact':(150,48,.18,.5,.25),'latch':(520,110,.25,.4,.1),'poison':(770,170,.3,.42,.5),'release':(240,500,.12,.25,0),'blade':(980,360,.18,.5,.5),'cut':(1100,800,.09,.3,.6),'wave':(150,290,.22,.23,.08),'shock':(310,65,.25,.6,.18),'clash':(180,70,.19,.48,.4),'shatter':(840,250,.15,.34,.72)}
def audio(r,path,nframes):
    sr=48000;a=np.zeros((nframes*800,2),np.float32);rng=np.random.default_rng(r['seed'])
    for st,kind,side,x,y,amount in r['events']:
        if kind not in SOUNDS:continue
        f0,f1,dur,amp,noise=SOUNDS[kind];t=np.arange(round(dur*sr))/sr
        z=(np.sin(2*np.pi*(f0*t+(f1-f0)*t*t/(2*dur)))*(1-noise)+rng.uniform(-1,1,len(t))*noise)*np.minimum(1,t/.003)*np.exp(-5*t/dur)*amp
        pos=round((INTRO/FPS+st/HZ)*sr);pan=(x/SIZE-.5)*1.4;n=min(len(z),len(a)-pos)
        if n>0:a[pos:pos+n]+=z[:n,None]*np.array([math.sqrt((1-pan)/2),math.sqrt((1+pan)/2)])
    a*=min(2,.84/max(.001,float(np.max(np.abs(a)))))
    with wave.open(str(path),'wb') as w:w.setparams((2,2,sr,0,'NONE','not compressed'));w.writeframes((a*32767).astype('<i2').tobytes())
def render(seed,roles,out):
    r=simulate(seed,roles,True);frames=r['frames'];events=r['events'];colors=[ROSTER[k]['color'] for k in roles]
    if roles[0]==roles[1]:colors=[(255,100,130),(65,196,255)]
    base=Image.new('RGB',(W,H),(12,15,25));d=ImageDraw.Draw(base)
    d.text((360,67),'BOUNCE ARENA',font=f24,anchor='mm',fill=(155,165,187));d.text((360,121),f'{roles[0].upper()}  vs  {roles[1].upper()}',font=f42,anchor='mm',fill='white')
    d.rounded_rectangle((X-6,Y-6,X+SIZE+6,Y+SIZE+6),8,fill=(83,91,115))
    for i in range(2):
        bx=60+340*i;d.text((bx,174),roles[i].upper(),font=f30,fill=colors[i]);d.text((bx,251),ROSTER[roles[i]]['ability'],font=f18,fill=(177,187,205))
    d.text((360,1110),'PICK YOUR SIDE',font=f24,anchor='mm',fill=(145,155,179));d.text((360,1155),f'BATTLE {seed:04d}',font=f18,anchor='mm',fill=(89,101,126))
    board=Image.new('RGB',(SIZE,SIZE),(21,26,40));g=ImageDraw.Draw(board)
    for q in range(50,SIZE,50):g.line((q,0,q,SIZE),fill=(27,33,48));g.line((0,q,SIZE,q),fill=(27,33,48))
    history=[deque(maxlen=16),deque(maxlen=16)];recent=deque();ei=0
    cues={'blade':'BLADE HIT','cut':'THORN CUT','shock':'SHOCKWAVE HIT','poison':'POISONED','latch':'LIFE DRAIN','clash':'DRAIN CLASH','shatter':'THORNS SHATTERED'}
    def frame(state,phase):
        nonlocal ei
        step,p,hp,hazards,latch,poison,angles=state;t=step/HZ;im=base.copy();d=ImageDraw.Draw(im);arena=board.copy();g=ImageDraw.Draw(arena)
        for i in range(2):
            bx=60+340*i;d.rounded_rectangle((bx,215,bx+260,237),11,fill=(41,48,66))
            if hp[i]>.15:d.rounded_rectangle((bx,215,bx+260*hp[i]/100,237),min(11,130*hp[i]/100),fill=colors[i])
            d.text((bx+260,183),str(math.ceil(hp[i])),font=f30,anchor='ra',fill=colors[i])
        for kind,owner,(x,y),axis,born,expiry in hazards:
            col=colors[owner]
            if kind=='wave':
                rr=(step-born)*330/HZ;fade=max(.1,1-(step-born)/(expiry-born));color=tuple(int(21+(v-21)*fade*.8) for v in col)
                if rr>0:g.ellipse((x-rr,y-rr,x+rr,y+rr),outline=color,width=4)
            else:
                nx,ny=(1 if x==0 else -1,0) if axis==0 else (0,1 if y==0 else -1);tx,ty=-ny,nx;col=tuple(round(v*min(1,max(.18,(expiry-step)/HZ/2))) for v in col)
                for offset in (-13,0,13):
                    cx,cy=x+tx*offset,y+ty*offset;length=27 if offset==0 else 18
                    g.polygon([(cx-tx*7,cy-ty*7),(cx+nx*length,cy+ny*length),(cx+tx*7,cy+ty*7)],fill=col)
        if phase=='fight':
            while ei<len(events) and events[ei][0]<=step:recent.append(events[ei]);ei+=1
            while recent and step-recent[0][0]>HZ*.65:recent.popleft()
            for i in range(2):history[i].append(p[i])
        for i in range(2):
            for j,(x,y) in enumerate(history[i]):
                frac=(j+1)/len(history[i]);rr=R*(.18+.62*frac);col=tuple(int(21+(z-21)*frac*.32) for z in colors[i]);g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=col)
        if latch:g.line((*p[0],*p[1]),fill=colors[latch[0]],width=11)
        for st,kind,side,px,py,amount in recent:
            if kind not in SOUNDS:continue
            age=(step-st)/HZ;count=10 if kind in ('blade','shock','poison','impact') else 5
            for j in range(count):
                a=2*math.pi*j/count+st*.13;dist=R+age*105;x=px+math.cos(a)*dist;y=py+math.sin(a)*dist;rad=max(1,4*(1-age*1.5));col=tuple(int(v*max(.15,1-age*1.5)) for v in colors[side]);g.ellipse((x-rad,y-rad,x+rad,y+rad),fill=col)
        for i,(x,y) in enumerate(p):
            col=colors[i];dark=tuple(round(v*.33) for v in col);role=roles[i];ang=math.atan2(p[1-i][1]-y,p[1-i][0]-x)
            if poison[i]:g.ellipse((x-R-7,y-R-7,x+R+7,y+R+7),outline=colors[1-i],width=3)
            if role=='Orbit':
                g.ellipse((x-56,y-56,x+56,y+56),outline=tuple(round(v*.4) for v in col),width=2)
                for a in (angles[i],angles[i]+math.pi):
                    bx=x+56*math.cos(a);by=y+56*math.sin(a)
                    g.line((x,y,bx,by),fill=tuple(round(v*.55) for v in col),width=3)
                    g.polygon([(bx+math.cos(a+k)*rad,by+math.sin(a+k)*rad) for k,rad in ((0,10),(math.pi/2,8),(math.pi,10),(-math.pi/2,8))],fill=col,outline='white')
            elif role=='Venom':
                for j in range(8):
                    a=j*math.pi/4+t*1.9;g.polygon([(x+math.cos(a+k)*rad,y+math.sin(a+k)*rad) for k,rad in ((-.24,R-3),(0,R+9),(.24,R-3))],fill=col)
            g.ellipse((x-R,y-R,x+R,y+R),fill=dark,outline=col,width=3);g.ellipse((x-12,y-15,x-3,y-6),fill=tuple(min(255,v+30) for v in col))
            if role=='Leech':
                for sign in (-1,1):g.polygon([(x+math.cos(ang+a*sign)*rad,y+math.sin(ang+a*sign)*rad) for a,rad in ((.48,R-5),(.28,R+12),(.08,R-5))],fill=(255,233,232))
            elif role=='Pulse':g.ellipse((x-15,y-15,x+15,y+15),outline=col,width=2);g.ellipse((x-5,y-5,x+5,y+5),fill=col)
            else:g.ellipse((x-7,y-7,x+7,y+7),fill=col)
        im.paste(arena,(X,Y));status='WHO WINS?' if phase=='intro' else ('DRAW' if r['winner'] is None else roles[r['winner']].upper()+' WINS') if phase=='outro' else 'LIFE DRAIN' if latch else 'OVERTIME' if t>=50 else '';color='white'
        if phase=='outro' and r['winner'] is not None:color=colors[r['winner']]
        if phase=='fight' and not latch:
            for st,kind,side,px,py,amount in reversed(recent):
                if kind in cues:status=cues[kind]+(f'  −{amount:g}' if amount else '');color=colors[side];break
        d.text((360,974),status,font=f56 if phase=='outro' else f30,anchor='mm',fill=color);d.text((360,1042),f'{t:04.1f}s',font=f30,anchor='mm',fill=(177,187,205))
        return im.tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        wav=pathlib.Path(tmp)/'sound.wav';audio(r,wav,len(frames)+INTRO+OUTRO)
        proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','-','-i',str(wav),'-c:v','libx264','-preset','ultrafast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',out],stdin=subprocess.PIPE)
        try:
            intro=frame(frames[0],'intro')
            for _ in range(INTRO):proc.stdin.write(intro)
            for state in frames:proc.stdin.write(frame(state,'fight'))
            end=frame(frames[-1],'outro')
            for _ in range(OUTRO):proc.stdin.write(end)
        finally:
            proc.stdin.close();assert proc.wait()==0
    print({k:r[k] for k in ('seed','roles','winner','hp','seconds','finished')})
if __name__=='__main__':render(int(sys.argv[1]),(sys.argv[2],sys.argv[3]),sys.argv[4])
