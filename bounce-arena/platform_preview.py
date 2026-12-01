"""Private TikTok-style UI preview. Never overlays the production file in place."""
import argparse, math, subprocess, tempfile, json
from scaled_draw import ScaledDraw
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from arena import simulate
from thorns import PRODUCTION
W,H=720,1280
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
# Conservative approximate UI bounds based on the owner-provided reference.
# Screen layouts vary; these are not TikTok's official safe-zone specs.
CONTROLS=((632,570,718,654),(634,680,718,761),(634,785,718,865),(634,890,718,970),(634,995,718,1075))

def overlay(path,scale=1.):
    im=Image.new('RGBA',(round(W*scale),round(H*scale)));d=ScaledDraw(im,scale)
    def txt(x,y,s,n=22,b=False,anchor='mm',fill=(248,248,250,255)):
        d.text((x,y),s,font=ImageFont.truetype(BOLD if b else FONT,n),anchor=anchor,fill=fill,stroke_width=1,stroke_fill=(0,0,0,190))
    white=(247,247,250,255);gray=(166,170,181,255);pink=(255,64,108,255)
    d.rectangle((0,0,W,80),fill=(0,0,0,105));txt(28,25,'07:16',20,True,'lm');txt(690,25,'100%',18,True,'rm')
    txt(35,73,'LIVE',20,True,'lm');txt(170,73,'Friends',23,fill=gray);txt(325,73,'Following',23,fill=gray);txt(480,73,'For You',23,True);d.line((450,95,510,95),fill=white,width=3)
    d.ellipse((659,60,683,84),outline=white,width=3);d.line((680,81,691,92),fill=white,width=3)
    d.rounded_rectangle((16,111,186,142),radius=6,fill=(0,0,0,180));txt(101,126,'MOCK UI PREVIEW',14,True)
    cx=674
    d.ellipse((cx-32,580,cx+32,644),fill=(46,50,64,255),outline=white,width=2);txt(cx,612,'BA',23,True)
    d.ellipse((cx-13,631,cx+13,657),fill=pink);txt(cx,644,'+',23,True)
    # Heart, comment bubble, bookmark, share arrow; figures are explicit placeholders.
    d.ellipse((cx-28,683,cx+2,715),fill=white);d.ellipse((cx-2,683,cx+28,715),fill=white);d.polygon(((cx-28,702),(cx+28,702),(cx,734)),fill=white);txt(cx,748,'—',18)
    d.ellipse((cx-27,786,cx+27,829),fill=white);d.polygon(((cx-15,817),(cx-19,835),(cx+1,822)),fill=white)
    for x in (-10,0,10):d.ellipse((cx+x-2,805,cx+x+2,809),fill=(0,0,0,255))
    txt(cx,850,'—',18)
    d.rounded_rectangle((cx-19,891,cx+19,939),radius=4,fill=white);d.polygon(((cx-19,940),(cx,926),(cx+19,940)),fill=(0,0,0,255));txt(cx,954,'—',18)
    d.polygon(((cx-30,1027),(cx-12,1008),(cx+5,1008),(cx+5,993),(cx+30,1018),(cx+5,1042),(cx+5,1028),(cx-10,1028),(cx-30,1044)),fill=white);txt(cx,1060,'—',18)
    d.rectangle((0,1095,720,1208),fill=(0,0,0,105));txt(20,1120,'@bouncearena · placeholder',22,True,'lm');txt(20,1153,'Who are you backing?',21,False,'lm');txt(20,1182,'Original sound · simulation',17,False,'lm',gray)
    d.rectangle((0,1208,720,1280),fill=(0,0,0,250));d.line((0,1208,720,1208),fill=(80,80,86,255),width=1)
    for x,s in ((65,'Home'),(207,'Friends'),(515,'Inbox'),(652,'Profile')):txt(x,1250,s,20,s=='Home')
    d.rounded_rectangle((331,1225,389,1264),radius=8,fill=white);d.line((346,1245,374,1245),fill=(0,0,0,255),width=3);d.line((360,1232,360,1258),fill=(0,0,0,255),width=3)
    im.save(path)

def preview(src,out,*,shift=0):
    src,out=Path(src),Path(out)
    if src.resolve()==out.resolve():raise ValueError('preview cannot overwrite source')
    if out.exists():raise FileExistsError(out)
    if shift not in (0,32):raise ValueError('expected 0 or 32 pixel shift')
    with tempfile.TemporaryDirectory() as tmp:
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(src)]))['streams'][0]
        w,h=info['width'],info['height'];scale=w/W
        if h!=round(H*scale):raise ValueError('expected 9:16 source')
        mask=Path(tmp)/'mock.png';overlay(mask,scale)
        offset=round(shift*scale);pre=f'crop={w-offset}:{h}:{offset}:0,pad={w}:{h}:0:0x07090e,' if shift else ''
        subprocess.run(['ffmpeg','-y','-v','error','-i',str(src),'-i',str(mask),'-filter_complex_threads','2','-filter_complex',f'[0:v]{pre}format=rgba[base];[base][1:v]overlay=0:0:format=auto,format=yuv420p[v]','-map','[v]','-map','0:a?','-c:v','libx264','-threads','2','-preset','fast','-crf','16','-c:a','copy','-movflags','+faststart',str(out)],check=True)

def audit(seed,roles,display,left):
    r=simulate(seed,roles,True,size=500,radius=42.5,thorn_rules=PRODUCTION);scale=display/500;rr=42.5*scale
    def overlap(x,y,hx,hy):return any(x+hx>=a and x-hx<=c and y+hy>=b and y-hy<=d for a,b,c,d in CONTROLS)
    body=health=0
    for state in r['frames']:
        pts=[(left+x*scale,310+y*scale) for x,y in state[1]]
        body+=any(overlap(x,y,rr,rr) for x,y in pts)
        health+=any(overlap(x,y,25*scale,22*scale) for x,y in pts)
    n=len(r['frames']);return dict(display=display,left=left,frames=n,body_overlap_frames=body,health_overlap_frames=health,body_overlap_pct=round(100*body/n,2),health_overlap_pct=round(100*health/n,2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--shift',type=int,default=0);a=p.parse_args();preview(a.source,a.output,shift=a.shift)
