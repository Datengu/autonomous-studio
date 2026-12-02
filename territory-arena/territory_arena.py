"""TinkerTempo Territory Arena. Deterministic 2-D territory simulation + MP4 renderer.
Run: python territory_arena.py --seed 42 --out match.mp4
Dependencies: numpy, opencv-python, Pillow, ffmpeg. No network or external assets.
"""
import argparse, hashlib, json, math, subprocess, tempfile, wave
from functools import lru_cache
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from audio_v1 import audio, VERSION as AUDIO_VERSION

GRID=540; R=GRID/2-1; BALL=12.; BRUSH=29.; SPEED=235.; DT=1/240
CX=GRID/2-.5
YY,XX=np.ogrid[:GRID,:GRID]
MASK=(XX-CX)**2+(YY-CX)**2<=R**2
AREA=int(MASK.sum())
FPS=30; W,H=1080,1920; D=810; X=(W-D)//2; Y=510
COLORS=np.array([[180,28,66],[30,82,171]],dtype=np.uint8)
BRIGHT=[(255,66,110),(64,174,255)]

class Game:
    def __init__(self,seed):
        self.rng=np.random.default_rng(seed); self.grid=np.broadcast_to((np.arange(GRID)>=GRID//2).astype(np.uint8),(GRID,GRID)).copy(); self.p=np.array([[CX-23,CX+43],[CX+23,CX-43]],float)
        # Different initial headings, same speed and ball/brush size.
        a=self.rng.uniform(-.9,.9); b=self.rng.uniform(-.9,.9)
        self.v=SPEED*np.array([[math.cos(a),math.sin(a)],[-math.cos(b),math.sin(b)]])
        self.events=[]; self.t=0.; self.cool=np.zeros(2); self.contacts=[0,0]; self.wall=[0,0]; self.ball_contacts=0
        self.order=0
    def paint(self,i,p):
        x,y=p; x0=max(0,int(x-BRUSH-1)); x1=min(GRID,int(x+BRUSH+2)); y0=max(0,int(y-BRUSH-1)); y1=min(GRID,int(y+BRUSH+2));
        mask=((XX[:,x0:x1]-x)**2+(YY[y0:y1,:]-y)**2<=BRUSH**2)&MASK[y0:y1,x0:x1]
        tile=self.grid[y0:y1,x0:x1]; changed=int(np.count_nonzero(mask&(tile!=i))); tile[mask]=i; return changed
    def score(self):
        return int(np.count_nonzero(self.grid[MASK]==0))
    def step(self):
        self.t+=DT; self.cool=np.maximum(0,self.cool-DT)
        for i in (self.order,1-self.order):
            p=self.p[i]; v=self.v[i]; q=p+v*DT; c=q-CX; d=np.linalg.norm(c)
            if d>R-BALL:
                n=c/d; q=CX+n*(R-BALL-0.02)
                if np.dot(v,n)>0:
                    self.v[i]=v-2*np.dot(v,n)*n; v=self.v[i]; self.wall[i]+=1; self.events.append((self.t,i,'wall',0))
            # Probe front semicircle. Contact with opposing territory captures a patch,
            # then reflects off estimated local boundary. This is a game rule, not a real material.
            u=v/SPEED; side=np.array([-u[1],u[0]])
            angles=np.linspace(-1.15,1.15,9); dirs=np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*side
            probe=q+BALL*dirs; ix=np.clip(np.rint(probe[:,0]).astype(int),0,GRID-1); iy=np.clip(np.rint(probe[:,1]).astype(int),0,GRID-1)
            hit=MASK[iy,ix]&(self.grid[iy,ix]!=i)
            center_enemy=self.grid[int(np.clip(round(q[1]),0,GRID-1)),int(np.clip(round(q[0]),0,GRID-1))]!=i
            if (hit.any() or center_enemy) and self.cool[i]<=0:
                contact=dirs[hit].mean(axis=0) if hit.any() else u
                n=contact/max(1e-9,np.linalg.norm(contact))
                # Paint centred on the contact point rather than across the whole path.
                changed=self.paint(i,q+n*BALL*.65)
                if changed:
                    vn=np.dot(v,n); self.v[i]=v-2*max(0,vn)*n
                    self.v[i]*=SPEED/np.linalg.norm(self.v[i]); self.cool[i]=.035
                    self.contacts[i]+=1; self.events.append((self.t,i,'capture',changed))
            self.p[i]=q
        self.order=1-self.order
        # Equal-mass elastic sphere collision in the plane.
        delta=self.p[1]-self.p[0]; d=np.linalg.norm(delta)
        if d<2*BALL and d>1e-8:
            n=delta/d; correction=n*(2*BALL-d+0.002)/2; self.p[0]-=correction; self.p[1]+=correction
            closing=np.dot(self.v[0]-self.v[1],n)
            if closing>0:
                self.v[0]-=closing*n; self.v[1]+=closing*n
                # Re-normalize to constant gameplay speed after elastic impulse.
                for i in range(2):
                    norm=np.linalg.norm(self.v[i]); self.v[i]=self.v[i]*SPEED/norm if norm>1e-8 else (n*SPEED*(2*i-1))
                self.ball_contacts+=1; self.events.append((self.t,0,'ball',0))
        for i in range(2):
            c=self.p[i]-CX; d=np.linalg.norm(c)
            if d>R-BALL: self.p[i]=CX+c/d*(R-BALL-.02)
        # Only capture events change territory; the cooldown prevents repeated bounce chatter.

FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
MONO='/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
@lru_cache(maxsize=32)
def font(n,mono=False): return ImageFont.truetype(MONO if mono else FONT,n)
def text(img,xy,s,f,c):
    draw=ImageDraw.Draw(img); draw.text(xy,s,font=f,fill=c,anchor='mm',stroke_width=0)

# Static composition. Arena centred with generous phone crop margin (135px per side).
base=Image.new('RGB',(W,H),(7,9,14)); d=ImageDraw.Draw(base)
text(base,(W//2,183),'TERRITORY DUEL',font(31),(132,146,166))
text(base,(W//2,260),'RED  vs  BLUE',font(57),(242,245,250))
text(base,(W//2,1422),'MOST TERRITORY WINS',font(35),(228,234,244))
text(base,(W//2,1480),'PICK YOUR SIDE',font(27),(136,151,173))
base_arr=np.array(base)
# Antialiased round alpha mask and border at actual output resolution.
oy,ox=np.ogrid[:D,:D]; dist=np.sqrt((ox-(D-1)/2)**2+(oy-(D-1)/2)**2)
alpha=np.clip(D/2-dist,0,1).astype(np.float32)[...,None]
border=np.clip(D/2-dist,0,1)*np.clip(dist-(D/2-4),0,1)
base_roi=base_arr[Y:Y+D,X:X+D].copy()

def render_frame(g,red,remaining,final=False):
    f=base_arr.copy(); key=sum(g.contacts)
    if getattr(g,"_cached_key",None)!=key:
        board=cv2.resize(COLORS[g.grid],(D,D),interpolation=cv2.INTER_LINEAR)
        roi=np.uint8(board*alpha+base_roi*(1-alpha)); g._cached_board=np.uint8(roi*(1-border[...,None])+np.array([235,240,249])*border[...,None]); g._cached_key=key
    roi=g._cached_board.copy()
    # Spherical markers with bright fill, contrast outline, highlight. Pure game rendering.
    for i,(px,py) in enumerate(g.p):
        x=int(px*D/GRID); y=int(py*D/GRID); r=round(BALL*D/GRID)
        cv2.circle(roi,(x+2,y+3),r+3,(18,22,28),-1,cv2.LINE_AA)
        cv2.circle(roi,(x,y),r+2,(242,246,251),-1,cv2.LINE_AA)
        cv2.circle(roi,(x,y),r-1,BRIGHT[i],-1,cv2.LINE_AA)
        cv2.circle(roi,(x-5,y-5),3,(255,218,230) if i==0 else (210,239,255),-1,cv2.LINE_AA)
    f[Y:Y+D,X:X+D]=roi
    # Render changing text in a small region only.
    p=red*100/AREA; hud_key=(red,remaining)
    if getattr(g,"_hud_key",None)!=hud_key:
        hud=Image.fromarray(f[310:500].copy())
        text(hud,(320,49),f'{p:.1f}%',font(66,True),BRIGHT[0]); text(hud,(760,49),f'{100-p:.1f}%',font(66,True),BRIGHT[1]);
        m,s=divmod(max(0,remaining),60); text(hud,(540,141),f'{m}:{s:02d}',font(52,True),(244,246,251)); g._hud=np.array(hud); g._hud_key=hud_key
    f[310:500]=g._hud
    if final:
        strip=Image.new('RGB',(W,195),(7,9,14)); winner=0 if red>AREA/2 else 1
        text(strip,(540,58),'DRAW' if 2*red==AREA else ('RED WINS' if winner==0 else 'BLUE WINS'),font(69),BRIGHT[winner] if 2*red!=AREA else (245,245,245))
        text(strip,(540,135),f'{max(p,100-p):.1f}% OF THE ARENA',font(31),(234,240,250)); f[1360:1555]=np.array(strip)
    return f

def run_sim(seed,seconds=60):
    g=Game(seed); history=[g.score()]
    for f in range(seconds*FPS):
        for _ in range(8):g.step()
        if f%FPS==FPS-1: history.append(g.score())
        assert np.max(np.linalg.norm(g.p-CX,axis=1))<=R-BALL+1e-5
        assert np.allclose(np.linalg.norm(g.v,axis=1),SPEED,atol=1e-7)
    return g,history

def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=42);p.add_argument('--seconds',type=int,default=60);p.add_argument('--out',type=Path,default=Path('territory_duel.mp4'));p.add_argument('--test',action='store_true');p.add_argument('--preview',action='store_true');args=p.parse_args()
    if args.test:
        for seed in [args.seed,args.seed+1,args.seed+2]:
            g,h=run_sim(seed,args.seconds); g2,h2=run_sim(seed,args.seconds); assert h==h2 and np.array_equal(g.grid,g2.grid) and np.array_equal(g.p,g2.p); assert h[0]*2==AREA and min(g.contacts)>0; print(seed,'red range',round(min(h)*100/AREA,1),round(max(h)*100/AREA,1),'final',round(h[-1]*100/AREA,1),'captures',g.contacts,'wall',g.wall,flush=True)
        return
    g=Game(args.seed); args.out.parent.mkdir(parents=True,exist_ok=True)
    if args.preview:
        for f in [0,10,30]:
            while g.t<f-1e-8:g.step()
            Image.fromarray(render_frame(g,g.score(),args.seconds-f)).save(args.out.parent/f'preview_{f:02d}.png')
        return
    with tempfile.TemporaryDirectory() as tmp:
        video=Path(tmp)/'silent.mp4'; wav=Path(tmp)/'sound.wav'
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',str(video)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE); history=[]
        try:
            for f in range(args.seconds*FPS):
                red=g.score(); remaining=args.seconds-f//FPS
                frame=render_frame(g,red,remaining); proc.stdin.write(frame.tobytes())
                if f%(10*FPS)==0: print('Rendered',f//FPS,'seconds',flush=True); Image.fromarray(frame).save(args.out.parent/f'frame_{f//FPS:02d}.png')
                if f%FPS==0:history.append(red)
                for _ in range(8):g.step()
            red=g.score(); history.append(red); final=render_frame(g,red,0,True); Image.fromarray(final).save(args.out.parent/'final.png'); data=final.tobytes()
            for _ in range(3*FPS):proc.stdin.write(data)
        finally:proc.stdin.close(); code=proc.wait()
        if code:raise RuntimeError(f'encoder exited {code}')
        audio(g.events,wav,args.seconds+3)
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(video),'-i',str(wav),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(args.out)],check=True)
    manifest=dict(audio_version=AUDIO_VERSION,seed=args.seed,duration=args.seconds+3,red_percent=red*100/AREA,blue_percent=100-red*100/AREA,captures=g.contacts,wall_contacts=g.wall,ball_contacts=g.ball_contacts,red_pixel_counts=history,area_pixels=AREA,sha256=hashlib.file_digest(args.out.open('rb'),'sha256').hexdigest())
    args.out.with_suffix('.json').write_text(json.dumps(manifest,indent=2)); print(json.dumps(manifest),flush=True)
if __name__=='__main__': main()
