import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
r=json.load(open(sys.argv[1])); out=sys.argv[2]
w,h=720,1280
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',n)
f,b,s=font(32),font(48),font(22)
units={f'{side}:{i}':dict(u,maxhp=u['hp']) for side,t in enumerate(r['teams']) for i,u in enumerate(t)}
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','24','-i','-','-c:v','libx264','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
for k in range(len(r['events'])+2):
 e=r['events'][k-1] if 0<k<=len(r['events']) else None
 if e: units[e['to']]['hp']-=e['damage']
 im=Image.new('RGB',(w,h),'#101725');d=ImageDraw.Draw(im)
 d.text((360,90),'EVOLUTION ARENA',font=b,anchor='mm',fill='white');d.text((360,155),'BLUE  vs  RED',font=f,anchor='mm',fill='#a8bbd5')
 for key,u in units.items():
  side,i=map(int,key.split(':'));x=190+340*side;y=340+230*i;color=['#65baff','#ff847e'][side] if u['hp'] else '#555b66'
  d.rounded_rectangle((x-125,y-85,x+125,y+85),20,fill='#26364c',outline=color,width=5 if e and key in (e['from'],e['to']) else 2)
  d.text((x,y-40),u['name'],font=f,anchor='mm',fill=color);d.rectangle((x-100,y+10,x+100,y+28),fill='#101725');d.rectangle((x-100,y+10,x-100+200*u['hp']/u['maxhp'],y+28),fill=color);d.text((x,y+52),f"{u['hp']} / {u['maxhp']} HP",font=s,anchor='mm',fill='white')
  if e and key==e['to']:d.text((x,y-105),f"−{e['damage']}",font=b,anchor='mm',fill='#ffbd80')
 msg=f"ROUND {e['round']+1}" if e else ('GET READY' if k==0 else r['winner'].upper()+' WINS')
 d.text((360,1100),msg,font=b,anchor='mm',fill='white')
 for _ in range(36 if not e else 6):p.stdin.write(im.tobytes())
p.stdin.close();assert p.wait()==0
assert all(units[u['id']]['hp']==u['hp'] for u in r['units'])
print('PASS: rendered replay; final HP matches engine')
