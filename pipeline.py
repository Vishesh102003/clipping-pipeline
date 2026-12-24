#!/usr/bin/env python3
"""Fast clipping pipeline. Own/permission/campaign ONLY. No posting.
Speed defaults: 720p cap, section download, YouTube captions first
(skip WhisperX), transcript/model cache, base model, superfast export
720x1280@30 bilinear (benchmarked 2026-12-22: 20s clip 15.8s veryfast ->
10.3s superfast, SSIM 0.986 vs veryfast; 1080x1920 = 22.2s, avoid).
No GPU on VM (no /dev/dri, no NVENC device); parallel exports give no
gain on 1.5-CPU quota (29.0s vs 28.2s for 2 clips) and delay clip #1,
so export is sequential, threads=0.
Stages: download -> captions?fallback-clips : transcribe(base)->clips -> approve -> export
"""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
INPUT,WORK,OUT,MODELS=ROOT/"input",ROOT/"work",ROOT/"output",ROOT/"models"
def die(m): print(f"ERROR: {m}",file=sys.stderr);sys.exit(1)
def run(cmd):
    t=time.time();print("+"," ".join(map(str,cmd)),flush=True)
    subprocess.run(cmd,check=True);print(f"[{time.time()-t:.1f}s]")
def rights(a):
    if getattr(a,'rights',None) not in ("own","permission","campaign") or not a.confirm_rights:
        die("Pass --rights own|permission|campaign AND --confirm-rights")
def cmd_download(a):
    rights(a);INPUT.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,"-m","yt_dlp","--js-runtimes","node","--remote-components","ejs:github","-f",f"bv*[height<={a.height}]+ba/b[height<={a.height}]/b",
      "--merge-output-format","mp4","--concurrent-fragments","4","--ignore-errors",
      "--write-subs","--write-auto-subs","--sub-langs",a.sub_langs,
      "--convert-subs","srt","-o",str(INPUT/"%(id)s-%(title).60s.%(ext)s")]
    if a.section: cmd+=["--download-sections",f"*{a.section}","--force-keyframes-at-cuts"]
    cmd.append(a.url);run(cmd)
    (INPUT/"RIGHTS.txt").write_text(f"url={a.url}\nrights={a.rights}\nsection={a.section or 'full'}\n")
def parse_srt(p):
    segs=[];txt=Path(p).read_text(errors="ignore")
    for b in re.split(r"\n\s*\n",txt):
        m=re.search(r"(\d+):(\d+):([\d,]+)\s*-->\s*(\d+):(\d+):([\d,]+)",b)
        if not m: continue
        f=lambda h,mi,s:int(h)*3600+int(mi)*60+float(s.replace(",","."))
        lines=[l.strip() for l in b.splitlines() if l.strip() and "-->" not in l and not l.strip().isdigit()]
        text=re.sub(r"<[^>]+>",""," ".join(lines)).strip()
        if text: segs.append({"start":f(*m.groups()[:3]),"end":f(*m.groups()[3:]),"text":text})
    # dedupe rolling auto-captions
    out=[]
    for s in segs:
        if out and s["text"]==out[-1]["text"]: out[-1]["end"]=s["end"]
        else: out.append(s)
    return {"language":"captions","segments":out}
def find_captions(src):
    stem=Path(src).stem
    cands=sorted(INPUT.glob(stem.split('.')[0]+"*.srt"))
    return cands[0] if cands else None
def transcript_for(src,a):
    """Captions first, then cached transcript, only then WhisperX."""
    WORK.mkdir(parents=True,exist_ok=True)
    out=WORK/(Path(src).stem+".transcript.json")
    if out.exists() and not getattr(a,'force',False):
        print(f"Cache hit transcript {out}");return out
    cap=find_captions(src)
    if cap:
        data=parse_srt(cap)
        # Section download: video starts at section start, captions keep original
        # timeline -> shift caption times back so clip/export times match the file.
        try:
            rights_txt=(INPUT/"RIGHTS.txt").read_text()
            m=re.search(r"section=([0-9:]+)-",rights_txt)
            if m and data["segments"]:
                off=sum(int(x)*60**i for i,x in enumerate(reversed(m.group(1).split(":"))))
                if off and data["segments"][0]["start"]>=off-5:
                    data["segments"]=[{**seg,"start":max(0,seg["start"]-off),"end":max(0,seg["end"]-off)} for seg in data["segments"] if seg["end"]>off]
                    print(f"Section offset -{off}s applied to captions")
        except Exception:
            pass
        if data["segments"]:
            out.write_text(json.dumps(data,ensure_ascii=False,indent=1))
            print(f"YouTube captions used ({cap.name}, {len(data['segments'])} segs) - WhisperX skipped")
            return out
    print("No captions - WhisperX (base, cached model)")
    import whisperx
    # Model cache: default HF cache (~/.cache/huggingface, tiny already cached =
    # no re-download). Set HF_HOME=~/workspace/clipping-pipeline/models/hf to
    # relocate the cache into models/ instead.
    audio=whisperx.load_audio(str(src))
    model=whisperx.load_model(getattr(a,'model','base'),"cpu",compute_type="int8",
        language=getattr(a,'language',None) or None)
    result=model.transcribe(audio,batch_size=8)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=1,default=str));return out
def cmd_transcribe(a):
    t=transcript_for(a.input,a);print("Wrote",t)
SHORTS_MAX=180  # YouTube Shorts limit (3 min); clips never exceed this
def _save(src,clips,transcript=None):
    WORK.mkdir(parents=True,exist_ok=True)
    clips=[(float(c[0]),min(float(c[1]),float(c[0])+SHORTS_MAX),c[2] if len(c)>2 else "") for c in clips]
    from growth import applied_package
    out_clips=[]
    for i,c in enumerate(clips):
        base={"id":i+1,"start":float(c[0]),"end":float(c[1]),
          "duration":round(float(c[1])-float(c[0]),1),"text":(c[2][:600] if len(c)>2 else "")}
        meta=c[3] if len(c)>3 and isinstance(c[3],dict) else {}
        pkg=applied_package({**base,**meta},index=i+1)
        # AUTO-SELECT: top-3 checklist-passing A/B clips are approved by the
        # pipeline itself (growth applied, not just shown). Others wait.
        auto=bool(meta.get("selected_rank",i+1)<=3 and pkg["grade"] in ("A","B")
                  and pkg["applied"]["checklist_passed"])
        out_clips.append({**base,**pkg,"approved":auto,"auto_approved":auto,
          "hook":pkg["applied"]["hook_applied"],
          "segments":meta.get("segments",[])})
    out_clips.sort(key=lambda x:x["applied"]["selected_rank"])
    data={"source":str(src),"transcript":str(transcript) if transcript else None,
          "growth_applied":True,"clips":out_clips}
    out=WORK/(Path(src).stem+".clips.json");out.write_text(json.dumps(data,ensure_ascii=False,indent=1))
    print(f"Wrote {out} ({len(clips)} clips, auto-approved "
          f"{[c['id'] for c in out_clips if c['auto_approved']]}) growth APPLIED")
    return out
def chunk(tpath,maxs):
    maxs=min(maxs,SHORTS_MAX)
    t=json.loads(Path(tpath).read_text());clips=[];start=None;text=""
    for s in t.get("segments",[]):
        if start is None:start=s["start"]
        text+=" "+s["text"].strip()
        if s["end"]-start>=maxs:clips.append((start,s["end"],text));start,text=None,""
    if start is not None and text.strip() and t["segments"]:clips.append((start,t["segments"][-1]["end"],text))
    return [c for c in clips if c[1]-c[0]>=10]
def cmd_clips(a):
    if getattr(a,'clipsai',False):
        from clipsai import ClipFinder,Transcriber
        tr=Transcriber().transcribe(audio_file_path=str(a.input))
        _save(a.input,[(c.start_time,c.end_time,"") for c in ClipFinder().find_clips(transcription=tr)]);return
    t=a.transcript or transcript_for(a.input,a)
    if getattr(a,'chunk',False):  # legacy fixed chunking, explicit only
        _save(a.input,chunk(t,a.max_seconds),transcript=t);return
    from growth import select_candidates
    segs=json.loads(Path(t).read_text()).get("segments",[])
    picked=select_candidates(segs,target=a.max_seconds,top=a.top)
    if not picked: die("No candidate clips >=18s in transcript")
    for c in picked:
        print(f"SELECTED #{c['selected_rank']} {c['start']:.1f}-{c['end']:.1f}s "
              f"grade {c['grade']} score {c['virality_score']} hook={c['hook']!r} trims={c['trim_notes']}")
    _save(a.input,[(c["start"],c["end"],c["text"],c) for c in picked],transcript=t)
def _is_shorts_file(p):
    """True only if existing export probes vertical 9:16 and <=180s."""
    r=subprocess.run(["ffprobe","-v","error","-select_streams","v:0",
      "-show_entries","stream=width,height:format=duration","-of","json",str(p)],
      capture_output=True,text=True)
    try:
        d=json.loads(r.stdout);s=d["streams"][0]
        w,h,dur=int(s["width"]),int(s["height"]),float(d["format"]["duration"])
        return w<h and 0.50<=w/h<=0.60 and 0<dur<=SHORTS_MAX
    except Exception:
        return False
def _probe(p):
    r=subprocess.run(["ffprobe","-v","error","-show_entries",
      "stream=codec_type,codec_name,width,height","-of","json",str(p)],
      capture_output=True,text=True)
    try:return json.loads(r.stdout)["streams"]
    except Exception:return []

def _ass_time(t):
    t=max(0.0,float(t));h=int(t//3600);m=int(t%3600//60);sec=t%60
    return f"{h}:{m:02d}:{sec:05.2f}"
def _ass_escape(t):
    return re.sub(r"[{}]","",str(t)).replace("\n"," ").strip()
def write_ass(clip,path):
    """Burned captions actually rendered: hook overlay 0-2.5s (top) +
    centre bold 1-3 word chunks timed from transcript segments."""
    start=float(clip["start"]); segs=clip.get("segments") or []
    lines=["[Script Info]","ScriptType: v4.00+","PlayResX: 720","PlayResY: 1280","",
      "[V4+ Styles]",
      "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
      "Style: Cap,Noto Sans,54,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,5,40,40,0,1",
      "Style: Hook,Noto Sans,46,&H0000FFFF,&H0000FFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,3,3,1,8,36,36,64,1","",
      "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    hook=(clip.get("applied") or {}).get("hook_applied") or clip.get("hook") or ""
    if hook:
        lines.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(2.5)},Hook,,0,0,0,,{_ass_escape(hook)}")
    # Re-hook overlays at 15s marks + share/save end CTA, burned automatically.
    ap=clip.get("applied") or {}; dur=float(clip["end"])-start
    for rh in ap.get("rehook_overlays") or []:
        t=float(rh["at_sec"])
        if t<dur-1:
            lines.append(f"Dialogue: 1,{_ass_time(t)},{_ass_time(min(t+2.0,dur))},Hook,,0,0,0,,{_ass_escape(rh['line'])}")
    if ap.get("end_cta") and dur>6:
        lines.append(f"Dialogue: 1,{_ass_time(dur-2.0)},{_ass_time(dur)},Hook,,0,0,0,,{_ass_escape(ap['end_cta'])}")
    n=0
    for seg in segs:
        words=_ass_escape(seg.get("text","")).split()
        if not words: continue
        s0=max(0.0,float(seg["start"])-start); s1=max(s0+0.3,float(seg["end"])-start)
        chunks=[" ".join(words[i:i+3]) for i in range(0,len(words),3)]
        step=(s1-s0)/len(chunks)
        for k,ch in enumerate(chunks):
            lines.append(f"Dialogue: 0,{_ass_time(s0+k*step)},{_ass_time(s0+(k+1)*step)},Cap,,0,0,0,,{ch.upper()}")
            n+=1
    if n==0 and clip.get("text"):  # no segment timing: spread words evenly
        words=_ass_escape(clip["text"]).split(); dur=float(clip["end"])-start
        chunks=[" ".join(words[i:i+3]) for i in range(0,len(words),3)]
        step=dur/max(len(chunks),1)
        for k,ch in enumerate(chunks):
            lines.append(f"Dialogue: 0,{_ass_time(k*step)},{_ass_time((k+1)*step)},Cap,,0,0,0,,{ch.upper()}")
            n+=1
    Path(path).write_text("\n".join(lines)+"\n"); return n
def zoom_filter(w,h,dur,ass_path=None,speed=1.0):
    """Pattern interrupts rendered: alternating punch-zoom (1.0x/1.14x)
    every ~4s via split/concat, then burned ASS captions on top."""
    seg_len=4.0; parts=[]; labels=[]; t=0.0; i=0
    while t<dur-0.2:
        e=min(dur,t+seg_len); zoom=1.14 if i%2 else 1.0
        zw,zh=int(w*zoom)//2*2,int(h*zoom)//2*2
        parts.append(f"[0:v]trim={t:.2f}:{e:.2f},setpts=PTS-STARTPTS,"
          f"scale={zw}:{zh}:force_original_aspect_ratio=increase:flags=bilinear,"
          f"crop={w}:{h},fps=30,setsar=1[v{i}]")
        labels.append(f"[v{i}]"); t=e; i+=1
    fc=";".join(parts)+";"+"".join(labels)+f"concat=n={i}:v=1:a=0[vc0]"
    # Auto-fix slow pacing: speed_factor from growth.auto_fix_clip.
    fc+=f";[vc0]setpts=PTS/{speed}[vc]" if speed and speed!=1.0 else ";[vc0]null[vc]"
    if ass_path:
        esc=str(ass_path).replace("\\","/").replace(":","\\:").replace("'","\\'")
        fc+=f";[vc]subtitles='{esc}'[vout]"
    else:
        fc+=";[vc]null[vout]"
    return fc
def enforce_checklist(clip,force=False):
    ap=clip.get("applied") or {}
    if not ap:
        if not force: die(f"clip{clip['id']:02d} has no applied growth package; re-run clips (or --force-checklist)")
        return
    failed=[k for k,v in (ap.get("checklist") or {}).items() if not v]
    if failed and not force:
        die(f"clip{clip['id']:02d} CHECKLIST FAILED {failed} grade={clip.get('grade')} "
            f"warnings={clip.get('warnings')} (fix or --force-checklist)")
    if failed: print(f"WARNING checklist override clip{clip['id']:02d}: {failed}")
def cmd_export(a):
    data=json.loads(Path(a.clips).read_text());src=a.input or data["source"]
    approved=[c for c in data["clips"] if c.get("approved")]
    if a.approve:
        ids={int(x) for x in a.approve.split(",")};approved=[c for c in data["clips"] if c["id"] in ids]
    if not approved:die("No approved/auto-approved clips")
    OUT.mkdir(parents=True,exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    w,h=(1080,1920) if a.full else (540,960) if a.fast else (720,1280)
    preset=a.preset;crf=a.crf if a.crf is not None else (20 if a.fast else 22)
    streams=_probe(src);aud=next((x for x in streams if x["codec_type"]=="audio"),{})
    # Growth is APPLIED by default: burned captions+hook, punch-zoom pattern
    # interrupts, checklist enforced, SEO/pinned/posting sidecar for uploader.
    # --no-growth restores plain centre-crop (and stream-copy fast path).
    for c in approved:
        # Fix-before-posting auto-fix: adjusted trims from growth win.
        ap0=c.get("applied") or {}
        if ap0.get("adjusted_start") is not None:
            c={**c,"start":float(ap0["adjusted_start"]),"end":float(ap0["adjusted_end"])}
        dur=float(c["end"])-float(c["start"])
        if dur<=0 or dur>SHORTS_MAX:
            die(f"clip{c['id']:02d} is {dur:.1f}s; Shorts must be <={SHORTS_MAX}s")
        if not a.no_growth: enforce_checklist(c,force=a.force_checklist)
        dst=OUT/f"{Path(src).stem}-clip{c['id']:02d}-9x16.mp4"
        sidecar=Path(str(dst)+".growth.json")
        if dst.exists() and dst.stat().st_size>100_000 and _is_shorts_file(dst) \
           and (a.no_growth or sidecar.exists()) and not a.force:
            print("Skip complete",dst);continue
        tmp=dst.with_suffix(".tmp.mp4");t0=time.time()
        acodec=["-c:a","copy"] if aud.get("codec_name")=="aac" else ["-c:a","aac","-b:a","128k"]
        if a.no_growth:
            vf=(f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=bilinear,"
                f"crop={w}:{h},fps=30,setsar=1")
            if a.captions:vf+=f",subtitles='{a.captions}':force_style='FontSize=26,Bold=1,Alignment=5,MarginV=0,Outline=3,Shadow=1'"
            run(["ffmpeg","-v","error","-y","-ss",str(c["start"]),"-i",src,"-t",str(dur),
              "-vf",vf,"-c:v","libx264","-preset",preset,"-crf",str(crf),
              "-pix_fmt","yuv420p","-profile:v","high","-level","4.0",
              "-movflags","+faststart","-threads","0"]
              +acodec+[str(tmp)])
        else:
            ass=WORK/f"{Path(src).stem}-clip{c['id']:02d}.ass"
            ncap=write_ass(c,ass)
            speed=float(c['applied'].get('speed_factor') or 1.0)
            fc=zoom_filter(w,h,dur,ass_path=ass,speed=speed)
            print(f"APPLIED clip{c['id']:02d}: hook={c['applied']['hook_applied']!r} "
                  f"captions={ncap} chunks zooms@{c['applied']['pattern_interrupt_zooms_at_sec']} "
                  f"title={c['applied']['seo_title']!r} post={c['applied']['post_at_ist']}")
            # Loudness normalise to Shorts/Reels level (-14 LUFS) + speed;
            # quiet clips lose the mute-scroll and the swipe test.
            af_parts=([f"atempo={speed}"] if speed!=1.0 else [])+\
                ["loudnorm=I=-14:TP=-1.5:LRA=11"]
            afilter=["-af",",".join(af_parts)] if aud.get("codec_name") else []
            if afilter: acodec=["-c:a","aac","-b:a","128k"]
            run(["ffmpeg","-v","error","-y","-ss",str(c["start"]),"-i",src,"-t",str(dur),
              "-filter_complex",fc,"-map","[vout]","-map","0:a?"]+afilter+[
              "-c:v","libx264","-preset",preset,"-crf",str(crf),
              "-pix_fmt","yuv420p","-profile:v","high","-level","4.0",
              "-movflags","+faststart","-threads","0"]
              +acodec+["-shortest",str(tmp)])
        tmp.replace(dst)
        thumb=None
        if not a.no_growth:
            # Thumbnail AUTO-generated on every export (was manual/dashboard):
            # frame at 1s + cover headline burned in; uploader attaches it.
            thumb=str(dst.with_suffix(".thumb.jpg"))
            try:
                class _T: pass
                t=_T();t.input=str(dst);t.at=1.0
                t.text=(c["applied"].get("cover_text") or c["applied"]["hook_applied"])
                t.out=thumb;cmd_thumbnail(t)
            except Exception as e:
                print(f"Thumbnail auto-gen failed (export still OK): {e}");thumb=None
            ap=c["applied"]
            sidecar.write_text(json.dumps({
              "title":ap["seo_title"],"description":ap["seo_description"],
              "tags":ap["seo_tags"],"pinned_comment":ap["pinned_comment"],
              "post_at_utc":ap["post_at_utc"],"post_at_ist":ap["post_at_ist"],
              "hook":ap["hook_applied"],"grade":c.get("grade"),
              "virality_score":c.get("virality_score"),
              "checklist":ap["checklist"],"checklist_passed":ap["checklist_passed"],
              "captions_burned":True,"pattern_interrupt_zooms_at_sec":ap["pattern_interrupt_zooms_at_sec"],
              "series_part":ap.get("series_part"),"end_cta":ap.get("end_cta"),
              "rehook_overlays":ap.get("rehook_overlays"),
              "ab_hook_variants":ap.get("ab_hook_variants"),
              "checklist_override":bool(a.force_checklist and not ap["checklist_passed"]),
              "auto_fixes":ap.get("auto_fixes",[]),"remaining_warnings":ap.get("remaining_warnings",[]),
              "speed_factor":ap.get("speed_factor",1.0),
              "thumbnail":thumb,"cover_text":ap.get("cover_text"),
              "hook_angle":ap.get("hook_angle"),"subscores":c.get("subscores"),
              "smart_signals":ap.get("smart_signals"),
              "duration_sec":round(dur,1),
              "source_clip":str(dst)},ensure_ascii=False,indent=1))
            print("Sidecar",sidecar)
        print(f"Exported {dst} {time.time()-t0:.1f}s {dst.stat().st_size/1e6:.1f}MB")
def cmd_preview(a):
    """Low-res 9:16 preview MP4 for dashboard playback (faststart so it
    streams immediately). Input may be the source (with --start/--end) or
    an already-exported clip (start 0)."""
    dur=float(a.end)-float(a.start)
    if dur<=0 or dur>SHORTS_MAX:die(f"preview range {dur:.1f}s invalid (max {SHORTS_MAX}s)")
    w,h=540,960
    vf=(f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=bilinear,"
        f"crop={w}:{h},fps=30,setsar=1")
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    run(["ffmpeg","-v","error","-y","-ss",str(a.start),"-i",a.input,"-t",str(dur),
      "-vf",vf+",format=yuv420p","-c:v","libx264","-preset","superfast","-crf","28",
      "-pix_fmt","yuv420p","-profile:v","high","-level","4.0",
      "-maxrate","1200k","-bufsize","2400k","-threads","0",
      "-c:a","aac","-b:a","64k","-movflags","+faststart",a.out])
    print(f"Preview {a.out} {Path(a.out).stat().st_size/1e6:.2f}MB")
def cmd_thumbnail(a):
    """720x1280 JPG thumbnail: frame at --at seconds into the input (source
    timeline, or exported clip timeline) + headline burned in at the bottom.
    Text goes through a temp file so quotes/emoji never break drawtext."""
    import textwrap, tempfile
    headline=(a.text or "").strip()
    lines=textwrap.wrap(headline,width=18)[:4] if headline else []
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    vf="scale=720:1280:force_original_aspect_ratio=increase:flags=bilinear,crop=720:1280,setsar=1"
    tmp=None
    if lines:
        fd,tmp=tempfile.mkstemp(suffix=".txt");os.write(fd,"\n".join(lines).encode());os.close(fd)
        font="/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
        # Dark band behind text (bottom ~34%), white bold headline on top.
        vf+=(f",drawbox=x=0:y=ih*0.66:w=iw:h=ih*0.34:color=black@0.55:t=fill"
             f",drawtext=fontfile={font}:textfile={tmp}:fontsize=64:fontcolor=white"
             f":line_spacing=10:x=(w-text_w)/2:y=h*0.70:shadowcolor=black@0.8:shadowx=3:shadowy=3")
    try:
        run(["ffmpeg","-v","error","-y","-ss",str(a.at),"-i",a.input,"-frames:v","1",
          "-vf",vf,"-q:v","3",a.out])
    finally:
        if tmp:os.unlink(tmp)
    print(f"Thumbnail {a.out} {Path(a.out).stat().st_size/1e3:.0f}KB")
def cmd_growth(a):
    from growth import growth_package
    print(json.dumps(growth_package(a.text,a.duration,a.hook,a.caption,a.index),ensure_ascii=False,indent=1))
def cmd_analytics(a):
    from growth import analytics_feedback
    m={}
    for k in ("viewed_pct","apv_pct","views","likes","comments","shares","saves"):
        v=getattr(a,k,None)
        if v is not None: m[k]=v
    print(json.dumps(analytics_feedback(m),ensure_ascii=False,indent=1))
def cmd_campaign(a):
    from growth import campaign_score,brief_compliance,distribution_plan,loophole_stack
    c={"cpm":a.cpm,"india_cpm":a.india_cpm,"budget_remaining":a.budget_remaining,
     "budget_total":a.budget_total,"min_payout":a.min_payout,"cap":a.cap,
     "platforms":a.platforms.split(",") if a.platforms else [],
     "source_age_hours":a.source_age_hours,"application_required":a.application,
     "required_tags":a.required_tags.split(",") if a.required_tags else [],
     "required_handles":a.required_handles.split(",") if a.required_handles else []}
    out=campaign_score(c)
    out["brief"]=brief_compliance(c,a.caption,a.duration,a.posted_minutes_ago)
    out["distribution_plan"]=distribution_plan()
    out["loophole_stack"]=loophole_stack({"expected_views":8000},c)
    print(json.dumps(out,ensure_ascii=False,indent=1))
def cmd_run(a):
    t0=time.time();cmd_download(a)
    newest=max(INPUT.glob("*.mp4"),key=lambda p:p.stat().st_mtime)
    a.input=str(newest);a.transcript=None;a.clipsai=False;a.force=False;a.top=getattr(a,"top",8)
    cmd_clips(a);print(f"Done {time.time()-t0:.1f}s STOPPED at approval gate")
def cmd_doctor(a):
    import speaker_track
    for c in speaker_track.doctor(deep=a.deep):
        mark="OK " if c["ok"] else ("?? " if c["ok"] is None else "FAIL")
        print(f"[{mark}] {c['check']}: {c['detail']}")
    if not speaker_track.load_hf_token(): print("\n"+speaker_track.SETUP_STEPS)
def cmd_speaker_resize(a):
    import speaker_track
    try:
        crops=speaker_track.speaker_crops(a.input)
    except RuntimeError as e: die(str(e))
    print(f"Speaker segments: {len(crops.get('segments') or [])} "
          f"crop {crops['crop_width']}x{crops['crop_height']}")
    if a.crops_out: Path(a.crops_out).write_text(json.dumps(crops,indent=1))
    speaker_track.render_crops(a.input,crops,a.out)
    print("Exported",a.out)
def cmd_prompt_clip(a):
    import opus_parity as op
    t=a.transcript or transcript_for(a.input,a)
    segs=json.loads(Path(t).read_text()).get("segments",[])
    picked=op.prompt_to_clip(segs,a.prompt,top=a.top,target=a.max_seconds,genre=a.genre)
    for c in picked: print(f"PROMPT-CLIP {c['start']:.1f}-{c['end']:.1f}s score={c['prompt_score']} matched={c['matched']} {c['text'][:90]!r}")
    _save(a.input,[(c["start"],c["end"],c["text"],c) for c in picked],transcript=t)
def cmd_opus_edit(a):
    """Free Opus-style edit: multi-aspect reframe, speech enhance, colour,
    upscale-sharpen, logo overlay, own-file B-roll insert, filler/pause cut."""
    import opus_parity as op
    w,h=op.ASPECTS[a.aspect]
    vf=f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps=30,setsar=1"
    if a.color: vf+=",eq=contrast=1.06:saturation=1.12:brightness=0.02"
    if a.upscale: vf+=",unsharp=5:5:0.8:5:5:0.0"
    af="loudnorm=I=-14:TP=-1.5:LRA=11"
    if a.enhance: af="highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3,"+af
    inputs=["-i",a.input]; fc=f"[0:v]{vf}[v0]"; last="v0"; idx=1
    if a.broll:
        inputs+=["-i",a.broll]
        fc+=f";[{idx}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},trim=0:{a.broll_dur},setpts=PTS-STARTPTS+{a.broll_at}/TB[bv]"
        fc+=f";[{last}][bv]overlay=enable='between(t,{a.broll_at},{a.broll_at+a.broll_dur})'[v{idx}]"; last=f"v{idx}"; idx+=1
    if a.logo:
        inputs+=["-i",a.logo]
        fc+=f";[{idx}:v]scale=140:-1[lg];[{last}][lg]overlay=W-w-24:24[v{idx}]"; last=f"v{idx}"; idx+=1
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    run(["ffmpeg","-v","error","-y"]+inputs+["-filter_complex",fc,"-map",f"[{last}]","-map","0:a?",
      "-af",af,"-c:v","libx264","-preset","superfast","-crf","22","-pix_fmt","yuv420p",
      "-profile:v","high","-level","4.0","-movflags","+faststart","-shortest",a.out])
    print(f"OpusEdit {a.out} {w}x{h} aspect={a.aspect}")
def cmd_nle_export(a):
    import opus_parity as op
    segs=json.loads(Path(a.transcript).read_text()).get("segments",[])
    Path(a.out_xml).write_text(op.nle_xml(Path(a.input).name,segs))
    Path(a.out_srt).write_text(op.to_srt(segs)); print("NLE",a.out_xml,a.out_srt)
def cmd_opus_features(a):
    import opus_parity as op
    from collections import Counter
    print(json.dumps({"counts":Counter(v["status"] for v in op.FEATURE_MATRIX.values()),
      "features":op.FEATURE_MATRIX},indent=1,default=dict))
def cmd_opus_chat(a):
    import opus_parity as op; print(json.dumps(op.parse_chat_edit(a.message),indent=1))
def cmd_recipe(a):
    import opus_parity as op
    print(json.dumps(op.RECIPES if not a.name else op.RECIPES[a.name],indent=1))
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(required=True)
    for name in ("download","run"):
        d=sub.add_parser(name);d.add_argument("url")
        d.add_argument("--rights",choices=["own","permission","campaign"]);d.add_argument("--confirm-rights",action="store_true")
        d.add_argument("--height",type=int,default=720,help="max height (default 720)")
        d.add_argument("--section",help="e.g. 00:10:00-00:20:00 download only this part")
        d.add_argument("--sub-langs",default="en",help="exact langs; en.* caused HTTP 429 on auto-translated tracks")
        if name=="run":d.add_argument("--model",default="base");d.add_argument("--language",default="");d.add_argument("--max-seconds",type=int,default=45)
        d.set_defaults(fn=cmd_download if name=="download" else cmd_run)
    t=sub.add_parser("transcribe");t.add_argument("input");t.add_argument("--model",default="base")
    t.add_argument("--language",default="");t.add_argument("--force",action="store_true");t.set_defaults(fn=cmd_transcribe)
    c=sub.add_parser("clips");c.add_argument("input");c.add_argument("--transcript")
    c.add_argument("--fallback",action="store_true",help="(default fast path)")
    c.add_argument("--clipsai",action="store_true",help="slow ClipsAI re-transcribe")
    c.add_argument("--model",default="base");c.add_argument("--language",default="");c.add_argument("--force",action="store_true")
    c.add_argument("--max-seconds",type=int,default=45);c.add_argument("--top",type=int,default=5)
    c.add_argument("--chunk",action="store_true",help="legacy fixed chunking (no auto-select)")
    c.set_defaults(fn=cmd_clips)
    e=sub.add_parser("export");e.add_argument("clips");e.add_argument("--input");e.add_argument("--approve")
    e.add_argument("--captions");e.add_argument("--full",action="store_true",help="1080x1920 (slow, ~2.2x) instead of 720x1280")
    e.add_argument("--fast",action="store_true",help="540x960 superfast crf20, fastest quality-safe")
    e.add_argument("--preset",default="superfast");e.add_argument("--crf",type=int)
    e.add_argument("--no-growth",action="store_true",help="plain export, no captions/zooms/checklist")
    e.add_argument("--force-checklist",action="store_true")
    e.add_argument("--force",action="store_true",help="re-export even if complete")
    e.set_defaults(fn=cmd_export)
    pv=sub.add_parser("preview");pv.add_argument("input")
    pv.add_argument("--start",type=float,default=0);pv.add_argument("--end",type=float,required=True)
    pv.add_argument("--out",required=True);pv.set_defaults(fn=cmd_preview)
    th=sub.add_parser("thumbnail");th.add_argument("input")
    th.add_argument("--at",type=float,default=1.0);th.add_argument("--text",default="")
    th.add_argument("--out",required=True);th.set_defaults(fn=cmd_thumbnail)
    g=sub.add_parser("growth",help="full growth package for a clip");g.add_argument("--text",default="");g.add_argument("--duration",type=float,default=40);g.add_argument("--hook",default="");g.add_argument("--caption",default="");g.add_argument("--index",type=int,default=1);g.set_defaults(fn=cmd_growth)
    an=sub.add_parser("analytics",help="diagnose posted Short metrics");an.add_argument("--viewed-pct",type=float);an.add_argument("--apv-pct",type=float);an.add_argument("--views",type=float);an.add_argument("--likes",type=float);an.add_argument("--comments",type=float);an.add_argument("--shares",type=float);an.add_argument("--saves",type=float);an.set_defaults(fn=cmd_analytics)
    cp=sub.add_parser("campaign",help="score a Content Rewards/Vyro clipping campaign (EV, India rate, budget race, brief)")
    cp.add_argument("--cpm",type=float,default=1);cp.add_argument("--india-cpm",type=float)
    cp.add_argument("--budget-remaining",type=float,default=0);cp.add_argument("--budget-total",type=float)
    cp.add_argument("--min-payout",type=float,default=3);cp.add_argument("--cap",type=float,default=200)
    cp.add_argument("--platforms",default="youtube,instagram");cp.add_argument("--source-age-hours",type=float)
    cp.add_argument("--application",action="store_true");cp.add_argument("--required-tags",default="")
    cp.add_argument("--required-handles",default="");cp.add_argument("--caption",default="")
    cp.add_argument("--duration",type=float,default=45);cp.add_argument("--posted-minutes-ago",type=float)
    cp.set_defaults(fn=cmd_campaign)
    dr=sub.add_parser("doctor",help="check libmagic/models/HF token setup")
    dr.add_argument("--deep",action="store_true",help="also import clipsai resize (slow)")
    dr.set_defaults(fn=cmd_doctor)
    sr=sub.add_parser("speaker-resize",help="speaker-tracking 9:16 (ClipsAI+Pyannote, HF token in secrets/hf_token.txt)")
    sr.add_argument("input");sr.add_argument("--out",required=True)
    sr.add_argument("--crops-out");sr.set_defaults(fn=cmd_speaker_resize)
    pc=sub.add_parser("prompt-clip",help="prompt/topic-to-clip search (Opus ClipAnything-style, free)")
    pc.add_argument("input");pc.add_argument("--prompt",required=True);pc.add_argument("--genre",default="")
    pc.add_argument("--transcript");pc.add_argument("--model",default="base");pc.add_argument("--language",default="")
    pc.add_argument("--force",action="store_true");pc.add_argument("--max-seconds",type=int,default=45)
    pc.add_argument("--top",type=int,default=5);pc.set_defaults(fn=cmd_prompt_clip)
    oe=sub.add_parser("opus-edit",help="multi-aspect reframe+enhance+colour+logo+B-roll (free)")
    oe.add_argument("input");oe.add_argument("--out",required=True)
    oe.add_argument("--aspect",choices=["9:16","1:1","4:5","16:9"],default="9:16")
    oe.add_argument("--logo");oe.add_argument("--broll");oe.add_argument("--broll-at",type=float,default=6)
    oe.add_argument("--broll-dur",type=float,default=2.5);oe.add_argument("--enhance",action="store_true")
    oe.add_argument("--color",action="store_true");oe.add_argument("--upscale",action="store_true")
    oe.set_defaults(fn=cmd_opus_edit)
    ne=sub.add_parser("nle-export",help="Premiere/DaVinci FCP7 XML + SRT")
    ne.add_argument("input");ne.add_argument("--transcript",required=True)
    ne.add_argument("--out-xml",required=True);ne.add_argument("--out-srt",required=True);ne.set_defaults(fn=cmd_nle_export)
    rc=sub.add_parser("recipe",help="saved editing recipes");rc.add_argument("--name",default="");rc.set_defaults(fn=cmd_recipe)
    of=sub.add_parser("opus-features",help="verified Opus parity matrix");of.set_defaults(fn=cmd_opus_features)
    oc=sub.add_parser("opus-chat",help="AI-Producer-style chat edit parser");oc.add_argument("message");oc.set_defaults(fn=cmd_opus_chat)
    a=p.parse_args();a.fn(a)
if __name__=="__main__":main()
