"""Synchronized visual geometry comparison at equal display arena widths."""
import math, subprocess, sys
from collections import deque
from PIL import Image, ImageDraw, ImageFont
from arena import ROSTER, simulate, HZ
from size_study import RATIOS
W,H=1080,1240; BOX=490; FPS=60
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n):return ImageFont.truetype(FONT,n)
F_TITLE,F_LABEL,F_SMALL=font(37),font(27),font(20)
def compare(seed,roles,out,size=600,seconds=20):
    runs=[simulate(seed,roles,True,size=size,radius=size*ratio/2) for ratio in RATIOS]
    colors=[ROSTER[k]['color'] for k in roles];scale=BOX/size
    base=Image.new('RGB',(W,H),(8,10,16));d=ImageDraw.Draw(base)
    d.text((W/2,27),f'{roles[0].upper()}  ×  {roles[1].upper()}',font=F_TITLE,anchor='mt',fill='white')
    d.text((W/2,75),f'SAME SEED {seed}  •  ARENA {size}  •  REAL TIME',font=F_SMALL,anchor='mt',fill=(157,165,186))
    for i,ratio in enumerate(RATIOS):
        x=30+(i%2)*530;y=141+(i//2)*545
        d.text((x+BOX/2,y-9),f'{ratio*100:.1f}%  DIAMETER',font=F_LABEL,anchor='mb',fill='white')
        d.rectangle((x-2,y-2,x+BOX+1,y+BOX+1),fill=(100,113,138))
    fonts=[font(max(15,round(BOX*r*.47))) for r in RATIOS]
    trails=[[deque(maxlen=10),deque(maxlen=10)] for _ in runs]
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','ultrafast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
    try:
        for frame in range(round(seconds*FPS)):
            im=base.copy();d=ImageDraw.Draw(im)
            for i,(r,ratio) in enumerate(zip(runs,RATIOS)):
                x0=30+i%2*530;y0=141+i//2*545;radius=size*ratio/2;rr=radius*scale
                step,p,hp,hazards,latch,poison,angles=r['frames'][min(frame,len(r['frames'])-1)]
                board=Image.new('RGB',(BOX,BOX),(13,16,24));g=ImageDraw.Draw(board)
                for kind,owner,(x,y),axis,born,expiry in hazards:
                    x*=scale;y*=scale;c=colors[owner]
                    if kind=='wave':
                        w=(step-born)*330/HZ*scale
                        if w>0:g.ellipse((x-w,y-w,x+w,y+w),outline=tuple(round(v*.55) for v in c),width=3)
                    else:
                        nx,ny=(1 if x==0 else -1,0) if axis==0 else (0,1 if y==0 else -1);tx,ty=-ny,nx
                        for offset in (-13,0,13):
                            cx=x+tx*offset*scale;cy=y+ty*offset*scale;h=(27 if offset==0 else 18)*scale;w=7*scale
                            g.polygon([(cx-tx*w,cy-ty*w),(cx+nx*h,cy+ny*h),(cx+tx*w,cy+ty*w)],fill=c)
                for j,(x,y) in enumerate(p):
                    x*=scale;y*=scale;trail=trails[i][j];trail.append((x,y));c=colors[j]
                    for k,(a,b) in enumerate(trail):
                        f=(k+1)/len(trail);rad=rr*(.15+.5*f);g.ellipse((a-rad,b-rad,a+rad,b+rad),fill=tuple(round(v*.26*f+10) for v in c))
                if latch:g.line(tuple(z*scale for point in p for z in point),fill=colors[latch[0]],width=9)
                for j,(x,y) in enumerate(p):
                    x*=scale;y*=scale;c=colors[j];role=roles[j];a=math.atan2(p[1-j][1]-p[j][1],p[1-j][0]-p[j][0])
                    if poison[j]:g.ellipse((x-rr-5,y-rr-5,x+rr+5,y+rr+5),outline=colors[1-j],width=2)
                    if role=='Orbit':
                        reach=(radius+31)*scale
                        g.ellipse((x-reach,y-reach,x+reach,y+reach),outline=tuple(round(v*.4) for v in c),width=2)
                        for theta in (angles[j],angles[j]+math.pi):
                            bx=x+reach*math.cos(theta);by=y+reach*math.sin(theta);g.line((x,y,bx,by),fill=c,width=2);g.ellipse((bx-6,by-6,bx+6,by+6),fill=c,outline='white')
                    if role=='Venom':
                        for k in range(8):
                            theta=k*math.pi/4+step/HZ*1.9
                            g.polygon([(x+math.cos(theta+b)*rad,y+math.sin(theta+b)*rad) for b,rad in ((-.24,rr-2),(0,rr+7),(.24,rr-2))],fill=c)
                    g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=tuple(round(v*.65) for v in c),outline=c,width=3)
                    if role=='Leech':
                        for sign in (-1,1):g.polygon([(x+math.cos(a+b*sign)*rad,y+math.sin(a+b*sign)*rad) for b,rad in ((.48,rr-3),(.28,rr+10),(.08,rr-3))],fill=(255,233,232))
                    g.text((x,y),str(math.ceil(hp[j])),font=fonts[i],anchor='mm',fill='white',stroke_width=1,stroke_fill=(8,10,16))
                if frame>=len(r['frames']):
                    g.text((BOX/2,BOX/2),('DRAW' if r['winner'] is None else roles[r['winner']].upper()+' WINS'),font=F_LABEL,anchor='mm',fill='white',stroke_width=3,stroke_fill=(8,10,16))
                im.paste(board,(x0,y0))
            d.text((W/2,1212),f'{frame/FPS:04.1f}s  •  NO SPEED OR DAMAGE CHANGES',font=F_SMALL,anchor='mm',fill=(157,165,186));proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close();assert proc.wait()==0
    print([(round(r['seconds'],2),r['winner']) for r in runs])
if __name__=='__main__':compare(int(sys.argv[1]),(sys.argv[2],sys.argv[3]),sys.argv[4])
