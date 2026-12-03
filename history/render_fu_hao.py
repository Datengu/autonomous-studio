import html, json, math, os, re, subprocess, time
from pathlib import Path
from urllib.parse import quote
import numpy as np
import requests
import soundfile as sf
from PIL import Image, ImageOps, ImageDraw, ImageFont
from kokoro import KPipeline

OUT=Path("history-output"); OUT.mkdir(exist_ok=True)
TMP=Path("history-work"); TMP.mkdir(exist_ok=True)
W,H,FPS=1080,1920,30
VOICE=os.environ.get("HISTORY_VOICE","bm_george")
SOURCES=["https://smarthistory.org/tomb-of-fu-hao","https://english.henan.gov.cn/2019/10-22/989951.html","https://www.khanacademy.org/humanities/art-asia/imperial-china/shang-dynasty/a/war-and-sacrifice-the-tomb-of-fu-hao"]
# Each shot has a fact-checked caption, spoken text, and a curated photograph.
SHOTS=[
("CHINA • c. 1200 BC","A woman commanded armies in ancient China, more than three thousand years ago.","Fu Hao Tomb and Statue, c. 1200 BC, Reign of King Wu Ding, Shang Dynasty (10197641944).jpg","Modern statue and reconstructed tomb"),
("FU HAO","Her name was Fu Hao. She was a royal consort of King Wu Ding, but her importance went far beyond the palace.","Shang Bronze Owl Zun, Fuhao Tomb.jpg","Bronze vessel from Fu Hao’s tomb"),
("WRITTEN IN BONE","We know about her because the Shang court recorded questions to its ancestors on animal bones and turtle shells.","Ancient Chinese Writing on Ox Scapula, Shang Dynasty Oracle Bone, Yinxu.jpg","Shang oracle bone • contextual example"),
("A MILITARY COMMANDER","Those inscriptions reveal that Fu Hao took part in military campaigns, and commanded troops in her own right.","Ancient Chinese Writing on Tortoise Plastron, Shang Dynasty Oracle Bone.jpg","Shang oracle bone • contextual example"),
("POWER BEYOND THE BATTLEFIELD","She also held land and performed important royal rituals. Her responsibilities were remarkable even within the royal family.","Shang Bronze Owl Zun, Fuhao Tomb, Anyang.jpg","Bronze vessel from her tomb"),
("1976 • ANYANG","Then, in nineteen seventy-six, archaeologist Zheng Zhenxiang and her team uncovered her tomb at the ancient Shang capital.","Fu Hao Tomb and Statue, c. 1200 BC, Reign of King Wu Ding, Shang Dynasty (10197641944).jpg","Modern statue and reconstructed tomb"),
("AN INTACT ROYAL TOMB","Unlike many royal burials at the site, this one had survived ancient looting. Inside lay an extraordinary collection of bronze and jade.","Jade animal 2 from Fu Hao tomb.jpg","Jade animal from Fu Hao’s tomb"),
("OVER 130 WEAPONS","Among the burial goods were over a hundred and thirty weapons, including imposing bronze axes.","Fuhao Bronze Yue, Replica (10197312056).jpg","Museum replica of Fu Hao’s bronze axe"),
("A NAME FROM THE BRONZE AGE","Inscriptions on her bronze vessels linked the tomb to the woman already known from the oracle bones.","Shang bronze owl zun (9849043033).jpg","Bronze owl vessel from Fu Hao’s tomb"),
("FU HAO • SHANG DYNASTY","Her exact appearance is lost to history. But her story survives, not just in legend, but in the surviving evidence of her own age.","Shang Bronze Owl Zun, Fuhao Tomb.jpg","Bronze vessel from Fu Hao’s tomb")
]
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SERIF="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
session=requests.Session()
session.headers["User-Agent"]="UnderHeavenHistoryPrototype/1.0 (https://github.com/Datengu/autonomous-studio; historical educational media)"
def get(url, **kw):
    for attempt in range(4):
        try:
            r=session.get(url, timeout=45, **kw); r.raise_for_status(); return r
        except requests.RequestException:
            if attempt==3: raise
            time.sleep(3*(attempt+1))
def plain(s): return html.unescape(re.sub(r"<[^>]+>"," ",s)).strip()
def acquire(name,i):
    api="https://commons.wikimedia.org/w/api.php"
    data=get(api,params={"action":"query","titles":"File:"+name,"redirects":1,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1800,"format":"json"}).json()
    page=next(iter(data["query"]["pages"].values()))
    info=page["imageinfo"][0]; meta=info["extmetadata"]
    def m(k): return plain(meta.get(k,{}).get("value",""))
    license=m("LicenseShortName")
    if license not in ("CC0","CC0 1.0","Public domain","PDM","CC BY 4.0","CC BY 3.0","CC BY 2.0"):
        raise ValueError(f"Asset blocked by licence gate: {name}: {license}")
    p=TMP/f"photo{i}.jpg"
    p.write_bytes(get(info.get("thumburl",info["url"])).content)
    with Image.open(p) as im: im.verify()
    credit={"file":page["title"],"author":m("Artist"),"license":license,"license_url":m("LicenseUrl"),"source":info["descriptionurl"],"changes":"Cropped/resized; animated camera movement"}
    return p,credit
def run(*args): subprocess.run([str(a) for a in args],check=True)
def wrap(draw,text,font,width):
    lines=[]; row=""
    for word in text.split():
        new=(row+" "+word).strip()
        if draw.textlength(new,font=font)>width and row: lines.append(row); row=word
        else: row=new
    return lines+[row]
def panel(i, heading, caption, credit, subtitle, title=False):
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,240),fill=(15,15,14,255))
    d.rectangle((0,1190,W,H),fill=(15,15,14,255))
    d.rectangle((76,85,148,89),fill=(199,157,93,255))
    d.text((76,112),heading,font=ImageFont.truetype(SERIF,46),fill=(241,220,177))
    d.text((76,1210),caption,font=ImageFont.truetype(FONT,30),fill=(208,199,181))
    d.line((76,1275,970,1275),fill=(91,76,56),width=2)
    f=ImageFont.truetype(BOLD,61)
    lines=wrap(d,subtitle,f,855)
    y=1340
    for line in lines:
        d.text((76,y),line,font=f,fill=(247,244,235)); y+=80
    attribution=f"{credit['author']} / {credit['license']} / Wikimedia Commons"
    d.text((76,1740),attribution[:100],font=ImageFont.truetype(FONT,23),fill=(183,175,158))
    d.text((76,1790),"UNDER HEAVEN     •     SHANG DYNASTY",font=ImageFont.truetype(FONT,26),fill=(199,157,93))
    p=TMP/f"overlay{i}.png"; im.save(p); return p
def prepare_photo(src,i):
    with Image.open(src) as im:
        im=ImageOps.exif_transpose(im).convert("RGB")
        # Show the whole artefact; use a charcoal matte rather than inventing imagery.
        bg=Image.new("RGB",(W,950),(22,22,20))
        fitted=ImageOps.contain(im,(W,950),Image.Resampling.LANCZOS)
        bg.paste(fitted,((W-fitted.width)//2,(950-fitted.height)//2))
        p=TMP/f"plate{i}.jpg"; bg.save(p,quality=95); return p
def main():
    pipeline=KPipeline(lang_code="b",device="cpu")
    credits=[]; segments=[]; total=0
    for i,(heading,narration,file,caption) in enumerate(SHOTS):
        print(f"Shot {i+1}: {heading}",flush=True)
        photo,credit=acquire(file,i); credits.append(credit)
        # Speech-only substitutions: use identical spelling in captions.
        spoken=narration.replace("Fu Hao","Foo How").replace("Wu Ding","Woo Ding").replace("Zheng Zhenxiang","Jung Jen-shyang")
        chunks=[np.asarray(audio) for _,_,audio in pipeline(spoken,voice=VOICE,speed=0.96) if audio is not None]
        if not chunks: raise RuntimeError("Kokoro produced no audio")
        audio=np.concatenate([np.zeros(2400,dtype=np.float32),*chunks,np.zeros(7200,dtype=np.float32)])
        frames=math.ceil(len(audio)/24000*FPS)
        audio=np.pad(audio,(0,max(0,frames*800-len(audio))))
        wav=TMP/f"shot{i}.wav"; sf.write(wav,audio,24000)
        seconds=frames/FPS; total+=seconds
        # Subtitles are phrase-sized, displayed in proportion to word count.
        # Actual scene boundaries are derived from the generated WAV duration.
        phrases=re.split(r"(?<=[,.])\s+",narration)
        phrases=[x for phrase in phrases for x in ([" ".join(phrase.split()[j:j+9]) for j in range(0,len(phrase.split()),9)]) if x]
        if not phrases: phrases=[narration]
        # Render multiple overlay PNGs, selecting each via timestamp in FFmpeg.
        overlays=[panel(f"{i}_{j}",heading,caption,credit,p) for j,p in enumerate(phrases)]
        plate=prepare_photo(photo,i)
        inputs=["-loop","1","-framerate",str(FPS),"-i",plate]
        for p in overlays: inputs+=["-loop","1","-framerate",str(FPS),"-i",p]
        inputs+=["-i",wav]
        filters=[f"[0:v]scale=2160:1900,zoompan=z='1+0.00018*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x950:fps={FPS},pad=1080:1920:0:240:color=0x0f0f0e[base]"]
        words=sum(len(p.split()) for p in phrases); start=0; last="base"
        for j,p in enumerate(phrases):
            end=seconds if j==len(phrases)-1 else start+seconds*len(p.split())/words
            label=f"v{j}"
            enable="" if len(phrases)==1 else f":enable='gte(t,{start:.4f})*lt(t,{end:.4f})'"
            filters.append(f"[{last}][{j+1}:v]overlay=0:0{enable}[{label}]")
            start=end; last=label
        output=TMP/f"shot{i}.mp4"
        run("ffmpeg","-hide_banner","-loglevel","error","-y","-filter_complex_threads","2",*inputs,"-filter_complex",";".join(filters),"-map",f"[{last}]","-map",f"{len(overlays)+1}:a","-t",f"{seconds:.6f}","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-threads","3","-c:a","aac","-b:a","160k","-ar","48000",output)
        segments.append(output)
    listing=TMP/"concat.txt"; listing.write_text("\n".join(f"file '{p.name}'" for p in segments)+"\n")
    video=OUT/"Fu_Hao_neural_documentary.mp4"
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",listing,"-c","copy","-movflags","+faststart",video)
    (OUT/"credits.json").write_text(json.dumps({"sources":SOURCES,"photos":credits,"narration":"Kokoro "+VOICE,"visuals":"Real photographs only; modern replicas and contextual objects labelled.","duration_seconds":total},indent=2,ensure_ascii=False))
    (OUT/"script.txt").write_text("\n\n".join(s[1] for s in SHOTS))
    run("ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_name,width,height","-of","json",video)

# V3: discovery-led narrative, photographic cuts, data-based map, phrase captions.
from PIL import ImageFilter, ImageEnhance
from difflib import SequenceMatcher
import unicodedata

V3=[
("axe","In 1976, archaeologists opened a tomb in China.","1976"),
("axes","Inside were more than a hundred bronze weapons.","130 WEAPONS"),
("tomb","But the person buried there was not a king.",""),
("statue","She was a woman named Fu Hao.","FU HAO"),
("map","Rewind three thousand years, to the Shang dynasty.","c. 1200 BC"),
("statue","Fu Hao was a wife of King Wu Ding.",""),
("owl","But life at the royal court was only part of her story.",""),
("bone","The king's diviners recorded their questions on animal bones.",""),
("bone2","Some asked about military campaigns involving Fu Hao.",""),
("axe","Because she was not just a royal consort.",""),
("axes","She was a military commander in her own right.","MILITARY COMMANDER"),
("bone3","The inscriptions also show her performing royal rituals.",""),
("gong","She held responsibilities few people in the kingdom could match.",""),
("tomb","When she died, around twelve hundred BC, she was buried at the Shang capital.",""),
("map","And there her burial remained, at what is now Anyang.","ANYANG"),
("tomb2","Unlike many nearby royal tombs, hers had escaped ancient looters.",""),
("jade","The excavation uncovered hundreds of jade objects.","755 JADE OBJECTS"),
("phoenix","Some were already ancient when Fu Hao was alive.",""),
("you","Alongside them were hundreds of bronze objects.","468 BRONZE OBJECTS"),
("axe","Including great axes, symbols of military authority.",""),
("owl2","And inscriptions on bronze vessels gave archaeologists her name.",""),
("bone","The woman in the ancient records was no longer just a name.",""),
("statue","We will never know exactly what Fu Hao looked like.",""),
("owl","But her own civilisation left us the evidence of who she was.",""),
]
ASSETS={
"axe":("Fuhao Bronze Yue, Replica (10197312056).jpg","Bronze axe • museum replica"),
"axes":("Shang Bronze Yue Axes, Copies of Yue from Fu Hao Tomb (45912978111).jpg","Bronze axes • museum replicas"),
"tomb":("Fu Hao Tomb, c. 1200 BC, Reign of King Wu Ding, Shang Dynasty (10197734303).jpg","Reconstructed burial chamber"),
"tomb2":("Fu Hao Tomb, c. 1200 BC, Reign of King Wu Ding, Shang Dynasty (10197735753).jpg","Reconstructed burial chamber"),
"statue":("Fu Hao Tomb and Statue, c. 1200 BC, Reign of King Wu Ding, Shang Dynasty (10197641944).jpg","Modern statue • not a contemporary portrait"),
"owl":("Shang Bronze Owl Zun, Fuhao Tomb.jpg","Bronze owl vessel • Fu Hao's tomb"),
"owl2":("Shang bronze owl zun (9849043033).jpg","Bronze owl vessel • Fu Hao's tomb"),
"bone":("Ancient Chinese Writing on Ox Scapula, Shang Dynasty Oracle Bone, Yinxu.jpg","Shang oracle bone • contextual example"),
"bone2":("Ancient Chinese Writing on Tortoise Plastron, Shang Dynasty Oracle Bone.jpg","Shang oracle bone • contextual example"),
"bone3":("Shang Ox Bone Oracle Bones.jpg","Shang oracle bones • contextual example"),
"jade":("Jade animal 2 from Fu Hao tomb.jpg","Jade animal • Fu Hao's tomb"),
"phoenix":("Shang Jade Phoenix, Fu Hao Tomb, c. 1200 BC.jpg","Jade phoenix • Fu Hao's tomb"),
"you":("Shang Bronze You, Tomb of Fuhao.jpg","Bronze vessel • Fu Hao's tomb"),
"gong":("Shang Bronze Gong, Fuhao Tomb.jpg","Bronze vessel • Fu Hao's tomb"),
}
MAPURL="https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson"
def font(size,bold=False):
    return ImageFont.truetype(BOLD if bold else FONT,size)

def locator_map():
    data=get(MAPURL).json()
    im=Image.new("RGB",(W,H),(19,30,35)); d=ImageDraw.Draw(im)
    # Modern geographic locator, not an asserted Shang boundary.
    def project(pt):
        lon,lat=pt[:2]; return ((lon-75)*21+8,(55-lat)*27+320)
    for f in data["features"]:
        geom=f["geometry"]; p=f["properties"]
        polys=[geom["coordinates"]] if geom["type"]=="Polygon" else geom["coordinates"] if geom["type"]=="MultiPolygon" else []
        for poly in polys:
            if not poly: continue
            ring=poly[0]
            if max(x[0] for x in ring)<68 or min(x[0] for x in ring)>135 or max(x[1] for x in ring)<10 or min(x[1] for x in ring)>61: continue
            col=(126,108,76) if p.get("ADMIN")=="China" else (66,70,62)
            d.polygon([project(q) for q in ring],fill=col,outline=(109,111,95),width=2)
    x,y=project((114.316,36.121))
    d.ellipse((x-25,y-25,x+25,y+25),outline=(250,220,148),width=4)
    d.ellipse((x-10,y-10,x+10,y+10),fill=(255,223,143))
    d.line((x,y,x-90,y-110),fill=(250,220,148),width=3)
    d.text((x-250,y-165),"ANYANG",font=font(45,True),fill=(255,238,195),stroke_width=2,stroke_fill=(20,26,29))
    d.text((64,250),"EAST ASIA",font=font(42,True),fill=(237,221,191))
    d.text((64,310),"Modern geography • ancient site",font=font(30),fill=(212,211,195))
    p=TMP/"locator.jpg"; im.save(p,quality=95)
    return p,{"author":"Natural Earth","license":"Public domain","source":MAPURL,"changes":"Original geographic locator graphic; modern boundaries; no ancient borders claimed."}

def plate(src,i,key):
    with Image.open(src) as raw:
        im=ImageOps.exif_transpose(raw).convert("RGB")
    if key=="map": bg=im.resize((W,H))
    else:
        bg=ImageOps.fit(im,(W,H),method=Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(42))
        bg=ImageEnhance.Brightness(bg).enhance(.46)
        # A sharp, uncropped photograph occupies most of the usable frame.
        # On alternating detail cuts use a larger central crop, explicitly labelled.
        if i in (1,5,9,13,19,21):
            sharp=ImageOps.fit(im,(W,1320),method=Image.Resampling.LANCZOS,centering=(.5,.48))
        else:
            sharp=ImageOps.contain(im,(W,1330),Image.Resampling.LANCZOS)
        xx=(W-sharp.width)//2; yy=230+(1330-sharp.height)//2
        mask=Image.new("L",sharp.size,255)
        # Feather the photograph into its own blurred surround, not an invented scene.
        if sharp.width>60 and sharp.height>60:
            dd=ImageDraw.Draw(mask); dd.rectangle((0,0,sharp.width-1,sharp.height-1),outline=0,width=8); mask=mask.filter(ImageFilter.GaussianBlur(8))
        bg.paste(sharp,(xx,yy),mask)
    p=TMP/f"v3plate{i}.jpg"; bg.save(p,quality=95); return p

def overlay(i,caption,credit,callout):
    im=Image.new("RGBA",(W,H)); d=ImageDraw.Draw(im)
    # Soft vignettes keep the image visible, unlike the V2 panels.
    for y in range(0,280):
        d.line((0,y,W,y),fill=(8,10,11,int(155*(1-y/280)**2)))
    for y in range(1130,H):
        d.line((0,y,W,y),fill=(8,10,11,int(210*((y-1130)/(H-1130))**1.1)))
    d.text((65,100),"UNDER HEAVEN",font=font(30,True),fill=(241,216,166),stroke_width=1,stroke_fill=(13,13,13))
    d.text((65,145),"SHANG DYNASTY",font=font(25),fill=(240,240,230),stroke_width=1,stroke_fill=(13,13,13))
    if callout:
        f=font(80 if len(callout)<13 else 56,True)
        for j,line in enumerate(wrap(d,callout,f,830)):
            d.text((65,222+j*85),line,font=f,fill=(255,222,150),stroke_width=3,stroke_fill=(20,20,17))
    for j,line in enumerate(wrap(d,caption,font(28),850)):
        d.text((65,1080+j*34),line,font=font(28),fill=(245,239,224),stroke_width=2,stroke_fill=(16,17,16))
    author=credit.get("author","")
    if "Gary Todd" in author: author="Gary Todd"
    attribution=author+" • "+credit["license"]+(" • Wikimedia Commons" if caption!="Modern geographic locator" else "")
    for j,line in enumerate(wrap(d,attribution,font(21),850)[:2]):
        d.text((65,1540+j*25),line,font=font(21),fill=(236,228,211),stroke_width=1,stroke_fill=(10,10,10))
    p=TMP/f"v3overlay{i}.png"; im.save(p); return p

def ass_time(t):
    cs=max(0,round(t*100)); h,cs=divmod(cs,360000); m,cs=divmod(cs,6000); s,cs=divmod(cs,100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"
def norm(t): return re.sub(r"[^a-z0-9]","",t.lower())
def captions_for(text, spoken, result, start, duration):
    # The speech-only spelling substitutions keep the same word count.
    words=text.split(); spoken_words=spoken.split()
    tokens=[t for t in (getattr(result,"tokens",None) or []) if norm(getattr(t,"text","")) and getattr(t,"start_ts",None) is not None and getattr(t,"end_ts",None) is not None] if result is not None else []
    # Match spoken words to timed model tokens, retaining original names onscreen.
    match=SequenceMatcher(None,[norm(w) for w in spoken_words],[norm(t.text) for t in tokens],autojunk=False)
    times={}
    for a,b,n in match.get_matching_blocks():
        for j in range(n): times[a+j]=(float(tokens[b+j].start_ts),float(tokens[b+j].end_ts))
    measured=len(times)>=.85*len(words) and len(words)==len(spoken_words)
    lines=[]; n=len(words)
    for j in range(0,n,8):
        end=min(n,j+8)
        a=times.get(j,(duration*j/n,0))[0] if measured else duration*j/n
        b=times.get(end-1,(0,duration*end/n))[1] if measured else duration*end/n
        # hold to the start of the next phrase rather than flashing gaps
        if measured and end<n: b=times.get(end,(b,b))[0]
        if end==n: b=duration
        a=0 if j==0 else min(duration,a); b=max(a+.06,min(duration,b))
        phrase=" ".join(words[j:end])
        lines.append(f"Dialogue: 0,{ass_time(start+a)},{ass_time(start+b)},Caption,,0,0,0,,{phrase}")
    return lines,measured

def score(duration,voice):
    sr=24000; n=len(voice); t=np.arange(n)/sr
    music=np.zeros(n,dtype=np.float32)
    # Original low, slow harmonic bed. No external recording or music licence.
    chords=[(55,82.4069,130.8128),(49,73.4162,116.5409),(55,82.4069,110),(43.6535,65.4064,130.8128)]
    for j,begin in enumerate(np.arange(0,duration,8)):
        a=int(begin*sr); b=min(n,int((begin+11)*sr))
        if b<=a: continue
        tt=np.arange(b-a)/sr; env=np.minimum(1,tt/2)*np.minimum(1,(len(tt)/sr-tt)/2.5)
        chord=chords[j%len(chords)]
        pad=sum((np.sin(2*np.pi*f*tt)+.22*np.sin(2*np.pi*(2*f+.17)*tt))* (.85+.15*np.sin(2*np.pi*.17*tt+j)) for f in chord)/4
        music[a:b]+=pad*env*.026
    for begin in (0.03,10,30,48):
        a=int(begin*sr); b=min(n,a+int(sr*1.3))
        if b<=a: continue
        tt=np.arange(b-a)/sr
        music[a:b]+=.025*np.sin(2*np.pi*(65*tt+14*(1-np.exp(-4*tt))))*np.exp(-tt*4)*np.minimum(1,tt*80)
    fade=np.minimum(1,t/0.12)*np.minimum(1,np.maximum(0,(n/sr-t)/1.4))
    rms=np.sqrt(np.mean(voice**2)+1e-9)
    voice=voice*min(2.5,.14/rms)
    combined=voice+music*fade
    peak=np.max(np.abs(combined))
    if peak>.94: combined*=.94/peak
    return combined.astype(np.float32)

def main_v3():
    pipeline=KPipeline(lang_code="b",device="cpu")
    cache={}; credits=[]; segments=[]; audio_parts=[]; events=[]; measured_count=0; timeline=0
    for i,(key,narration,callout) in enumerate(V3):
        print(f"V3 shot {i+1}/{len(V3)}: {key}",flush=True)
        if key not in cache:
            if key=="map":
                try:
                    src,credit=locator_map(); caption="Modern geographic locator"
                except Exception as exc:
                    print("Map unavailable; substituting site photograph:",exc,flush=True)
                    src,credit=acquire(ASSETS["tomb"][0],i); caption=ASSETS["tomb"][1]
                    cache[key]=(src,credit,caption,"tomb")
            else:
                name,caption=ASSETS[key]; src,credit=acquire(name,i)
            if key not in cache: cache[key]=(src,credit,caption,key)
            credits.append(credit)
        src,credit,caption,visualkey=cache[key]
        spoken=narration.replace("Fu Hao","Foo How").replace("Wu Ding","Woo Ding").replace("Anyang","An Yang")
        results=[r for r in pipeline(spoken,voice=VOICE,speed=1.02) if r.audio is not None]
        if not results: raise RuntimeError("No neural audio")
        voice=np.concatenate([np.asarray(r.audio) for r in results]).astype(np.float32)
        lead=0.03 if i else .02; tail=.15 if i not in (3,10,15,23) else .30
        audio=np.concatenate([np.zeros(round(24000*lead)),voice,np.zeros(round(24000*tail))]).astype(np.float32)
        frames=math.ceil(len(audio)/800); audio=np.pad(audio,(0,frames*800-len(audio)))
        duration=frames/30; audio_parts.append(audio)
        cues,measured=captions_for(narration,spoken,results[0] if len(results)==1 else None,timeline+lead,len(voice)/24000)
        events.extend(cues); measured_count+=int(measured); timeline+=duration
        pic=plate(src,i,visualkey); ov=overlay(i,caption,credit,callout)
        dest=TMP/f"v3shot{i:02}.mp4"
        zoom="1.015+0.0006*on" if i%3!=1 else "1.12-0.0005*on"
        z=f"max(1.01,min(1.16,{zoom}))"
        vf="[0:v][1:v]overlay=0:0,format=yuv420p[v]"
        run("ffmpeg","-hide_banner","-loglevel","error","-y","-filter_complex_threads","2","-loop","1","-framerate","30","-i",pic,"-loop","1","-framerate","30","-i",ov,"-filter_complex",vf,"-map","[v]","-frames:v",frames,"-an","-c:v","libx264","-preset","ultrafast","-crf","18","-threads","3",dest)
        segments.append(dest)
    listing=TMP/"v3concat.txt"; listing.write_text("\n".join(f"file '{p.name}'" for p in segments)+"\n")
    rough=TMP/"v3silent.mp4"
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",listing,"-c","copy",rough)
    ass=TMP/"captions.ass"
    ass.write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Caption,DejaVu Sans,53,&H00FFFFFF,&H000000FF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,3,3,2,85,150,480,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""+ "\n".join(events)+"\n")
    voice=np.concatenate(audio_parts); wav=TMP/"v3mix.wav"; sf.write(wav,score(timeline,voice),24000)
    video=OUT/"Fu_Hao_V4.mp4"
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-i",rough,"-i",wav,"-vf",f"ass={ass}","-c:v","libx264","-preset","veryfast","-crf","20","-threads","4","-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart","-shortest",video)
    (OUT/"credits.json").write_text(json.dumps({"sources":SOURCES,"photos":credits,"narration":"Kokoro "+VOICE,"music":"Ambient arrangement of real public-domain guqin recordings, not a Shang-era reconstruction","music_credits":MUSIC_CREDITS,"visuals":"Real photographs only, modern replicas and statue identified in narration; full image attribution and source details in this record, to accompany any publication.","duration_seconds":timeline,"shots":len(V3),"model_timed_caption_shots":measured_count,"estimated_caption_shots":len(V3)-measured_count},indent=2,ensure_ascii=False))
    (OUT/"script.txt").write_text("\n".join(s[1] for s in V3))
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-ss","1","-i",video,"-frames:v","1","-vf","scale=540:960",OUT/"preview.jpg")
    run("ffprobe","-v","error","-show_entries","format=duration,size:stream=codec_name,width,height","-of","json",video)

# V4: intentionally understated photographic edit.
V3=[
("statue","Three thousand years ago, a woman commanded armies in ancient China.",""),
("tomb","In 1976, archaeologists uncovered her undisturbed tomb.",""),
("axes","Among its contents were a hundred and thirty bronze weapons.",""),
("statue","Her name was Fu Hao. This modern statue commemorates her.",""),
("owl","She lived during the Shang dynasty, and was a wife of King Wu Ding.",""),
("bone","We already knew her name from inscriptions carved into animal bones.",""),
("bone2","But those records reveal something far more unusual than her royal marriage.",""),
("axe","Fu Hao was a military commander in her own right.",""),
("axes","These modern replicas show the enormous ceremonial axes associated with her burial.",""),
("bone3","The oracle bones also record her role in religious ceremonies.",""),
("gong","She had responsibilities that few people at the Shang court could match.",""),
("tomb2","When she died, she was buried near the capital, at what is now Anyang.",""),
("jade","Her tomb contained hundreds of jade objects.",""),
("phoenix","Some of them were already ancient in her lifetime.",""),
("you","And bronze vessels carried inscriptions that helped identify the tomb's owner.",""),
("owl2","The discovery confirmed the remarkable woman described in the ancient records.",""),
("statue","We don't know exactly what she looked like.",""),
("owl","But three thousand years later, the evidence of her life is still here.",""),
]
MUSIC_CREDITS=[]
def plate(src,i,key):
    with Image.open(src) as raw:
        im=ImageOps.exif_transpose(raw).convert("RGB")
    # Black photographic matte, no blur, fake backgrounds or presentation panels.
    bg=Image.new("RGB",(W,H),(9,9,9))
    sharp=ImageOps.contain(im,(W,1540),Image.Resampling.LANCZOS)
    xx=(W-sharp.width)//2; yy=180+(1540-sharp.height)//2
    bg.paste(sharp,(xx,yy))
    p=TMP/f"plain{i}.jpg"; bg.save(p,quality=96); return p
def overlay(i,caption,credit,callout):
    im=Image.new("RGBA",(W,H)); d=ImageDraw.Draw(im)
    # Only the episode's chronological location; no headings, brands or source overlays.
    # The marker describes the subject's period, not the date the photograph was taken.
    x0,x1=85,905; y=150; x=x0+(x1-x0)*(1600-1200)/(1600-1046)
    for yy in range(64,228):
        d.line((0,yy,W,yy),fill=(8,8,8,int(115*max(0,1-abs(yy-145)/83))))
    d.line((x0,y,x1,y),fill=(220,220,220,155),width=2)
    for xx in (x0,x1):
        d.line((xx,y-5,xx,y+5),fill=(230,230,230,210),width=2)
    d.ellipse((x-6,y-6,x+6,y+6),fill=(255,255,255,255))
    d.text((x,110),"c. 1200 BC",font=font(33,True),fill="white",anchor="mm",stroke_width=1,stroke_fill=(12,12,12))
    d.text((x0,178),"1600 BC",font=font(22),fill=(220,220,220),anchor="lm")
    d.text((x1,178),"1046 BC",font=font(22),fill=(220,220,220),anchor="rm")
    d.text(((x0+x1)/2,184),"Shang dynasty",font=font(24),fill=(225,225,225),anchor="mm")
    p=TMP/f"plainoverlay{i}.png"; im.save(p); return p
def real_audio_sample(name):
    data=get("https://commons.wikimedia.org/w/api.php",params={"action":"query","titles":"File:"+name,"prop":"imageinfo","iiprop":"url|extmetadata","format":"json"}).json()
    page=next(iter(data["query"]["pages"].values()))
    info=page["imageinfo"][0]; meta=info["extmetadata"]
    def m(k): return plain(meta.get(k,{}).get("value",""))
    lic=m("LicenseShortName")
    if lic not in ("Public domain","PDM","CC0","CC0 1.0"):
        raise ValueError("Music sample licence rejected: "+lic)
    src=TMP/name; src.write_bytes(get(info["url"]).content)
    wav=src.with_suffix(".wav")
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-i",src,"-ac","1","-ar","24000",wav)
    audio,_=sf.read(wav,dtype="float32")
    MUSIC_CREDITS.append({"file":page["title"],"author":m("Artist"),"license":lic,"source":info["descriptionurl"],"changes":"Excerpted, softly layered and faded into original ambient arrangement."})
    return audio
def score(duration,voice):
    sr=24000; n=len(voice); t=np.arange(n)/sr
    music=np.zeros(n,dtype=np.float32)
    # Actual guqin recordings, released to the public domain by the performer.
    # These are modern recordings, not a reconstruction of a Shang composition.
    names=["Fanyin.ogg","Qiliang diao.ogg","Zheng diao.ogg"]
    samples=[]
    for name in names:
        try:
            a=real_audio_sample(name)
            a=a/(np.max(np.abs(a))+1e-8)
            samples.append(a)
        except Exception as exc:
            print("Skipping unavailable music sample",name,exc,flush=True)
    if not samples: raise RuntimeError("No verified public-domain guqin audio could be retrieved")
    # Sparse real instrument phrases, fading over one another, with quiet natural decay.
    for j,begin in enumerate(np.arange(.3,duration,8.8)):
        a=int(begin*sr); clip=samples[j%len(samples)]; b=min(n,a+len(clip))
        if b<=a: continue
        clip=clip[:b-a]; tt=np.arange(len(clip))/sr
        env=np.minimum(1,tt/.8)*np.minimum(1,(len(clip)/sr-tt)/2.2)
        music[a:b]+=clip*env*.068
    # A very soft reverberant tail, without drums or stingers.
    dry=music.copy()
    for delay,gain in ((.19,.18),(.37,.10),(.67,.05)):
        k=round(delay*sr); music[k:]+=dry[:-k]*gain
    fade=np.minimum(1,t/.55)*np.minimum(1,np.maximum(0,(n/sr-t)/1.2))
    rms=np.sqrt(np.mean(voice**2)+1e-9)
    voice=voice*min(2.5,.14/rms)
    combined=voice+music*fade
    peak=np.max(np.abs(combined))
    if peak>.94: combined*=.94/peak
    return combined.astype(np.float32)
if __name__=="__main__": main_v3()
