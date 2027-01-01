"""Reproducible, offline-first creative renderer. All exports are unsent drafts."""
from __future__ import annotations
import csv, io, json, math, os, re, shutil, subprocess, tempfile, time, zipfile
from dataclasses import dataclass, asdict, replace
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DEFAULT_URL = "https://bella-bona-lunchplan-pfyrtqpt4jjbmhkbujuhof.streamlit.app/"
FORMATS = ("static", "carousel", "video")
PERSONAS = ["Office Manager", "HR / People & Culture", "Workplace / Facility Manager",
            "CFO / Finance", "CEO / Managing Director", "Procurement"]
FOREST="#163E30"; DARK="#102F27"; CREAM="#FAF8EF"; ORANGE="#D84921"; YELLOW="#FFCA56"; WHITE="#FFFFFF"; MUTED="#45584E"
PALE="#E9EEE2"
RES = {"static":(1080,1350), "carousel":(1080,1080), "video":(1080,1920)}
TEMPLATES = json.loads((ROOT/"briefs.json").read_text(encoding="utf-8"))
CTA = "Lunchbudget berechnen"
DISCLOSURE = "CASE-STUDY-KONZEPT · KI-BILD"
FFMPEG_TIMEOUT = 100

@dataclass(frozen=True)
class Brief:
    id:str
    angle:str
    persona:str
    visual:str
    hook:str
    sub:str
    proof:str
    story:list[str]
    variant:str
    variant_sub:str
    city:str="Nürnberg"
    parent_id:str=""
    generation:int=1
    custom:bool=False

def clean_city(city):
    city=" ".join(city.split())
    if not city or len(city)>45 or not re.fullmatch(r"[\wäöüÄÖÜß .()/-]+",city):
        raise ValueError("Enter a city name (1–45 characters).")
    return city

def load_briefs(city="Nürnberg"):
    city=clean_city(city)
    def fill(t):
        return t.replace("{city}",city)
    return [Brief(**{k:([fill(x) for x in v] if isinstance(v,list) else fill(v) if isinstance(v,str) else v)
                    for k,v in row.items()},city=city) for row in TEMPLATES]

def customize(base, persona, hook, sub):
    return replace(base, persona=persona, hook=hook.strip(), sub=sub.strip(),
                   proof="Individuelle Lunchplanung", story=[hook.strip(),sub.strip(),"Lunchbudget im Rechner planen."],
                   custom=True, id=base.id+"C")

def next_brief(b:Brief, parent_id:str):
    # The next batch changes hook, subheading and first two video/carousel panels,
    # and retains the parent for traceability. Keep original fact-checked angle.
    return replace(b, id=b.id+"R", hook=b.variant, sub=b.variant_sub,
                   story=[b.variant,b.variant_sub,"Lunchbudget im Rechner planen."],
                   parent_id=parent_id, generation=b.generation+1)

def validate_url(url):
    p=urlsplit(url)
    if p.scheme!="https" or not p.netloc or p.username or p.password:
        raise ValueError("Use a public HTTPS landing page URL.")
    return url

def creative_id(b,fmt):
    return f"{b.id}-{fmt.upper()}"

def utm(url, b, fmt):
    p=urlsplit(validate_url(url))
    pairs=[(k,v) for k,v in parse_qsl(p.query) if not k.startswith("utm_")]
    def slug(s): return re.sub(r"[^a-z0-9]+","_",s.lower().replace("ü","ue").replace("ö","oe").replace("ä","ae")).strip("_")
    pairs += [("utm_source","linkedin_meta"),("utm_medium","paid_social"),
              ("utm_campaign",slug(b.city)+"_lunch_launch"),("utm_content",creative_id(b,fmt).lower())]
    return urlunsplit((p.scheme,p.netloc,p.path,urlencode(pairs),p.fragment))

def preflight(b,fmt):
    errors=[]; notices=[]
    if fmt not in FORMATS: errors.append("Unknown format")
    if b.persona not in PERSONAS: errors.append("Unknown persona")
    if not re.fullmatch(r"[0-9]{2}[CR]*", b.id): errors.append("Invalid brief ID")
    if not (ASSETS/"photos"/(b.visual+".webp")).is_file(): errors.append("Missing visual")
    if b.visual not in {t["visual"] for t in TEMPLATES}: errors.append("Unknown visual")
    if not b.hook or len(b.hook)>115 or not b.sub or len(b.sub)>180: errors.append("Hook or body missing/too long")
    if any(not s or len(s)>180 for s in b.story) or len(b.story)!=3: errors.append("Story must contain 3 short beats")
    text=" ".join([b.hook,b.sub,b.proof,*b.story]).lower()
    redflags={
      "Testimonial or unverified social proof":r"testimonial|kundenstimme|kundenbewertung|bewertung|vertrauen uns|5 sterne|five stars|five-star|review|100\+ kunden|zufriedene kunden|unsere kunden sagen",
      "Absolute or quantified unsupported claim":r"garantier|guarantee|100\s*%|(?:\d+\s*%\s*(?:weniger|mehr|ersparnis|savings))|klimaneutral|co2-neutral|zero waste|steuerfrei|tax.free|keine steuern",
      "Outbound / personal information":r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|https?://|\b(?:anrufen|call now)\b",
      "False launch proof":r"bereits in .{0,35} (?:verfügbar|aktiv)|jetzt in .{0,35} verfügbar|available now|our customers",
      "Invented quote":r'["„“”«»]',
    }
    for msg,expr in redflags.items():
        if re.search(expr,text,re.I): errors.append(msg)
    if b.custom: notices.append("Custom brief: factual statements must be checked by a human.")
    if b.generation>1: notices.append("Iteration: review the changed hook and claim.")
    notices += ["AI illustration, not actual food/customer/employee evidence.", "Human sign-off required; no publishing integration."]
    return errors,notices

def fnt(size,face="bold"):
    file={"bold":"Inter_700Bold.ttf","regular":"Inter_400Regular.ttf","serif":"PlayfairDisplay_700Bold.ttf",
          "italic":"PlayfairDisplay_700Bold_Italic.ttf"}[face]
    return ImageFont.truetype(str(ASSETS/"fonts"/file),size)

def lines_for(text,font,maxw):
    lines=[]
    for para in text.split("\n"):
        line=""
        for word in para.split():
            maybe=(line+" "+word).strip()
            if font.getlength(maybe)<=maxw: line=maybe
            else:
                if line: lines.append(line)
                line=word
        if line: lines.append(line)
    return lines

def fit_text(draw,text,box,fill,face="bold",maximum=80,minimum=27,leading=1.1,align="left"):
    x,y,w,h=box
    for size in range(maximum,minimum-1,-1):
        font=fnt(size,face); lines=lines_for(text,font,w)
        gap=math.ceil(size*leading)
        if lines and len(lines)*gap<=h and max(font.getlength(l) for l in lines)<=w:
            for i,line in enumerate(lines):
                xx=x if align=="left" else x+(w-font.getlength(line))/2
                draw.text((xx,y+i*gap),line,font=font,fill=fill,anchor="lt")
            return len(lines)*gap
    raise ValueError("Text does not fit design: "+text[:70])

def photo(im, name, box, radius=30):
    x,y,w,h=box
    with Image.open(ASSETS/"photos"/(name+".webp")) as src:
        p=ImageOps.fit(src.convert("RGB"),(w,h),method=Image.Resampling.LANCZOS,centering=(0.5,0.12 if name in {"team","manager"} and w/h>1.8 else 0.5))
    mask=Image.new("L",(w,h),0); ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=radius,fill=255)
    im.paste(p,(x,y),mask)

def shell(size,b,bg=CREAM):
    im=Image.new("RGB",size,bg)
    d=ImageDraw.Draw(im); w,h=size; dark=bg in (FOREST,DARK)
    text=WHITE if dark else FOREST
    d.text((62,54),"Bella",font=fnt(49,"serif"),fill=text,anchor="lt")
    a=fnt(49,"serif").getlength("Bella")
    d.text((62+a+2,54),"&",font=fnt(49,"italic"),fill=YELLOW if dark else ORANGE,anchor="lt")
    a+=fnt(49,"italic").getlength("&")+4
    d.text((62+a,54),"Bona",font=fnt(49,"serif"),fill=text,anchor="lt")
    d.text((w-62,72),DISCLOSURE,font=fnt(23,"bold"),fill="#E4EADF" if dark else MUTED,anchor="rt")
    d.line((62,132,w-62,132),fill="#648276" if dark else "#D8DCD0",width=2)
    return im,d,text

def button(draw,box,label=CTA):
    x,y,w,h=box
    draw.rounded_rectangle((x,y,x+w,y+h),radius=h//2,fill=YELLOW)
    fit_text(draw,label,(x+26,y+(h-38)//2,w-52,48),FOREST,maximum=34,minimum=26,align="center")

def footer(d,w,h,fg=FOREST):
    d.text((62,h-61),"Unabhängige Demo · Keine echte Buchung",font=fnt(23,"regular"),fill=fg,anchor="lb")
    d.text((w-62,h-61),"B2B LUNCH",font=fnt(23,"bold"),fill=fg,anchor="rb")

def static_art(b):
    w,h=RES["static"]; mode=(int(b.id[:2])-1 + (b.generation-1))%3
    if mode==0:
        im,d,fg=shell((w,h),b,CREAM)
        fit_text(d,b.hook,(62,170,956,245),FOREST,"serif",maximum=86)
        fit_text(d,b.sub,(64,430,950,127),MUTED,"regular",maximum=38,minimum=29)
        photo(im,b.visual,(62,580,956,523),34)
        d.rounded_rectangle((82,990,998,1080),radius=18,fill=FOREST)
        fit_text(d,b.proof,(105,1017,870,48),WHITE,maximum=31,minimum=23,align="center")
        button(d,(62,1140,956,90));footer(d,w,h)
    elif mode==1:
        im,d,fg=shell((w,h),b,FOREST)
        photo(im,b.visual,(62,165,956,490),34)
        fit_text(d,b.hook,(62,690,950,215),WHITE,"serif",maximum=75)
        fit_text(d,b.sub,(64,915,950,142),"#E7EEE5","regular",maximum=38,minimum=28)
        button(d,(62,1140,956,90));footer(d,w,h,"#E7EEE5")
    else:
        im,d,fg=shell((w,h),b,CREAM)
        d.rounded_rectangle((62,170,1018,595),radius=34,fill=PALE)
        fit_text(d,b.hook,(92,206,896,232),FOREST,"serif",maximum=78)
        fit_text(d,b.sub,(94,465,896,105),MUTED,"regular",maximum=36,minimum=26)
        photo(im,b.visual,(62,624,956,490),34)
        button(d,(62,1140,956,90));footer(d,w,h)
    return im

def carousel_art(b,k):
    w,h=RES["carousel"]
    bg=FOREST if k==2 else CREAM
    im,d,fg=shell((w,h),b,bg)
    if k==0:
        fit_text(d,b.hook,(62,160,956,226),FOREST,"serif",maximum=74)
        photo(im,b.visual,(62,405,956,495),28)
        d.text((62,940),"WEITER  →",font=fnt(33,"bold"),fill=ORANGE,anchor="lt")
    elif k==1:
        d.rounded_rectangle((62,174,1018,365),radius=28,fill=PALE)
        fit_text(d,b.story[1],(88,207,904,140),FOREST,"serif",maximum=55,minimum=33)
        photo(im,b.visual,(62,391,956,450),28)
        fit_text(d,b.proof,(64,875,952,95),FOREST,"bold",maximum=34,minimum=24)
    else:
        photo(im,b.visual,(62,165,956,318),28)
        fit_text(d,b.story[2],(62,525,956,183),WHITE,"serif",maximum=64,minimum=33)
        button(d,(62,760,956,99))
        fit_text(d,"Kostenloser Demo-Rechner. Keine Buchung.",(62,890,956,68),"#E4EADF","regular",maximum=30)
    d.text((1018,1032),f"{k+1} / 3",font=fnt(27,"bold"),fill=fg,anchor="rb")
    d.text((62,1032),"CASE STUDY · ENTWURF",font=fnt(24,"bold"),fill=fg,anchor="lb")
    return im

def video_art(b,k):
    w,h=RES["video"]
    bg=FOREST if k==2 else CREAM
    im,d,fg=shell((w,h),b,bg)
    # Text and CTA live in the central area, away from common mobile UI overlays.
    for i in range(3):
        d.rounded_rectangle((100+i*300,174,380+i*300,186),radius=6,fill=YELLOW if i<=k else "#C7D1C4")
    hook=[b.hook,b.story[1],b.story[2]][k]
    if k==0:
        fit_text(d,hook,(92,242,896,400),fg,"serif",maximum=98,minimum=45)
        photo(im,b.visual,(92,682,896,782),40)
        fit_text(d,b.proof,(92,1510,896,150),fg,"bold",maximum=45,minimum=29)
    elif k==1:
        photo(im,b.visual,(92,242,896,700),40)
        fit_text(d,hook,(92,1000,896,420),fg,"serif",maximum=86,minimum=40)
        fit_text(d,b.proof,(92,1510,896,150),fg,"bold",maximum=44,minimum=29)
    else:
        photo(im,b.visual,(92,242,896,650),40)
        fit_text(d,hook,(92,950,896,380),WHITE,"serif",maximum=84,minimum=40)
        button(d,(92,1400,896,110))
        fit_text(d,"Kostenloser Demo-Rechner",(92,1548,896,100),"#E4EADF","regular",maximum=36)
    d.text((92,1740),"Unabhängige Demo · Keine echte Buchung",font=fnt(28,"regular"),fill=fg,anchor="lt")
    return im

def ffmpeg_exe():
    if os.environ.get("FFMPEG_BINARY"): return os.environ["FFMPEG_BINARY"]
    path=shutil.which("ffmpeg")
    if path: return path
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:
        raise RuntimeError("FFmpeg is missing. Install requirements.txt or install FFmpeg.") from e

def encode_video(frames,out):
    # Three 3-second scenes with gentle zoom and fade transitions. No music/voice.
    with tempfile.TemporaryDirectory() as tmp:
        paths=[]
        for i,frame in enumerate(frames):
            p=Path(tmp)/f"scene{i}.png"; frame.save(p);paths.append(p)
        cmd=[ffmpeg_exe(),"-hide_banner","-loglevel","error","-y","-filter_complex_threads","1"]
        for p in paths: cmd+=["-i",str(p)]
        filters=[]
        for i in range(3):
            filters.append(f"[{i}:v]scale=1080:1920,zoompan=z='1+0.00025*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=72:s=1080x1920:fps=24,setsar=1,fade=t=in:st=0:d=0.16,fade=t=out:st=2.84:d=0.16[v{i}]")
        cmd += ["-filter_complex",";".join(filters)+";[v0][v1][v2]concat=n=3:v=1:a=0[v]",
                "-map","[v]","-an","-c:v","libx264","-preset","veryfast","-crf","23","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
        run=subprocess.run(cmd,capture_output=True,text=True,timeout=FFMPEG_TIMEOUT)
        if run.returncode: raise RuntimeError("FFmpeg: "+run.stderr[-1000:])

def write_csv(path,rows):
    if not rows:return
    with Path(path).open("w",encoding="utf-8-sig",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def read_csv(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))

def verify_file(path,fmt):
    if not path.is_file() or path.stat().st_size<1000: raise ValueError("Missing or empty output")
    if fmt in ("static","carousel"):
        with Image.open(path) as i:
            if i.size!=RES[fmt]:raise ValueError("Unexpected dimensions")
            i.verify()
    else:
        # Decode and check runtime/size without relying on ffprobe availability.
        proc=subprocess.run([ffmpeg_exe(),"-hide_banner","-i",str(path),"-f","null","-"],capture_output=True,text=True,timeout=40)
        if proc.returncode or "1080x1920" not in proc.stderr or "Duration: 00:00:09." not in proc.stderr:
            raise ValueError("Video did not decode at expected dimensions and duration")

def render_one(b,fmt,root,url=DEFAULT_URL):
    errors,notes=preflight(b,fmt)
    if errors: raise ValueError("; ".join(errors))
    cid=creative_id(b,fmt); folder=root/"creatives"/cid; folder.mkdir(parents=True,exist_ok=False)
    files=[]; preview=folder/"preview.jpg"
    if fmt=="static":
        im=static_art(b); p=folder/"ad.png"; im.save(p,optimize=True);files=[p]; im.thumbnail((540,675));im.save(preview,quality=87)
    elif fmt=="carousel":
        imgs=[carousel_art(b,k) for k in range(3)]
        for k,im in enumerate(imgs):
            p=folder/f"slide_{k+1:02}.png";im.save(p,optimize=True);files.append(p)
        imgs[0].save(folder/"carousel.pdf",save_all=True,append_images=imgs[1:],resolution=108)
        thumb=imgs[0].copy();thumb.thumbnail((540,540));thumb.save(preview,quality=87)
    else:
        frames=[video_art(b,k) for k in range(3)]
        p=folder/"ad.mp4";encode_video(frames,p);files=[p]
        thumb=frames[0].copy();thumb.thumbnail((400,720));thumb.save(preview,quality=87)
    for p in files:verify_file(p,fmt)
    record={"creative_id":cid,"city":b.city,"persona":b.persona,"angle":b.angle,"hook":b.hook,
        "body":b.sub,"ad_copy":b.hook+" "+b.sub+" Kostenlose Demo: "+CTA+".",
        "cta":CTA,"format":fmt,"platform":"Meta / LinkedIn (placement review required)",
        "dimensions":"x".join(map(str,RES[fmt])),"duration_seconds":9 if fmt=="video" else "",
        "files":" | ".join(str(p.relative_to(root)) for p in files),"preview":str(preview.relative_to(root)),
        "carousel_pdf":str((folder/"carousel.pdf").relative_to(root)) if fmt=="carousel" else "",
        "landing_page":utm(url,b,fmt),"visual":b.visual,"visual_origin":"AI-generated illustration; no real customer, employee or product photo",
        "qa_status":"TECHNICAL_PASS · HUMAN_REVIEW_REQUIRED","qa_notes":" | ".join(notes),
        "publish_status":"DRAFT_ONLY","parent_id":b.parent_id,"generation":b.generation}
    (folder/"brief.json").write_text(json.dumps(asdict(b),ensure_ascii=False,indent=2),encoding="utf-8")
    (folder/"creative.json").write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding="utf-8")
    return record

def make_gallery(root,rows):
    import html
    esc=lambda s:html.escape(str(s),quote=True)
    cards=[]
    for r in rows:
        f=esc(r["files"].split(" | ")[0]); pv=esc(r["preview"])
        used= "<video controls preload='none' poster='"+pv+"' src='"+f+"'></video>" if r["format"]=="video" else "<a href='"+f+"'><img src='"+pv+"' alt='"+esc(r["hook"])+"'></a>"
        links=" ".join(f"<a href='{esc(p)}'>Slide {i+1}</a>" for i,p in enumerate(r["files"].split(" | "))) if r["format"]=="carousel" else f"<a href='{f}'>Open asset</a>"
        if r["carousel_pdf"]: links+=f" <a href='{esc(r['carousel_pdf'])}'>PDF</a>"
        cards.append(f"<article data-format='{esc(r['format'])}'>{used}<div class='info'><span>{esc(r['creative_id'])} · {esc(r['format'])}</span><h2>{esc(r['hook'])}</h2><p>{esc(r['angle'])} · {esc(r['persona'])}</p><p>{links}</p></div></article>")
    doc="""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bella&Bona Creative Library</title><style>
    *{box-sizing:border-box}body{margin:0;background:#faf8ef;color:#163e30;font:16px system-ui,sans-serif}main{max-width:1260px;margin:auto;padding:36px 22px}header{border-bottom:1px solid #d5dacd;margin-bottom:28px;padding-bottom:24px}h1{font:700 clamp(38px,6vw,65px) Georgia;margin:12px 0}h2{font:700 22px Georgia;margin:8px 0}p{line-height:1.55}small,span{color:#53675d}button{border:1px solid #bdc9bc;background:white;color:#163e30;padding:10px 20px;border-radius:22px;cursor:pointer;font-weight:700}button.active{background:#163e30;color:white}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(265px,1fr));gap:22px}article{border:1px solid #d9dfd3;border-radius:15px;overflow:hidden;background:white}img,video{width:100%;height:345px;display:block;object-fit:contain;background:#eef0e7}.info{padding:18px}a{color:#2c654e;font-weight:700;margin-right:8px}.filters{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}</style><main><header><small>CASE STUDY · CREATIVE ENGINE</small><h1>Creative library.</h1><p>Finished creative drafts. All images are AI illustrations; none depict actual Bella&Bona customers or employees. Nothing has been published.</p><a href='manifest.csv'>Creative manifest (CSV)</a> <a href='qa_report.csv'>Quality checks (CSV)</a></header><div class='filters'>"""+ "".join(f"<button onclick='filter(this,{json.dumps(fmt)})' class={'active' if fmt=='all' else 'inactive'}>{fmt.title()}</button>" for fmt in ["all",*FORMATS]) + "</div><div class='grid'>"+"".join(cards)+"</div></main><script>function filter(btn,f){document.querySelectorAll('button').forEach(b=>b.classList.remove('active'));btn.classList.add('active');document.querySelectorAll('article').forEach(a=>a.hidden=f!=='all'&&a.dataset.format!==f)}</script></html>"
    (root/"gallery.html").write_text(doc,encoding="utf-8")

def run_batch(briefs,formats,root,url=DEFAULT_URL,progress=None):
    root=Path(root);root.mkdir(parents=True,exist_ok=False);validate_url(url)
    rows=[];qa=[]; selected=[(b,f) for b in briefs for f in formats]
    start=time.monotonic()
    for i,(b,f) in enumerate(selected):
        cid=creative_id(b,f)
        try:
            row=render_one(b,f,root,url);rows.append(row)
            qa.append({"creative_id":cid,"status":"PASS","checks":"Brief validation | claim flags | label | text fits | file decode | dimensions","human_review":"PENDING","notes":row["qa_notes"]})
        except Exception as e:
            folder=root/"creatives"/cid
            if folder.exists():shutil.rmtree(folder)
            qa.append({"creative_id":cid,"status":"BLOCKED","checks":"Preflight or render","human_review":"NOT_READY","notes":str(e)})
        if progress:progress(i+1,len(selected),cid,qa[-1]["status"])
    write_csv(root/"manifest.csv",rows);write_csv(root/"qa_report.csv",qa)
    (root/"briefs_used.json").write_text(json.dumps([asdict(b) for b in briefs],ensure_ascii=False,indent=2),encoding="utf-8")
    (root/"run_summary.json").write_text(json.dumps({"requested":len(selected),"finished":len(rows),"blocked":len(selected)-len(rows),"elapsed_seconds":round(time.monotonic()-start,1),"draft_only":True},indent=2))
    if rows:
        make_gallery(root,rows)
        write_csv(root/"performance_template.csv",[{"creative_id":r["creative_id"],"impressions":"","clicks":"","calculator_leads":"","qualified_leads":"","spend_eur":""} for r in rows])
    return rows,qa

def zip_dir(root):
    root=Path(root);out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():z.write(f,str(f.relative_to(root)))
    return out.getvalue()

def simulate_performance(rows):
    # Deliberately fabricated fixture only; no external ad data.
    results=[]
    for ix,r in enumerate(rows):
        i=int(r["creative_id"][:2]); f=FORMATS.index(r["format"])
        imp=1400+i*137+f*240
        clicks=round(imp*(0.008+((i*3+f*5)%11)*0.0016))
        lead=max(1,round(clicks*(0.055+((i+f)%6)*0.025)))
        qualified=max(0,min(lead,round(lead*(0.15+((i*2+f)%5)*0.1))))
        spend=round(imp*(0.012+f*0.004),2)
        results.append(dict(creative_id=r["creative_id"],impressions=imp,clicks=clicks,calculator_leads=lead,qualified_leads=qualified,spend_eur=spend))
    return results

def parse_performance(raw,manifest):
    known={r["creative_id"]:r for r in manifest}; out=[]; seen=set()
    for row in raw:
        cid=row.get("creative_id","")
        if cid not in known or cid in seen: raise ValueError("Unknown or duplicate creative ID: "+cid)
        seen.add(cid)
        try:
            ns=[int(row[x]) for x in ("impressions","clicks","calculator_leads","qualified_leads")]
            spend=float(row["spend_eur"])
        except (ValueError,TypeError,KeyError):raise ValueError("Fill numeric metrics for "+cid)
        im,cl,le,q=ns
        if not (0<=q<=le<=cl<=im) or not math.isfinite(spend) or spend<0:raise ValueError("Invalid funnel values for "+cid)
        out.append({**row,"impressions":im,"clicks":cl,"calculator_leads":le,"qualified_leads":q,"spend_eur":spend,
                    "ctr_pct":round(100*cl/im,2) if im else 0,"cpl_eur":round(spend/le,2) if le else None,"cpql_eur":round(spend/q,2) if q else None,
                    "angle":known[cid]["angle"],"format":known[cid]["format"]})
    return out

def rank_performance(results):
    # Guard against tiny samples: at least 1,000 impressions and 2 leads.
    eligible=[r for r in results if r["impressions"]>=1000 and r["calculator_leads"]>=2 and r["spend_eur"]>0]
    return sorted(eligible,key=lambda r:(0 if r["qualified_leads"] else 1,r["cpql_eur"] if r["cpql_eur"] is not None else r["cpl_eur"],-r["ctr_pct"]))

def select_winners(ranked,n=3):
    chosen=[];seen=set()
    for r in ranked:
        if r["angle"] in seen:continue
        chosen.append(r);seen.add(r["angle"])
        if len(chosen)>=n:break
    return chosen

def briefs_from_run(root):
    return [Brief(**x) for x in json.loads((Path(root)/"briefs_used.json").read_text(encoding="utf-8"))]

def iterate_winners(root,winners):
    briefs=briefs_from_run(root); by_id={creative_id(b,f):b for b in briefs for f in FORMATS}
    return [next_brief(by_id[w["creative_id"]],w["creative_id"]) for w in winners]

def main():
    import argparse
    parser=argparse.ArgumentParser(description="Generate an offline creative campaign.")
    parser.add_argument("--city",default="Nürnberg")
    parser.add_argument("--out",default="runs/campaign")
    parser.add_argument("--formats",nargs="+",choices=FORMATS,default=list(FORMATS))
    parser.add_argument("--angles",nargs="+",default=[str(i).zfill(2) for i in range(1,11)])
    parser.add_argument("--url",default=DEFAULT_URL)
    args=parser.parse_args()
    briefs=[b for b in load_briefs(args.city) if b.id in args.angles]
    if not briefs:parser.error("No valid angles selected.")
    rows,qa=run_batch(briefs,args.formats,Path(args.out),args.url,
        lambda i,n,c,s:print(f"{i}/{n} {c}: {s}",flush=True))
    print(f"Finished {len(rows)} / {len(qa)}. See {args.out}/gallery.html")
    if len(rows)!=len(qa):raise SystemExit(1)
if __name__=="__main__":main()
