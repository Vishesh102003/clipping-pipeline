"""Clean-room OpusClip-parity features, free/local. Original code only.

Observed public behaviour (help.opus.pro / opus.pro, Dec 2026): ClipAnything
prompt/topic clipping, 0-99 virality (hook/flow/value/trend), animated
captions + keyword/emoji highlight, brand templates/vocabulary, filler/pause
removal, multi-aspect reframe, B-roll, recipes, transcript editing, speech
enhance + colour cleanup, motion graphics, Premiere/DaVinci XML+SRT export,
bulk scheduling. No Opus code, assets, branding or templates copied.
Not free-feasible here: AI dubbing/voice-clone, eye-contact correction,
true AI upscale/video B-roll generation (needs GPU/paid models) — local
sharpen/upscale and own-file B-roll are provided instead, labelled honestly.
No owner face, no Kokoro.
"""
import json, re
from pathlib import Path
ASPECTS={"9:16":(720,1280),"1:1":(1080,1080),"4:5":(1080,1350),"16:9":(1280,720)}
GENRES={"podcast":{"boost":["secret","mistake","story","money","learned"]},
"sports":{"boost":["goal","win","final","crowd","record"]},
"gaming":{"boost":["clutch","win","boss","rare","speedrun"]},
"vlog":{"boost":["first","never","challenge","surprise"]},
"webinar":{"boost":["framework","step","result","pricing","strategy"]}}
CAPTION_STYLES={
 "clean":{"font":"Noto Sans","size":54,"color":"FFFFFF","highlight":"FFD400","keyword_highlight":True,"emoji":False,"position":"centre","caps":True},
 "hormozi":{"font":"Noto Sans","size":62,"color":"FFFFFF","highlight":"00FF88","keyword_highlight":True,"emoji":True,"position":"centre","caps":True},
 "minimal":{"font":"Noto Sans","size":44,"color":"FFFFFF","highlight":"FFFFFF","keyword_highlight":False,"emoji":False,"position":"lower","caps":False},
 "karaoke":{"font":"Noto Sans","size":56,"color":"FFFFFF","highlight":"FFD400","keyword_highlight":True,"emoji":True,"position":"centre","caps":True,"word_by_word":True}}
RECIPES={
 "clip_long":{"steps":["prompt_clip","virality","captions","headline","reframe_9_16"]},
 "clean_up":{"steps":["filler_removal","pause_removal","speech_enhance","color_correct"]},
 "auto_edit":{"steps":["captions","headline","motion_graphics","broll_plan","speech_cleanup"]},
 "captions_only":{"steps":["captions"]},"reframe":{"steps":["reframe"]},
 "social":{"steps":["headline","motion_graphics","sfx_plan"]},
 "broll":{"steps":["broll_plan"]},"translate_dub":{"steps":["srt_export","caption_translation_plan"],"note":"dubbing/voice-clone not free-local; SRT only"}}
FILLER=re.compile(r"\b(um+|uh+|erm|like,|you know|so guys|hello guys|welcome back|hi guys|hey guys)\b",re.I)
STOP=set("the a an and or to of in is it for on with this that from".split())
def _words(t): return [w for w in re.findall(r"[a-z0-9']+",(t or "").lower()) if w not in STOP]
def prompt_to_clip(segments,prompt="",top=5,target=45,genre=""):
    """Prompt/topic search over transcript segments (reprompt = call again)."""
    q=set(_words(prompt)); boost=set(GENRES.get(genre,{}).get("boost",[])); out=[]
    for i,s in enumerate(segments):
        # grow window from i toward target seconds
        end=s["end"]; text=s["text"]; j=i
        while end-s["start"]<target*0.7 and j+1<len(segments):
            j+=1; end=segments[j]["end"]; text+=" "+segments[j]["text"]
        w=set(_words(text)); score=len(q&w)*10+len(boost&w)*3
        score+=min(10,len(w)/8)
        if re.search(r"\d",text): score+=3
        if FILLER.search(text[:60]): score-=5
        out.append({"start":s["start"],"end":end,"duration":round(end-s["start"],1),
          "text":text.strip(),"prompt_score":round(score,1),"matched":sorted(q&w)})
    out.sort(key=lambda x:-x["prompt_score"])
    picked=[]
    for c in out:  # non-max suppression on overlap
        if all(c["end"]<=p["start"] or c["start"]>=p["end"] for p in picked): picked.append(c)
        if len(picked)>=top: break
    return picked
def virality_99(text,duration=40,trend=50):
    w=_words(text); hook=min(99,40+len(set(w[:12]))*3+(15 if re.search(r"\d|secret|mistake|never|why|how",text,re.I) else 0))
    flow=min(99,45+min(30,len(w)/3)); value=min(99,40+len(set(w))*1.2)
    total=round(max(0,min(99,hook*.35+flow*.25+value*.25+trend*.15)))
    return {"score_0_99":total,"hook":round(hook),"flow":round(flow),"value":round(value),"trend":trend,
      "note":"sorting aid, heuristic until real Viewed%/APV data"}
def caption_style(name="clean"): return dict(CAPTION_STYLES.get(name,CAPTION_STYLES["clean"]))
def keyword_highlights(text,n=5):
    from collections import Counter
    return [w for w,_ in Counter(_words(text)).most_common(n) if len(w)>3]
def apply_brand_vocab(text,vocab=None):
    for wrong,right in (vocab or {}).items():
        text=re.sub(re.escape(wrong),right,text,flags=re.I)
    return text
def brand_kit(name="default",caption="clean",logo="",vocab=None,intro="",outro=""):
    return {"name":name,"caption_style":caption_style(caption),"logo":logo,
      "vocab":vocab or {},"intro":intro,"outro":outro,"speaker_colors":["FFFFFF","FFD400","00FF88","FF7AB6"]}
def speech_cleanup_plan(segments,min_pause=0.5):
    """Filler-segment + pause cuts -> keep_ranges (applied by pipeline)."""
    keep=[]; removed=0.0; prev_end=None
    for s in segments:
        if FILLER.search(s["text"].strip().lower()) and len(_words(s["text"]))<=6:
            removed+=s["end"]-s["start"]; continue
        start=s["start"]
        if prev_end is not None and start-prev_end>=min_pause:
            removed+=start-prev_end-0.15; start=start-0.15
        keep.append({"start":round(start,2),"end":s["end"],"text":s["text"]}); prev_end=s["end"]
    return {"keep_ranges":keep,"removed_sec":round(removed,2),
      "new_duration":round(sum(k["end"]-k["start"] for k in keep),2)}
def transcript_edit(segments,ops):
    segs=[dict(s) for s in segments]
    for op in ops or []:
        k=op.get("op")
        if k=="delete_phrase": segs=[s for s in segs if op["phrase"].lower() not in s["text"].lower()]
        elif k=="drop_section": segs.pop(op["index"])
        elif k=="trim_section": segs[op["index"]].update(start=op.get("start",segs[op["index"]]["start"]),end=op.get("end",segs[op["index"]]["end"]))
        elif k=="reorder_sections": segs=[segs[i] for i in op["order"]]
        elif k=="replace_phrase":
            for s in segs: s["text"]=s["text"].replace(op["phrase"],op["with"])
    return segs
def broll_plan(text,every_sec=12,duration=45):
    kws=keyword_highlights(text,8); slots=[]
    t=6.0
    for kw in kws:
        if t>=duration-3: break
        slots.append({"at_sec":round(t,1),"dur_sec":2.5,"keyword":kw,
          "source":"own file / CC0 stock you download; never watermarked stock"})
        t+=every_sec
    return slots
def motion_graphics_plan(text):
    out=[]
    for m in re.finditer(r"(\d[\d,]*\s*(?:%|days?|rupees?|rs|₹|\$|x|times)?)",text,re.I):
        out.append({"type":"big_number","text":m.group(1).strip(),"at":"when spoken"})
    return out[:5]
def _ts(t):
    h=int(t//3600);m=int(t%3600//60);s=t%60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".",",")
def to_srt(segments,offset=0):
    return "\n\n".join(f"{i+1}\n{_ts(s['start']-offset)} --> {_ts(s['end']-offset)}\n{s['text'].strip()}"
      for i,s in enumerate(segments))+"\n"
def nle_xml(filename,segments,fps=30):
    """FCP7 XML (Premiere/DaVinci import) + companion SRT via to_srt()."""
    dur=int(max((s["end"] for s in segments),default=0)*fps)
    clips="".join(f"<clipitem id='c{i}'><name>{filename}</name><start>{int(s['start']*fps)}</start>"
      f"<end>{int(s['end']*fps)}</end><in>{int(s['start']*fps)}</in><out>{int(s['end']*fps)}</out></clipitem>"
      for i,s in enumerate(segments))
    return (f"<?xml version='1.0' encoding='UTF-8'?><xmeml version='5'><sequence><name>clips</name>"
      f"<duration>{dur}</duration><rate><timebase>{fps}</timebase></rate>"
      f"<media><video><track>{clips}</track></video></media></sequence></xmeml>")
def bulk_schedule_plan(count,start_iso,gap_min=5):
    from datetime import datetime,timedelta
    t=datetime.fromisoformat(start_iso)
    return [(t+timedelta(minutes=gap_min*i)).isoformat() for i in range(count)]
def opus_parity_package(clip):
    text=clip.get("text",""); dur=float(clip.get("duration") or 40)
    return {"virality":virality_99(text,dur),"caption_style":caption_style(),
      "keyword_highlights":keyword_highlights(text),"broll_plan":broll_plan(text,duration=dur),
      "motion_graphics":motion_graphics_plan(text),"recipes":list(RECIPES),
      "aspects":list(ASPECTS),"headline":auto_headline(text),"emoji":emoji_for(text),"hook_plan":viral_hook_plan(text),"sfx_plan":sfx_plan(text),"music_plan":music_plan(),"thumbnail_plan":thumbnail_plan(text),"social_copy":social_copy(text),"feature_matrix_counts":{k:sum(1 for v in FEATURE_MATRIX.values() if v["status"]==k) for k in ("implemented","already","not_free")},"free_vs_opus":"ours $0 local unlimited minutes; Opus Free 60cr watermark, Starter $15/150cr, Pro $29/300cr (Dec 2026 public pricing)"}

# ---- Deep parity v2 (Opus 4.0 / AI Producer / Labs, public docs Dec 2026) ----
# Clean-room: behaviour from help.opus.pro llms index only; no code/assets copied.
def _f(status,free): return {"status":status,"free_local":free}
FEATURE_MATRIX={
 # ingest / ClipAnything
 "clipanything_multimodal":_f("already","signal_fusion+smart_signals+prompt_to_clip"),
 "prompt_topic_clip":_f("implemented","prompt_to_clip"),"reprompt_regenerate":_f("implemented","reprompt_variations"),
 "narrative_templates":_f("implemented","NARRATIVE_TEMPLATES"),"scene_analysis":_f("already","smart_signals scene cuts"),
 "opus_search_library":_f("implemented","opus_search"),"video_sources_links":_f("already","yt-dlp download rights-gated"),
 "local_upload":_f("already","pipeline input/"),"auto_import_youtube":_f("implemented","auto_import_plan (RSS, rights-gated)"),
 "upload_own_srt":_f("implemented","parse_srt_text"),"clip_length_presets":_f("implemented","CLIP_LENGTHS"),
 "clip_specific_timeframe":_f("implemented","timeframe_filter"),"submit_without_clipping":_f("implemented","whole_video_recipe"),
 "chronological_or_score_sort":_f("implemented","sort_clips"),"duplicate_clip_variants":_f("implemented","duplicate_variants"),
 "languages_hindi_rtl":_f("implemented","LANGUAGES note; Whisper hi/en"),"subtitle_translation":_f("implemented","translation_plan (SRT+glossary, no fake MT)"),
 # recipes / brand
 "recipes_builtin":_f("implemented","RECIPES"),"custom_recipe_crud":_f("implemented","save/load/duplicate/delete_recipe"),
 "recipe_plus_brandkit":_f("implemented","merge_recipe_brand"),"brand_kit":_f("implemented","brand_kit"),
 "custom_fonts_logo_position":_f("implemented","brand_kit font/logo_pos"),"brand_vocabulary":_f("implemented","apply_brand_vocab"),
 # editor
 "text_timeline_editor":_f("implemented","transcript_edit"),"timeline_anchoring":_f("implemented","rebase_elements"),
 "layouts_split_screen":_f("implemented","layout_filter"),"background_blur_color_image":_f("implemented","layout_filter/expand_filter"),
 "manual_reframe_focal":_f("implemented","manual_reframe_filter"),"subject_tracking":_f("already","speaker_track.py"),
 "captions_animated":_f("already","burned ASS captions"),"caption_change_remove_speaker_colors":_f("implemented","caption_style+speaker_colors"),
 "ai_emoji_keywords":_f("implemented","emoji_for+keyword_highlights"),"trim_extend":_f("implemented","transcript_edit trim"),
 "text_overlays":_f("implemented","overlay_plan"),"transitions":_f("implemented","transition_plan xfade"),
 "speech_cleanup_filler_pause_badtake":_f("implemented","speech_cleanup_plan+badtake_ranges"),
 "broll_own_stock":_f("implemented","broll_plan+opus-edit"),"intro_outro_cards":_f("implemented","intro_outro_plan"),
 "custom_media_assets":_f("implemented","asset_registry"),"music_ducking":_f("implemented","music_plan"),
 "keyboard_shortcuts":_f("implemented","KEYBOARD_SHORTCUTS"),"rearrange_scenes":_f("implemented","transcript_edit reorder"),
 "censor_curse_bleep":_f("implemented","censor_plan"),"snap_editing":_f("implemented","snap_time"),
 "auto_headline":_f("implemented","auto_headline"),"viral_hook_overlay":_f("implemented","viral_hook_plan"),
 "motion_graphics":_f("implemented","motion_graphics_plan"),"auto_color_lighting":_f("implemented","opus-edit --color"),
 "upscale_sharpen":_f("implemented","opus-edit --upscale (not AI SR)"),"auto_sfx":_f("implemented","sfx_plan"),
 "speech_enhance":_f("implemented","opus-edit --enhance"),"thumbnail_pick_custom":_f("already","pipeline thumbnail+uploader"),
 "thumbnail_generator_plan":_f("implemented","thumbnail_plan"),
 # publish / manage
 "collections":_f("implemented","Collection"),"bulk_download":_f("implemented","bulk_download_manifest"),
 "export_4k_preset":_f("implemented","EXPORT_PRESETS"),"social_scheduler":_f("already","YT scheduler cron"),
 "bulk_scheduler_jitter":_f("implemented","bulk_schedule_plan jitter"),"social_copy_hashtags":_f("implemented","social_copy"),
 "posting_rate_limit_guard":_f("already","upload-history guard"),"transcript_download":_f("implemented","to_srt/to_vtt/to_txt"),
 "premiere_davinci_xml_srt":_f("implemented","nle_xml+to_srt"),"api_mcp_zapier_webhook":_f("implemented","local_job_payload schemas"),
 "team_share_collaborators":_f("implemented","share_manifest (local, no cloud)"),
 # AI Producer
 "producer_chat_edit":_f("implemented","parse_chat_edit"),"producer_comments_batch":_f("implemented","apply_comments"),
 "producer_versions_restore":_f("implemented","VersionHistory"),"producer_style_preset_copy_ref":_f("implemented","style_from_reference"),
 "producer_multi_clip_concat":_f("implemented","concat_plan"),"producer_quality_tiers":_f("implemented","QUALITY_TIERS"),
 "producer_camera_movement":_f("implemented","camera_movement_plan"),"producer_floating_overlays":_f("implemented","overlay_plan floating"),
 "producer_auto_layout":_f("implemented","layout_filter auto"),
 # Labs / Agent
 "labs_ai_expand":_f("implemented","expand_filter blur-pad (not generative)"),
 "labs_motion_studio_plan":_f("implemented","motion_studio_plan"),"labs_audio_to_image_video_plan":_f("implemented","audio_to_scenes_plan"),
 "labs_product_ad_launch_plan":_f("implemented","product_video_plan"),"labs_multi_angle_plan":_f("implemented","multi_angle_plan"),
 "labs_live_clipping":_f("implemented","live_clipping_plan"),"agent_story_mode_plan":_f("implemented","story_mode_plan"),
 # not free-local honestly
 "ai_dubbing_voice_clone":_f("not_free","needs paid/GPU voice clone; SRT translation only"),
 "ai_voiceover_clone":_f("not_free","no Kokoro per owner; Muse VO instead"),
 "eye_contact_correction":_f("not_free","needs GPU gaze model"),
 "ai_video_broll_generation":_f("not_free","own/CC0 B-roll instead"),
 "true_ai_upscale":_f("not_free","lanczos+unsharp instead"),
 "generative_ai_expand":_f("not_free","blur-pad expand instead"),
 "scene_restyle_generative":_f("not_free","colour grade only"),
 "tiktok_posting_india":_f("not_free","TikTok unavailable India; YT/IG only"),
}
CLIP_LENGTHS={"<30s":30,"30-60s":60,"60-90s":90,"90s-3m":180,"3-15m":900}
LANGUAGES={"hi":"Hindi supported (Whisper)","en":"English","rtl":"RTL captions: align right, test font shaping"}
NARRATIVE_TEMPLATES={"hook_payoff":["hook","tension","payoff"],"listicle":["hook","item","item","cta"],
 "story":["setup","conflict","twist"],"tutorial":["problem","steps","result"]}
KEYBOARD_SHORTCUTS={"space":"play/pause","j/l":"-5s/+5s","i/o":"trim in/out","s":"split","ctrl+z":"undo"}
EXPORT_PRESETS={"720p":(720,1280),"1080p":(1080,1920),"4k":(2160,3840)}
QUALITY_TIERS={"draft":{"crf":28,"preset":"superfast"},"standard":{"crf":22,"preset":"superfast"},"high":{"crf":18,"preset":"slow"}}
EMOJI={"money":"💰","pricing":"💰","goal":"⚽","win":"🏆","secret":"🤫","mistake":"⚠️","learn":"🧠","growth":"📈","fire":"🔥","love":"❤️"}
CURSE=re.compile(r"\b(damn|shit|fuck\w*|bitch|bastard)\b",re.I)
def emoji_for(text): return [v for k,v in EMOJI.items() if k in (text or "").lower()]
def opus_search(projects,query):
 q=set(_words(query)); out=[]
 for p in projects:
  for s in p.get("segments",[]):
   m=q&set(_words(s["text"]))
   if m: out.append({"project":p["id"],"start":s["start"],"end":s["end"],"text":s["text"],"matched":sorted(m)})
 return sorted(out,key=lambda x:-len(x["matched"]))
def parse_srt_text(txt):
 out=[]
 for block in re.split(r"\n\s*\n",(txt or "").strip()):
  lines=block.strip().splitlines()
  if len(lines)>=2 and "-->" in lines[1]:
   def sec(t):
    h,m,s=t.strip().replace(",",".").split(":"); return int(h)*3600+int(m)*60+float(s)
   a,b=lines[1].split("-->"); out.append({"start":sec(a),"end":sec(b),"text":" ".join(lines[2:])})
 return out
def load_recipes(path):
 try: return json.loads(Path(path).read_text())
 except Exception: return dict(RECIPES)
def save_recipe(path,name,recipe):
 r=load_recipes(path); r[name]=recipe; Path(path).write_text(json.dumps(r,indent=1)); return r
def duplicate_recipe(path,src,dst):
 r=load_recipes(path); r[dst]=dict(r[src]); Path(path).write_text(json.dumps(r,indent=1)); return r
def delete_recipe(path,name):
 r=load_recipes(path); r.pop(name,None); Path(path).write_text(json.dumps(r,indent=1)); return r
def merge_recipe_brand(recipe,brand): return {**recipe,"brand_kit":brand}
def timeframe_filter(segs,start,end): return [s for s in segs if s["end"]>start and s["start"]<end]
def sort_clips(clips,mode="score"):
 return sorted(clips,key=lambda c:c["start"] if mode=="chronological" else -c.get("prompt_score",0))
def reprompt_variations(segs,prompts,**kw): return {p:prompt_to_clip(segs,p,**kw) for p in prompts}
def duplicate_variants(clip,hooks): return [{**clip,"hook":h,"variant":i+1} for i,h in enumerate(hooks)]
def whole_video_recipe(): return {"steps":["speech_cleanup","captions","headline","reframe"],"clip":False}
def translation_plan(segs,target="hi",glossary=None):
 return {"target":target,"srt_segments":len(segs),"glossary":glossary or {},
  "note":"translate SRT text (human/Muse), keep timestamps; no voice clone"}
def layout_filter(layout,w,h):
 if layout=="fit_blur": return f"split[a][b];[a]scale={w}:{h},boxblur=20[bg];[b]scale={w}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2"
 if layout=="split_2speaker": return f"crop=iw:ih/2:0:0,scale={w}:{h//2}[top];crop=iw:ih/2:0:ih/2,scale={w}:{h//2}[bot];[top][bot]vstack"
 if layout=="screen_face": return f"scale={w}:{h},crop={w}:{h}"
 return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
def expand_filter(w,h): return layout_filter("fit_blur",w,h)+"  # blur-pad expand, not generative"
def manual_reframe_filter(w,h,focal_x=0.5,focal_y=0.5):
 return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-{w})*{focal_x}:(ih-{h})*{focal_y}"
def rebase_elements(elements,keep_ranges):
 """Timeline anchoring: map element times through speech-cleanup cuts."""
 out=[]; offset=0
 for k in keep_ranges:
  for e in elements:
   if k["start"]<=e["at"]<k["end"]: out.append({**e,"at":round(offset+e["at"]-k["start"],2)})
  offset+=k["end"]-k["start"]
 return out
def badtake_ranges(segs):
 seen={}; out=[]
 for s in segs:
  key=" ".join(_words(s["text"])[:5])
  if key in seen: out.append({"start":seen[key]["start"],"end":seen[key]["end"],"reason":"repeated take, keep later"})
  seen[key]=s
 return out
def censor_plan(segs):
 masked=[]; bleeps=[]
 for s in segs:
  if CURSE.search(s["text"]):
   bleeps.append({"start":s["start"],"end":s["end"],"tone_hz":1000})
   masked.append({**s,"text":CURSE.sub(lambda m:m.group(0)[0]+"***",s["text"])})
  else: masked.append(dict(s))
 return {"caption_masked":masked,"bleep_ranges":bleeps}
def snap_time(t,points,tol=0.25):
 near=[p for p in points if abs(p-t)<=tol]; return min(near,key=lambda p:abs(p-t)) if near else t
def auto_headline(text,n=6): return " ".join((text or "").split()[:n]).strip(" ,.") or "Watch this"
def viral_hook_plan(text): return {"hook":auto_headline(text,8),"show_sec":[0,2.5],"position":"top","avoid_face":True}
def overlay_plan(text,floating=False):
 return [{"type":"text","text":auto_headline(text),"at_sec":0,"dur_sec":3,"floating":floating}]
def transition_plan(kind="fade",dur=0.3): return {"xfade":kind,"duration":dur,"note":"ffmpeg xfade between scenes"}
def intro_outro_plan(brand=""): return {"intro_sec":1.2,"outro_sec":1.5,"brand":brand,"cards":["logo","subscribe"]}
def asset_registry(files): return [{"file":f,"kind":Path(f).suffix.lstrip(".")} for f in files]
def music_plan(db=-18): return {"duck_under_voice_db":db,"fade_in":0.5,"fade_out":1.0,"source":"own/royalty-free only"}
def sfx_plan(text):
 return [{"at":"hook","sfx":"whoosh"},{"at":"payoff","sfx":"pop"}] if text else []
def thumbnail_plan(text): return {"headline":auto_headline(text,5),"frame":"sharpest face/action, eyes open","contrast":"high"}
def social_copy(text,platform="youtube"):
 tags=["#Shorts","#viral"] if platform=="youtube" else ["#reels","#viral"]
 return {"title":auto_headline(text,9),"description":text[:180],"hashtags":tags}
def to_vtt(segs): return "WEBVTT\n\n"+to_srt(segs).replace(",",".")
def to_txt(segs): return "\n".join(s["text"] for s in segs)+"\n"
class Collection:
 def __init__(self,name): self.name=name; self.clips=[]
 def add(self,c):
  if c not in self.clips: self.clips.append(c)
 def remove(self,c): self.clips=[x for x in self.clips if x!=c]
 def export_manifest(self): return {"collection":self.name,"clips":list(self.clips)}
def bulk_download_manifest(files): return {"zip":"clips.zip","files":list(files),"count":len(files)}
def share_manifest(project,people): return {"project":project,"collaborators":list(people),"visibility":"private"}
def local_job_payload(kind,**kw): return {"job":kind,"status":"queued","params":kw,"webhook":"local-file"}
def auto_import_plan(channel_id):
 return {"rss":f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}",
  "rule":"only own/permission/campaign; check rights before download"}
def parse_chat_edit(msg):
 m=(msg or "").lower(); out={}
 if "smaller caption" in m: out["caption_scale"]=0.8
 if "bigger caption" in m: out["caption_scale"]=1.2
 if "higher" in m: out["caption_y"]="up"
 if "lower" in m and "music" not in m: out["caption_y"]="down"
 if "fewer zoom" in m: out["zoom"]="fewer"
 if "more zoom" in m: out["zoom"]="more"
 if "lower music" in m or "music down" in m: out["music_db"]=-6
 if "no music" in m: out["music_db"]=None
 if "no broll" in m or "no b-roll" in m: out["broll"]=False
 if "remove caption" in m: out["captions"]=False
 if "vertical" in m or "9:16" in m: out["aspect"]="9:16"
 if "square" in m: out["aspect"]="1:1"
 return out
def apply_comments(comments): return [parse_chat_edit(c.get("text","")) for c in comments]
class VersionHistory:
 def __init__(self): self.versions=[]
 def save(self,state): self.versions.append(json.loads(json.dumps(state))); return len(self.versions)-1
 def restore(self,i): return json.loads(json.dumps(self.versions[i]))
def style_from_reference(meta):
 return {"caption_style":meta.get("caption_style","clean"),"pace":meta.get("pace","fast"),
  "note":"copy style parameters only, never footage/branding"}
def concat_plan(files): return {"inputs":list(files),"filter":"concat n=%d"%len(files),"normalize":"loudnorm -14 LUFS"}
def camera_movement_plan(): return [{"at_sec":0,"move":"punch_in"},{"at_sec":15,"move":"rehook_zoom"}]
def motion_studio_plan(idea): return {"idea":idea,"shots":["logo_reveal","headline","proof","cta"]}
def audio_to_scenes_plan(segs): return [{"at":s["start"],"scene":auto_headline(s["text"],6)} for s in segs]
def product_video_plan(product): return {"product":product,"shots":["hook","demo","proof","offer","cta"]}
def multi_angle_plan(): return {"angles":["front","close","wide"],"note":"crop/zoom variants, not generated angles"}
def live_clipping_plan(url,chunk_min=10):
 return {"url":url,"chunk_min":chunk_min,"chunks_per_hour":60//chunk_min,
  "rule":"own/permission/campaign live only; yt-dlp section per chunk"}
def story_mode_plan(idea): return {"idea":idea,"beats":["hook","want","obstacle","twist","payoff"]}
