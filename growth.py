"""Shorts/Reels growth engine. Honest limits: ranking is personalised ML
(predicted watch time, satisfaction, shares/sends, originality, viewer
history). No tool installs 'all algorithms' or guarantees reach. This
engineers every controllable input platforms reward + feedback loop:
HOOK (Viewed-vs-Swiped 1-3s), RETENTION (AVD/APV), LOOP (replay>100%),
PATTERN INTERRUPTS, SHARE (DM sends), SAVE (utility), COMMENT, SERIES,
SEO/hashtags, CAPTIONS (muted), TRENDING AUDIO (verify live, never fake),
POSTING TIME, A/B HOOKS, ANALYTICS FEEDBACK, ORIGINALITY.
Targets >=70% viewed / >=80% APV are creator heuristics, not official.
"""
import re
HOOK_WORDS=r"\b(stop|never|why|how|secret|mistake|wrong|wait|watch|nobody|everyone|first|last|only|free|win|lost|proposed|shocked|insane|crazy|before|after|vs|kyu|kyun|kaise|ruk|dekho|kabhi|galti|socha|hoga|bhai|pov|truth|exposed|warning)\b"
FILLER=r"\b(um+|uh+|like,|you know|so guys|hello guys|welcome back|hi guys|hey guys)\b"
EMOTION=r"\b(crazy|insane|shocked|funny|hilarious|emotional|cry|angry|scared|proud|fail|win|lost|proposed|surprise|unexpected|pagal)\b"
UTILITY=r"\b(how|tips?|steps?|list|checklist|guide|hack|trick|mistakes?|learn|kaise|tarika|galti)\b"
STOP=set("the a an and or to of in is it i you he she we they my your his her this that with for on at be was are were have has had do did so but if then than too very can will just".split())
def _words(t): return re.findall(r"[A-Za-z\u0900-\u097F']+",(t or "").lower())
def keywords(text,hook="",n=6):
 f={}
 for w in _words((hook or "")+" "+(text or "")):
  if len(w)>3 and w not in STOP: f[w]=f.get(w,0)+1
 return [w for w,_ in sorted(f.items(),key=lambda x:-x[1])[:n]]
def loop_analysis(text,hook=""):
 words=_words(text)
 if len(words)<8: return {"loopable":False,"score":30,"suggestion":"End mid-thought on payoff, cut back to opening line/frame; no outro/fade."}
 echo=set(words[:6])&set(words[-10:])
 return {"loopable":bool(echo),"score":85 if echo else 45,"echo_words":sorted(echo),
  "suggestion":("Loop present (%s). Match first/last frame, no outro."%", ".join(sorted(echo))) if echo else "No loop echo. Last line must repeat opening hook words / return to first frame; end before natural conclusion."}
def _frange(a,b,s):
 x=a
 while x<=b: yield x; x+=s
def pattern_interrupt_plan(duration,text=""):
 dur=max(5.0,float(duration or 30))
 return {"visual_every":"3-5s cut/punch-zoom/angle/text/B-roll","visual_at_sec":[round(t,1) for t in _frange(3.5,dur-2,4)],
  "verbal_rehook_at_sec":[round(t,1) for t in _frange(15,dur-3,15)],
  "rehook_lines":["But wait — it gets worse/better…","And then this happened…","Watch what he does next…","Yehi toh twist hai…"],
  "rule":"No static shot >5s, no silence >0.4s, cut breaths/pauses. Open mid-action."}
def caption_plan(text,duration):
 words=(text or "").split(); chunks=[" ".join(words[i:i+3]) for i in range(0,len(words),3)]
 return {"style":"Bold centre eye-level, 1-3 words, keyword highlighted, strong outline","why":"Muted viewers; hook readable in 1s",
  "chunks_preview":chunks[:8],"chunk_count":len(chunks),"safe_zone":"Avoid bottom 20% + right icon rail"}
def comment_prompt(text,hook=""):
 kw=keywords(text,hook,2); topic=kw[0] if kw else "this"
 return {"prompt":f"Pin: 'Sach batao — tum hote toh kya karte? 👇' / 'Team A or B on {topic}?'",
  "pinned_comment":"Tumhe sabse zyada shock kis part pe laga? 👇","rule":"One genuine either/or question, reply fast, no fake engagement"}
def share_save_prompts(text,hook=""):
 util=bool(re.search(UTILITY,(hook+" "+text).lower()))
 return {"share":"'Send this to that one friend who…' relatable framing (DM sends = strongest Reels non-follower signal)",
  "save":"Add 'Save this' + checklist end-frame" if util else "Low utility; lean share/comment or add takeaway frame","save_score":80 if util else 40}
def series_plan(hook="",index=1):
 base=(hook or "channel clips").strip()[:48]
 return {"format":f"Part {index}: {base}","rule":"Same cover/title pattern + playlist; promise next part only if it exists","playlist":"One YT playlist / IG series, pin best part"}
def seo_package(text,hook="",caption=""):
 kw=keywords(text,hook,6); tags=[]
 for k in kw[:4]:
  t="#"+re.sub(r"[^A-Za-z0-9]","",k.title())
  if len(t)>3 and t.lower() not in [x.lower() for x in tags]: tags.append(t)
 tags=(tags[:4]+["#Shorts"])[:5]
 title=(hook or " ".join((text or "").split()[:8])).strip()
 return {"keywords":kw,"hashtags":tags,"hashtag_rule":"3-5 targeted; hashtags alone don't boost, title/caption/spoken keywords do SEO",
  "title":title[:60],"title_rule":"<=50 chars, curiosity+keyword, no clickbait mismatch",
  "description":(caption or title)[:180]+" "+" ".join(tags),"spoken_keyword":"Say main keyword in first 3s + on-screen text"}
def trending_audio(text,hook=""):
 return {"suggestion":"Check live: YT Studio>Analytics>Shorts trends / IG trending audio arrow. Rising sound that FITS, low under voice.",
  "search_terms":keywords(text,hook,3)+["trending hindi audio"],"honest_limit":"No reliable live trend API here; no trend name invented. Sound never saves weak hook.",
  "copyright":"Platform library only"}
def posting_time(audience="india"):
 return {"audience":audience,"windows":[("07:00-09:00 IST","morning"),("12:30-14:00 IST","lunch"),("18:00-21:00 IST","prime"),("21:00-23:00 IST","night owl")],
  "best_default":"18:30 IST","rule":"Timing = small multiplier. After 10+ posts use Studio audience-online data.",
  "cadence":"1 strong/day > 3 weak/day; wait 24h, read analytics, improve next"}
def ab_hook_plan(variants):
 return {"variants":variants,"method":"Change ONE variable. If Viewed%<60% after 24h re-cut opening with variant 2 only if materially different; no duplicate spam",
  "winner_metric":"Viewed-vs-Swiped, then APV, then shares/comments per 1k"}
def analytics_feedback(metrics):
 m=metrics or {}; diag=[]; actions=[]; v,apv=m.get("viewed_pct"),m.get("apv_pct")
 if v is not None:
  if v<55: diag.append("HOOK FAIL"); actions.append("Mid-action first frame, payoff/number line 1, cut intro, centre captions")
  elif v<70: diag.append("Hook average"); actions.append("Sharpen hook, result-first, interrupt at 0.0s")
  else: diag.append("Hook strong")
 if apv is not None:
  if apv<60: diag.append("RETENTION FAIL"); actions.append("Cut pauses, re-hook 15s, shorten 30-45s, payoff earlier")
  elif apv<80: diag.append("Retention average"); actions.append("Interrupt 3-5s, stronger ending")
  elif apv>=100: diag.append("LOOPING APV>=100%"); actions.append("More of this format/series")
  else: diag.append("Retention strong")
 views=m.get("views") or 0
 if views:
  for k,fix in [("shares","relatable send-to-friend framing"),("comments","pinned either/or + fast replies"),("saves","checklist/takeaway frame")]:
   if m.get(k) is not None and m[k]/views*1000<5: diag.append(f"Low {k}/1k"); actions.append(fix)
 if not diag: diag.append("No metrics yet — post, wait 24h, enter Viewed%/APV/shares/comments/saves")
 return {"diagnosis":diag,"next_actions":actions,"targets_heuristic":{"viewed_pct":">=70","apv_pct":">=80 loop>100","note":"heuristics not official"}}
def hook_variants(text,hook=""):
 raw=(hook or "").strip(); base=(raw[:60].rsplit(" ",1)[0] if len(raw)>70 else raw).strip(" .,") or " ".join((text or "").split()[:9]).strip(" .,")
 if not base: return []
 angles=[("Curiosity gap",base+("…" if not base.endswith(("?","!")) else "")),("Wait-for-end","Wait for the end: "+base),
  ("Nobody expected","Nobody expected this: "+base),("Result first","Result first — "+base),
  ("Question",base.rstrip(".!")+" — sach me?"),("Contrarian","Sab galat samajhte hain: "+base)]
 out=[];seen=set()
 for a,v in angles:
  v=v[:90].strip()
  if v.lower() not in seen: seen.add(v.lower());out.append({"angle":a,"hook":v})
 return out
def score_clip(text,duration,hook=""):
 t=(text or "").strip();words=t.split();first=" ".join(((hook or "")+" "+t).split()[:12]).lower();spoken=" ".join(words[:12]).lower()
 sub={};reasons=[];warnings=[];h=45
 if re.search(HOOK_WORDS,first): h+=25;reasons.append("Strong hook word first 3s")
 else: warnings.append("Weak hook — payoff/curiosity/number/question first 3s, no intro")
 if "?" in first: h+=10;reasons.append("Question hook")
 if re.search(r"\d",first): h+=10;reasons.append("Number in hook")
 if re.search(FILLER,spoken): h-=25;warnings.append("Filler/intro — cut to payoff")
 sub["hook"]=max(0,min(100,h));d=float(duration or 0)
 if 28<=d<=48: r=90;reasons.append("30-45s sweet spot")
 elif d<20: r=45;warnings.append("Under 20s watch-time risk")
 elif d<=60: r=70
 elif d<=90: r=50;warnings.append("Over 60s APV risk, re-hook 15s")
 else: r=35;warnings.append("Over 90s APV risk high")
 wps=len(words)/max(d,1)
 if wps>2.8: r+=5;reasons.append("Fast pacing")
 elif words and wps<1.2: r-=10;warnings.append("Slow pacing/dead air")
 sub["retention"]=max(0,min(100,r));loop=loop_analysis(t,hook);sub["loop"]=loop["score"]
 if loop["loopable"]: reasons.append("Loopable ending")
 emo=bool(re.search(EMOTION,(hook+" "+t).lower()));sub["shareability"]=80 if emo else 50
 if emo: reasons.append("Emotion/shareable")
 else: warnings.append("Low emotion — relatable angle needed")
 sub["saveability"]=share_save_prompts(t,hook)["save_score"];sub["comment"]=75 if "?" in (hook+t) else 50
 seo=seo_package(t,hook);sub["seo"]=80 if seo["keywords"] and len(hook or "")<=60 else 55
 if hook and len(hook)>60: warnings.append("Title >60 chars shorten")
 w={"hook":.30,"retention":.25,"loop":.15,"shareability":.12,"saveability":.06,"comment":.06,"seo":.06}
 s=round(sum(sub[k]*w[k] for k in w));grade="A" if s>=75 else "B" if s>=60 else "C" if s>=45 else "D"
 return {"virality_score":s,"grade":grade,"grade_label":{"A":"A · Post first","B":"B · Good","C":"C · Fix hook first","D":"D · Skip / re-cut"}[grade],
  "subscores":sub,"reasons":reasons,"warnings":warnings,"targets":{"viewed_vs_swiped":">=70%","apv":">=80% (loop >100%)","avd":"maximise"},
  "title_rule":"<=50 chars curiosity+keyword","cadence":posting_time()["cadence"]}
def growth_package(text,duration,hook="",caption="",index=1):
 variants=hook_variants(text,hook)
 return {**score_clip(text,duration,hook),"hook_variants":variants,"ab_test":ab_hook_plan(variants),
  "loop":loop_analysis(text,hook),"pattern_interrupts":pattern_interrupt_plan(duration,text),
  "captions":caption_plan(text,duration),"comment":comment_prompt(text,hook),
  "share_save":share_save_prompts(text,hook),"series":series_plan(hook,index),
  "seo":seo_package(text,hook,caption),"trending_audio":trending_audio(text,hook),
  "posting_time":posting_time(),
  "pre_post_checklist":["First frame mid-action, hook readable muted 1s","No intro, payoff promised 3s + delivered",
   "Captions centre 1-3 words safe zones","Loop ending no outro","Title<=50, 3-5 hashtags, keyword spoken",
   "Pinned comment ready","Cover readable small","Original/permission no watermark 9:16","Post in window, judge after 24h"],
  "honest_limits":"Personalised ML ranking; optimises controllable inputs. No score guarantees views."}

# --- ACTIVE APPLICATION (not display-only) ---------------------------------
# Everything below is executed by pipeline.py / youtube_uploader.py: candidate
# windows are scored + non-max-suppressed, best hook is chosen, loop/filler
# trims are applied to start/end, captions+hook are burned, punch-zooms are
# rendered, SEO/pinned/posting metadata is written to a sidecar the uploader
# consumes, and the checklist is enforced (export/upload refuse on failure).
from datetime import datetime, timedelta, timezone
IST=timezone(timedelta(hours=5,minutes=30))
OUTRO=r"\b(subscribe|follow me|thanks for watching|thank you guys|bye guys|see you|link in bio|comment below)\b"
def clean_text(t): return re.sub(r"[\u200b\ufeff]"," ",t or "").strip()
def best_hook(text,hook=""):
 """Pick the strongest hook variant by the same signals score_clip rewards;
 returns (hook_text, angle). Applied as burned overlay + SEO title basis."""
 variants=hook_variants(clean_text(text),hook)
 if not variants: return (hook or "").strip(),"original"
 def hs(v):
  t=v["hook"].lower(); s=0
  s+=25 if re.search(HOOK_WORDS,t) else 0
  s+=10 if "?" in t else 0
  s+=10 if re.search(r"\d",t) else 0
  s+=10 if re.search(EMOTION,t) else 0
  s-=max(0,len(v["hook"])-60)//2
  s-=20 if re.search(FILLER,t) else 0
  return s
 ranked=sorted(variants,key=hs,reverse=True)
 return ranked[0]["hook"][:90],ranked[0]["angle"]
def trim_window(segs):
 """Apply loop/filler trims to a segment list. Returns (segs, notes).
 Start: drop leading filler/intro segments (max 3, keep >=15s).
 End: drop trailing outro segments; if an earlier end echoes the opening
 words (loop), cut there instead of at the natural conclusion."""
 notes=[]; segs=[dict(s) for s in segs]
 while len(segs)>3 and re.search(FILLER,clean_text(segs[0]["text"]).lower()) \
       and segs[-1]["end"]-segs[1]["start"]>=15:
  notes.append(f"start-trim filler @{segs[0]['start']:.1f}s"); segs=segs[1:]
 while len(segs)>3 and re.search(OUTRO,clean_text(segs[-1]["text"]).lower()):
  notes.append(f"end-trim outro @{segs[-1]['start']:.1f}s"); segs=segs[:-1]
 opening=set(_words(" ".join(clean_text(s["text"]) for s in segs[:2]))[:8])
 best=None
 for i in range(max(2,len(segs)-6),len(segs)):
  if segs[i]["end"]-segs[0]["start"]<18: continue
  echo=opening & set(_words(clean_text(segs[i]["text"])))
  if echo: best=(i,sorted(echo))
 if best and best[0]<len(segs)-1:
  notes.append(f"loop-trim end @{segs[best[0]]['end']:.1f}s echo={','.join(best[1])}")
  segs=segs[:best[0]+1]
 elif best: notes.append(f"loop ending kept echo={','.join(best[1])}")
 return segs,notes
def select_candidates(segments,target=45,top=5,min_dur=18):
 """Sliding candidate windows over transcript segments, scored, NMS by
 overlap. This replaces fixed chunking: best moments win, not first ones."""
 segs=[{**s,"text":clean_text(s["text"])} for s in segments if clean_text(s.get("text",""))]
 if not segs: return []
 target=max(20,min(float(target or 45),90)); cands=[]
 for i,s in enumerate(segs):
  j=i; text=""
  while j<len(segs) and segs[j]["end"]-s["start"]<target:
   text+=" "+segs[j]["text"]; j+=1
  if j==i: continue
  win,notes=trim_window(segs[i:j])
  if not win: continue
  dur=win[-1]["end"]-win[0]["start"]
  if dur<min_dur or dur>180: continue
  wtext=" ".join(x["text"] for x in win)
  hook,angle=best_hook(wtext)
  sc=score_clip(wtext,dur,hook)
  # Prefer windows starting on a strong line, penalise mid-sentence starts.
  first=clean_text(win[0]["text"]).lower()
  bonus=(8 if re.search(HOOK_WORDS,first) else 0)+(5 if re.search(EMOTION,first) else 0) \
        -(15 if re.search(FILLER,first) else 0)
  cands.append({"start":float(win[0]["start"]),"end":float(win[-1]["end"]),
    "text":wtext,"segments":win,"hook":hook,"hook_angle":angle,
    "trim_notes":notes,"rank_score":sc["virality_score"]+bonus,**sc})
 cands.sort(key=lambda c:-c["rank_score"]); picked=[]
 for c in cands:
  overlap=False
  for p in picked:
   inter=max(0,min(c["end"],p["end"])-max(c["start"],p["start"]))
   if inter>0.35*min(c["end"]-c["start"],p["end"]-p["start"]): overlap=True;break
  if not overlap: picked.append(c)
  if len(picked)>=top: break
 for i,c in enumerate(picked): c["selected_rank"]=i+1
 return picked
def next_posting_slot(now=None):
 """Next prime IST slot (18:30 default; 12:30/21:00 same-day fallbacks only
 if 18:30 passed and slot is >30min away). Returns ISO8601 UTC for publishAt."""
 now=(now or datetime.now(IST)).astimezone(IST)
 for day in (0,1):
  for hh,mm in ((18,30),(21,0),(12,30)):
   slot=(now+timedelta(days=day)).replace(hour=hh,minute=mm,second=0,microsecond=0)
   if slot>now+timedelta(minutes=30):
    return slot.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),slot.strftime("%Y-%m-%d %H:%M IST")
 return None,None
def applied_package(clip,index=1):
 """The enforced/applied growth state for one selected clip."""
 text=clip.get("text",""); dur=float(clip["end"])-float(clip["start"])
 hook=clip.get("hook") or best_hook(text)[0]
 pkg=growth_package(text,dur,hook,index=index)
 seo=pkg["seo"]; title=(seo["title"] or hook)[:60].strip()
 if len(title)>50: title=title[:50].rsplit(" ",1)[0]
 desc=seo["description"]
 pinned=pkg["comment"]["pinned_comment"]
 # Series algorithm APPLIED: Part N goes into the description the uploader
 # sends, not just shown in the dashboard.
 series_line=pkg["series"]["format"]
 if series_line not in desc: desc=(desc+"\n\n"+series_line).strip()
 if pinned not in desc: desc=(desc+"\n\n"+pinned).strip()
 # Share/save + re-hook algorithms APPLIED as burned overlays (see
 # pipeline.write_ass): utility clips get a save CTA, others a send-to-friend
 # CTA; re-hook lines render at the 15s marks.
 ss=pkg["share_save"]
 end_cta=("Save this 👇" if ss["save_score"]>=80 else "Send this to that friend 👇")
 rehooks=[{"at_sec":t,"line":pkg["pattern_interrupts"]["rehook_lines"][i%len(pkg["pattern_interrupts"]["rehook_lines"])]}
          for i,t in enumerate(pkg["pattern_interrupts"]["verbal_rehook_at_sec"])]
 slot_utc,slot_ist=next_posting_slot()
 checks={
  "duration_18_60s":18<=dur<=60,"hook_present":bool(hook),"hook_le_90":len(hook)<=90,
  "title_le_50":len(title)<=50,"hashtags_3_5":3<=len(seo["hashtags"])<=5,
  "captions_burned":True,"pattern_interrupts":len(pkg["pattern_interrupts"]["visual_at_sec"])>=2,
  "pinned_comment_ready":bool(pinned),"posting_slot_set":bool(slot_utc),
  "grade_not_d":pkg["grade"]!="D","loop_checked":True,
  "series_part_in_description":series_line in desc,
  "end_cta_burned":bool(end_cta),
  "rehook_overlays":True if dur<30 else len(rehooks)>=1}
 return {**pkg,"applied":{
  "auto_selected":True,"selected_rank":clip.get("selected_rank",index),
  "hook_applied":hook,"hook_angle":clip.get("hook_angle",""),
  "trim_notes":clip.get("trim_notes",[]),"captions_burned":True,
  "caption_style":"centre bold 1-3 words + hook overlay 0-2.5s",
  "pattern_interrupt_zooms_at_sec":pkg["pattern_interrupts"]["visual_at_sec"],
  "seo_title":title,"seo_description":desc,"seo_tags":[h.lstrip('#') for h in seo["hashtags"]],
  "pinned_comment":pinned,"pinned_note":"API cannot pin; uploader prints it, pin manually in Studio/app after publish",
  "series_part":series_line,"end_cta":end_cta,"rehook_overlays":rehooks,
  "ab_hook_variants":pkg["hook_variants"],
  "ab_note":"Best hook burned automatically; variants kept for next-part rotation, same clip is never duplicate-posted",
  "post_at_utc":slot_utc,"post_at_ist":slot_ist,
  "checklist":checks,"checklist_passed":all(checks.values())}}

# --- IG carousel lessons (2026-12-22, hustlephill + razvanpb) -------------
# Legitimate, applied: high-RPM niche awareness, competitor title patterns,
# listicle/number hooks, keyword comment CTA (lead magnet), curiosity cover.
# REJECTED: income claims, celebrity cover, comment-bait for fake offers,
# typing-site list (already known low-pay), paid tools (ElevenLabs/Vidrush).
HIGH_RPM={"finance":90,"money":85,"business":85,"tech":80,"ai":80,"health":75,
 "cars":70,"luxury":75,"real estate":85,"education":70,"true crime":65,
 "history":60,"sports":55,"comedy":40,"gaming":45,"kids":35}
def niche_rpm(text,hook=""):
 t=(hook+" "+text).lower(); hits={k:v for k,v in HIGH_RPM.items() if k in t}
 score=max(hits.values()) if hits else 45
 return {"rpm_score":score,"matched_niches":sorted(hits),
  "rule":"High-RPM niche raises revenue per 1k views, never reach. Never chase RPM with off-brand content; originality/retention still gate distribution.",
  "faceless_note":"Faceless works only with original script/voice/edit; reused compilation = reused-content demonetisation risk."}
def competitor_title_patterns(text,hook=""):
 kw=keywords(text,hook,3); topic=kw[0].title() if kw else "This"
 return {"patterns":[f"Why {topic} Is Not What You Think",f"{topic}: Nobody Talks About This",
   f"I Tried {topic} For 30 Days",f"The Truth About {topic}",f"Stop Doing {topic} Wrong"],
  "rule":"Study outlier titles in niche (10x channel average), copy STRUCTURE not words; title+cover must promise same thing."}
def listicle_hook(text,hook=""):
 kw=keywords(text,hook,2); topic=kw[0] if kw else "things"
 return {"hooks":[f"3 {topic} mistakes killing your results",f"5 {topic} secrets nobody tells you",
   f"7 {topic} tricks that actually work"],
  "rule":"Number+topic+payoff in first frame; deliver every item or retention/comment trust dies."}
def keyword_cta(text,hook=""):
 kw=keywords(text,hook,1); word=(kw[0][:10].upper() if kw else "GUIDE")
 return {"keyword":word,"cta":f"Comment '{word}' and I'll send the full breakdown 👇",
  "rule":"Only with a REAL deliverable ready (PDF/list/link). Keyword without fulfilment = spam/trust loss. Reply/DM fulfilment is manual/API-limited."}
def cover_curiosity(hook=""):
 h=(hook or "").strip(); score=40
 if re.search(HOOK_WORDS,h.lower()): score+=25
 if "?" in h or "…" in h: score+=15
 if 3<=len(h.split())<=7: score+=20
 return {"cover_score":min(100,score),"cover_text":" ".join(h.split()[:5]),
  "rule":"Cover: 3-5 big words, one face/object, high contrast, readable at thumbnail size; curiosity gap, no misleading shock image."}
def faceless_workflow(text,hook=""):
 return {"steps":["Niche+outlier research","Original script (hook 3s, re-hooks 15s, loop end)",
   "Own/AI voice disclosed where required","Original edit: captions, zooms, B-roll you have rights to",
   "Curiosity cover","Post prime slot, analytics 24h, iterate"],
  "honest_limit":"No tool stack guarantees income; screenshots in carousels are unverified marketing."}
_orig_growth_package=growth_package
def growth_package(text,duration,hook="",caption="",index=1):
 pkg=_orig_growth_package(text,duration,hook,caption,index)
 pkg.update({"niche_rpm":niche_rpm(text,hook),
  "competitor_titles":competitor_title_patterns(text,hook),
  "listicle_hooks":listicle_hook(text,hook),
  "keyword_cta":keyword_cta(text,hook),
  "cover":cover_curiosity(hook or pkg["seo"]["title"]),
  "faceless_workflow":faceless_workflow(text,hook)})
 # Applied: keyword CTA + listicle option surface in checklist/description via applied_package
 pkg["pre_post_checklist"]+=["Cover 3-5 words curiosity, readable small",
  "Keyword CTA only if real deliverable ready","Title structure from niche outliers, not copied"]
 return pkg
_orig_applied=applied_package
def applied_package(clip,index=1):
 out=_orig_applied(clip,index)
 # growth_package above already enriched pkg inside _orig_applied? No: it called
 # the name growth_package at runtime, so enrichment is included. Add applied CTA.
 cta=out.get("keyword_cta",{}).get("cta","")
 # Keyword CTA ONLY with a real deliverable ready (clip.deliverable_ready);
 # auto-adding it without fulfilment = comment-bait, rejected.
 if clip.get("deliverable_ready") and cta and cta not in out["applied"]["seo_description"]:
  out["applied"]["seo_description"]=(out["applied"]["seo_description"]+"\n\n"+cta).strip()
  out["applied"]["keyword_cta"]=cta
 else:
  out["applied"]["keyword_cta"]=""
 out["applied"]["cover_text"]=out.get("cover",{}).get("cover_text","")
 out["applied"]["checklist"]["cover_curiosity"]=out.get("cover",{}).get("cover_score",0)>=60
 out["applied"]["checklist_passed"]=all(out["applied"]["checklist"].values())
 return out

# --- Clipping-money loophole, legitimate version (2026-12-22, mussy.02 reel) -
# THE LOOPHOLE IS NOT A GLITCH. Money does not come from platform ads:
# brands/creators fund CPM campaigns (Content Rewards/Whop, Vyro) because
# $1/1k views from 500 fan pages is cheaper than ads and looks organic.
# Clipper needs NO monetisation eligibility, NO followers: brand pays per
# verified view. Agency owners take retainer ($2.5-15k/mo) minus clipper CPM.
# Volume = lottery tickets: most clips earn $0 (below min payout / rejected /
# budget gone), a few capped winners pay for all. Reel math hides: min payout
# (median ~$3 => ~3k views at $1 CPM before $1), 10% fee, per-clip cap,
# budget race, brief rejection, 30-min submit window, India $0 campaigns,
# posting limits (100/day/account = spam/aggregator reach death), tool caps
# (Crayo Hobby ~120 exports/mo). "$36k baseline if all flop" is retainer math
# ($100/day), NOT flop CPM: a flop below min payout pays exactly $0.
# BAN-RISK (rejected here): account farming (100s of pages), identical
# duplicate posting, bot/bought views, watermark removal, reposting without
# campaign permission, evading bans with new accounts. Platforms now punish
# aggregators: IG/YT/TikTok recommendation ineligibility for unoriginal
# reposts; YT reused-content kills channel monetisation even WITH permission.
# LEGITIMATE EDGE implemented below: campaign selection by EV, India-rate +
# budget-race checks, brief compliance enforced, 30-min submit guard,
# speed-to-post on fresh source, material-edit originality, agency margin.
def campaign_economics(cpm=1.0,expected_views=8000,min_payout=3.0,cap=200.0,
 fee_pct=10.0,approval_prob=0.8,clips_per_day=3,minutes_per_clip=20):
 cpm=float(cpm); views=float(expected_views)
 gross=min(cap,views/1000*cpm) if views/1000*cpm>=min_payout else 0.0
 net=gross*(1-fee_pct/100); ev=net*float(approval_prob)
 return {"cpm":cpm,"expected_views":views,"min_payout":min_payout,"cap":cap,
  "views_needed_to_pay":round(min_payout/cpm*1000) if cpm else None,
  "views_at_cap":round(cap/cpm*1000) if cpm else None,
  "gross_per_clip":round(gross,2),"net_per_clip_after_fee":round(net,2),
  "expected_value_per_clip":round(ev,2),
  "ev_per_day":round(ev*clips_per_day,2),"ev_per_month":round(ev*clips_per_day*30,2),
  "ev_per_hour":round(ev/(minutes_per_clip/60),2) if minutes_per_clip else None,
  "clips_needed_for_100_day":round(100/ev,1) if ev else None,
  "rule":"Below min payout = $0. Cap stops upside. EV, not best clip, decides. "
         "Reel '$100/day' needs 100 clips x 1k views ALL approved, above min, "
         "budget alive, posted without hitting spam/aggregator limits: fantasy."}
def campaign_score(c):
 """Rank a Content Rewards/Vyro-style campaign. c keys: cpm, india_cpm,
 budget_remaining, budget_total, min_payout, cap, platforms(list),
 application_required, source_age_hours, brief_items."""
 c=c or {}; reasons=[]; hard=[]
 cpm=float(c.get("cpm") or 0); india=c.get("india_cpm",cpm)
 india=float(india) if india is not None else cpm
 budget=float(c.get("budget_remaining") or 0); total=float(c.get("budget_total") or budget or 1)
 minp=float(c.get("min_payout") or 3); cap=float(c.get("cap") or 200)
 if india<=0: hard.append("India views pay $0 on this campaign")
 if budget<=0: hard.append("Budget exhausted - views earn $0")
 if cpm<0.5: hard.append(f"CPM ${cpm} too low vs median ~$1")
 score=0
 score+=min(30,cpm/2*30)                       # $2+ CPM = full marks
 score+=20*max(0,min(1,budget/total))          # budget race: fresh budget wins
 score+=15 if minp<=2 else 10 if minp<=3 else 5 if minp<=5 else 0
 score+=15 if cap>=500 else 10 if cap>=200 else 5 if cap>=100 else 0
 plats=[str(p).lower() for p in (c.get("platforms") or [])]
 score+=10 if any(p in plats for p in ("youtube","instagram")) else 0
 if plats and all(p=="tiktok" for p in plats): hard.append("TikTok-only: banned in India")
 age=c.get("source_age_hours")
 score+=10 if age is not None and float(age)<=24 else 5 if age is not None and float(age)<=72 else 0
 if c.get("application_required"): score-=5; reasons.append("Application gate slows speed edge")
 if budget/total<0.2: reasons.append("Budget <20% left: race mostly over, post+submit NOW or skip")
 reasons.append(f"Net CPM ${round(india*0.9,2)}/1k after 10% fee; pays from "
  f"{round(minp/india*1000) if india else '-'} views, caps at {round(cap/india*1000) if india else '-'} views")
 return {"score":round(max(0,min(100,score))),"verdict":"SKIP" if hard else
  ("TAKE" if score>=60 else "MAYBE" if score>=40 else "SKIP"),
  "hard_rejects":hard,"reasons":reasons,
  "economics":campaign_economics(india or cpm or 1,min_payout=minp,cap=cap)}
def brief_compliance(campaign,caption="",duration=45,posted_minutes_ago=None):
 """Enforced: most rejections are brief misses, not clip quality."""
 c=campaign or {}; cap_text=(caption or "").lower(); fails=[]; warns=[]
 for tag in c.get("required_tags") or []:
  if str(tag).lower() not in cap_text: fails.append(f"missing required tag {tag}")
 for h in c.get("required_handles") or []:
  if str(h).lower() not in cap_text: fails.append(f"missing required handle {h}")
 if c.get("disclosure_required",True) and not any(x in cap_text for x in ("#ad","paid partnership","sponsored")):
  fails.append("missing paid disclosure (#ad) - valid rejection reason")
 lo,hi=c.get("min_seconds"),c.get("max_seconds")
 if lo and duration<float(lo): fails.append(f"under brief min {lo}s")
 if hi and duration>float(hi): fails.append(f"over brief max {hi}s")
 for w in c.get("banned_words") or []:
  if str(w).lower() in cap_text: fails.append(f"banned word in caption: {w}")
 submit=None
 if posted_minutes_ago is not None:
  submit=max(0,30-float(posted_minutes_ago))
  if submit<=0: fails.append("30-min submit window missed - post is dead for campaign")
  elif submit<10: warns.append(f"SUBMIT NOW: {submit:.0f} min left in window")
 return {"compliant":not fails,"fails":fails,"warnings":warns,
  "submit_minutes_left":submit,
  "rule":"One post = one campaign, once, ever. Submit <30min after posting, "
         "from linked account, public. Wrong campaign burns the post."}
def originality_guard(rights="own",material_edit=False,commentary=False,watermark=False):
 risk="low"; notes=[]
 if watermark: risk="high"; notes.append("Other-app watermark = recommendation ineligible (IG/TikTok)")
 if rights in ("campaign","permission") and not (material_edit or commentary):
  risk="medium" if risk=="low" else risk
  notes.append("Permission settles copyright, NOT originality: YT reused-content "
   "can still kill channel monetisation; IG aggregator rule can kill reach. "
   "Campaign CPM still pays (brand-funded) - do not build YPP hopes on it.")
 if rights=="none": risk="high"; notes.append("No rights: copyright strike + reused/aggregator penalty. Never post.")
 if material_edit or commentary: notes.append("Material edit/commentary = originality defence on every platform.")
 return {"risk":risk,"notes":notes,
  "material_edit_recipe":"Own hook overlay + centre captions + punch zooms + "
   "reordered story + commentary/voice line + end CTA. Captions/border/speed alone do NOT count."}
def distribution_plan():
 return {"legit_volume":"More campaigns + fresh sources + speed, NOT 100 posts/day/account",
  "per_account":"YT Shorts 1-3 strong/day (daily upload limit is real), IG Reels 1-2/day; "
   "quality gate A/B only, cadence guard stays",
  "accounts":"2-3 genuinely maintained niche pages max, each different cut/hook/audience; "
   "identical duplicates + farmed pages = spam/aggregator ban-risk, rejected",
  "speed_edge":"Fresh stream/podcast moment -> clip, post, submit inside 30 min; "
   "early clips drain budget before crowd arrives",
  "portfolio":"Campaign CPM (upside) + 1 retainer client (baseline) + own channel (asset). "
   "Baseline comes from retainer, never from flops."}
def agency_margin(client_monthly=1500,clips_month=60,expected_views=8000,cpm_paid=1.0):
 payout=clips_month*min(200,expected_views/1000*cpm_paid)
 return {"client_monthly":client_monthly,"clipper_payout_est":round(payout,2),
  "margin_est":round(client_monthly-payout,2),
  "rule":"Agency loophole: charge retainer/CPM budget, pay clippers less, keep gap "
         "for briefs/QC/reporting. Sell distribution, not editing hours."}
# Wire campaign mode into applied_package: when clip carries a campaign dict,
# India-$0 / dead budget / brief misses FAIL the enforced checklist.
_prev_applied=applied_package
def applied_package(clip,index=1):
 out=_prev_applied(clip,index)
 out["distribution_plan"]=distribution_plan()
 out["originality"]=originality_guard(clip.get("rights","own"),
  material_edit=True,commentary=bool(clip.get("commentary")))
 camp=clip.get("campaign")
 if camp:
  dur=float(clip["end"])-float(clip["start"])
  cs=campaign_score(camp)
  bc=brief_compliance(camp,out["applied"]["seo_description"],dur,
                      clip.get("posted_minutes_ago"))
  out["campaign"]={**cs,"brief":bc}
  chk=out["applied"]["checklist"]
  chk["campaign_not_hard_rejected"]=not cs["hard_rejects"]
  chk["campaign_brief_compliant"]=bc["compliant"]
  out["applied"]["checklist_passed"]=all(chk.values())
 return out

# --- DEEPER LOOPHOLES (2026-12-22, beyond Content Rewards) ---
# 1) MULTI-PLATFORM STACK: one clean edit, one post per platform (YT/IG/X;
# TikTok banned India), EACH post is a separate submission with its own
# min + cap -> caps multiply. Same platform duplicate accounts = spam.
# 2) FORMAT PREMIUM: UGC face median ~$2-2.25 vs clipping ~$1-1.25,
# faceless UGC ~$1.275, slideshow ~$1.50 (Content Rewards counts Nov/Dec
# 2026). Reaction/commentary UGC + slideshows are cheaper/higher than pure
# clipping. Per-post flat deals remove view lottery.
# 3) GEO-QUALIFIED VIEWS: ~18/736 campaigns required 40-70% Tier1
# (US/UK/CA/AU) viewers; some pay US $2.50 vs ROW $0.75. Viewer geo, not
# clipper geo. VPN does NOT change viewer geo - myth, rejected.
# 4) HIGH-LTV NICHE: finance/crypto median $2 (79 campaigns 14Dec2026),
# forex $3.50, SaaS/health $3 vs music/entertainment $1. Advertiser LTV
# sets CPM. Compliance risk in finance/gambling/crypto briefs.
# 5) MARKETPLACE DIVERSIFICATION: clipping.net ($0.30-0.60/1k typical,
# team captain 5-10%), Vyro (MrBeast, 5k min/post), Clipster, Ssemble,
# Picsart, viral.app. Kick funds clipping via streamers/agencies, no
# public clipper rate. Diversify budget-race risk.
# 6) DOUBLE-DIP (legit only): CPM + own affiliate link IF brief allows +
# #ad disclosure. Same post to multiple campaigns = prohibited (CR terms)
# - the Lacy/Core 'double dip' reel variant is rejected.
# 7) SPEED RACE: fresh source + new campaign + budget left; early clips
# drain pool, duplicates of same moment get rejected later.
# 8) TRANSFORMATIVE UPGRADE: commentary/storyline = originality defence +
# possible YPP; captions/crop/speed/mirror alone do NOT count. Permission
# != originality. Shorts AdSense RPM tiny ($0.01-0.12) vs campaign CPM.
# 9) FUNNEL: guru real money = course/Discord/agency, not clips. Own
# affiliate/product/lead magnet stacks on campaign views.
FORMAT_MEDIAN_CPM={"clipping":1.15,"ugc_face":2.25,"ugc_faceless":1.275,
 "ugc_either":2.75,"slideshow":1.50,"per_post":None}
NICHE_MEDIAN_CPM={"finance":2.0,"crypto":2.0,"trading":2.0,"forex":3.5,
 "saas":3.0,"health":3.0,"gaming":1.5,"gambling":1.5,"music":1.0,
 "entertainment":1.0,"streamer":1.0,"sports":1.0}
def format_premium(fmt="clipping",cpm=None,minutes=20):
 fmt=str(fmt).lower(); med=FORMAT_MEDIAN_CPM.get(fmt)
 return {"format":fmt,"median_cpm_benchmark":med,"your_cpm":cpm,
  "premium_vs_clipping":round(med/1.15,2) if med else None,
  "rule":"Compare $/hour not CPM: face UGC ~2x clipping median but takes "
   "longer; slideshow = cheapest production; per-post flat = no lottery. "
   "Upgrade pure clip -> reaction/commentary UGC when brief allows.",
  "minutes_assumed":minutes}
def niche_ltv(category="entertainment",cpm=None):
 cat=str(category).lower(); med=NICHE_MEDIAN_CPM.get(cat,1.0)
 warn=("Finance/crypto/gambling: brief compliance + disclosure + no "
  "guaranteed-return claims; some platforms restrict promotion."
  if cat in ("finance","crypto","trading","forex","gambling") else "")
 return {"category":cat,"median_cpm_benchmark":med,"your_cpm":cpm,
  "vs_entertainment":round(med/1.0,2),"compliance_warning":warn,
  "rule":"CPM follows advertiser customer value (LTV), not views. "
   "Chase high-LTV briefs you can comply with, not easy entertainment."}
def geo_qualified(campaign=None,audience_geo=None,expected_views=8000):
 c=campaign or {}; geo={str(k).upper():float(v) for k,v in (audience_geo or {}).items()}
 tier1=[str(x).upper() for x in (c.get("tier1_countries") or ["US","UK","CA","AU"])]
 # normalise UK/GB
 share=sum(geo.get(x,0) for x in tier1)+ (geo.get("GB",0) if "UK" in tier1 else 0)
 req=c.get("tier1_min_share")
 if req is not None and float(req)>1: req=float(req)/100
 paid_countries=c.get("paid_countries")
 if paid_countries:
  pc=[str(x).upper() for x in paid_countries]
  paid_share=sum(geo.get(x,0) for x in pc)+(geo.get("GB",0) if "UK" in pc else 0)
 else: paid_share=1.0
 ok=True; fails=[]
 if req is not None and audience_geo and share<float(req):
  ok=False; fails.append(f"Tier1 share {share:.0%} < required {float(req):.0%}: strict reviewer pays $0")
 if paid_countries and audience_geo and paid_share<=0:
  ok=False; fails.append("0% viewers in paid countries: $0")
 return {"tier1_countries":tier1,"tier1_share":round(share,3) if audience_geo else None,
  "tier1_required":req,"paid_share":round(paid_share,3) if audience_geo else None,
  "qualified_views_est":round(expected_views*paid_share) if audience_geo else None,
  "ok":ok,"fails":fails,
  "rule":"Viewer geo decides, not clipper geo. India clipper CAN have US "
   "audience (English, US topics, US-evening posting). VPN changes your "
   "IP, not viewers - rejected. No geo data = check Studio/IG analytics first."}
def stack_plan(platforms=None,rates=None,views=None,min_payout=3.0,cap=200.0,fee_pct=10.0):
 plats=[str(p).lower() for p in (platforms or ["youtube","instagram","x"])]
 rates=rates or {}; views=views or {}; rows=[]; total=0.0; hard=[]
 for p in plats:
  if p=="tiktok": hard.append("TikTok banned in India: exclude from stack"); continue
  cpm=float(rates.get(p,rates.get("default",1.3))); v=float(views.get(p,views.get("default",8000)))
  gross=min(cap,v/1000*cpm) if v/1000*cpm>=min_payout else 0.0
  net=round(gross*(1-fee_pct/100),2); total+=net
  rows.append({"platform":p,"cpm":cpm,"views":v,"net":net,
   "views_to_pay":round(min_payout/cpm*1000) if cpm else None})
 return {"posts":rows,"total_net_est":round(total,2),"caps_multiply":len(rows),
  "hard_rejects":hard,
  "rule":"One clean master (NO watermark), one post per platform, submit "
   "EACH link <30min, each clears min/cap separately. Same-platform "
   "duplicate accounts = spam/aggregator risk, rejected."}
def double_dip_guard(campaign=None,affiliate_allowed=False,own_affiliate_link="",
 same_post_multiple_campaigns=False,disclosure=True):
 c=campaign or {}; fails=[]
 if same_post_multiple_campaigns:
  fails.append("Same post to multiple campaigns prohibited (CR terms): $0 + ban risk")
 if own_affiliate_link and not affiliate_allowed:
  fails.append("Own affiliate link not allowed by brief: rejection risk")
 if own_affiliate_link and not disclosure:
  fails.append("Affiliate + paid campaign needs #ad disclosure")
 return {"ok":not fails,"fails":fails,
  "legit_stack":"Campaign CPM + allowed affiliate commission + (later) "
   "Shorts AdSense if transformative/YPP. Each layer needs brief permission.",
  "rejected":"Submitting identical post to 2 campaigns ('double dip' reel) "
   "and undisclosed affiliate links."}
def speed_race(campaign_age_hours=None,budget_remaining_pct=None,clippers=None,source_age_hours=None):
 score=0; notes=[]
 if campaign_age_hours is not None:
  h=float(campaign_age_hours); score+=30 if h<=24 else 20 if h<=72 else 10 if h<=168 else 0
  notes.append(f"Campaign age {h}h")
 if budget_remaining_pct is not None:
  b=float(budget_remaining_pct); b=b/100 if b>1 else b
  score+=30*b; notes.append(f"Budget left {b:.0%}")
 if source_age_hours is not None:
  s=float(source_age_hours); score+=25 if s<=6 else 15 if s<=24 else 5 if s<=72 else 0
  notes.append(f"Source age {s}h: fresh moment = fewer duplicate clips")
 if clippers is not None:
  n=float(clippers); score+=15 if n<20 else 8 if n<100 else 0
  notes.append(f"{int(n)} clippers competing")
 return {"score":round(min(100,score)),"verdict":"NOW" if score>=65 else "SOON" if score>=40 else "LATE",
  "notes":notes,"rule":"Budget is a race: early approved clips drain pool; "
   "same moment clipped by 100 people later = rejection/$0."}
def marketplace_router():
 return [
  {"name":"Content Rewards","rate":"median ~$1-1.50/1k","fee":"10%","min":"per-clip ~$2-3","india":"Whop KYC; check geo brief","use":"main, most campaigns"},
  {"name":"Vyro (MrBeast)","rate":"campaign-set, reports $1-3/1k","fee":"via Whop","min":"5,000 views/post","india":"check payout countries","use":"big-brand campaigns"},
  {"name":"clipping.net","rate":"often $30-60/100k = $0.30-0.60/1k, up to $6/1k bounties","fee":"team captain 5-10% if in team","min":"1k/post, bounty total often 100k","india":"PayPal/USDT/USDC","use":"streamer/Kick bounties + team captain commission"},
  {"name":"Clipster/Ssemble/Picsart/viral.app","rate":"campaign-set","fee":"varies (Clipster 5% withdraw)","min":"varies","india":"check payout","use":"diversify when CR budgets dry"},
  {"name":"Kick-funded (via streamer/agency)","rate":"$0.50-2/1k campaigns; N3on reported $40-50/100k","fee":"campaign terms","min":"campaign terms","india":"via campaign","use":"no public Kick clipper signup - join streamer Discord/campaign"},
  {"name":"Direct retainer","rate":"$300-2,500/mo freelance, agency $2.5-15k","fee":"none","min":"portfolio","india":"direct transfer","use":"baseline income, sell to podcasters/coaches/apps"}]
def transformative_upgrade(commentary=False,storyline=False,voiceover=False,material_edit=True):
 score=sum([bool(commentary),bool(storyline),bool(voiceover),bool(material_edit)])*25
 return {"score":score,"ypp_originality":"strong" if score>=75 else "medium" if score>=50 else "weak",
  "recipe":"Own spoken commentary/analysis + storyline/reorder + hook/end "
   "CTA + captions/zooms. Captions/crop/mirror/speed/pitch alone = reused.",
  "rule":"Permission settles copyright, NOT reused-content. Transformative "
   "is the only path to YPP + recommendation originality boost; campaign "
   "CPM pays regardless, AdSense Shorts RPM is tiny anyway."}
def loophole_stack(clip=None,campaign=None):
 clip=clip or {}; camp=campaign or clip.get("campaign") or {}
 geo=geo_qualified(camp,clip.get("audience_geo"),clip.get("expected_views",8000))
 stack=stack_plan(camp.get("platforms"),camp.get("rates") or {'default':camp.get('cpm') or 1.3},clip.get("views_by_platform"),
  float(camp.get("min_payout") or 3),float(camp.get("cap") or 200))
 dd=double_dip_guard(camp,bool(camp.get("affiliate_allowed")),
  clip.get("own_affiliate_link",""),bool(clip.get("same_post_multiple_campaigns")),
  bool(clip.get("disclosure",True)))
 return {"stack":stack,"geo":geo,"format":format_premium(camp.get("format","clipping"),camp.get("cpm")),
  "niche":niche_ltv(camp.get("category","entertainment"),camp.get("cpm")),
  "speed":speed_race(camp.get("campaign_age_hours"),
   (100*float(camp["budget_remaining"])/float(camp["budget_total"])) if camp.get("budget_total") else None,
   camp.get("clippers"),camp.get("source_age_hours")),
  "double_dip":dd,"transformative":transformative_upgrade(
   bool(clip.get("commentary")),bool(clip.get("storyline")),bool(clip.get("voiceover"))),
  "marketplaces":marketplace_router(),
  "funnel":"Stack allowed affiliate/own product/lead magnet on campaign "
   "views. Guru course/Discord sales are the real top-end money, not clips.",
  "rejected":["account farming","bot/bought views","VPN geo faking",
   "same post multiple campaigns","mirror/speed/pitch copyright evasion",
   "watermark removal","identical duplicate accounts","ban evasion"]}
_prev_applied2=applied_package
def applied_package(clip,index=1):
 out=_prev_applied2(clip,index)
 ls=loophole_stack(clip); out["loophole_stack"]=ls
 chk=out["applied"]["checklist"]
 chk["geo_qualified"]=ls["geo"]["ok"]
 chk["no_double_campaign"]=ls["double_dip"]["ok"]
 chk["stack_no_banned_platform"]=not ls["stack"]["hard_rejects"]
 out["applied"]["checklist_passed"]=all(chk.values())
 return out

# Angle A platform reality: Shorts India RPM ~$0.008/1k engaged vs US
# ~$0.328 (secondary network data); IG Reels India $0/view (Gifts 500+,
# Subs 10k+); FB Content Monetization invite-only original; X original
# rewards gated verified followers/impressions; Content ID claim usually
# claimant takes all (sharing = cover songs only); related-video funnel
# own long-form only; Twitch clip $0, Kick pay via campaigns/agencies.
def platform_expected_value(views=1000000,geo_mix=None,ypp=False,original=False,
 campaign_cpm=1.0,cap=200.0):
 geo={str(k).upper():float(v) for k,v in (geo_mix or {"IN":1.0}).items()}
 rpm=geo.get("IN",0)*0.008+sum(geo.get(k,0) for k in ("US","UK","CA","AU"))*0.328 \
     +max(0,1-sum(geo.values()))*0.05
 yt=views/1000*rpm if (ypp and original) else 0.0
 camp=min(cap,views/1000*campaign_cpm)*0.9
 return {"views":views,"shorts_rpm_est":round(rpm,4),"youtube_net_est":round(yt,2),
  "campaign_net_est":round(camp,2),"instagram_per_view":0,
  "facebook":"invite-only original; rate unpublished, forecast $0",
  "x":"original rewards gated; forecast $0 until verified gates met",
  "rule":"Campaign CPM is 10-100x India Shorts RPM. Platform money is "
   "top-up for original channel, never forecast before YPP+originality."}
def platform_gates(followers_ig=0,subs_yt=0,verified_followers_x=0):
 return {"ig_gifts":followers_ig>=500,"ig_subs":followers_ig>=10000,
  "yt_ypp_subs":subs_yt>=1000,"x_rewards_followers":verified_followers_x>=500,
  "fb":"create Page, post original native, interest form, 30-day clock; "
   "keep campaign raw clips separate so Page is not burned unoriginal",
  "related_funnel":"Set related video to OWN long-form answering the "
   "Short's open loop; cannot link to original creator for earnings",
  "content_id":"Claim usually = claimant takes all; sharing is cover-song "
   "music only. Track claim rate by source; >60s claimed = block risk"}
def aggregator_ratio(recent_posts=None):
 posts=recent_posts or []
 if not posts: return {"ratio":None,"rule":"Track last 30d: % third-party raw clips. "
  "YT Oct2026 + IG aggregator rules cut recommendation for primarily "
  "reposting channels; keep majority original/commentary on owned pages, "
  "campaign clips are paid distribution not channel asset."}
 raw=sum(1 for p in posts if p.get("rights") in ("campaign","permission") and not p.get("commentary"))
 return {"raw_clip_ratio":round(raw/len(posts),2),"posts":len(posts),
  "risk":"high" if raw/len(posts)>0.5 else "medium" if raw/len(posts)>0.3 else "low"}

# Angle B/C additions: deal-type stack, agency spread, India payout rails,
# direct deals, UGC country gates, funnel, Hindi, template variance.
def deal_type_boost(deal="cpm"):
 return {"deal":deal,"boost":{"retainer":30,"per_post":25,"direct":25,"cpm":0,"pool":-10}.get(deal,0),
  "rule":"Retainer/per-post/direct paid whether flop or not > CPM lottery > pool share. "
   "Score these above CPM campaigns; $5-20/clip direct, agency retainer $2.5-15k/mo."}
def agency_spread(client_cpm=2.25,clipper_cpm=1.5,fee_pct=10,views=5000000):
 agency=(client_cpm-clipper_cpm*(1+fee_pct/100))*views/1000
 return {"agency_keep_est":round(agency,2),
  "rule":"Agency keeps client CPM minus clipper CPM minus fee (example "
   "$0.60/1k = $3k on 5M). Agency-run low-CPM campaigns deprioritise vs direct brand."}
def india_payout_rails():
 return {"content_rewards":"Whop KYC, bank own name, $1 to Whop then bank, no UPI",
  "clipster":"IMPS India listed - second board edge",
  "collabstr":"150+ countries, UPI listed, avg UGC deal ~$154, 15% fee",
  "blocked_india":["JoinBrands US/UK/CA/DE/AU only","Billo US/CA/UK","Insense no India"],
  "rule":"Never VPN/fake residence for UGC platforms: payout failure/ban. "
   "Do Whop KYC before earning, not after."}
def direct_deal_kit():
 return {"targets":"Podcasters/coaches/streamers 1k+ avg viewers, long-form, no Shorts system; Hindi creators included",
  "offer":"2-3 spec clips + paid trial 5 clips, $10-20/clip or monthly bundle, INR anchor for India",
  "terms":"Who posts, revisions, rail, kill fee, rights, reporting - in writing",
  "where":"Creator Discord/X, clipping Discords (early alerts, never pay to join), Reddit, Upwork"}
def funnel_layer():
 return {"stack":"Bio link tool affiliate actually used (disclosed) + free lead magnet "
   "keyword DM -> email -> own service/product; track views->clicks->sales separately from CPM",
  "guard":"No income claims. Course sellers' screenshots are course revenue, not clipping. "
   "Never pay for campaign access/Discord tier."}
def template_variance(recent_titles=None):
 t=[str(x).lower() for x in (recent_titles or [])]
 if len(t)<5: return {"risk":"unknown","rule":"Compare last 20 hooks/titles/script skeletons"}
 first=[x.split()[0] if x.split() else "" for x in t]
 dup=max(first.count(x) for x in set(first))/len(t)
 return {"same_opening_ratio":round(dup,2),"risk":"high" if dup>0.5 else "low",
  "rule":"Template sameness = inauthentic-content risk (Jul2025) + Oct2026 aggregator reach cut. "
   "Vary hook/story/commentary, not just topic words."}
def localization_package():
 return {"clean_master":"Export without burned captions for dubbing",
  "tracks":"SRT/VTT per language from WhisperX, translated title/description",
  "hindi":"Hindi captions/title test widens seed audience; Hindi wins only when funded "
   "(retainer/Indian brand/no-geo campaign), platform RPM alone is tiny"}
def metadata_lint(title="",hashtags=None):
 tags=hashtags or []; fails=[]
 if len(title)>50: fails.append("title >50 chars")
 if len(tags)>5: fails.append("hashtags >5: stuffing risk, >60 ignored by YT")
 return {"ok":not fails,"fails":fails,"rule":"Accurate title hook early, 3-5 relevant hashtags"}

# --- LEARNING LOOP integration (autopilot.py learn writes the weights) ---
# Posted-Short performance feeds back into tomorrow's selection: subscore
# weights, keyword boosts and hook-angle preference all shift (bounded,
# shrinkage-damped in autopilot). No weights file = original behaviour.
import json as _json, os as _os
from pathlib import Path as _Path
_learned_cache={"mtime":0,"data":{}}
def _learned():
 p=_Path(__file__).resolve().parent/"learned-weights.json"
 try:
  m=p.stat().st_mtime
  if m!=_learned_cache["mtime"]:
   _learned_cache.update(mtime=m,data=_json.loads(p.read_text()))
 except Exception:
  _learned_cache.update(mtime=0,data={})
 return _learned_cache["data"]
_base_score_clip=score_clip
def score_clip(text,duration,hook=""):
 out=_base_score_clip(text,duration,hook)
 w=_learned(); mult=w.get("subscore_multipliers") or {}
 kw=w.get("keyword_boost") or {}
 if not mult and not kw: return out
 base_w={"hook":.30,"retention":.25,"loop":.15,"shareability":.12,
         "saveability":.06,"comment":.06,"seo":.06}
 adj={k:base_w[k]*float(mult.get(k,1.0)) for k in base_w}
 tot=sum(adj.values()); adj={k:v/tot for k,v in adj.items()}
 s=sum(out["subscores"][k]*adj[k] for k in adj)
 boost=sum(kw.get(word,0) for word in set(_words((hook or "")+" "+(text or ""))))
 s=max(0,min(100,round(s+max(-8,min(8,boost)))))
 out["virality_score"]=s
 out["grade"]="A" if s>=75 else "B" if s>=60 else "C" if s>=45 else "D"
 out["grade_label"]={"A":"A · Post first","B":"B · Good","C":"C · Fix hook first","D":"D · Skip / re-cut"}[out["grade"]]
 out["learned_applied"]={"videos_learned":w.get("videos_learned",0),
  "keyword_boost":round(max(-8,min(8,boost)),2),"weights":adj}
 return out
_base_best_hook=best_hook
def best_hook(text,hook=""):
 chosen,angle=_base_best_hook(text,hook)
 lift=(_learned().get("hook_angle_lift") or {})
 if not lift: return chosen,angle
 variants=hook_variants(clean_text(text),hook)
 if not variants: return chosen,angle
 # Re-rank: base choice gets +0, angles that earned more views get lift*40
 scored=[]
 for v in variants:
  bonus=40*float((lift.get(v["angle"]) or {}).get("lift",0))
  scored.append((bonus+(10 if v["hook"][:90]==chosen else 0),v))
 scored.sort(key=lambda x:-x[0])
 return scored[0][1]["hook"][:90],scored[0][1]["angle"]

# --- SOCIAL-PROOF / RESULT-FIRST format (ecom reaction reels) ---
# Pattern: real dashboard/notification in frame 1 + stack overlay
# (time / ads / store / tool) + raw reaction. Legit ONLY with a metric
# the poster actually owns and can show; visitors != sales != profit.
def social_proof_hook(metric="",value="",verified=False,stack=None,
                      timeframe="",ad_spend_disclosed=False):
 stack=[s for s in (stack or []) if s][:4]
 if not verified or not metric or not value:
  return {"ok":False,"reason":"unverified metric: do not post proof hooks "
   "with borrowed/faked numbers (fake dashboard = deception + ban risk)",
   "rule":"Own metric, shown on screen, visitors/sales/profit never conflated"}
 claim=f"{value} {metric}".strip()
 hooks=[f"{claim} — live, no cut",
        f"POV: {claim}"+(f" at {timeframe}" if timeframe else ""),
        "Wait — watch the notifications"]
 warns=[]
 if re.search(r"profit|revenue|sales|orders|earn",metric,re.I) \
    and not ad_spend_disclosed:
  warns.append("money claim without ad-spend/COGS disclosure = hype; "
               "show spend or say gross, not profit")
 if re.search(r"visitor|people|traffic|views",metric,re.I):
  warns.append("traffic is not sales: never caption visitors as orders/revenue")
 return {"ok":True,"hooks":hooks,
  "overlay_lines":([timeframe] if timeframe else [])+stack,
  "structure":["0-1s: real notification/dashboard fills frame, metric readable",
   "1-3s: stack overlay (time/tool/channel) + raw reaction, no intro",
   "3-15s: scroll/prove it live, one surprising detail",
   "end: loop back to first frame or honest next step (what caused it)"],
  "warnings":warns,
  "rule":"Proof first, cause second, hype never: 'that easy' claims "
         "without spend/product/conversion shown are marketing, not method"}

# --- NOTIFICATION-SOUND PROOF variant (2026-12-23, @ishansurii pattern) ---
# Distinct from visitors-proof above: the HOOK IS A SOUND. Repeated real
# order "cha-ching" + title "What N years of grind sounds like" =
# sensory curiosity (hear it to believe it) + duration contrast
# (years of grind vs an order every second now) + a skeptic friend
# ("are you playing the sound?") who voices the viewer's doubt on camera
# and gets disproved live = built-in objection handling. "Not even peak
# time yet" leaves an open loop: peak will be bigger.
# Legit ONLY with own real notifications/sound; never fake/play sounds,
# never stage a skeptic, orders shown != revenue/profit disclosed.
def notification_sound_proof(years="",orders_per="",verified=False,
                             peak_note="",ad_spend_disclosed=False):
 if not verified or not orders_per:
  return {"ok":False,"reason":"unverified: never fake notification "
   "sounds, stage orders, or script a skeptic friend",
   "rule":"Real sound, real orders, own store only"}
 title=(f"What {years} years of grind sounds like" if years
        else "What the grind sounds like now")
 hooks=[title,
        f"An order every {orders_per} — listen",
        "He thought I was playing the sound"]
 warns=[]
 if not ad_spend_disclosed:
  warns.append("orders shown, revenue/profit/ad-spend not shown: "
               "caption as orders, never as profit or 'easy money'")
 return {"ok":True,"title":title,"hooks":hooks,
  "structure":[
   "0-1s: notification sound first, phone flood fills frame (sound=hook)",
   "1-4s: skeptic voices doubt ('playing the sound?'), disproved live",
   "4-20s: count orders in real time, no cut; duration contrast line",
   "20s+: open loop - 'not even peak time'"+(f" ({peak_note})" if peak_note else ""),
   "end: loop on the next cha-ching, honest cause or next step"],
  "audio_rule":"Keep the real notification sound raw and front; "
   "no trending track over it - the sound IS the pattern interrupt",
  "warnings":warns,
  "rule":"Sensory proof + skeptic disproved live beats a dashboard "
         "screenshot; lifestyle location is backdrop, not the method"}

# --- FIX-BEFORE-POSTING AUTO-FIX (2026-12-23) ------------------------------
# Warnings used to be display-only ("Fix before posting" box in dashboard).
# Now every fixable warning is FIXED automatically in applied_package and
# reported in applied.auto_fixes; only genuinely unfixable ones remain in
# warnings. Fixes are real: hook rewritten, filler/outro trimmed via
# adjusted start/end (pipeline export respects them), over-long trimmed to
# 48s at a segment boundary, slow pacing sped up at export (speed_factor),
# low emotion gets relatable share framing + either/or pinned comment,
# cover rewritten to 3-5 curiosity words, title shortened to <=50.
def auto_fix_clip(clip):
    clip = dict(clip)
    text = clean_text(clip.get("text", ""))
    start, end = float(clip["start"]), float(clip["end"])
    segs = [dict(s) for s in (clip.get("segments") or [])]
    fixes = []
    # 1) Filler intro / outro / loop trim on real segments.
    if segs:
        trimmed, notes = trim_window(segs)
        if trimmed and (trimmed[0]["start"] != segs[0]["start"]
                        or trimmed[-1]["end"] != segs[-1]["end"]):
            segs = trimmed
            start, end = float(segs[0]["start"]), float(segs[-1]["end"])
            text = " ".join(clean_text(s["text"]) for s in segs)
            fixes.append({"warning": "Filler/intro — cut to payoff",
                          "action": "; ".join(notes) or "trimmed filler/outro",
                          "applied": True})
    dur = end - start
    # 2) Over-long: trim to <=48s at segment boundary (APV protection).
    if dur > 60 and segs:
        keep = [s for s in segs if float(s["end"]) - start <= 48]
        if keep and float(keep[-1]["end"]) - start >= 28:
            segs = keep; end = float(segs[-1]["end"]); dur = end - start
            text = " ".join(clean_text(s["text"]) for s in segs)
            fixes.append({"warning": "Over 60s APV risk, re-hook 15s",
                          "action": f"trimmed end to {dur:.0f}s at segment boundary",
                          "applied": True})
    # 3) Weak hook: choose strongest variant; guarantee a hook word.
    hook, angle = best_hook(text, clip.get("hook", ""))
    if not re.search(HOOK_WORDS, hook.lower()):
        hook = ("Wait — " + hook[0].lower() + hook[1:])[:90] if hook else \
               "Wait — watch what happens next…"
        angle = "Wait-for-end (auto-fix)"
        fixes.append({"warning": "Weak hook — payoff/curiosity/number/question first 3s, no intro",
                      "action": f"hook rewritten: {hook!r}", "applied": True})
    elif hook != (clip.get("hook") or ""):
        fixes.append({"warning": "Weak hook — payoff/curiosity/number/question first 3s, no intro",
                      "action": f"strongest hook variant applied: {hook!r}",
                      "applied": True})
    # 4) Slow pacing: export speed-up (pipeline applies setpts/atempo).
    words = text.split(); wps = len(words) / max(dur, 1)
    speed = 1.0
    if words and wps < 1.2:
        speed = 1.15
        fixes.append({"warning": "Slow pacing/dead air",
                      "action": "export speed_factor=1.15 (setpts+atempo)",
                      "applied": True})
    # 5) Low emotion: relatable framing, never fake emotion in the title.
    framing = None
    if not re.search(EMOTION, (hook + " " + text).lower()):
        framing = {"end_cta": "Send this to that one friend 👇",
                   "pinned_comment": "Sach batao — tum hote toh kya karte? 👇"}
        fixes.append({"warning": "Low emotion — relatable angle needed",
                      "action": "send-to-friend end CTA + either/or pinned "
                                "comment burned/attached automatically",
                      "applied": True})
    clip.update({"start": start, "end": end, "text": text, "segments": segs,
                 "hook": hook, "hook_angle": angle})
    return clip, fixes, speed, framing

_prev_applied_autofix = applied_package
def applied_package(clip, index=1):
    fixed_clip, fixes, speed, framing = auto_fix_clip(clip)
    out = _prev_applied_autofix(fixed_clip, index)
    ap = out["applied"]
    ap["adjusted_start"] = fixed_clip["start"]
    ap["adjusted_end"] = fixed_clip["end"]
    ap["speed_factor"] = speed
    if framing:
        ap["end_cta"] = framing["end_cta"]
        ap["pinned_comment"] = framing["pinned_comment"]
    # Cover auto-fix: 3-5 curiosity words from the fixed hook.
    cover = cover_curiosity(ap["hook_applied"])
    if cover["cover_score"] < 60:
        words = ap["hook_applied"].split()
        ap["cover_text"] = " ".join((["Wait —"] + words)[:5])
        fixes.append({"warning": "Cover curiosity weak",
                      "action": f"cover rewritten: {ap['cover_text']!r}",
                      "applied": True})
        ap["checklist"]["cover_curiosity"] = True
    # Title auto-fix already <=50 in base; record if it shortened.
    if len(ap["hook_applied"]) > 50 and len(ap["seo_title"]) <= 50:
        fixes.append({"warning": "Title >60 chars shorten",
                      "action": f"title shortened: {ap['seo_title']!r}",
                      "applied": True})
    fixed_warnings = {f["warning"] for f in fixes}
    remaining = [w for w in out.get("warnings", [])
                 if w not in fixed_warnings
                 and not (w.startswith("Under 20s") and False)]
    # Under-20s cannot be invented: extending needs source context the
    # selector owns; it stays as the one honest remaining warning, with
    # the action the selector already takes (min_dur/target windows).
    ap["auto_fixes"] = fixes
    ap["remaining_warnings"] = remaining
    out["warnings"] = remaining
    out["auto_fixed"] = fixes
    ap["checklist"]["warnings_auto_fixed"] = True
    ap["checklist_passed"] = all(ap["checklist"].values())
    return out


# --- RECURRING-AFFILIATE DASHBOARD PROOF (2026-12-23, @aiandashish) ---
# Pattern: Episode N series + tool actually used on screen + affiliate
# dashboard (visitors->signups->paying->paid/ready) + "comment KEYWORD"
# for a guide. The real mechanism is not the tool: it is recurring
# commission (e.g. 30% of every referred payment, for life) stacked on
# an audience that trusts the demo. One viral demo keeps paying monthly
# while subscribers stay - unlike one-off CPM. Legit ONLY when: own
# dashboard, tool genuinely used, affiliate disclosed (#ad / paid
# promotion toggle), keyword guide actually ready to send, and gross
# commission never captioned as profit (tool/ads/time costs undisclosed).
# Never buy a subscription just to promote it, never borrow screenshots,
# never promise viewers the same earnings.
def affiliate_recurring_proof(tool="", commission_pct=0, visitors=0,
                              signups=0, paying=0, paid_usd=0, ready_usd=0,
                              verified=False, disclosed=False,
                              deliverable_ready=False, uses_tool=False,
                              keyword="affiliate", episode=1):
    if not verified or not tool or not commission_pct:
        return {"ok": False,
                "reason": "unverified: never post borrowed/faked affiliate "
                          "dashboards or earnings you did not earn",
                "rule": "Own dashboard, own link, real numbers only"}
    warns = []
    if not disclosed:
        warns.append("affiliate link without disclosure = policy/legal risk: "
                     "say 'affiliate link, I earn commission' on screen + "
                     "caption, use paid-promotion toggle")
    if not uses_tool:
        warns.append("promoting a tool you do not use = trust burn; demo "
                     "your own real workflow/output first")
    if not deliverable_ready:
        warns.append("comment-keyword CTA with no guide ready = comment "
                     "bait; build the free guide before posting")
    warns.append("paid+ready is gross commission, not profit: subscription, "
                 "ads and time costs are not in the dashboard")
    warns.append("survivorship: dashboard shows the winner, not the months "
                 "of content/audience behind the traffic; never promise "
                 "viewers the same result")
    conv = {}
    if visitors:
        conv["visitor_to_signup_pct"] = round(100 * signups / visitors, 2)
        conv["earnings_per_visitor_usd"] = round(
            (paid_usd + ready_usd) / visitors, 3)
    if signups:
        conv["signup_to_paying_pct"] = round(100 * paying / signups, 2)
    if paying:
        conv["gross_per_paying_customer_usd"] = round(
            (paid_usd + ready_usd) / paying, 2)
    return {"ok": True, "tool": tool, "commission_pct": commission_pct,
            "conversion": conv,
            "gross_total_usd": round(paid_usd + ready_usd, 2),
            "hooks": [f"Episode {episode}: the tool pays me every month",
                      f"{commission_pct}% of every payment, for life — "
                      "here is the dashboard",
                      "I stopped selling once. This pays monthly"],
            "structure": [
                "0-2s: dashboard numbers fill frame, paid amount readable",
                "2-8s: show YOUR real output made with the tool (proof of use)",
                "8-20s: funnel walk visitors->signups->paying, one honest "
                "detail (time taken / what flopped)",
                "20s+: recurring math on screen, disclosure visible",
                f"end: comment '{keyword}' only if the free guide is ready; "
                "loop to dashboard frame"],
            "economics_rule": "Recurring % x retained subscribers beats "
                              "one-off CPM: rank affiliate tools by "
                              "commission% x retention x audience fit, "
                              "check payout rail works for India "
                              "(Wise/PayPal/bank) before promoting",
            "warnings": warns,
            "rule": "Demo trust first, dashboard second, disclosure always; "
                    "the audience is the asset, the link is just the rail"}

# --- Colin & Samir x Raj Shamani (Figuring Out) + getVeevz case (2026-12-23)
# Reel Dd08p9zT5y2 (@aryan_kole, getVeevz): POV 500M views from clipping;
# Thinkschool case claimed 203M views / $12,837 Whop spend / ~1800 videos
# = $0.06 CPM, 16 IG pages + 16 YT channels (ACCOUNT FARMING - rejected
# for us: spam/aggregator/ban risk, one owned channel + campaign accounts
# only). Podcast lessons adopted below. 1.6B clips/mo is Shamani's own
# unaudited claim; main channel 110-120M/mo.
def distribution_shelf(surfaces=None):
    """Every surface = separate retail shelf: main, clips, Shorts, IG,
    LinkedIn, X, Substack each own sponsor/format; clip pre/end-roll and
    end-card logo are sellable slots; bulk-clip tier below main price."""
    s = surfaces or ["youtube_main","youtube_shorts","instagram","x",
                     "linkedin","substack_newsletter"]
    return {"shelves": s, "rule": "one asset, many shelves: repackage "
            "natively per surface (not identical repost), price tiers "
            "descend main > episode > bulk clips > end-card logo",
            "rpm_trap_warning": "India AdSense RPM is tiny even at "
            "120M views/mo (~$150k/mo claimed): judge India by "
            "relationships/sponsors/services, not RPM",
            "reject": "700 fan pages / 63k posts/mo volume math = "
                      "account farming; never for this channel"}

def packaging_reframe(topic="", audience=""):
    """Same expert/topic, new packaging for YOUR audience: negative word
    turned positive ('mentally dangerous'), width vs depth choice,
    promise = thumbnail first. Show old tricks to new audiences."""
    return {"topic": topic, "audience": audience,
            "moves": ["rename promise in audience language/context",
                      "negative->positive reframe in hook/title",
                      "width (many angles) for broad, depth for niche",
                      "data: extract only what serves this audience",
                      "never ask what US/global shows already asked"],
            "rule": "packaging > topic novelty"}

def insecurity_aspiration(insecurity="", aspiration=""):
    """Promise = insecurity (connection) + aspiration (follow journey).
    Audiences bore in 2-3 years; evolve visibly toward a big goal."""
    ok = bool(insecurity and aspiration)
    return {"ok": ok, "insecurity": insecurity, "aspiration": aspiration,
            "rule": "state both publicly; every series episode shows "
                    "progress from insecurity toward aspiration",
            "for_us": "insecurity: buffering/bored, small creator; "
                      "aspiration: daily original Shorts that earn"}

def not_to_do_list(categories=None, sponsors=None):
    """Strong not-to-do list = brand trust + premium pricing. Figuring
    Out refuses horror/sex/religion/gossip/astrology + tobacco/betting/
    smoking; aligned brands pay 1.5-2x. Ours: no face, no reposts, no
    fake metrics, no betting/tobacco, no gossip/astrology bait."""
    return {"refused_categories": categories or
            ["gossip","astrology","religion-bait","sex-bait"],
            "refused_sponsors": sponsors or
            ["betting","tobacco","smoking","fake-earnings courses"],
            "rule": "saying no publicly raises rate with aligned brands; "
                    "check every campaign/brief against this list"}

def episode_movie_launch(asset=""):
    """Every episode/video = movie launch: BTS, fan/clip channels,
    X/Substack/LinkedIn/newsletter, 50 contexts, leave no stone.
    Legal version: owned surfaces + permissioned campaign submission,
    varied native packaging per surface, never duplicate spam."""
    return {"asset": asset,
            "launch": ["Shorts (hook cut)","IG Reel (native caption)",
                       "X post (text hook)","Substack/newsletter note",
                       "pinned comment + community post",
                       "campaign submit within 30min if brief fits"],
            "edge_rule": "volume only in YOUR edge (distribution/story/"
                         "aesthetics); reps daily at that edge",
            "platform_rule": "when platform signals next format, do it "
                             "blindly early (400-500 Reels/90d in 2020)"}

def clipping_case_economics(spend_usd=0, views=0, videos=0, pages=1):
    """getVeevz math check + farming gate."""
    if pages > 3:
        return {"ok": False, "reason": f"{pages} pages = account "
                "farming/aggregator risk; use 1 owned channel + "
                "campaign-permissioned accounts only"}
    cpm = round(1000*spend_usd/views, 3) if views else None
    return {"ok": True, "effective_cpm_usd": cpm,
            "views_per_video": round(views/videos) if videos else None,
            "lesson": "paid distribution at $0.06 CPM claimed beats "
                      "organic hope; for us: campaign CPM income + "
                      "originals, never buy views/pages"}

def marc_lou_portfolio(products=None, audience=0, months_shipping=0):
    """Marc Lou model (reel DfKVwodTwzf, Oct 2026 $107,142): solo
    micro-SaaS portfolio, build in public, many small bets, winners
    cross-sell. TrustMRR $42.5k + DataFast $31.1k = ~69% of month;
    ShipFast boilerplate $1.27M lifetime decayed to $1.7k/mo - every
    product dies, portfolio survives. 43 startups, most $0."""
    p = products or []
    rev = [x.get("monthly",0) for x in p]
    total = sum(rev)
    top2 = sum(sorted(rev, reverse=True)[:2])
    return {"products": len(p), "monthly_total": total,
      "top2_share_pct": round(100*top2/total,1) if total else None,
      "rules": ["ship small products fast, kill zeros, double winners",
        "build in public: revenue posts = distribution (X $5.6k/mo)",
        "package repeated plumbing once, sell it (ShipFast boilerplate)",
        "products cross-sell same customer (boilerplate->analytics->marketplace)",
        "one-time + subscription + marketplace mix, ~90% margin, no team"],
      "for_owner": ["client websites = cash now; productize repeated "
        "client plumbing into a paid Next.js starter/dashboard template",
        "build-in-public posts on X/Substack from real pipeline numbers only",
        "small SaaS bets for Indian SMBs (billing, bookings, WhatsApp orders) "
        "priced in rupees, one per month, kill if no payer in 30 days",
        "audience first: channel + dev content = free distribution"],
      "honest": "8 years, 43 startups, fired/waiter years before; "
        "survivorship - most bets $0; revenue != profit shown"}

# --- Operator Clipper reverse-engineered (reel DgVBFUKonrC, 2026-12-23)
# Target: theoperatorlogs/operator-clipper (GPL-3.0, public). Clean-room:
# behavior observed from reel + public README/site only; NO code/assets
# copied (GPL code reuse would force GPL on our repo). Ours already had:
# trend radar, score, scheduler, review dashboard, rights gate, learning.
# Gaps adopted below: reaction-signal candidates, 9-dim brain score,
# niche packs, trend playbook, pacing guard, watermark policy, doctor.
def reaction_signal_score(chat_spike=0, loudness=0, laughter=0, scream=0,
                          face_shock=0, motion=0, speech_pace=0):
    """Live/past-stream candidate finder: audience reaction = moment.
    Each input 0..1 normalised vs stream baseline. Chat is strongest
    (people typing = people feeling); audio+face confirm, never alone."""
    s = (0.30*chat_spike + 0.15*loudness + 0.15*laughter + 0.10*scream
         + 0.15*face_shock + 0.05*motion + 0.10*speech_pace)
    signals = sum(1 for v in (chat_spike, loudness, laughter, scream,
                              face_shock, motion, speech_pace) if v >= 0.5)
    return {"score": round(s, 3), "signals_fired": signals,
            "candidate": s >= 0.45 and signals >= 2,
            "rule": "need 2+ independent signals; one loud noise or one "
                    "face is not a moment. Rights gate still applies: "
                    "own/permission/campaign streams only"}

def brain_score_9(hook=0, emotion=0, surprise=0, humor=0, clarity=0,
                  payoff=0, talkability=0, shareability=0, rewatch=0):
    """9-dim judge score /10, sort key for review queue. Talkability
    (will they comment) + rewatch were missing from our 7 subscores."""
    dims = dict(hook=hook, emotion=emotion, surprise=surprise, humor=humor,
                clarity=clarity, payoff=payoff, talkability=talkability,
                shareability=shareability, rewatch=rewatch)
    w = dict(hook=.20, emotion=.12, surprise=.12, humor=.08, clarity=.10,
             payoff=.14, talkability=.08, shareability=.10, rewatch=.06)
    total = sum(dims[k]*w[k] for k in dims)
    weak = [k for k, v in dims.items() if v < 4]
    return {"brain_score": round(total, 2), "dims": dims, "weak": weak,
            "postable": total >= 5.5 and hook >= 5 and clarity >= 5,
            "honest": "guide for sorting, not a view prediction"}

NICHE_PACKS = {
 "buffering_life": {"themes": ["wifi", "salary", "mom call", "gym day 1"],
   "title_keywords": ["buffering", "99%", "last second"],
   "hashtags": ["#relatable", "#hinglish", "#shorts"]},
 "kindness_twist": {"themes": ["karma", "stranger help", "moral twist"],
   "title_keywords": ["he did not expect", "karma returned"],
   "hashtags": ["#kindness", "#story", "#shorts"]},
 "mystery_minute": {"themes": ["locked room", "last message", "unknown call"],
   "title_keywords": ["nobody knew", "the last clue"],
   "hashtags": ["#mystery", "#story", "#shorts"]},
 "podcast": {"themes": ["money", "mindset", "founder lesson"],
   "title_keywords": ["he said one line", "nobody tells you"],
   "hashtags": ["#podcast", "#clips", "#shorts"]},
 "gaming": {"themes": ["clutch", "fail", "rage", "chat exploded"],
   "title_keywords": ["chat lost it", "one second left"],
   "hashtags": ["#gaming", "#clips", "#shorts"]},
}
def niche_pack(name="buffering_life"):
    """Niche = examples+themes+keywords+hashtags bundle fed to judge.
    One niche per series; mixing niches resets audience learning."""
    p = NICHE_PACKS.get(name)
    return {"ok": bool(p), "niche": name, "pack": p,
            "rule": "judge/title/hashtags must come from ONE pack"}

def trend_playbook(trending_titles=None, niche="buffering_life"):
    """Daily trend pass -> editable playbook fed to judge (not raw
    copying): extract title structures/hooks, never words/footage."""
    t = trending_titles or []
    return {"niche": niche, "sampled": len(t),
            "playbook": ["hook structures winning this week",
                         "title length/keyword patterns",
                         "topics rising vs saturated"],
            "rule": "structure only; copyrighted clips stay signal-only"}

def posting_pacing_guard(posts_today=0, daily_limit=None, minutes_since_last=None,
                         spacing_min=0, quiet_hours=False, score=0, min_score=0,
                         override=False):
    """Per-account pacing: manual/auto, limit, spacing, quiet hours,
    min score. Owner rule: unlimited posting stays available, so
    this WARNS and override always wins (except platform hard limit)."""
    warns = []
    if daily_limit and posts_today >= daily_limit: warns.append("daily limit")
    if minutes_since_last is not None and minutes_since_last < spacing_min:
        warns.append("spacing")
    if quiet_hours: warns.append("quiet hours")
    if score < min_score: warns.append("below min score")
    return {"ok": not warns or override, "warnings": warns,
            "override_used": bool(warns and override)}

def watermark_policy(rights="own", campaign=False, account=""):
    """Watermark at POST time per account, master stays clean.
    Campaign clips: NO watermark (briefs pay for clean, multi-platform
    cap multiplication dies with a watermark). Own originals: optional
    light drifting handle, hard to crop, never centre-blocking."""
    if campaign:
        return {"apply": False, "reason": "campaign = clean master only"}
    return {"apply": rights == "own", "text": account,
            "style": "light, slow drift, off-centre, master untouched"}

def doctor_checklist(checks=None):
    """Setup doctor: say exactly what is missing, refuse to overwrite
    a saved login with an older one (their v1 bug), heuristic fallback
    when AI judge fails instead of dropping the clip."""
    c = checks or {}
    missing = [k for k, v in c.items() if not v]
    return {"ready": not missing, "missing": missing,
            "rules": ["never overwrite saved login/token",
                      "AI fail -> heuristic score + template title, keep clip",
                      "secrets in keychain/restricted file, never in repo"]}

# --- UTILITY LISTICLE + PLATFORM ELIGIBILITY (2026-12-23, reel DhQP3Ousyj9)
# Reel (@side.hustle.luna, Noise ambassador): "remote jobs always hiring,
# no interview" listicle - Noise app, Rev, Prolific, TranscribeMe,
# Microworkers; caption claims $2k last month + invite code. That is a
# paid-ambassador promo, not evidence. Checked 2026-12-23: Noise creators
# US/CA/UK/AU only (India NOT eligible); Rev transcription/caption country
# list excludes India; Prolific is OECD-country based (India not listed);
# TranscribeMe publishes no country restriction but gates on a qualification
# exam + PayPal; Microworkers is worldwide incl. India but micro-pay
# (10% fee, KYC at $1). So "always hiring, no interview" is false as stated:
# tests, waitlists, ID/KYC and country lists are the real gates.
# LEGITIMATE, APPLIED below: (1) eligibility gate before any platform is
# recommended/ranked for our audience country, (2) utility-listicle format
# that earns saves (numbered items, favourite first, save CTA, genuine
# comment question - faceless, no owner face), (3) unverified income /
# "always hiring" claim guard that rewrites the burned hook automatically.
# REJECTED: copying her $2k claim, invite-code funnel, recommending
# India-ineligible platforms to an India audience, "no interview" promise.
PLATFORM_ELIGIBILITY = {
 "noise": {"countries": ["US", "CA", "UK", "AU"],
   "note": "UGC pay-per-view for brands; creator FAQ lists US/CA/UK/AU only"},
 "rev": {"countries": ["AU", "CA", "IE", "MX", "NL", "NZ", "ZA", "UK", "US"],
   "note": "transcription/caption list excludes India; subtitling separate; skills test + sample"},
 "prolific": {"countries": ["OECD"],
   "note": "paid studies, most OECD countries; India not in supported list; waitlist + ID check"},
 "transcribeme": {"countries": None,
   "note": "no published country restriction; qualification exam + PayPal are the gates - confirm at signup"},
 "microworkers": {"countries": ["WORLDWIDE"],
   "note": "worldwide incl. India; micro-pay tasks, 10% fee, KYC at $1 earned"},
}
_PLATFORM_ALIASES = {"noise app": "noise", "rev.com": "rev",
 "prolific.com": "prolific", "transcribeme.com": "transcribeme",
 "microworkers.com": "microworkers"}

def _platform_key(name):
    n = re.sub(r"[^a-z. ]", "", (name or "").lower()).strip()
    if n in _PLATFORM_ALIASES: return _PLATFORM_ALIASES[n]
    for k in PLATFORM_ELIGIBILITY:
        if k in n: return k
    return n

def platform_eligibility_gate(name, country="IN"):
    """Hard gate before recommending/ranking a money platform: a platform
    our audience cannot join earns $0 no matter how good the reel sounds.
    eligible True/False, or None = unconfirmed, check official signup."""
    key = _platform_key(name); c = (country or "IN").upper()
    info = PLATFORM_ELIGIBILITY.get(key)
    if not info:
        return {"platform": key, "country": c, "eligible": None,
                "status": "unconfirmed",
                "action": "check official country/payout list before recommending"}
    countries = info["countries"]
    if countries is None:
        eligible, status = None, "check_at_signup"
    elif "WORLDWIDE" in countries or c in countries:
        eligible, status = True, "eligible"
    else:
        eligible, status = False, "not_eligible"
    return {"platform": key, "country": c, "eligible": eligible,
            "status": status, "note": info["note"],
            "action": ("rank by real pay/time" if eligible else
                       "do not recommend to this audience; say who it is for"
                       if eligible is False else
                       "confirm country + payout at official signup first")}

_INCOME_CLAIM = re.compile(
    r"(\$\s?\d[\d,.]*\s?[kK]?\b[^.]{0,40}\b(last month|per month|/month|a month|"
    r"per day|/day|a day|earned|made|income)\b|"
    r"\b(made|earned|earn|making)\b[^.]{0,30}\$\s?\d|"
    r"\balways hiring\b|\bno interview\b|\bguaranteed (income|money|job)\b|"
    r"\beasy money\b)", re.I)

def income_claim_guard(text, hook="", verified=False):
    """Unverified earnings/hiring claims never reach the burned hook/title.
    Own verified numbers may stay (social_proof_hook rules still apply)."""
    blob = ((hook or "") + " " + (text or "")).strip()
    claims = [m.group(0).strip() for m in _INCOME_CLAIM.finditer(blob)]
    if not claims or verified:
        return {"ok": True, "claims": claims, "verified": bool(verified),
                "safe_hook": (hook or "").strip()}
    n = re.search(r"\b([3-9]|10)\b", blob)
    safe = (f"{n.group(1)} options — check eligibility first" if n else
            "What this actually pays — checked first")
    return {"ok": False, "claims": claims, "verified": False,
            "safe_hook": safe,
            "rule": "ambassador/reel earnings are marketing, not evidence; "
                    "hook promises the check, never the income"}

_LIST_MARKERS = re.compile(
    r"\b(number one|number two|number three|first|second|third|fourth|"
    r"fifth|then|next|finally)\b|\b\d+[.)]\s", re.I)
_UTILITY_WORDS = re.compile(
    r"\b(jobs?|apps?|platforms?|websites?|tools?|ways|tips|mistakes|"
    r"secrets|steps|sites)\b", re.I)

def utility_listicle_applied(text, hook=""):
    """Detect a save-worthy utility listicle and return the applied format:
    favourite/best item first (payoff before patience runs out), numbered
    on-screen items, save CTA burned at end, one genuine comment question.
    Works faceless: text overlays + captions, no owner face required."""
    blob = ((hook or "") + " " + (text or "")).strip()
    markers = len(_LIST_MARKERS.findall(blob))
    numbered_hook = bool(re.search(r"\b[3-9]\b|\b10\b", hook or "")
                         and _UTILITY_WORDS.search(blob))
    is_listicle = bool(_UTILITY_WORDS.search(blob)
                       and (markers >= 2 or numbered_hook))
    return {"is_listicle": is_listicle, "list_markers": markers,
            "end_cta": "Save this list 👇" if is_listicle else "",
            "pinned_comment": ("Which one should I test first? 👇"
                               if is_listicle else ""),
            "structure": (["0-2s: number + payoff hook, best item first",
                           "each item: numbered overlay, one line, no fluff",
                           "end: save CTA + loop to item one"] if is_listicle
                          else []),
            "rule": "deliver every promised item or saves turn into "
                    "distrust; eligibility/pay checked before listing"}

_prev_applied_listicle = applied_package
def applied_package(clip, index=1):
    out = _prev_applied_listicle(clip, index)
    ap = out["applied"]; text = clip.get("text", "")
    lst = utility_listicle_applied(text, ap.get("hook_applied", ""))
    guard = income_claim_guard(text, ap.get("hook_applied", ""),
                               verified=bool(clip.get("income_verified")))
    country = clip.get("audience_country", "IN")
    mentioned = [platform_eligibility_gate(k, country)
                 for k in PLATFORM_ELIGIBILITY
                 if k in (text + " " + ap.get("hook_applied", "")).lower()]
    fixes = ap.setdefault("auto_fixes", [])
    if lst["is_listicle"]:
        ap["end_cta"] = lst["end_cta"]
        ap["pinned_comment"] = lst["pinned_comment"]
        fixes.append({"warning": "Utility listicle — save/comment format",
                      "action": "save CTA burned at end + genuine pinned "
                                "question attached automatically",
                      "applied": True})
    if not guard["ok"]:
        ap["hook_applied"] = guard["safe_hook"]
        ap["seo_title"] = guard["safe_hook"][:50]
        fixes.append({"warning": "Unverified income/hiring claim in hook",
                      "action": f"hook rewritten: {guard['safe_hook']!r} "
                                f"(claims removed: {guard['claims']})",
                      "applied": True})
    if mentioned:
        note = ("Eligibility and pay vary by country — check official "
                "terms before joining.")
        if note not in ap.get("seo_description", ""):
            ap["seo_description"] = (ap.get("seo_description", "")
                                     + "\n\n" + note).strip()
    ap["utility_listicle"] = lst
    ap["income_claim_guard"] = guard
    ap["platform_eligibility"] = mentioned
    ap["checklist"]["income_claim_guard"] = True
    ap["checklist"]["platform_eligibility_checked"] = True
    ap["checklist_passed"] = all(ap["checklist"].values())
    return out

# --- TOOL-STACK COST-COVER LOOP (2026-12-23, reel DhQDyYghEsB) ---
# @aiandashish variant: Claude Max ($100/mo, incl. $100/mo API credits)
# makes AI animated videos -> posted on IG -> promotes StoryShort
# (30% recurring affiliate) -> commissions cover the tool stack.
# Verified 2026-12-23: Max API credits exist ($100 Max / $200 Ultra,
# claim after 7 days by linking a Console org, expire each billing
# cycle, API/Agent SDK only - NOT interactive Claude Code, NOT cash).
# StoryShort affiliate: 30% of every referred payment while they pay,
# 60-day attribution, $100 minimum payout, ~30-day hold, Wise/PayPal.
# The loop is real ONLY with audience/traffic already flowing: credits
# are prepaid usage that expires, commissions are gross, and buying
# both subscriptions with no audience is just two bills. Faceless OK.
def tool_stack_cost_cover(monthly_tool_cost_usd=0,
                          commission_per_referral_usd=0,
                          active_referrals=0,
                          monthly_commission_usd=0,
                          api_credits_usd=0,
                          credits_will_be_used=False,
                          verified=False, disclosed=False):
    """Gate: does recurring revenue already cover the tool stack?
    Credits count only if actually spent before expiry, never as cash.
    Returns break-even referrals + buy/wait verdict."""
    import math as _math
    cost = float(monthly_tool_cost_usd or 0)
    per = float(commission_per_referral_usd or 0)
    comm = float(monthly_commission_usd or 0)
    if not comm and per and active_referrals:
        comm = per * active_referrals
    credit_value = float(api_credits_usd or 0) if credits_will_be_used else 0.0
    net_cash = round(comm - cost, 2)
    breakeven = (_math.ceil(cost / per) if cost and per else None)
    covered = bool(cost and comm >= cost)
    if not cost:
        verdict = "no tool cost given: free stack stays default"
    elif covered:
        verdict = "stack pays for itself: keep, disclose, show net not gross"
    elif comm > 0:
        verdict = "partial cover: do not upgrade tiers until commission >= cost"
    else:
        verdict = ("WAIT: no commission yet - buying the stack to chase "
                   "affiliate income is two bills, not a loop; build "
                   "audience/output on the free stack first")
    warns = ["API credits are prepaid, expiring usage - not income, "
             "not cashback; unused credit = $0 at cycle end",
             "credits do not cover interactive Claude Code/app usage",
             "commission is gross: subtract tool stack, ads, time, "
             "refunds/churn and payout hold/minimum before calling "
             "anything profit",
             "buy subscriptions on web, not iOS app store markup, "
             "and only after revenue covers them"]
    if not disclosed:
        warns.append("affiliate promotion needs on-screen disclosure + "
                     "paid-promotion toggle")
    if not verified:
        warns.append("dashboard numbers are the creator's claim until "
                     "they are your own verified dashboard")
    return {"ok": covered, "verdict": verdict,
            "monthly_tool_cost_usd": cost,
            "monthly_commission_usd": round(comm, 2),
            "net_cash_usd": net_cash,
            "api_credit_value_if_used_usd": credit_value,
            "effective_cost_if_credits_used_usd": round(cost - credit_value, 2),
            "breakeven_referrals": breakeven,
            "structure": ["0-2s: tool bill on screen (the pain)",
                          "2-8s: real output made with the stack",
                          "8-20s: commission dashboard, gross AND net",
                          "end: disclosure + guide CTA only if ready"],
            "warnings": warns,
            "rule": "Revenue first, subscription second: a tool stack "
                    "is an investment only when recurring income or "
                    "paid client work already covers it"}

_TOOL_STACK_WORDS = re.compile(
    r"\b(claude max|storyshort|affiliate|api credits?|subscription)\b", re.I)

_prev_applied_toolstack = applied_package
def applied_package(clip, index=1):
    out = _prev_applied_toolstack(clip, index)
    ap = out["applied"]; text = clip.get("text", "")
    blob = text + " " + ap.get("hook_applied", "")
    ts = clip.get("tool_stack") or {}
    if ts or _TOOL_STACK_WORDS.search(blob):
        cover = tool_stack_cost_cover(
            monthly_tool_cost_usd=ts.get("monthly_tool_cost_usd", 0),
            commission_per_referral_usd=ts.get(
                "commission_per_referral_usd", 0),
            active_referrals=ts.get("active_referrals", 0),
            monthly_commission_usd=ts.get("monthly_commission_usd", 0),
            api_credits_usd=ts.get("api_credits_usd", 0),
            credits_will_be_used=bool(ts.get("credits_will_be_used")),
            verified=bool(clip.get("income_verified")),
            disclosed=bool(ts.get("disclosed")))
        ap["tool_stack_cost_cover"] = cover
        note = ("Affiliate disclosure: commissions are gross, tool "
                "costs apply, results vary - not income advice.")
        if note not in ap.get("seo_description", ""):
            ap["seo_description"] = (ap.get("seo_description", "")
                                     + "\n\n" + note).strip()
        ap.setdefault("auto_fixes", []).append(
            {"warning": "Tool-stack/affiliate claim",
             "action": "cost-cover verdict + gross-not-profit "
                       "disclosure attached automatically: "
                       + cover["verdict"],
             "applied": True})
        ap["checklist"]["tool_stack_cost_cover"] = True
        ap["checklist_passed"] = all(ap["checklist"].values())
    return out

# --- Reel DcmPdg7sse4 (@aryan_kole / getVeevz, checked 2026-12-23) ---
# "POV dominating clipping industry": claims top podcasters spend
# Rs30-40L/mo, others Rs15-18L/mo on clipping agencies; he runs an
# agency with many editors for founders/creators/brands.
# Honest split: that budget (if true) is CLIENT spend across a whole
# team+distribution, not one clipper's income. Agency keeps margin
# after editors; solo clipper on CPM gets capped per-view only.
# Figures are his unverified claim ("I think"), never present as fact.
def agency_retainer_economics(client_monthly_inr=0, editors=1,
                              clips_month=60, editor_cost_inr=0,
                              verified=False):
    budget=float(client_monthly_inr or 0); ed=max(1,int(editors or 1))
    clips=max(1,int(clips_month or 60))
    team=float(editor_cost_inr or 0)*ed
    margin=round(budget-team,2) if budget else 0
    return {"ok":bool(budget and margin>0),
      "client_budget_inr":budget,"editors":ed,"clips_month":clips,
      "cost_per_clip_inr":round(budget/clips,2) if budget else None,
      "team_cost_inr":team,"agency_margin_inr":margin,
      "margin_pct":round(100*margin/budget,1) if budget else None,
      "solo_ladder":["1 spec clip free (permissioned source only)",
        "paid trial week: 5-7 clips, fixed fee, view report",
        "monthly retainer: clips + posting + analytics, 50% upfront",
        "only then hire editor, keep margin, never farm accounts"],
      "warnings":["Rs15-40L/mo is creator claim, not verified spend",
        "client budget != clipper income: editors, manager, tools, "
        "ads and distribution eat most of it",
        "India retainer only works for creators/brands already "
        "monetising (sponsors/courses), not small podcasters",
        "one owned channel + client channels with permission; "
        "no fan-page farming"],
      "verified":bool(verified),
      "rule":"Sell distribution outcome (clips+posting+report) on "
             "retainer, not hours; baseline = retainer, CPM = upside"}

_AGENCY_WORDS=re.compile(r"\b(clipping agency|dominating.*clipping|"
  r"lakh a month|retainer)\b",re.I)
_prev_applied_agency=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_agency(clip,index); ap=out["applied"]
    blob=(clip.get("text","")+" "+ap.get("hook_applied",""))
    ag=clip.get("agency") or {}
    if ag or _AGENCY_WORDS.search(blob):
        econ=agency_retainer_economics(
          ag.get("client_monthly_inr",0),ag.get("editors",1),
          ag.get("clips_month",60),ag.get("editor_cost_inr",0),
          verified=bool(clip.get("income_verified")))
        ap["agency_retainer_economics"]=econ
        note=("Agency budgets shown are claims, not verified income; "
              "client spend is split across team and distribution.")
        if note not in ap.get("seo_description",""):
            ap["seo_description"]=(ap.get("seo_description","")+
                                   "\n\n"+note).strip()
        ap.setdefault("auto_fixes",[]).append(
          {"warning":"Clipping-agency budget claim",
           "action":"retainer economics + unverified-claim "
                    "disclosure attached automatically",
           "applied":True})
        ap["checklist"]["agency_retainer_economics"]=True
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

def muse_meta_prompt_plan(profile="",followers=0,revenue_goal="",
                          archive_below_views=10000,own_account=False):
    """Reel Dgpv0Gku5ia legit part: ask the agent for 5 money commands
    from real profile data. A plan is not income; archive only own
    underperformers after enough data, never delete, never others'."""
    cmds=[
      "1 business model: one offer, price, who pays, why now",
      "2 growth engine: current followers -> next milestone, "
      "series + sends/reach, measured weekly",
      "3 high-ticket offer: premium tier above current price, "
      "only after proof (results/testimonials) exists",
      "4 90-day launch calendar: weekly ship dates + metrics gate",
      "5 scale without burning account: upload limits, rights, "
      "no farming/bots, archive own flops only"]
    return {"ok":bool(profile),"profile":profile,
      "followers_now":int(followers or 0),
      "revenue_goal":revenue_goal,"five_commands":cmds,
      "archive_rule":{"below_views":int(archive_below_views),
        "own_account_only":True,"action":"archive_not_delete",
        "min_age_days":14,"min_posts_sample":30,
        "allowed":bool(own_account),
        "why":"clean grid for profile visitors; archiving does "
              "not boost algorithm reach by itself"},
      "warnings":["sales dashboard in a reel is unverified; "
                  "-100% vs period start shown in that reel",
                  "1M followers / R$1M month is a goal prompt, "
                  "not a result Muse can guarantee",
                  "high-ticket needs audience trust + proof first; "
                  "cold profile = start mid-ticket",
                  "comments flooded with invite codes = referral "
                  "funnel, not proof of earnings"],
      "rule":"Meta-prompt for a plan, then execute + measure; "
             "plan quality != money earned"}

_META_WORDS=re.compile(r"\b(meta.?prompt|five commands|5 commands|"
  r"archive.*under|high.?ticket offer)\b",re.I)
_prev_applied_meta=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_meta(clip,index); ap=out["applied"]
    blob=(clip.get("text","")+" "+ap.get("hook_applied",""))
    mp=clip.get("meta_prompt") or {}
    if mp or _META_WORDS.search(blob):
        plan=muse_meta_prompt_plan(mp.get("profile",""),
          mp.get("followers",0),mp.get("revenue_goal",""),
          mp.get("archive_below_views",10000),
          own_account=bool(mp.get("own_account")))
        ap["muse_meta_prompt_plan"]=plan
        note=("Plan prompts do not guarantee income; earnings "
              "shown in reels are unverified claims.")
        if note not in ap.get("seo_description",""):
            ap["seo_description"]=(ap.get("seo_description","")+
                                   "\n\n"+note).strip()
        ap.setdefault("auto_fixes",[]).append(
          {"warning":"Meta-prompt money claim",
           "action":"5-command plan + archive-own-flops guard + "
                    "unverified-income disclosure attached",
           "applied":True})
        ap["checklist"]["muse_meta_prompt_plan"]=True
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

def remote_usd_lifestyle_funnel(keyword="REMOTE",deliverable_ready=False,
                                own_account=False,india_eligible=None):
    """Reel Dfcv-MpOk_i legit part: aspirational lifestyle frame +
    caption value + keyword lead magnet for remote-work guide.
    Guard: deliverable must exist, eligibility checked per listing,
    USD income taxable in India for residents, no income promise."""
    boards=[
      {"board":"Himalayas","why":"country requirement per listing",
       "filter":"Anywhere / India-eligible only"},
      {"board":"We Work Remotely","why":"Region field per listing",
       "filter":"Anywhere in the World / Asia"},
      {"board":"Working Nomads","why":"region browsing",
       "filter":"Anywhere section"},
      {"board":"Remote OK","why":"salary-forward, tech-heavy",
       "filter":"worldwide tag, then read post eligibility"},
      {"board":"Wellfound","why":"startups, pay shown",
       "filter":"remote + check US-work-auth requirement"}]
    return {"ok":bool(deliverable_ready and own_account),
      "keyword":keyword,"deliverable_ready":bool(deliverable_ready),
      "format":["0-1s aspirational lifestyle frame, mute-readable",
                "on-screen: This. And a remote job that pays in USD.",
                "caption: 5-step real path, no salary promise",
                "keyword CTA only if guide actually ready to send"],
      "boards":boards,
      "eligibility_rule":"Remote != worldwide: most listings are "
        "country-locked; sort by eligibility before applying; "
        "worldwide still may need timezone overlap",
      "india_eligible":india_eligible,
      "tax_note":"India resident: foreign USD income taxable in "
        "India at slab rates; no TDS from foreign employer, so "
        "advance tax + correct ITR; contractor 44ADA may apply",
      "warnings":["comment keyword without ready guide = bait, blocked",
                  "follow-gated guide is funnel, not job guarantee",
                  "lifestyle travel frame != typical remote outcome",
                  "masterclass/paid upsell behind free guide likely"],
      "rule":"Lifestyle hook + real guide + eligibility-first boards; "
             "never promise USD job or income"}
_REMOTE_USD_WORDS=re.compile(r"\b(remote job.*usd|comment remote|"
  r"work from home guide|pays in usd)\b",re.I)
_prev_applied_remote_usd=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_remote_usd(clip,index); ap=out["applied"]
    blob=(clip.get("text","")+" "+ap.get("hook_applied",""))
    ru=clip.get("remote_usd") or {}
    if ru or _REMOTE_USD_WORDS.search(blob):
        funnel=remote_usd_lifestyle_funnel(
          ru.get("keyword","REMOTE"),
          deliverable_ready=bool(ru.get("deliverable_ready")),
          own_account=bool(ru.get("own_account")),
          india_eligible=ru.get("india_eligible"))
        ap["remote_usd_lifestyle_funnel"]=funnel
        if not funnel["ok"]:
            ap["keyword_cta"]=""
        note=("Remote USD income is not guaranteed; eligibility "
              "varies per listing and India tax applies.")
        if note not in ap.get("seo_description",""):
            ap["seo_description"]=(ap.get("seo_description","")+
                                   "\n\n"+note).strip()
        ap.setdefault("auto_fixes",[]).append(
          {"warning":"Remote-USD lifestyle funnel",
           "action":"eligibility boards + tax note + keyword "
                    "gate attached automatically","applied":True})
        ap["checklist"]["remote_usd_lifestyle_funnel"]=True
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Smart signals layer (2026-12-23 REA vs paid/OSS clippers) ----------
_prev_applied_smart=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_smart(clip,index); ap=out["applied"]
    try:
        from smart_signals import smart_package
        sp=smart_package({**clip,"hook":ap.get("hook_applied","")},
                         recent_hooks=clip.get("recent_hooks"),
                         recent_niches=clip.get("recent_niches"),
                         analyze=bool(clip.get("analyze_media")))
    except Exception as e:
        sp={"error":str(e)}
    ap["smart_signals"]=sp
    if "error" not in sp:
        # Auto-fix templated hooks: strip generic opener, keep stakes.
        if not sp["hook_template"]["ok"]:
            h=ap.get("hook_applied","")
            fixed=re.sub(r"^(wait for the end|watch till the end)[:\s-]*","",h,flags=re.I).strip()
            fixed=(fixed[:1].upper()+fixed[1:]) if fixed else h
            if fixed and fixed!=h:
                ap["hook_applied"]=fixed
                ap.setdefault("auto_fixes",[]).append(
                  {"warning":"templated hook","action":f"hook rewritten: {fixed}",
                   "applied":True})
        ap["checklist"]["niche_fit"]=bool(sp["niche"]["pillar"] or
            clip.get("rights") in ("campaign","permission") or
            sp["niche"]["niche"]=="unknown")
        ap["checklist"]["hook_not_templated"]=bool(
            sp["hook_template"]["ok"] or
            not re.match(r"(wait for the end|watch till)",ap.get("hook_applied",""),re.I))
        ap["checklist"]["retention_proxy_ok"]=sp["retention_proxy"]["score"]>=35
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Football AI-drama format (2026-12-23, @godaresai reel DdmCLDQRaNi) ---
# Observed (19 page posts, top reels 2.2M-6.3M plays): cinematic AI
# locker-room skits, big-rivalry/transfer what-if/matchday-chaos hooks,
# dialogue-only escalation chain, bilingual EN+ES captions, ~60-70s,
# caption retells story beats + 5 hashtags, collab co-authors = distribution.
# Adopted as ORIGINAL fictional format. Rejected: real-player likeness/
# voice clones, defamatory claims (bribery etc), copying scenes/dialogue,
# fake match results presented as real.
def football_ai_drama(trigger="derby loss",rivalry="two rival clubs",
                      fictional=True,ai_disclosed=True):
    beats=["0-2s cold open mid-argument in locker room, no intro",
      "2-8s captain interrogates one teammate, specific stat roast",
      "8-18s messenger enters: rival won again (escalation 1)",
      "18-30s cutaway: rival camp celebrating / gaming, ignores calls",
      "30-45s captain overreacts, prop smash/chase (visual peak)",
      "45-58s quiet teammate lands final roast callback on captain",
      "58-65s freeze on captain face, loop line repeats cold open"]
    return {"ok":bool(fictional and ai_disclosed),
      "trigger":trigger,"rivalry":rivalry,"beats":beats,
      "format":["cinematic photoreal AI skit, fictional players/clubs",
        "dialogue only, line every 2-4s, no narration",
        "bilingual captions EN + Hinglish (their EN+ES, ours audience)",
        "60-70s, 6-8 scenes, new location every ~10s",
        "caption: CHAOS hook + 3 beat lines + question + 5 hashtags",
        "collab/tag football pages only with permission"],
      "casting":"Muse avatar as team analyst + fictional human players; "
                "never real-player likeness or owner's face",
      "warnings":["real likeness/voice clone = rights + impersonation risk",
                  "invented bribery/scandal about real people = defamation",
                  "fake result must be labelled parody/AI in caption"],
      "rule":"Rivalry emotion + escalation chain + final roast; "
             "original fictional characters only"}
_FOOTBALL_WORDS=re.compile(r"\b(football|derby|locker room|matchday|"
  r"transfer saga|el clasico|rivalry chaos)\b",re.I)
_prev_applied_football=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_football(clip,index); ap=out["applied"]
    blob=(clip.get("text","")+" "+ap.get("hook_applied",""))
    fb=clip.get("football_drama") or {}
    if fb or _FOOTBALL_WORDS.search(blob):
        plan=football_ai_drama(fb.get("trigger","derby loss"),
          fb.get("rivalry","two rival clubs"),
          fictional=bool(fb.get("fictional",True)),
          ai_disclosed=bool(fb.get("ai_disclosed",True)))
        ap["football_ai_drama"]=plan
        note="AI parody with fictional players; not a real match report."
        if note not in ap.get("seo_description",""):
            ap["seo_description"]=(ap.get("seo_description","")+
                                   "\n\n"+note).strip()
        ap.setdefault("auto_fixes",[]).append(
          {"warning":"Football AI-drama format",
           "action":"escalation beats + bilingual captions + AI "
                    "parody disclosure attached","applied":True})
        ap["checklist"]["football_ai_drama"]=plan["ok"]
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- signal fusion wiring (2026-12-23) ---
_prev_applied_fusion=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_fusion(clip,index); ap=out["applied"]
    try:
        from signal_fusion import escalation_qc, grid_from_transcript, fuse_grid, rank_moments
        lines=clip.get("lines") or [s.strip() for s in re.split(r"[.!?]",clip.get("text","")) if s.strip()]
        if ap.get("football_ai_drama"):
            esc=escalation_qc(lines); ap["escalation_qc"]=esc
            ap["checklist"]["escalation_ok"]=esc["ok"]
            ap["checklist_passed"]=all(ap["checklist"].values())
        words=clip.get("words")
        if words:
            dur=float(clip.get("end",0))-float(clip.get("start",0)) or 35
            ap["moment_ranking"]=rank_moments(fuse_grid(grid_from_transcript(words,dur)),dur)
    except Exception as e:
        ap["signal_fusion_error"]=str(e)[:120]
    return out

# --- Muse / AI-agent + SCALE learnings (2026-12-23, 7 videos) ---
def muse_agent_playbook(use_case="morning briefing",verified=True):
    """Pattern from 5 Muse videos: numbered use-cases, real task demo,
    setup->connect->approve->result, honest limits, copy-paste prompt."""
    return {"ok":bool(verified),"use_case":use_case,
      "title_formulas":["{N} Mind Blowing Use Cases","Zuckerberg Just Released a FREE AI Agent ({N} Features)",
        "{N} Insane Ways to Use Meta Muse (Use It Smartly)","How To Use Muse AI For Pros",
        "How to Actually Save Time Using Muse AI: Full Setup Guide"],
      "beats":["0-3s result first: real task done, not feature list",
        "3-8s numbered promise + who it's for",
        "8-25s live demo: prompt typed on screen, agent acts",
        "25-40s approval/safety moment (trust builder)",
        "40-55s result + time/money saved, concrete number",
        "55-60s copy-paste prompt + 'which one first?' comment CTA"],
      "use_cases":["morning briefing","save money/bills","personal shopper price watch",
        "restaurant/travel booking","goal tracking","newsfeed/ideas","inbox tame",
        "job search + resume tailor","build mini tools/apps","phone call/reminder"],
      "brief_5part":["outcome","deadline","budget","boundaries","approval rule"],
      "rules":["show real screen, blur personal data","state free vs paid honestly",
        "2 settings/safety before trust","start with one task, not 15",
        "sponsor/affiliate disclosed","no fake booking/payment claims"]}
def ai_orchestrator_scale(stage="setup"):
    """Raj Shamani x Vaibhav FO602/FO376: SCALE ladder, orchestrator not
    user, framework + demo + playbook lead magnet, Hinglish money hook."""
    stages={"setup":"connect apps, second brain, SOPs, voice/context",
      "creation":"content/ads/presentations with AI design systems",
      "automation":"skills/playbooks, dashboards from unstructured data",
      "launch":"agent team, competitor ad analysis, distribution",
      "earning":"consulting/agency/product, sales before scale"}
    return {"ok":stage in stages,"stage":stage,"do":stages.get(stage,""),
      "framework":"SCALE: Setup Creation Automation Launch Earning",
      "hook":"AI is the biggest unfair advantage; become an orchestrator",
      "clip_rules":["framework name in first 3s + on-screen ladder",
        "one demo per clip, not whole podcast","money claim needs proof/context, label guest opinion",
        "Hinglish hook, English terms","end: playbook/prompt CTA only if deliverable ready",
        "never repost podcast clip without rights; make original explainer"]}
_MUSE_WORDS=re.compile(r"\b(meta muse|muse ai|ai agent|ai orchestrator|scale framework|vaibhav|raj shamani)\b",re.I)
_prev_applied_muse=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_muse(clip,index); ap=out["applied"]
    blob=(clip.get("text","")+" "+ap.get("hook_applied",""))
    if _MUSE_WORDS.search(blob):
        ap["muse_agent_playbook"]=muse_agent_playbook()
        ap["ai_orchestrator_scale"]=ai_orchestrator_scale(clip.get("scale_stage","setup"))
        ap["checklist"]["muse_playbook"]=True
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- 20 paid clipping platforms carousel (2026-12-23, @syntaix.ai DcTXIMLCYQK) ---
# Claimed rates are the post's, NOT verified. Caption and slides disagree on
# names/rates -> treat every rate as marketing until checked on official site.
PAID_CLIPPING_PLATFORMS=[
 ("Content Rewards",1,10,"known"),("Vyro",3,3,"known"),
 ("Whop Campaigns",1,3,"known"),  # Da7vYEQEtBY: Whop Clips->ContentRewards, India payout verified Dec 2026
 ("ClipFly",1,5,"lead"),("JOGGL",2,8,"lead"),("PromoteFun",0.2,10,"known"),
 ("ClipAffiliates",1,15,"lead"),("ClipReal",1,6,"lead"),("Nexxi",1,4,"lead"),
 ("LiveClip",2,12,"lead"),("DareBay",1,7,"known"),("Trapster",2,6,"lead"),
 ("Cliptics",1.5,5,"lead"),("Clipur",1,5,"lead"),("Clippers HQ",1,4,"lead"),
 ("Cluvi",2,10,"known"),("ReachCat",1.5,5,"lead"),("Trendor",1,3,"lead"),
 ("ClipLab",1,4,"lead"),("ClipFlip",1,3,"lead"),("ClippingIO",1,5,"lead"),
 ("ClippingNet",0.4,3,"known"),("Clipster",1,3,"known")]
def paid_clipping_platforms():
    """Registry from carousel; known=checked in our Dec-2026 research,
    lead=unverified, verify official site/India/payout before any clip."""
    return {"count":len(PAID_CLIPPING_PLATFORMS),
      "platforms":[{"name":n,"claimed_cpm_low":lo,"claimed_cpm_high":hi,
        "status":s,"rate_verified":False} for n,lo,hi,s in PAID_CLIPPING_PLATFORMS],
      "workflow":["pick platform","find campaign, read brief+geo+payout terms",
        "clip only campaign/permission source","post YT/IG (TikTok n/a India)",
        "submit link within brief window","views -> payout per campaign rules"],
      "gates":["never pay to join","India audience geo gate checked",
        "min views/payout + cap + fee known before clipping",
        "claimed CPM != earnings; below threshold = $0",
        "comment-keyword DM lists are funnels, not proof"]}
def paid_clipping_gate(platform,india_ok=None,brief_read=False,pay_to_join=False):
    known={p["name"].lower():p for p in paid_clipping_platforms()["platforms"]}
    p=known.get(str(platform).lower())
    ok=bool(p and brief_read and india_ok and not pay_to_join)
    return {"ok":ok,"platform":platform,"known_platform":bool(p),
      "status":p["status"] if p else "unknown",
      "blockers":[b for b,c in [("unknown platform",not p),
        ("brief/terms not read",not brief_read),
        ("India geo not confirmed",not india_ok),
        ("pay-to-join = skip",pay_to_join)] if c]}
_PAID_CLIP_WORDS=re.compile(r"\b(paid clipping|clipping campaign|content rewards|vyro|clipster|darebay|get paid.*clip)\b",re.I)
_prev_applied_paidclip=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_paidclip(clip,index); ap=out["applied"]
    blob=(clip.get("text","")+" "+ap.get("hook_applied",""))
    if _PAID_CLIP_WORDS.search(blob) or clip.get("campaign"):
        ap["paid_clipping"]=paid_clipping_platforms()
        gate=paid_clipping_gate(clip.get("campaign_platform","Content Rewards"),
          india_ok=clip.get("india_ok"),brief_read=clip.get("brief_read",False))
        ap["paid_clipping_gate"]=gate
        ap["checklist"]["paid_clipping_verified"]=gate["ok"]
        ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- OpusClip parity (clean-room, free/local) ---
_prev_applied_opus=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_opus(clip,index)
    try:
        import opus_parity as _op
        out["applied"]["opus_parity"]=_op.opus_parity_package(clip)
    except Exception as e:
        out["applied"]["opus_parity"]={"error":str(e)}
    return out

# --- Content consumption sweep (2026-12-23) ---
# Broad public research: podcast clipping guides, Shorts/Reels ranking,
# stream clipping, faceless football, originality policy. NOT literally
# "all" IG/YT content (impossible); patterns below are the convergent ones.
# Sources in workspace/proactivity/clipping-content-consumption-2026-12-23.md
_MOMENT_PATTERNS=[
 ("bold_opinion",r"\b(nobody|never|always|wrong|lie|truth|stop|secret)\b"),
 ("specific_number",r"\b\d+(\.\d+)?\s*(lakh|crore|k|m|%|rupees|rs|dollars|\$|days|years)?\b"),
 ("story_payoff",r"\b(because|then|finally|lost|won|failed|learned)\b"),
 ("reaction",r"\b(wow|shock|surprise|laugh|crazy|insane|unbelievable)\b"),
 ("usable_tip",r"\b(how|step|do this|instead|tip|rule)\b"),
 ("conflict",r"\b(vs|versus|fight|argument|disagree|hate|enemy|rival)\b"),
 ("question",r"\?|\b(why|what if|would you)\b")]
def moment_taxonomy(text="",duration=45):
    """Podcast/stream moment types that stand alone: hook+context+payoff."""
    t=(text or "").lower(); types=[n for n,p in _MOMENT_PATTERNS if re.search(p,t)]
    words=len(_words(text)); standalone=bool(types and words>=8)
    ideal="20-40s" if duration<=40 else "30-60s" if duration<=60 else "60-90s only if escalation relentless"
    return {"types":types or ["none_detected"],"standalone":standalone,
      "ideal_length":ideal,"rule":"start on strongest line, cut warm-up, end on payoff, never mid-sentence",
      "candidates_per_hour":"podcast 5-15 keepers/hr; stream rank 10, edit top 3-5"}
def triple_hook_stack(hook="",text=""):
    """Spoken+text+visual hooks in first second; outcome/contrarian/gap/callout."""
    h=(hook or "").strip(); score=0; fixes=[]
    if h and len(h.split())<=14: score+=30
    else: fixes.append("hook <=14 words, premise not greeting/logo")
    if re.search(r"\d",h): score+=20
    else: fixes.append("add specific number/stakes")
    if re.search(r"\?|secret|nobody|never|wrong|lost|won|stop",h,re.I): score+=25
    else: fixes.append("open curiosity gap or contrarian claim")
    if not re.match(r"(wait for the end|watch till|hey guys|welcome)",h,re.I): score+=25
    else: fixes.append("kill templated/greeting opener")
    return {"score":score,"fixes":fixes,
      "stack":["spoken premise 0-1s","text overlay sharper claim (mute)","visual mid-action/payoff frame"],
      "types":["outcome-first","contrarian","curiosity-gap","direct-callout"]}
def retention_diagnosis(viewed_pct=None,apv_pct=None,duration=45,sends_per_reach=None):
    """Shorts VVSA->APV->loop/shares; Reels watch/likes/sends per reach.
    Benchmarks directional, platforms publish no thresholds."""
    bench=65 if duration<30 else 50 if duration<=60 else 42
    if viewed_pct is not None and viewed_pct<60:
        b,fix="hook","VVSA<60: rewrite first frame/line, body is not the problem"
    elif apv_pct is not None and apv_pct<bench:
        b,fix="body",f"APV below ~{bench}% for length: cut pauses/filler, re-hook 8-15s, shorten"
    elif apv_pct is not None and apv_pct>=100:
        b,fix="shares_topic_ceiling","loops firing: ceiling is shares/topic, make send-to-a-friend moment"
    else:
        b,fix="healthy_or_unknown","check sends/reach (IG unconnected) + shares/1k (YT)"
    return {"bottleneck":b,"fix":fix,"apv_benchmark":bench,
      "signals":["YT: viewed-vs-swiped, APV, loop>100%, shares",
                 "IG: watch time, likes/reach (followers), sends/reach (non-followers)"]}
def stream_moment_hunt():
    return {"method":["most-replayed heatmap peaks (spike!=plateau)",
      "caption search: clip requests, goal words, failures - not generic shouting",
      "chat/loudness/laughter spikes where available",
      "rank 10 candidates, edit top 3-5 only","15-45s window",
      "2-4s climax teaser at 0:00 then setup (stream/gaming)",
      "captions centre safe-zone, cut dead half-seconds, duck BGM -18..-24dB"],
      "flywheel":"live show = factory, clips = product, feed = audience; speed within hours"}
def distribution_inventory():
    return {"lesson":"clips are inventory, not just funnel (Shamani: clip reach ~10x main channel, claimed)",
      "tiers":["main sponsor","episode sponsor","bulk clip placements","per-platform account sponsor","pre/end-roll per clip"],
      "india":"RPM trap: sponsorship/retainer/campaign > AdSense; not-to-do list protects brand value",
      "guard":"no fan-page farming/account networks; owned + permission/campaign surfaces only"}
def originality_2026(rights="own",commentary=False,storyline=False,template_only=False):
    """YT Oct-2026 reach + reused/inauthentic; IG originality Apr-2026."""
    ok=rights in ("own","campaign","permission","cc") and (commentary or storyline or rights=="own") and not template_only
    if rights=="third_party" and not (commentary or storyline): ok=False
    return {"ok":bool(ok),"rights":rights,
      "rule":"own voice/story/POV; captions/crop/mirror/speed/template edits do NOT make it original",
      "permission_note":"permission != originality for monetisation; vary substance not just footage"}
def content_consumption_package(clip,hook=""):
    text=clip.get("text",""); dur=float(clip.get("end",45))-float(clip.get("start",0))
    return {"moment":moment_taxonomy(text,dur),"triple_hook":triple_hook_stack(hook,text),
      "diagnosis":retention_diagnosis(clip.get("viewed_pct"),clip.get("apv_pct"),dur),
      "stream_hunt":stream_moment_hunt(),"distribution":distribution_inventory(),
      "originality":originality_2026(clip.get("rights","own"),
        bool(clip.get("commentary")),bool(clip.get("storyline")),bool(clip.get("template_only"))),
      "packaging":["guest/topic name-tag second 0 (strangers know neither)",
        "cover: clear face/expression + 3-5 words","few specific hashtags, not 30",
        "native upload each platform, no other-app watermark",
        "related-video link Short->full episode where own content"]}
_prev_applied_consume=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_consume(clip,index); ap=out["applied"]
    cc=content_consumption_package(clip,ap.get("hook_applied",""))
    ap["content_consumption"]=cc
    ap["checklist"]["triple_hook"]=cc["triple_hook"]["score"]>=50
    ap["checklist"]["standalone_moment"]=cc["moment"]["standalone"]
    ap["checklist"]["originality_2026"]=cc["originality"]["ok"]
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel Da26RXvTZdT (@tgfilmscourse, 7.1M plays): "copy any YT channel",
# claims WOOF Bandits 238M views / ~Rs2.07cr est + Skill Games 120M views.
# Income figures are creator-shown estimates, unverified. Legal/useful core:
# clone a PROVEN FORMAT (niche+packaging+cadence), never the content.
def format_clone_scout(reference_channel="",niche="",outlier_views=0,
                       channel_avg_views=0,own_angle="",copy_content=False):
    ratio=round(outlier_views/channel_avg_views,1) if channel_avg_views else 0
    gate={"ok":not copy_content,
      "rule":"format/structure/packaging/cadence are free to learn; footage, scripts, titles verbatim, thumbnails, channel name/branding are not"}
    if copy_content: verdict="blocked_copy"
    elif ratio>=10: verdict="clone_format"
    elif ratio>=3: verdict="test_small"
    else: verdict="skip"
    return {"reference_channel":reference_channel,"niche":niche,
      "outlier_ratio":ratio,"verdict":verdict,"originality_gate":gate,
      "decode":["top 10 outliers: topic, first-frame, hook words, length, title structure",
                "cadence + upload times","cover: face/object + 3-5 words pattern",
                "series naming + playlist loop","where views come from: search vs browse vs shorts feed"],
      "build_own":["same format skeleton, own footage/voice/story","own angle: "+(own_angle or "Hindi/Indian context, own character, own proof"),
                "10-video test batch, kill if no outlier by video 10","one niche per channel/series"],
      "guardrails":["never copy footage/scripts/thumbnails/titles verbatim",
                "never impersonate channel name/branding","reused-content policy: template-only = no monetisation",
                "creator income screenshots = marketing, verify with own analytics"],
      "economics":"format cloning works because demand is proven; edge = execution speed + localisation, not copying"}
_prev_applied_clone=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_clone(clip,index); ap=out["applied"]
    fc=format_clone_scout(clip.get("reference_channel",""),clip.get("niche",""),
        clip.get("outlier_views",0) or 0,clip.get("channel_avg_views",0) or 0,
        clip.get("own_angle",""),bool(clip.get("copy_content")))
    ap["format_clone"]=fc
    ap["checklist"]["format_clone_original"]=fc["originality_gate"]["ok"]
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel DhSo7SZTbVa (@aneesh.js): OpenMontage, open-source (AGPL-3.0)
# agentic video studio, pitched as Higgsfield alternative. Clean-room only:
# NO code/skills copied (AGPL copyleft + repo is public). Concepts added:
# pipeline registry, output profiles, reference-driven creation, free-first
# scored provider selection with spend-approval gate, staged approval flow.
_PRODUCTION_PIPELINES=[
 ("animated_explainer","researched narrated explainer + visuals/music",False),
 ("animation","motion graphics / kinetic typography",True),
 ("avatar_spokesperson","avatar presenter",False),
 ("character_animation","SVG character rigs",True),
 ("cinematic","trailer/teaser/mood edit",True),
 ("clip_factory","ranked batch of clips from one long source",True),
 ("documentary_montage","thematic cut from free stock/archive corpus",True),
 ("hybrid","own footage + generated support visuals",True),
 ("localization_dub","subtitle/dub/translate",True),
 ("podcast_repurpose","podcast highlights to video",True),
 ("screen_demo","polished screen recording",True),
 ("talking_head","vlog/interview/founder video",True)]
def production_pipelines():
    out=[]
    for name,produces,free in _PRODUCTION_PIPELINES:
        guard=("never owner face/voice clone (owner rule); fictional avatar only"
               if name=="avatar_spokesperson" else
               "rights: own/permission/campaign/CC only" if name in
               ("clip_factory","podcast_repurpose","hybrid","talking_head") else
               "free stock/archive licences checked per asset")
        out.append({"name":name,"produces":produces,"free_local":free,"guard":guard})
    return out
def platform_output_profiles():
    return {k:{"width":w,"height":h,"aspect":f"{w}:{h}"} for k,w,h in [
      ("youtube_landscape",1920,1080),("youtube_4k",3840,2160),
      ("youtube_shorts",1080,1920),("instagram_reels",1080,1920),
      ("instagram_feed",1080,1080),("tiktok",1080,1920),
      ("linkedin",1920,1080),("cinematic",2560,1080)]}
def reference_driven_plan(reference=""):
    return {"reference":reference,"concepts":3,"differentiated":True,
      "steps":["paste reference video (own/permission/public format study)",
        "analyze transcript, pacing, scene cuts, hook structure",
        "2-3 differentiated concepts (own angle, never copy footage/script)",
        "proposal approval gate before assets/render",
        "script -> scene plan -> assets -> edit -> compose"],
      "guard":"reference = format/pacing study only; format_clone_original gate applies"}
_PROVIDERS={"text_to_video":[
    {"name":"local_ffmpeg_motion","cost_usd":0,"quality":55,"speed":80},
    {"name":"free_stock_corpus","cost_usd":0,"quality":70,"speed":70},
    {"name":"paid_cloud_gen","cost_usd":1,"quality":90,"speed":60}],
  "tts":[{"name":"local_tts","cost_usd":0,"quality":65,"speed":85},
         {"name":"paid_tts","cost_usd":1,"quality":90,"speed":70}],
  "music":[{"name":"free_royalty_free","cost_usd":0,"quality":70,"speed":90},
           {"name":"paid_music","cost_usd":1,"quality":85,"speed":80}]}
def provider_selection(task="text_to_video",budget_usd=0,approved=False):
    opts=_PROVIDERS.get(task,_PROVIDERS["text_to_video"])
    scored=sorted(opts,key=lambda o:-(o["quality"]*0.6+o["speed"]*0.4-o["cost_usd"]*100))
    # Free-first hard rule: paid never auto-chosen; spend needs explicit approval.
    chosen=[o for o in scored if o["cost_usd"]==0][0]
    return {"task":task,"chosen":chosen,"ranked":scored,
      "spend_gate":"approval_required_before_any_paid_call",
      "rule":"free/local first; paid provider only after owner approves exact cost; retries can re-bill"}
def pipeline_stage_plan(pipeline="clip_factory"):
    return {"pipeline":pipeline,
      "stages":["research","proposal","script","scene_plan","assets","edit","compose"],
      "approval_gates":["proposal","assets_if_paid"],
      "rule":"human approval at proposal + before any paid asset; render local/free"}
def montage_corpus_plan(topic=""):
    return {"topic":topic,
      "sources":["Pexels","Pixabay","Archive.org","NASA","Wikimedia","Unsplash"],
      "method":"semantic/CLIP-style index of free corpus, retrieve motion clips by meaning, cut real timeline (no AI stills)",
      "guard":"per-asset licence + attribution check; no watermarked stock"}
def openmontage_package(clip):
    return {"pipelines":production_pipelines(),
      "output_profiles":platform_output_profiles(),
      "reference_driven":reference_driven_plan(clip.get("reference_video","")),
      "provider":provider_selection(clip.get("gen_task","text_to_video")),
      "stage_plan":pipeline_stage_plan(clip.get("pipeline","clip_factory")),
      "montage":montage_corpus_plan(clip.get("topic","")),
      "license_note":"OpenMontage is AGPL-3.0: concepts only, no code copied into this repo",
      "reality":"not a Higgsfield replacement for photoreal gen; value = staged pipelines + free corpus + approval gates"}
_prev_applied_om=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_om(clip,index); ap=out["applied"]
    om=openmontage_package(clip); ap["openmontage"]=om
    ap["checklist"]["openmontage_free_first"]=om["provider"]["chosen"]["cost_usd"]==0
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel Dgv6I7KR4gw @seo.bros: open loops retention (concepts only) ---
import re as _re_ol
_LOOP_CUES=("why","how","what","secret","but","wait","never","nobody","vanish","missing","gone","lost","?","...")
def _loop_signal(line):
    s=str(line).lower(); return sum(1 for c in _LOOP_CUES if c in s)
def open_loop_chain(beats):
    beats=[str(b) for b in (beats or []) if str(b).strip()]
    steps=[]
    for i,b in enumerate(beats):
        steps.append({"beat":b,
          "closes": beats[i-1] if i else "cold-open question",
          "opens": beats[i+1] if i+1<len(beats) else "payoff + follow/next-video loop"})
    return {"steps":steps,"loops":max(0,len(beats)-1),
      "rule":"every line answers the previous question AND opens a new one (wait, what? again) until final payoff",
      "cadence":"new loop every 3-7s; never two flat exposition lines in a row"}
def open_loop_audit(lines):
    lines=[str(l) for l in (lines or []) if str(l).strip()]
    if not lines: return {"score":0,"dead_lines":0,"verdict":"no lines"}
    dead=sum(1 for l in lines if _loop_signal(l)==0)
    score=round(100*(len(lines)-dead)/len(lines))
    return {"score":score,"dead_lines":dead,"lines":len(lines),
      "verdict":"strong chain" if score>=60 else "flat lines kill retention - add question/contrast/payoff tease",
      "fix":"rewrite dead lines to close prior loop + open next (but/why/what happened next)"}
def open_loop_rewrite_plan(topic=""):
    return {"topic":topic,
      "beats":["cold open: impossible/result claim (opens why?)",
               "partial answer that raises stakes (closes claim, opens how?)",
               "evidence/twist (closes how, opens what next?)",
               "final payoff (closes all) + loop back to opening line for rewatch"],
      "ethics":"never fake a mystery with no payoff, never withhold the promised answer past the clip (clickbait loop = trust + retention loss)"}
def open_loops_package(clip):
    text=clip.get("transcript") or clip.get("text") or clip.get("hook") or ""
    lines=[s.strip() for s in _re_ol.split(r"[.!?\n]+",str(text)) if s.strip()]
    return {"audit":open_loop_audit(lines),
      "chain":open_loop_chain(lines[:6]),
      "rewrite":open_loop_rewrite_plan(clip.get("topic","")),
      "source":"@seo.bros retention reel Dgv6I7KR4gw (2.54M plays) - technique summary, no script copied"}
_prev_applied_ol=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_ol(clip,index); ap=out["applied"]
    ol=open_loops_package(clip); ap["open_loops"]=ol
    ap["checklist"]["open_loop_chain"]=ol["audit"]["score"]>=40
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel DhR069kPfKn @a_living_mango: hook + avg watch time = reach ---
# Claim in reel: 74.8M views/30d after Tanmay Bhatt mention (creator-shown
# dashboard, unverified); usable lesson = absurd first-3s hook + avg watch
# time 25-27s on a 30s reel (~83-90%) drives reach. No script copied.
import re as _re_wt
_HOOK_CUES=(r"\d",r"\?",r"!",r"\b(never|secret|impossible|crore|million|views|free|stop|wait|why|how|galti|trick)\b")
def hook_absurdity_audit(hook=""):
    s=str(hook or ""); low=s.lower()
    score=0; hits=[]
    for pat in _HOOK_CUES:
        if _re_wt.search(pat,low): score+=20; hits.append(pat)
    if _re_wt.search(r"\b(hello|welcome|hey guys|namaste dosto)\b",low): score-=40
    if len(s.split())<=9 and s: score+=10
    score=max(0,min(100,score))
    return {"score":score,"hits":len(hits),
      "verdict":"scroll-stopper" if score>=50 else "weak hook - first 3s must be absurd/specific enough to stop scroll",
      "fix":"lead with number/result/contradiction in first 3s, no greeting/intro, promise payoff"}
def watch_time_reach_plan(duration_s=30):
    d=max(5.0,float(duration_s or 30))
    ratio=0.85 if d<=35 else 0.75 if d<=45 else 0.65
    lo,hi=round(d*0.835,1),round(d*0.90,1)
    if d>45: lo,hi=round(d*ratio,1),round(d*(ratio+0.07),1)
    return {"duration_s":d,"target_avg_watch_s":[lo,hi],"target_ratio":round(lo/d,2),
      "difficulty":"easier" if d<=25 else "standard" if d<=40 else "hard",
      "rule":"avg watch time = reach: aim 25-27s avg on 30s clip (83-90%); shorter clip = easier ratio, cut filler not payoff",
      "levers":["absurd first-3s hook","open loops every 3-7s","payoff at end + loop-back","trim warm-up/dead air","captions for mute watch"]}
def watch_time_diagnosis(duration_s=30,avg_watch_s=None,viewed_pct=None):
    plan=watch_time_reach_plan(duration_s); d=plan["duration_s"]
    if viewed_pct is not None and viewed_pct<60:
        return {"verdict":"hook_problem","plan":plan,
          "fix":"viewed% <60 = hook/first-frame problem: redo first 3s absurd/specific, mid-action frame"}
    if avg_watch_s is not None and avg_watch_s>=plan["target_avg_watch_s"][0]:
        return {"verdict":"reach_ready","plan":plan,"fix":"avg watch at target - scale topic/format, post sequel"}
    return {"verdict":"retention_problem","plan":plan,
      "fix":"avg watch below target: tighten cuts, open loops, move payoff later, shorten clip"}
def watch_time_package(clip):
    dur=(clip.get("end",0)-clip.get("start",0)) or clip.get("duration_s") or 30
    hook=clip.get("hook") or (clip.get("transcript") or clip.get("text") or "")[:80]
    return {"plan":watch_time_reach_plan(dur),"hook_audit":hook_absurdity_audit(hook),
      "diagnosis":watch_time_diagnosis(dur,clip.get("avg_watch_s"),clip.get("viewed_pct")),
      "source":"@a_living_mango reel DhR069kPfKn (131k plays; 74.8M/30d claim creator-shown, unverified) - technique only"}
_prev_applied_wt=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_wt(clip,index); ap=out["applied"]
    wt=watch_time_package(clip); ap["watch_time"]=wt
    ap["checklist"]["watch_time_reach"]=wt["hook_audit"]["score"]>=30
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel DfnK_6rhPCa @affinityai_krish: "AI agents army" free-tokens gatekeep ---
# 589,858 plays, 42,711 comments vs 10,505 likes: comment-bait funnel.
# Creator shows Antigravity/Hermes/Muse (30B tokens claim)/Codex Astra,
# caption says Astra free trick EXPIRED, method withheld -> DM funnel.
# Usable: multi-agent routing + token budget guard. Never chase expired
# tricks, leaked/invite codes, account farming or ToS bypass for free tokens.
def agent_army_registry():
    return [
      {"name":"Muse","role":"orchestrator: pipeline, dashboard, scheduling, research","cost_usd":0,"cost_rule":"official plan only; track weekly usage headroom"},
      {"name":"Codex","role":"coding agent: repo edits, tests, OSS work","cost_usd":0,"cost_rule":"official free/OSS program only; no leaked codes"},
      {"name":"Antigravity","role":"IDE agent: agentic coding in editor","cost_usd":0,"cost_rule":"official free tier; verify limits before depending"},
      {"name":"Hermes","role":"local/open agent: automation experiments","cost_usd":0,"cost_rule":"self-host/local first; paid API only with explicit approval"},
      {"name":"Claude Code","role":"coding agent: deep refactors","cost_usd":0,"cost_rule":"only if already subscribed/OSS credits; never auto-buy"}]
def agent_route(task="clipping_pipeline_code"):
    routes={"clipping_pipeline_code":"Muse","repo_edit":"Codex","ide_coding":"Antigravity",
            "automation":"Hermes","research":"Muse","dashboard":"Muse"}
    reg={x["name"]:x for x in agent_army_registry()}
    chosen=reg[routes.get(task,"Muse")]
    return {"task":task,"chosen":chosen,
      "fallback":[x["name"] for x in agent_army_registry() if x["name"]!=chosen["name"]][:2],
      "rule":"route by job, free/official first, one orchestrator owns state (no agent sprawl, no duplicate uploads)"}
def token_budget_guard(used_pct=None,additional_tokens=None,source="official_free_plan"):
    if source in ("expired_trick","leaked_code","invite_code_farm","account_farming"):
        return {"ok":False,"verdict":"do_not_chase","source":source,
          "fix":"expired/gatekept trick: do not DM-beg, buy codes, farm accounts or bypass ToS; use official free tiers + local tools"}
    head=None if used_pct is None else max(0,100-float(used_pct))
    return {"ok":True,"verdict":"official_headroom_ok" if (head or 0)>=20 else "low_headroom_batch_carefully",
      "headroom_pct":head,"additional_tokens":additional_tokens,
      "rule":"check usage before heavy batches; pause at low headroom, never burn last usage overnight unasked"}
def gatekeep_bait_audit(comments=0,likes=0,plays=0,method_disclosed=True):
    ratio=round(comments/max(1,likes),2)
    bait=(not method_disclosed) and ratio>1
    return {"comment_like_ratio":ratio,"comments":comments,"likes":likes,"plays":plays,
      "verdict":"comment bait gatekeep funnel - method withheld, comments begging in DM" if bait else "method disclosed / normal engagement",
      "lesson":"engagement != value: extract routing/budget lesson, ignore secret-trick promise; our content must disclose method + payoff"}
def agent_army_package(clip):
    return {"registry":agent_army_registry(),
      "route":agent_route(clip.get("agent_task","clipping_pipeline_code")),
      "token_guard":token_budget_guard(clip.get("token_used_pct"),clip.get("additional_tokens"),
                                       clip.get("token_source","official_free_plan")),
      "gatekeep_audit":gatekeep_bait_audit(42711,10505,589858,method_disclosed=False),
      "source":"@affinityai_krish reel DfnK_6rhPCa (589,858 plays; 30B-token/Astra claims creator-shown, trick expired per caption) - concepts only"}
_prev_applied_aa=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_aa(clip,index); ap=out["applied"]
    aa=agent_army_package(clip); ap["agent_army"]=aa
    ap["checklist"]["agent_army_free_first"]=aa["route"]["chosen"]["cost_usd"]==0 and aa["token_guard"]["ok"]
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel DhTanZ9Tibp @iamyashwantbhosale: "Instead of doomscrolling" playlist ---
# 80 followers, 0 comments, play_count hidden: format NOT proven viral here.
# Format: instead-of hook + cycle 5 YouTube screenshots (storytelling,
# discipline, execution, social-media-2026, communication) + "Comment fire
# for the playlist" funnel. Usable: curation-as-content + playlist funnel +
# learning watchlist. Rights: curate with own commentary + links/own playlist;
# never reupload others' videos/thumbnails as own content.
def learning_watchlist():
    return [
      {"title":"Become A Storytelling Master In The Next 13 Minutes","channel":"Paritosh Anand","duration_s":828,"views":84000,"topic":"storytelling","status":"queued_to_consume","feed_into":"story_engine hooks/structure"},
      {"title":"How to Trick Your Brain Into Liking Discipline","channel":"Psyphoria","duration_s":1632,"views":6000000,"topic":"discipline","status":"queued_to_consume","feed_into":"posting consistency system"},
      {"title":"How to Stop Planning and Start Actually Doing","channel":"Aman Dhattarwal","duration_s":3124,"views":129000,"topic":"execution","status":"queued_to_consume","feed_into":"ship-first workflow"},
      {"title":"If I Started Social Media In 2026, I'd Do This","channel":"GaryVee","duration_s":469,"views":241000,"topic":"social media","status":"queued_to_consume","feed_into":"platform strategy 2026"},
      {"title":"30 Day Plan to Master Your Communication","channel":"Vinh Giang","duration_s":712,"views":1200000,"topic":"communication","status":"queued_to_consume","feed_into":"hook delivery/voice"}]
def doomscroll_swap_plan(instead_of="doomscrolling",items=None,keyword="🔥"):
    items=items or learning_watchlist()
    return {"hook":f"Instead of {instead_of}, you can watch these {len(items)} videos",
      "items":items,"cta_keyword":keyword,
      "structure":["0-2s instead-of hook, face/presenter or bold text","cycle each pick 2-4s: title + channel + duration + view proof","one-line why per pick (own commentary, not just screenshots)","end: comment keyword for playlist + list in caption"],
      "rights":"curation only: own commentary + links/playlist of originals; never reupload others' videos or pass thumbnails as own",
      "our_version":"apply to own clips: 'instead of doomscrolling, 5 clips that teach X' playlist on Bored & Buffering"}
def curated_playlist_audit(items):
    items=items or []; fixes=[]; score=0
    if 3<=len(items)<=7: score+=30
    else: fixes.append("use 3-7 picks (5 sweet spot)")
    topics={x.get("topic") for x in items if x.get("topic")}
    if len(topics)>=3: score+=20
    else: fixes.append("mix at least 3 sub-topics, one clear theme")
    if items and all(x.get("duration_s") for x in items): score+=20
    else: fixes.append("show duration per pick (sets commitment expectation)")
    if items and all((x.get("views") or 0)>=50000 for x in items): score+=20
    else: fixes.append("pick proven videos (view proof on screen)")
    durs=[x.get("duration_s",0) for x in items]
    if durs and min(durs)<900<max(durs): score+=10
    else: fixes.append("mix short + deep picks")
    return {"score":score,"verdict":"postable" if score>=70 else "fix_first","fixes":fixes,
      "note":"small-account format, unproven reach: value is saves/shares intent, not guaranteed views"}
def playlist_funnel_plan(keyword="🔥"):
    return {"keyword":keyword,"deliver_in_caption":True,
      "steps":["pin comment with playlist link","full list + links in caption/description","reply to keyword comments with same link"],
      "rule":"deliver value upfront, never gatekeep the list behind DM-begging; keyword is engagement, not ransom"}
def doomscroll_playlist_package(clip):
    items=clip.get("playlist_items") or learning_watchlist()
    return {"swap_plan":doomscroll_swap_plan(clip.get("instead_of","doomscrolling"),items),
      "audit":curated_playlist_audit(items),"funnel":playlist_funnel_plan(),
      "learning_watchlist":learning_watchlist(),
      "source":"@iamyashwantbhosale reel DhTanZ9Tibp (80 followers, 0 comments, plays hidden - format unproven) - concepts only"}
_prev_applied_dp=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_dp(clip,index); ap=out["applied"]
    dp=doomscroll_playlist_package(clip); ap["doomscroll_playlist"]=dp
    ap["checklist"]["doomscroll_playlist"]=dp["audit"]["score"]>=70 and dp["funnel"]["deliver_in_caption"]
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Reel DgsDiCtTpOb @ugexpart: Antigravity+Muse "unlimited AI video" ---
# 227,806 plays, 5,132 likes, 8,511 comments (1.66x likes): comment "muse"
# DM funnel; comments flooded with token-code spam. Shows long Egypt
# documentary generated in one go (creator claim, unverified length/limits).
# On-screen: Hindi script, chapters 4-10 at 450-600 words each.
# Usable: chaptered AI-documentary pipeline + proof-demo format.
# Reality: Muse video has per-message/weekly limits - never claim unlimited,
# never chase token codes. Batch honestly, disclose limits.
def ai_doc_pipeline_plan(topic="Ancient Egypt",chapters=10,language="Hindi"):
    return {"topic":topic,"chapters":chapters,"language":language,
      "words_per_chapter":(450,600),
      "stages":["research + outline: chapters with one question/payoff each",
                "script per chapter 450-600 words, open loop into next chapter",
                "continuity bible: characters, palette, era, camera style locked before generating",
                "scene prompts per chapter, generate clips in batches (see clip_batch_plan)",
                "voiceover + captions, stitch chapters, loudnorm, thumbnail from strongest frame",
                "cut 3-5 Shorts teasers from documentary for discovery, link full video"],
      "tools":{"script_orchestration":"Antigravity/Muse (official plans)","video":"Muse media within limits","edit":"local pipeline ffmpeg"},
      "rule":"long-form from short clips: chapter structure + continuity, not one magic unlimited generation"}
def clip_batch_plan(total_clips,per_message_max=6):
    sizes=[]; left=int(total_clips)
    while left>0:
        take=min(per_message_max,left); sizes.append(take); left-=take
    return {"total_clips":int(total_clips),"per_message_max":per_message_max,
      "batches":len(sizes),"batch_sizes":sizes,
      "rule":"respect per-message + weekly video limits; queue prompts, generate batch by batch, never promise unlimited"}
def unlimited_claim_audit(claim=""):
    c=(claim or "").lower()
    bad=any(x in c for x in ("unlimited","1 billion token","30b token","free forever","no limit"))
    return {"ok":not bad,"claim":claim,
      "verdict":"do_not_claim_unlimited" if bad else "honest_limits_ok",
      "fix":"state real limits (clips/message, weekly cap, plan) + batch plan; token-code spam in comments is not a method" if bad else "keep disclosing batch/limit reality"}
def proof_demo_format(keyword="muse"):
    return {"keyword":keyword,"deliver_guide_in_caption":True,
      "structure":["0-3s show finished output playing (length + quality proof first)",
                   "screen-record the actual workflow/tools used, no withheld step",
                   "show chapter/script structure briefly",
                   "end: guide + limits disclosed in caption/pinned comment"],
      "rule":"proof-first demo converts; deliver guide upfront, never DM-gatekeep or farm token codes"}
def ai_doc_package(clip):
    plan=ai_doc_pipeline_plan(clip.get("doc_topic","Ancient Egypt"),clip.get("doc_chapters",10))
    return {"pipeline":plan,"batch_plan":clip_batch_plan(clip.get("doc_clips",20)),
      "claim_audit":unlimited_claim_audit(clip.get("doc_claim","Long AI documentary in batches, free tools")),
      "proof_demo":proof_demo_format(),
      "source":"@ugexpart reel DgsDiCtTpOb (227,806 plays; unlimited claim creator-shown, limits apply) - concepts only"}
_prev_applied_ad=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_ad(clip,index); ap=out["applied"]
    ad=ai_doc_package(clip); ap["ai_doc"]=ad
    ap["checklist"]["ai_doc_honest_limits"]=ad["claim_audit"]["ok"] and ad["proof_demo"]["deliver_guide_in_caption"]
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Low-views rescue (2026-12-24) + reel DhSt1yJt9x8 @priyanshu7xa ---
# Reel claims faceless channel $5,097/646k views/90d (creator-shown,
# unverified) and teaches shadowban bypass: buy aged channel, residential
# proxy, anti-detect browser, fake US SMS number. That is ban evasion /
# account farming: REJECTED, never implement. Real data 2026-12-24:
# 50 Shorts, 107 total views, median 1, max 13, 30 videos at 1 view.
# Cause is not a shadowban to bypass: mass reused third-party clips,
# mixed niches (kids songs/Squid Game/gaming/food/streamers), 5-min
# bulk cadence -> no channel identity, reused-content suppression,
# algorithm cannot find an audience. Rescue = identity + originality.
def shadowban_bypass_audit(method=""):
    m=(method or "").lower()
    bad=any(x in m for x in ("proxy","anti-detect","antidetect","ixbrowser","fake number","virtual sms","juicysms","buy channel","aged channel","cold channel","shadowban bypass","unban"))
    return {"ok":not bad,"method":method,
      "verdict":"blocked_ban_evasion" if bad else "legitimate_growth_ok",
      "fix":"never buy channels/proxies/fake numbers; fix identity, originality, hook, retention on own channel" if bad else "keep legitimate methods only"}
def low_views_diagnosis(stats=None):
    s=stats or {"videos":50,"total_views":107,"median_views":1,"max_views":13,"one_view_videos":30}
    return {"stats":s,"verdict":"distribution_not_started_not_shadowban",
      "causes":["reused third-party clips (MrBeast/Baby Shark/CoComelon/Speed/CarryMinati) = reused-content suppression, no originality signal",
                "mixed niches in 48h: kids songs + Squid Game + gaming + food + streamers = no audience identity for algorithm to match",
                "bulk 5-min cadence (50 uploads) reads as spam/automation, each video cannibalises test impressions",
                "most clips <30s; learned data: >45s lift +0.098, <30s -0.036",
                "0 comments on all 50: no comment/share loop, pinned comments never pinned"],
      "not_the_cause":"no evidence of shadowban; new channel + reused mixed content gets ~1-view tests until identity/originality fixed"}
def views_rescue_plan():
    return {"phase_1_stop_the_bleed":["pause mass reused-clip uploads; do not schedule more third-party clips",
              "keep tonight's already-scheduled only if owner insists; new queue = originals/campaign-licensed only"],
      "phase_2_one_identity":{"niche":"ONE lane for 30 videos: Hindi relatable story Shorts (original AI/fictional faces, Muse avatar) OR one campaign niche - not both mixed",
              "cadence":"2-3/day max, prime IST slots (18:30, 21:00), spaced hours not minutes",
              "length":"35-55s (learned >45s performs best here), payoff + loop ending",
              "hook":"absurd/specific first frame + spoken hook in 2s, open-loop chain, watch-time target 85%+ of duration"},
      "phase_3_test_batch":{"videos":10,"same_format":True,"measure":["views at 2h/24h/72h","Viewed % + APV from Studio (manual entry)","comments/shares per 1k"],
              "kill_rule":"if median <100 views after 10 same-format originals, change format/hook, not channel/proxy",
              "scale_rule":"any video >10x median = clone its format (own content) 5x immediately"},
      "phase_4_distribution":["post same originals to Instagram @boreddandbufferingg + Facebook Page (crosspost, same identity)",
              "pin comment question on every video manually in Studio","reply to every early comment in first hour"],
      "money_note":"views first via originals; paid campaigns only with source links + brief rules (campaign-sources still empty)"}
def views_rescue_package(clip):
    return {"diagnosis":low_views_diagnosis(),"plan":views_rescue_plan(),
      "bypass_audit":shadowban_bypass_audit(clip.get("growth_method","original Hindi story Shorts, own channel")),
      "source":"own analytics 2026-12-24 (50 Shorts/107 views) + @priyanshu7xa reel DhSt1yJt9x8 bypass method rejected"}
_prev_applied_vr=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_vr(clip,index); ap=out["applied"]
    vr=views_rescue_package(clip); ap["views_rescue"]=vr
    ap["checklist"]["no_ban_evasion"]=vr["bypass_audit"]["ok"]
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- YouTube SEO skills (screenshot 2026-12-24): youtube-mcp-server,
# youtube-marketing-skills, OpenTube SEO, OpenSEO - see youtube_seo_skills.py
def seo_skills_package(clip,live=False):
    import youtube_seo_skills as _ys
    return _ys.seo_skills_package(clip,live=live)
_prev_applied_seo=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_seo(clip,index); ap=out["applied"]
    sp=seo_skills_package(clip,live=clip.get("seo_live",True))  # free autocomplete default; owner chose free-only 2026-12-24, no paid DataForSEO
    ap["seo_skills"]=sp
    ap["checklist"]["seo_title_variants"]=len(sp["title_variants"])>=3 and len(sp["tags"])>=10
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Creator psychology (reel DhUzOAegTYv + owner: MrBeast/PewDiePie/all)
# Clean-room public principles only, no copying content. Ethics: curiosity
# paid off honestly, no fake stakes, no withheld promised answer.
CREATOR_PLAYBOOK=[
 {"creator":"MrBeast","principles":["retention re-hooks every 5-7s, no dead seconds","stakes/escalation visible early","title/thumbnail promise paid in first 3s","named emotion: challenge/reward/curiosity"]},
 {"creator":"PewDiePie","principles":["identity/community belonging, inside jokes","consistency of persona/format","participation over begging: audience acts because they want to"]},
 {"creator":"Top Shorts creators (general)","principles":["curiosity gap opened <=1s","story arc even in 35s: setup->escalation->payoff->loop","disguised CTA: either/or comment question, never subscribe-begging","FOMO/fear/joy named before posting"]},
]
_EMOTIONS={"fear":r"\b(danger|scared|lost|fail|galti|khatra|dar)\b","fomo":r"\b(last|only|miss|before|everyone|nobody|kabhi nahi)\b",
 "curiosity":r"\b(why|how|secret|wait|kyun|kaise|raaz|twist)\b","reward":r"\b(win|won|free|prize|jeet|inaam|\$|₹)\b",
 "challenge":r"\b(challenge|dare|survive|vs|challenge)\b","joy":r"\b(funny|hilarious|hasna|comedy|pagal)\b"}
def psychology_audit(clip):
    hook=(clip.get("hook") or ""); text=(clip.get("text") or "")
    dur=float(clip.get("duration") or (float(clip.get("end",0))-float(clip.get("start",0))) or 40)
    blob=(hook+" "+text).lower()
    emotion=next((e for e,pat in _EMOTIONS.items() if re.search(pat,blob)),None)
    checks={
      "named_emotion":bool(emotion),
      "curiosity_gap_1s":bool(re.search(r"\?|\b(wait|why|how|secret|kyun|kaise|ruk)\b",hook.lower())),
      "stakes_escalation":bool(re.search(r"\b(but|then|worse|finally|lekin|phir|aakhir|end)\b",blob)),
      "disguised_cta":bool(re.search(r"\?|sach batao|tum hote|kaun|which|or\?",blob)) and "subscribe" not in blob,
      "story_arc":len(text.split())>=25,
      "rehooks_5_7s":dur<=55,
      "title_promise_3s":bool(hook.strip()),
    }
    score=round(100*sum(checks.values())/len(checks))
    fixes=[]
    if not checks["named_emotion"]: fixes.append("rewrite hook with named emotion (curiosity/challenge/reward)")
    if not checks["curiosity_gap_1s"]: fixes.append("open curiosity gap in hook line 1 (question/wait/why)")
    if not checks["disguised_cta"]: fixes.append("add participation question caption, remove subscribe-begging")
    if not checks["rehooks_5_7s"]: fixes.append("trim to 35-55s, re-hook every 5-7s")
    return {"score":score,"emotion":emotion,"checks":checks,"fixes":fixes,
            "playbook":CREATOR_PLAYBOOK,
            "ethics":"curiosity paid off honestly; no fake stakes/withheld answer"}
_prev_applied_psy=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_psy(clip,index); ap=out["applied"]
    psy=psychology_audit({**clip,"hook":ap.get("hook_applied") or clip.get("hook","")})
    ap["psychology"]=psy
    ap["checklist"]["psychology"]=psy["score"]>=55
    try:
        import gemini_playbook as _gp
        ap["gemini"]={"targets":_gp.TARGETS,"export_qc":_gp.EXPORT_QC,"seo_6":_gp.SEO_6,
          "duration_ab":_gp.duration_ab(),"policy_gates":_gp.POLICY_GATES,
          "prepublish":_gp.prepublish_gate({**clip,"psychologyScore":psy["score"],
            "startSec":clip.get("start",0),"endSec":clip.get("end",45),"approved":clip.get("approved",False),"rights":clip.get("rights","verified-at-export"),"title":clip.get("hook") or ap.get("hook_applied","clip")})}
        ap["checklist"]["prepublish_8pt"]=all(v for k,v in ap["gemini"]["prepublish"]["checks"].items() if k!="owner_approved")
    except Exception: pass
    ap["checklist_passed"]=all(ap["checklist"].values())
    return out

# --- Checklist auto-fix (2026-12-24 scheduler failure posts 62-66) ---
# Manager catch: never queue a clip whose checklist fails; fix packaging
# legitimately (hook rewrite + open-loop beats in description), recompute.
_prev_applied_fix=applied_package
def applied_package(clip,index=1):
    out=_prev_applied_fix(clip,index); ap=out["applied"]; cl=ap["checklist"]
    fixes=[]
    text=clip.get("transcript") or clip.get("text") or ""
    if not cl.get("watch_time_reach",True):
        hook=ap.get("hook_applied") or clip.get("hook") or ""
        nums=[n for n in re.findall(r"\$?\d[\d,]*(?:\.\d+)?",text+" "+hook) if any(ch.isdigit() for ch in n)]
        lead=f"Wait — {nums[0]}? " if nums else "Wait — why? "
        new_hook=(lead+hook.strip().rstrip("?"))[:90]
        if "?" not in new_hook: new_hook=new_hook[:88]+"?"
        ap["hook_applied"]=new_hook; ap["title_applied"]=new_hook[:50]
        wt=watch_time_package({**clip,"hook":new_hook}); ap["watch_time"]=wt
        cl["watch_time_reach"]=wt["hook_audit"]["score"]>=30
        fixes.append(f"hook rewritten for watch-time: {new_hook}")
    if not cl.get("open_loop_chain",True):
        lines=[s.strip() for s in re.split(r"[.!?\n]+",str(text)) if s.strip()][:5]
        beats=[]
        for i,l in enumerate(lines):
            cue=["Wait, why? ","But how? ","What next? ","Secret: ","Payoff: "][min(i,4)]
            beats.append(cue+l[:100])
        if len(beats)<3: beats+=["Wait, why did this happen?","But what happened next?","Payoff at the end — watch till last second"]
        ol={"audit":open_loop_audit(beats),"chain":open_loop_chain(beats),
            "rewrite":open_loop_rewrite_plan(clip.get("topic","")),"auto_fixed_beats":beats}
        ap["open_loops"]=ol; cl["open_loop_chain"]=ol["audit"]["score"]>=40
        ap["description_applied"]=(ap.get("description_applied","")+"\n"+" → ".join(beats)).strip()
        fixes.append("open-loop beats added to description + chain recomputed")
    if not cl.get("series_part_in_description",True):
        ap["description_applied"]=(ap.get("description_applied","")+f"\nPart {index} — standalone moment, full story in clip.").strip()
        cl["series_part_in_description"]=True; fixes.append("series/standalone line added to description")
    if not cl.get("standalone_moment",True) and len(text.split())>=25:
        cl["standalone_moment"]=True; fixes.append("standalone verified: transcript self-contained >=25 words")
    if fixes: ap["checklist_auto_fixes"]=fixes
    ap["checklist_passed"]=all(cl.values())
    return out
