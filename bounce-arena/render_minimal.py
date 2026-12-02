"""Portrait replay renderer for the expandable physics arena."""
import math, sys, subprocess, tempfile, wave, pathlib
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scaled_draw import ScaledDraw
from export_quality import PROFILES,layout,compose_frame,encoding_args
from video_presentation import PRESENTATIONS,timing,palette,fit_font,bright,body_color,flame,hit_sparks
from balance import BALANCES,V12
from contact import MOTIONS,CORRECTED
from arena import simulate, ROSTER, SIZE, R, HZ, FUSE_RADIUS
from thorns import LEGACY, PRODUCTION, triangle
from advanced import BALL_R,ECHO_R,SILK_WIDTH
from special import BOOM_R,MINI_R
from final_roster import ROSTER as FINAL_ROSTER
from final_visuals import HAZARDS as FINAL_HAZARDS,draw_hazard as draw_final_hazard,draw_body as draw_final_body
from win_chances import chances,draw_chances,upset_label
from victory_finish import terminal_velocity,ending,draw_burst
from cup_presentation import progression,draw_progress,GOLD
from expansion import EMBER_RADIUS, MINE_RADIUS, MINE_ARM, RICO_MAX
W,H=720,1280; Y=310; FPS=60; INTRO=90; OUTRO=150
SAFE_DISPLAY=540
# Protect the full border against centre-cropped 9:20 portrait playback.
# Include an extra 8 logical pixels beyond the theoretical crop boundary.
SAFE_INSET=math.ceil((W-H*9/20)/2)+8

def safe_geometry(display=SAFE_DISPLAY,left=None):
    display=int(display)
    x=(W-display)//2 if left is None else int(left)
    if not (400<=display<=660 and x-3>=SAFE_INSET and x+display+3<=W-SAFE_INSET):
        raise ValueError(f'unsafe portrait geometry: display={display}, left={x}; require both border edges inside {SAFE_INSET}px inset')
    return display,x,x+display//2

FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f18,f24,f30,f42,f56=[ImageFont.truetype(FONT,n) for n in (18,24,30,42,56)]
SOUNDS={'bounce':(270,120,.08,.22,.08),'impact':(150,48,.18,.5,.25),'latch':(520,110,.25,.4,.1),'poison':(770,170,.3,.42,.5),'release':(240,500,.12,.25,0),'blade':(980,360,.18,.5,.5),'cut':(1100,800,.09,.3,.6),'wave':(150,290,.22,.23,.08),'shock':(310,65,.25,.6,.18),'clash':(180,70,.19,.48,.4),'shatter':(840,250,.15,.34,.72),'burn':(620,210,.20,.34,.6),'mine':(500,640,.09,.18,.03),'blast':(100,35,.28,.62,.68),'ram':(160,45,.22,.62,.3),'charge':(370,700,.09,.12,.05),'discharge':(720,160,.16,.24,.23),'shot':(830,500,.07,.13,.18),'shot_hit':(510,230,.12,.33,.35),'fuse':(115,38,.38,.58,.65),'flail_hit':(210,70,.20,.45,.42),'echo_hit':(670,310,.23,.38,.08),'weave':(1000,1350,.07,.12,.05),'silk_break':(1250,360,.12,.28,.27),'throw':(580,970,.13,.20,.06),'return':(880,480,.13,.17,.05),'catch':(480,760,.08,.13,.03),'boom_hit':(1000,250,.16,.42,.30),'split':(320,790,.14,.24,.08),'mini_hit':(420,190,.14,.36,.14)}
SOUNDS.update({'magnet':(190,470,.19,.24,.10),'magnet_hit':(440,95,.22,.44,.20),'star':(810,1240,.09,.18,.06),'star_hit':(1100,480,.15,.38,.16),'thrust':(520,880,.10,.22,.10),'lance_hit':(890,220,.18,.46,.22),'prism':(340,960,.20,.18,.03),'prism_hit':(920,310,.19,.42,.12),'deploy':(300,630,.13,.19,.08),'turret_shot':(710,450,.09,.21,.16)})
FINISH_SOUNDS={'finish_burst':(360,65,.21,.36,.48),'finish_win':(440,660,.19,.24,.04),'finish_tail':(660,880,.28,.22,.02),'finish_upset':(660,1100,.36,.28,.05),'finish_bounce':(270,120,.08,.13,.08),'finish_champion':(880,1320,.48,.25,.02)}
def audio(r,path,nframes,size=SIZE,*,intro_frames=INTRO,finish_cues=()):
    sr=48000;a=np.zeros((nframes*800,2),np.float32);rng=np.random.default_rng(r['seed'])
    for st,kind,side,x,y,amount in r['events']:
        if kind not in SOUNDS:continue
        f0,f1,dur,amp,noise=SOUNDS[kind];t=np.arange(round(dur*sr))/sr
        z=(np.sin(2*np.pi*(f0*t+(f1-f0)*t*t/(2*dur)))*(1-noise)+rng.uniform(-1,1,len(t))*noise)*np.minimum(1,t/.003)*np.exp(-5*t/dur)*amp
        pos=round((intro_frames/FPS+st/HZ)*sr);pan=(x/size-.5)*1.4;n=min(len(z),len(a)-pos)
        if n>0:a[pos:pos+n]+=z[:n,None]*np.array([math.sqrt((1-pan)/2),math.sqrt((1+pan)/2)])
    a*=min(2,.84/max(.001,float(np.max(np.abs(a)))))
    # Separate mix leaves the original combat normalization and random stream untouched.
    for frame_index,kind,x in finish_cues:
        f0,f1,dur,amp,noise=FINISH_SOUNDS[kind];t=np.arange(round(dur*sr))/sr
        z=(np.sin(2*np.pi*(f0*t+(f1-f0)*t*t/(2*dur)))*(1-noise)+rng.uniform(-1,1,len(t))*noise)*np.minimum(1,t/.003)*np.exp(-5*t/dur)*amp
        pos=frame_index*800;pan=(x/size-.5)*1.4;n=min(len(z),len(a)-pos)
        if n>0:
            segment=a[pos:pos+n];extra=z[:n,None]*np.array([math.sqrt((1-pan)/2),math.sqrt((1+pan)/2)])
            segment+=np.clip(extra,-.92-segment,.92-segment)
    with wave.open(str(path),'wb') as w:w.setparams((2,2,sr,0,'NONE','not compressed'));w.writeframes((a*32767).astype('<i2').tobytes())
def render(seed,roles,out,size=SIZE,radius=R,*,thorn_rules=LEGACY,anti_stagnation=True,display=SAFE_DISPLAY,left=None,quality="production",balance=V12,motion=CORRECTED,chapter=None,final_chapter=False,presentation="classic",outro_label=None,win_chances=False,animated_finish=True,cup=None):
    intro_frames,outro_frames=timing(presentation);vivid=presentation=="vivid"
    if cup is not None:
        progression(cup,roles)
        if not vivid or final_chapter!=(len(cup[1])==2):raise ValueError('invalid cup presentation')
        if final_chapter:outro_frames=180
    SIZE,R=size,radius
    DISPLAY,X,CX=safe_geometry(display,left)
    status_y=Y+DISPLAY+64
    detail_y=status_y+68
    if quality not in PROFILES:raise ValueError("invalid quality")
    profile,(width,height),canvas_size,board_px,raster_px=layout(quality,W,H,DISPLAY,SIZE)
    scale=profile.ui_scale
    master=quality=="master"
    board_scale=raster_px/SIZE
    hpfont=ImageFont.truetype(FONT,max(16,round(R*.96)))
    if vivid:
        hpfont=fit_font(FONT,"100",R*1.62,start=max(16,round(R*1.24)))
        hpfont_short=fit_font(FONT,"99",R*1.62,start=max(16,round(R*1.24)))
    counts=chances(roles,size=size,radius=radius,balance=balance,motion=motion,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation) if win_chances else None
    r=simulate(seed,roles,True,size=size,radius=radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,balance=balance,motion=motion);frames=r['frames'];events=r['events'];colors=[ROSTER[k]['color'] for k in roles]
    animate=animated_finish and r['finished'] and r['winner'] is not None
    upset=upset_label(counts,r['winner']) if counts else None
    finish,ending_cues=([],[])
    if animate:
        velocity=terminal_velocity(r,size=size,radius=radius,thorn_rules=thorn_rules,anti_stagnation=anti_stagnation,balance=balance,motion=motion)
        finish,ending_cues=ending(r,velocity,size,radius,outro_frames,FPS,bool(upset))
    if animate and cup is not None and final_chapter:ending_cues.append((round(.46*FPS),'finish_champion',size/2))
    finish_cues=[(intro_frames+len(frames)+i,k,x) for i,k,x in ending_cues]
    if roles[0]==roles[1]:colors=[(255,100,130),(65,196,255)]
    if vivid:colors=palette(roles,colors)
    base=Image.new('RGB',canvas_size,(2,3,5) if vivid else (7,9,14));d=ScaledDraw(base,scale)
    if outro_label is not None and (not isinstance(outro_label,str) or not 1<=len(outro_label)<=40):raise ValueError('invalid outro label')
    if chapter is not None and (not isinstance(chapter,str) or not 1<=len(chapter)<=36):raise ValueError('invalid chapter label')
    if vivid:
        d.text((CX,174 if cup is not None else 158),chapter or 'BOUNCE ARENA',font=f18,anchor='mm',fill=(170,181,195))
        for i,role in enumerate(roles):
            x=X+DISPLAY*(.25+.5*i);label=role.upper();font=fit_font(FONT,label,DISPLAY*.43,start=57)
            d.text((x,213),label,font=font,anchor='mm',fill=colors[i])
            ability=ROSTER[role]['ability'];d.text((x,247 if counts else 263),ability,font=fit_font(FONT,ability,DISPLAY*.44,start=22),anchor='mm',fill=bright(colors[i],.35))
        d.text((CX,213),'VS',font=f24,anchor='mm',fill='white')
    else:
        d.text((CX,180),chapter or 'BOUNCE ARENA',font=f18,anchor='mm',fill=(130,140,160))
        d.text((CX-20,235),roles[0].upper(),font=fit_font(FONT,roles[0].upper(),DISPLAY//2-24,start=42),anchor='rm',fill=colors[0]);d.text((CX,235),'×',font=f30,anchor='mm',fill='white');d.text((CX+20,235),roles[1].upper(),font=fit_font(FONT,roles[1].upper(),DISPLAY//2-24,start=42),anchor='lm',fill=colors[1])
    if cup is not None:draw_progress(d,cup,roles,None,X,DISPLAY,FONT)
    if counts:draw_chances(d,counts,colors,X,CX,DISPLAY,FONT,fit_font)
    d.rounded_rectangle((X-3,Y-3,X+DISPLAY+3,Y+DISPLAY+3),4,fill=GOLD if cup is not None and final_chapter else (225,232,241) if vivid else (105,115,135))
    board=Image.new('RGB',(raster_px,raster_px),(5,7,11) if vivid else (12,15,22))
    history=[deque(maxlen=20 if vivid else 16),deque(maxlen=20 if vivid else 16)];recent=deque();ei=0
    cues={'blade':'BLADE HIT','cut':'THORN CUT','shock':'SHOCKWAVE HIT','poison':'POISONED','latch':'LIFE DRAIN','clash':'DRAIN CLASH','shatter':'THORNS SHATTERED','burn':'BURN','blast':'MINE HIT','ram':'RAM HIT','discharge':'CHARGE BROKEN','shot_hit':'PROJECTILE HIT','fuse_hit':'BLAST HIT','flail_hit':'CHAIN STRIKE','echo_hit':'ECHO HIT','silk_hit':'SILK SNARE','boom_hit':'BLADE HIT','mini_hit':'MINI-BALL HIT','magnet_hit':'MAGNETIC PULL','star_hit':'STAR LINK HIT','lance_hit':'SPEAR HIT','prism_hit':'LASER HIT'}
    def frame(state,phase,finish_age=None,velocity=None):
        nonlocal ei
        step,p,hp,hazards,latch,poison,angles=state;t=step/HZ;im=base.copy();d=ScaledDraw(im,scale);arena=board.copy();g=ScaledDraw(arena,board_scale)
        charge_progress={owner:max(0,min(1,(step-born)/(expiry-born))) for kind,owner,_,_,born,expiry in hazards if kind=='fuse_charge'}
        for kind,owner,(x,y),axis,born,expiry in hazards:
            col=colors[owner]
            if kind=='boomerang':
                # Spin a clearly shaped weapon inside its collision radius.
                angle=step*.13;rr=BOOM_R
                def pt(u,v):return (x+rr*(u*math.cos(angle)-v*math.sin(angle)),y+rr*(u*math.sin(angle)+v*math.cos(angle)))
                g.ellipse((x-rr,y-rr,x+rr,y+rr),outline=tuple(round(v*.5) for v in col),width=1)
                g.polygon([pt(*q) for q in ((-.9,-.3),(0,-.88),(.9,-.3),(.48,.5),(0,.02),(-.48,.5))],fill=col,outline=bright(col,.65))
            elif kind=='mini_ball':
                rr=MINI_R
                g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=body_color(col),outline=bright(col,.55),width=2)
                g.ellipse((x-4,y-4,x+4,y+4),fill=bright(col,.8))
            elif kind in FINAL_HAZARDS:
                draw_final_hazard(g,kind,owner,x,y,axis,born,expiry,step,p,col)
            elif kind=='silk':
                qx,qy=axis;fade=max(.18,(expiry-step)/(expiry-born));c=tuple(round(15+(v-15)*fade*.85) for v in col)
                g.line((x,y,qx,qy),fill=bright(c,.18) if vivid else c,width=round(2*SILK_WIDTH))
                for ux,uy in ((x,y),(qx,qy)):
                    g.ellipse((ux-4,uy-4,ux+4,uy+4),fill=col)
            elif kind=='silk_slow':
                g.ellipse((x-R-8,y-R-8,x+R+8,y+R+8),outline=colors[1-owner],width=4)
            elif kind=='echo_ghost':
                rr=ECHO_R;c=tuple(round(12+(v-12)*.23) for v in col)
                g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=c,outline=tuple(round(v*.62) for v in col),width=3)
                for k in range(4):g.arc((x-rr+5,y-rr+5,x+rr-5,y+rr-5),k*90+10,k*90+55,fill=col,width=2)
                g.text((x,y),'ECHO',font=f18,anchor='mm',fill=col)
            elif kind=='flail_ball':
                px,py=p[owner];rr=BALL_R
                # The chain itself is cosmetic; only the spherical head deals damage.
                length=math.hypot(x-px,y-py);n=max(1,round(length/9))
                for k in range(n):
                    u=(k+.5)/n;cx=px+(x-px)*u;cy=py+(y-py)*u
                    g.ellipse((cx-3,cy-3,cx+3,cy+3),outline=col,width=2)
                g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=tuple(round(v*.66) for v in col),outline=col,width=3)
                for k in range(6):
                    a=k*math.tau/6+step*.04;g.line((x+math.cos(a)*rr*.5,y+math.sin(a)*rr*.5,x+math.cos(a)*rr,y+math.sin(a)*rr),fill=col,width=3)
            elif kind=='projectile':
                # A hard-edged core shows the real collision radius; a dim halo separates it from trails.
                rr=7; halo=tuple(round(v*.35) for v in col)
                g.ellipse((x-10,y-10,x+10,y+10),fill=halo)
                g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=col,outline=(235,245,255),width=1)
                if roles[owner]=='Rebound':g.ellipse((x-2,y-2,x+2,y+2),fill=(20,35,49))
            elif kind=='fuse_charge':
                # Last fifth of the countdown previews the actual blast footprint.
                progress=charge_progress[owner]
                if progress>.8:
                    fade=(progress-.8)*5;rr=FUSE_RADIUS
                    g.ellipse((x-rr,y-rr,x+rr,y+rr),outline=tuple(round(v*(.16+.28*fade)) for v in col),width=2)
            elif kind=='wave':
                rr=(step-born)*330/HZ;fade=max(.1,1-(step-born)/(expiry-born));color=tuple(int(21+(v-21)*fade*.8) for v in col)
                if rr>0:g.ellipse((x-rr,y-rr,x+rr,y+rr),outline=bright(color,.22) if vivid else color,width=5 if vivid else 4)
            elif kind=='ember':
                fade=max(.25,(expiry-step)/(expiry-born));rr=EMBER_RADIUS
                c=tuple(round(12+(v-12)*(.22+.55*fade)) for v in col)
                g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=c,outline=tuple(round(v*.8) for v in col),width=2)
                # A small bright core flickers within the actual circular hazard.
                core=rr*(.35+.15*math.sin(step*.21+born));g.ellipse((x-core,y-core,x+core,y+core),fill=tuple(round(v*fade) for v in col))
                if vivid:flame(g,x,y,rr,step,born,fade)
            elif kind=='mine':
                rr=MINE_RADIUS;armed=step-born>=round(MINE_ARM*HZ)
                g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=(20,27,35),outline=col,width=3)
                for a in (0,math.pi/2,math.pi,3*math.pi/2):
                    u=x+math.cos(a)*rr;v=y+math.sin(a)*rr;g.line((x+math.cos(a)*rr*.65,y+math.sin(a)*rr*.65,u,v),fill=col,width=3)
                g.ellipse((x-5,y-5,x+5,y+5),fill=(255,120,74) if armed else (130,136,150))
            else:
                nx,ny=(1 if x==0 else -1,0) if axis==0 else (0,1 if y==0 else -1);tx,ty=-ny,nx;col=tuple(round(v*min(1,max(.18,(expiry-step)/HZ/2))) for v in col)
                if thorn_rules.shape=='single':
                    verts=triangle((x,y),axis,thorn_rules.length,thorn_rules.half_width)
                    g.polygon(verts,fill=col,outline=tuple(min(255,v+25) for v in col))
                else:
                    for offset in (-13,0,13):
                        cx,cy=x+tx*offset,y+ty*offset;length=27 if offset==0 else 18
                        g.polygon([(cx-tx*7,cy-ty*7),(cx+nx*length,cy+ny*length),(cx+tx*7,cy+ty*7)],fill=col)
        if phase=='fight':
            while ei<len(events) and events[ei][0]<=step:recent.append(events[ei]);ei+=1
            while recent and step-recent[0][0]>HZ*.65:recent.popleft()
            for i in range(2):history[i].append(p[i])
        if finish_age is not None:
            history[r['winner']].append(p[r['winner']]);history[1-r['winner']].clear()
        for i in range(2):
            for j,(x,y) in enumerate(history[i]):
                frac=(j+1)/len(history[i]);rr=R*(.18+.62*frac);col=tuple(int(21+(z-21)*frac*(.50 if vivid else .32)) for z in colors[i]);g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=col)
        if latch:
            g.line((*p[0],*p[1]),fill=colors[latch[0]],width=11)
            if vivid:
                a,b=p[1-latch[0]],p[latch[0]]
                for k in range(4):
                    u=(step*.035+k/4)%1;x=a[0]+(b[0]-a[0])*u;y=a[1]+(b[1]-a[1])*u
                    g.ellipse((x-5,y-5,x+5,y+5),fill=(255,234,245))
        for st,kind,side,px,py,amount in (recent if finish_age is None else ()):
            if kind=='fuse':
                age=(step-st)/HZ
                if age<.45:
                    fade=1-age/.45;rr=FUSE_RADIUS
                    g.ellipse((px-rr,py-rr,px+rr,py+rr),outline=tuple(round(v*fade) for v in colors[side]),width=max(1,round(9*fade)))
                    r2=rr*min(1,.55+age*4)
                    g.ellipse((px-r2,py-r2,px+r2,py+r2),outline=tuple(round(v*fade*.55) for v in colors[side]),width=3)
                continue
            if kind=='explosion':
                age=(step-st)/HZ
                if age<.35:
                    rr=12+age*205;col=tuple(round(v*(1-age/.4)) for v in colors[side])
                    g.ellipse((px-rr,py-rr,px+rr,py+rr),outline=col,width=max(1,round(5*(1-age/.4))))
                continue
            if vivid and amount>0 and kind in cues:hit_sparks(g,px,py,colors[side],(step-st)/HZ,st,amount)
            if kind not in SOUNDS:continue
            age=(step-st)/HZ;count=10 if kind in ('blade','shock','poison','impact','ram','blast','burn') else 5
            for j in range(count):
                a=2*math.pi*j/count+st*.13;dist=R+age*105;x=px+math.cos(a)*dist;y=py+math.sin(a)*dist;rad=max(1,4*(1-age*1.5));col=tuple(int(v*max(.15,1-age*1.5)) for v in colors[side]);g.ellipse((x-rad,y-rad,x+rad,y+rad),fill=col)
        if finish_age is not None:
            loser=1-r['winner'];draw_burst(g,p[loser],colors[loser],finish_age,R,seed,bool(upset))
            wx,wy=p[r['winner']];rr=R+8+finish_age*10;fade=max(0.,1-finish_age/.6)
            if fade:g.ellipse((wx-rr,wy-rr,wx+rr,wy+rr),outline=tuple(round(z*fade) for z in colors[r['winner']]),width=3)
        for i,(x,y) in enumerate(p):
            if finish_age is not None and i!=r['winner']:continue
            col=colors[i];dark=body_color(col) if vivid else tuple(round(v*.65) for v in col);role=roles[i];ang=math.atan2(p[1-i][1]-y,p[1-i][0]-x)
            if velocity is not None:ang=math.atan2(velocity[1],velocity[0])
            if poison[i]:g.ellipse((x-R-7,y-R-7,x+R+7,y+R+7),outline=colors[1-i],width=3)
            if role=='Orbit':
                g.ellipse((x-(R+31),y-(R+31),x+(R+31),y+(R+31)),outline=tuple(round(v*.4) for v in col),width=2)
                for a in (angles[i],angles[i]+math.pi):
                    bx=x+(R+31)*math.cos(a);by=y+(R+31)*math.sin(a)
                    g.line((x,y,bx,by),fill=tuple(round(v*.55) for v in col),width=3)
                    g.polygon([(bx+math.cos(a+k)*rad,by+math.sin(a+k)*rad) for k,rad in ((0,10),(math.pi/2,8),(math.pi,10),(-math.pi/2,8))],fill=col,outline='white')
            elif role=='Ricochet':
                if len(history[i])>=2:
                    dx=x-history[i][-2][0];dy=y-history[i][-2][1]
                    a=math.atan2(dy,dx);speed=math.hypot(dx,dy)*FPS
                    if speed>330:
                        for k in (-.4,0,.4):
                            z=a+math.pi+k;g.line((x+math.cos(z)*R,y+math.sin(z)*R,x+math.cos(z)*(R+18),y+math.sin(z)*(R+18)),fill=col,width=4)
            elif role=='Fuse':
                progress=charge_progress.get(i,0)
                g.ellipse((x-R-9,y-R-9,x+R+9,y+R+9),outline=tuple(round(v*.27) for v in col),width=5)
                if progress>0:g.arc((x-R-9,y-R-9,x+R+9,y+R+9),-90,-90+360*progress,fill=col,width=5)
            elif role=='Rebound':
                for a in (ang,ang+math.pi):
                    g.line((x+math.cos(a)*(R-2),y+math.sin(a)*(R-2),x+math.cos(a)*(R+10),y+math.sin(a)*(R+10)),fill=col,width=6)
            elif role=='Scatter':
                for a in (ang-.42,ang,ang+.42):
                    g.line((x+math.cos(a)*(R-2),y+math.sin(a)*(R-2),x+math.cos(a)*(R+10),y+math.sin(a)*(R+10)),fill=col,width=4)
            elif role=='Echo':
                g.arc((x-R-6,y-R-6,x+R+6,y+R+6),40,140,fill=col,width=3)
                g.arc((x-R-6,y-R-6,x+R+6,y+R+6),220,320,fill=col,width=3)
            elif role=='Boomerang':
                g.arc((x-R-5,y-R-5,x+R+5,y+R+5),35,165,fill=col,width=4)
            elif role=='Splitter':
                for a in (math.pi/2,-math.pi/2):
                    xx=x+math.cos(a)*(R+5);yy=y+math.sin(a)*(R+5);g.ellipse((xx-6,yy-6,xx+6,yy+6),fill=col,outline=bright(col,.6),width=2)
            elif role in FINAL_ROSTER:
                draw_final_body(g,role,x,y,R,angles[i],ang,col)
            elif role=='Weaver':
                for k in range(6):
                    a=k*math.tau/6;g.line((x+math.cos(a)*(R-4),y+math.sin(a)*(R-4),x+math.cos(a)*(R+8),y+math.sin(a)*(R+8)),fill=col,width=2)
            elif role=='Venom':
                for j in range(8):
                    a=j*math.pi/4+t*1.9;g.polygon([(x+math.cos(a+k)*rad,y+math.sin(a+k)*rad) for k,rad in ((-.24,R-3),(0,R+9),(.24,R-3))],fill=col)
            g.ellipse((x-R,y-R,x+R,y+R),fill=dark,outline=bright(col,.55) if vivid else col,width=4 if vivid else 3);g.ellipse((x-12,y-15,x-3,y-6),fill=tuple(min(255,v+30) for v in col))
            if role=='Leech':
                for sign in (-1,1):g.polygon([(x+math.cos(ang+a*sign)*rad,y+math.sin(ang+a*sign)*rad) for a,rad in ((.48,R-5),(.28,R+12),(.08,R-5))],fill=(255,233,232))
            elif role=='Pulse':g.ellipse((x-15,y-15,x+15,y+15),outline=col,width=2);g.ellipse((x-5,y-5,x+5,y+5),fill=col)
            elif role=='Ember':
                g.arc((x-R+7,y-R+7,x+R-7,y+R-7),205,335,fill=(255,220,125),width=5)
            elif role=='Miner':
                for a in (math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4):
                    xx=x+math.cos(a)*(R-7);yy=y+math.sin(a)*(R-7);g.ellipse((xx-3,yy-3,xx+3,yy+3),fill=col)
            elif role=='Ricochet':
                g.arc((x-R+5,y-R+5,x+R-5,y+R-5),-35,35,fill=(255,246,180),width=5)
            g.text((x,y),str(math.ceil(hp[i])),font=hpfont_short if vivid and math.ceil(hp[i])<100 else hpfont,anchor='mm',fill='white',stroke_width=3 if vivid else 2,stroke_fill=(10,12,18))
        if not master:im.paste(arena.resize((board_px,board_px),Image.Resampling.LANCZOS) if raster_px!=board_px else arena,(round(X*scale),round(Y*scale)))
        status='WHO WINS?' if phase=='intro' else ('DRAW' if r['winner'] is None else roles[r['winner']].upper()+' WINS') if phase=='outro' else 'LIFE DRAIN' if latch else 'OVERTIME' if t>=50 else '';color='white'
        if phase=='outro' and r['winner'] is not None:
            color=colors[r['winner']]
            if cup is not None:
                draw_progress(d,cup,roles,roles[r['winner']],X,DISPLAY,FONT)
                if final_chapter:
                    color=GOLD
                    status=roles[r['winner']].upper()+' WINS'
        if phase=='fight' and not latch:
            for st,kind,side,px,py,amount in reversed(recent):
                if kind in cues:status=cues[kind]+((f'  −{amount:.1f}'.rstrip('0').rstrip('.') if vivid else f'  −{amount:g}') if amount else '');color=colors[side];break
        d.text((CX,status_y),status,font=fit_font(FONT,status,min(DISPLAY+30,2*min(CX,W-CX)-16),start=56) if phase=='outro' else f30,anchor='mm',fill=color)
        footer='CUP CHAMPION' if final_chapter and phase=='outro' and r['winner'] is not None else f'{t:04.1f}s'
        detail=None
        if phase=='outro' and r['winner'] is not None:
            remaining=math.ceil(r['hp'][r['winner']]);detail=f'{remaining} HP LEFT' if remaining<=20 else None
            if upset:detail=f'{counts[r["winner"]]}% UPSET'+(f' / {detail}' if detail else '')
        if detail:d.text((CX,detail_y),detail,font=fit_font(FONT,detail,DISPLAY*.95,start=30),anchor='mm',fill=color)
        if phase=='outro' and outro_label:
            d.text((CX,detail_y+48 if detail else detail_y),outro_label,font=fit_font(FONT,outro_label,DISPLAY*.95,start=30),anchor='mm',fill=(225,232,241))
        elif footer=='CUP CHAMPION' or (not vivid and not detail):d.text((CX,detail_y+48 if detail else detail_y),footer,font=f30,anchor='mm',fill=color if footer=='CUP CHAMPION' else (177,187,205))
        if master:im=compose_frame(im,arena,(width,height),board_px,(round(X*profile.output_scale),round(Y*profile.output_scale)))
        return im.tobytes()
    with tempfile.TemporaryDirectory() as tmp:
        wav=pathlib.Path(tmp)/'sound.wav';audio(r,wav,len(frames)+intro_frames+outro_frames,size,intro_frames=intro_frames,finish_cues=finish_cues)
        proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{width}x{height}','-framerate',str(FPS),'-i','-','-i',str(wav),*encoding_args(profile,master or quality=='upload'),out],stdin=subprocess.PIPE)
        try:
            if intro_frames:
                intro=frame(frames[0],'intro')
                for _ in range(intro_frames):proc.stdin.write(intro)
            for state in frames:proc.stdin.write(frame(state,'fight'))
            if animate:
                for state,age,velocity in finish:proc.stdin.write(frame(state,'outro',age,velocity))
            else:
                end=frame(frames[-1],'outro')
                for _ in range(outro_frames):proc.stdin.write(end)
        finally:
            proc.stdin.close();assert proc.wait()==0
    print({k:r[k] for k in ('seed','roles','winner','hp','seconds','finished')})
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('seed',type=int);p.add_argument('first',choices=ROSTER);p.add_argument('second',choices=ROSTER);p.add_argument('out');p.add_argument('size',type=float,nargs='?',default=500);p.add_argument('radius',type=float,nargs='?',default=42.5);p.add_argument('--legacy',action='store_true');p.add_argument('--display',type=int,default=SAFE_DISPLAY);p.add_argument('--left',type=int);p.add_argument('--original-motion',action='store_true');p.add_argument('--quality',choices=tuple(PROFILES),default='production');p.add_argument('--chapter');p.add_argument('--balance',choices=BALANCES,default='v12');p.add_argument('--motion',choices=MOTIONS,default=CORRECTED);p.add_argument('--presentation',choices=PRESENTATIONS,default='classic');p.add_argument('--win-chances',action='store_true');p.add_argument('--static-finish',action='store_true');a=p.parse_args()
    render(a.seed,(a.first,a.second),a.out,a.size,a.radius,thorn_rules=LEGACY if a.legacy else PRODUCTION,anti_stagnation=not a.original_motion,display=a.display,left=a.left,quality=a.quality,balance=BALANCES[a.balance],motion=a.motion,presentation=a.presentation,win_chances=a.win_chances,animated_finish=not a.static_finish,chapter=a.chapter)
