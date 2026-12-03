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
if __name__=="__main__": main()
