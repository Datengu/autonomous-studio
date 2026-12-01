"""Draw provisional roster abilities with the existing ScaledDraw interface."""
import math
from final_roster import ROSTER,STAR_WIDTH,LANCE_WIDTH,PRISM_WIDTH,TURRET_R
from video_presentation import bright,body_color

HAZARDS=('magnet_ring','star_node','star_link','lance_beam','prism_beam','turret')

def draw_hazard(g,kind,owner,x,y,axis,born,expiry,step,p,col):
    if kind=='magnet_ring':
        rr=axis;fade=max(.15,(expiry-step)/(expiry-born));c=tuple(round(v*fade*.65) for v in col)
        g.ellipse((x-rr,y-rr,x+rr,y+rr),outline=c,width=3)
        for k in range(8):
            a=k*math.tau/8;d=rr*(.65+.3*fade)
            g.line((x+math.cos(a)*d,y+math.sin(a)*d,x+math.cos(a)*(d-17),y+math.sin(a)*(d-17)),fill=col,width=3)
    elif kind=='star_node':
        g.polygon([(x+math.cos(k*math.pi/4)*rad,y+math.sin(k*math.pi/4)*rad) for k,rad in enumerate((10,4,10,4,10,4,10,4))],fill=col,outline=bright(col,.65))
    elif kind=='star_link':
        qx,qy=axis;g.line((x,y,qx,qy),fill=tuple(round(v*.48) for v in col),width=round(STAR_WIDTH*2))
        g.line((x,y,qx,qy),fill=bright(col,.55),width=2)
    elif kind=='lance_beam':
        qx,qy=axis;dx,dy=qx-x,qy-y;length=math.hypot(dx,dy)
        if length>1e-6:
            ux,uy=dx/length,dy/length;w=LANCE_WIDTH
            g.polygon([(x-uy*w,y+ux*w),(qx,qy),(x+uy*w,y-ux*w)],fill=col,outline=bright(col,.7))
    elif kind=='prism_beam':
        qx,qy=axis;g.line((x,y,qx,qy),fill=col,width=round(PRISM_WIDTH*2))
        g.line((x,y,qx,qy),fill=bright(col,.85),width=2)
    elif kind=='turret':
        rr=TURRET_R;a=math.atan2(p[1-owner][1]-y,p[1-owner][0]-x)
        g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=body_color(col),outline=bright(col,.55),width=3)
        g.line((x,y,x+math.cos(a)*(rr+8),y+math.sin(a)*(rr+8)),fill=col,width=5)
        g.ellipse((x-3,y-3,x+3,y+3),fill=bright(col,.7))

def draw_body(g,role,x,y,R,angle,ang,col):
    if role=='Magnet':
        for a in (0,180):g.arc((x-R-6,y-R-6,x+R+6,y+R+6),a+18,a+162,fill=col,width=5)
    elif role=='Constellation':
        for k in range(3):
            a=k*math.tau/3+angle;xx=x+math.cos(a)*(R+5);yy=y+math.sin(a)*(R+5)
            g.ellipse((xx-4,yy-4,xx+4,yy+4),fill=bright(col,.6))
    elif role=='Lance':
        for k in (-.3,.3):
            a=ang+k;g.line((x+math.cos(a)*(R-6),y+math.sin(a)*(R-6),x+math.cos(a)*(R+8),y+math.sin(a)*(R+8)),fill=col,width=3)
    elif role=='Prism':
        g.polygon([(x+math.cos(k*math.tau/3+angle)*(R+7),y+math.sin(k*math.tau/3+angle)*(R+7)) for k in range(3)],outline=col,width=3)
    elif role=='Sentinel':
        for k in range(4):
            a=k*math.pi/2;g.line((x+math.cos(a)*(R-3),y+math.sin(a)*(R-3),x+math.cos(a)*(R+8),y+math.sin(a)*(R+8)),fill=col,width=5)

