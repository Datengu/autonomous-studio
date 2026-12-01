"""Animated, vertical battle replay renderer."""
import json, math, subprocess, sys, tempfile, pathlib
from PIL import Image, ImageDraw, ImageFont
from audio import write_soundtrack
from timing import FPS, INTRO_FRAMES, IMPACT_FRAME, OUTRO_FRAMES, timeline
r=json.load(open(sys.argv[1])); out=sys.argv[2]
w,h=720,1280
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
f,b,s=font(30),font(44),font(20)
colors=['#65baff','#ff847e']
units={f'{side}:{i}':dict(u,maxhp=u['hp']) for side,t in enumerate(r['teams']) for i,u in enumerate(t)}
totals=[sum(u['hp'] for u in t) for t in r['teams']]
def pos(key):
    side,i=map(int,key.split(':'));return 175+370*side,340+225*i
def creature(d,x,y,u,color):
    d.ellipse((x-65,y+38,x+65,y+63),fill='#101725')
    if u['name']=='Guardian':
        d.polygon([(x-56,y-48),(x+56,y-48),(x+45,y+25),(x,y+57),(x-45,y+25)],fill=color,outline='#c8d9ed',width=3)
        d.polygon([(x-25,y-16),(x+25,y-16),(x,y+34)],fill='#24364b')
    elif u['name']=='Striker':
        d.polygon([(x,y-65),(x+63,y+30),(x+20,y+18),(x,y+48),(x-20,y+18),(x-63,y+30)],fill=color,outline='#c8d9ed',width=3)
        d.polygon([(x+6,y-34),(x-16,y+1),(x+3,y+1),(x-6,y+26),(x+24,y-12),(x+6,y-12)],fill='#24364b')
    else:
        d.rounded_rectangle((x-50,y-47,x+50,y+45),25,fill=color,outline='#c8d9ed',width=3)
        for q in (-1,1):d.ellipse((x+q*54-24,y-3,x+q*54+24,y+45),fill=color,outline='#24364b',width=3)
    for q in (-1,1):d.ellipse((x+q*17-5,y-27,x+q*17+5,y-17),fill='#172337')
    if not u['hp']:
        d.line((x-35,y-35,x+35,y+35),fill='#172337',width=8);d.line((x+35,y-35,x-35,y+35),fill='#172337',width=8)
audio_dir=tempfile.TemporaryDirectory()
audio_path=pathlib.Path(audio_dir.name)/'effects.wav'
write_soundtrack(r,audio_path)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(FPS),'-i','-','-i',str(audio_path),'-c:v','libx264','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',out],stdin=subprocess.PIPE)
def frame(e=None,t=0,phase='battle',beat=None,step=0):
    im=Image.new('RGB',(w,h),'#101725');d=ImageDraw.Draw(im)
    d.rounded_rectangle((20,225,700,1010),24,fill='#1b2a40',outline='#40536b',width=2)
    for y in (480,705):d.line((40,y,680,y),fill='#30435a',width=2)
    d.line((360,245,360,985),fill='#30435a',width=2)
    d.text((360,65),'TRIOMORPH TRIALS',font=b,anchor='mm',fill='white')
    d.text((360,115),'THREE CREATURES. ONE WINNER.',font=s,anchor='mm',fill='#a8bbd5')
    for side in (0,1):
        x=175+370*side;hp=sum(u['hp'] for k,u in units.items() if int(k[0])==side);color=colors[side]
        d.text((x,157),('BLUE','RED')[side],font=f,anchor='mm',fill=color)
        d.rectangle((x-130,180,x+130,196),fill='#26364c')
        if hp:d.rectangle((x-130,180,x-130+260*hp/totals[side],196),fill=color)
        d.text((x,210),f'{hp} HP',font=s,anchor='mm',fill=color)
    if e:
        ax,ay=pos(e['from']);tx,ty=pos(e['to']);q=min(1,step/IMPACT_FRAME);px=ax+(tx-ax)*q;py=ay+(ty-ay)*q
        d.line((ax,ay,tx,ty),fill='#58718d',width=3);d.ellipse((px-13,py-13,px+13,py+13),fill='#ffe5ad')
    for key,u in units.items():
        side=int(key[0]);x,y=pos(key);color=colors[side] if u['hp'] else '#555b66'
        if e and key==e['from']:x+=(1 if side==0 else -1)*30*math.sin(math.pi*t)
        if e and key==e['to'] and step>=IMPACT_FRAME:x+=9*math.sin(t*math.pi*5)*(1-t)
        creature(d,x,y,u,color)
        d.text((x,y+78),u['name'].upper(),font=s,anchor='mm',fill=color)
        d.rectangle((x-100,y+95,x+100,y+108),fill='#101725')
        if u['hp']:d.rectangle((x-100,y+95,x-100+200*u['hp']/u['maxhp'],y+108),fill=color)
        d.text((x,y+126),f"{u['hp']} / {u['maxhp']} HP",font=s,anchor='mm',fill='white')
        if e and key==e['to'] and step>=IMPACT_FRAME:
            progress=(step-IMPACT_FRAME)/max(1,beat['frames']-IMPACT_FRAME-1)
            for j in range(8):
                angle=j*math.pi/4;radius=48+progress*55;px=x+math.cos(angle)*radius;py=y+math.sin(angle)*radius
                d.ellipse((px-3,py-3,px+3,py+3),fill='#ffe5ad')
            d.text((x+(90 if side==0 else -90),y-20-40*progress),f"−{e['damage']}",font=b,anchor='mm',fill='#ffbd80',stroke_width=3,stroke_fill='#101725')
    msg=f"ROUND {e['round']+1}" if e else ('WHO WILL SURVIVE?' if phase=='intro' else r['winner'].upper()+' WINS')
    d.text((360,1080),msg,font=b,anchor='mm',fill='white')
    sub=units[e['from']]['name']+' attacks '+units[e['to']]['name'] if e else ('Pick your side' if phase=='intro' else f"{r['rounds']} rounds · {len(r['events'])} attacks")
    d.text((360,1140),sub,font=f,anchor='mm',fill='#a8bbd5')
    if beat and beat['cue'] and step>=IMPACT_FRAME:d.text((360,1190),beat['cue'],font=f,anchor='mm',fill='#ffbd80')
    d.text((360,1230),f"BATTLE #{r['seed']:04d}",font=s,anchor='mm',fill='#7891aa')
    return im.tobytes()
try:
    intro=frame(phase='intro')
    for _ in range(INTRO_FRAMES):p.stdin.write(intro)
    for e,beat in zip(r['events'],timeline(r)):
        for i in range(beat['frames']):
            if i==beat['impact']:units[e['to']]['hp']-=e['damage']
            p.stdin.write(frame(e,i/(beat['frames']-1),beat=beat,step=i))
    end=frame(phase='end')
    for _ in range(OUTRO_FRAMES):p.stdin.write(end)
finally:
    p.stdin.close()
    status=p.wait();audio_dir.cleanup()
    if status!=0:raise RuntimeError('FFmpeg failed')
assert all(units[u['id']]['hp']==u['hp'] for u in r['units'])
print('PASS: rendered replay; final HP matches engine')
