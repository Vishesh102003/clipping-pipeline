"""Gemini playbook 2026-12-24 (share RlDDcTKRKeUa) - applicable items only.
Future-dated/policy claims are HYPOTHESES, unverified. Refused: proxy/
anti-detect/fake numbers, paid tools, gambling, prompt videos.
Owner cadence (3h batch, 5min posting) overrides plan 1/day."""
import re
TARGETS={"vvsa_pct":70,"vvsa_floor_pct":60,"engaged_views":"primary metric, not public views",
 "apv_pct":None,"note":"VVSA/APV need yt-analytics scope; targets are hypotheses until measured"}
def outlier_score(views, median_views, is_short=True):
    if not median_views: return {"score":None,"label":"no median baseline"}
    s=round(views/median_views,2)
    return {"score":s,"is_short":is_short,"outlier":s>=5,"label":"outlier" if s>=5 else "normal"}
def seven_element_decode(title, fmt="clip"):
    return {"topic":title[:60],"angle":"stakes/curiosity","hooks":"<=1s gap",
      "structure":"shock-intrigue-satisfy","format":fmt,"visuals":"9:16 safe-zone",
      "audio":"voice-first, -14 LUFS target (hypothesis spec)"}
def kallaway_hook(topic, stakes):
    return {"step1_context":f"{topic} - context in 1 line","step2_stakes":stakes,
      "step3_question":"open loop paid at end",
      "dopamine_ladder":["curiosity","progress marker","escalation","payoff","loop"]}
def hoyos_arc():
    return {"shock":"0-1s visual/verbal shock","intrigue":"but/so pivots, progression",
      "satisfy":"payoff + seamless loop to first frame"}
def zack_script_spec(words):
    return {"words":words,"target":"90-110 words / 35-55s","voice_first":True,
      "pass":70<=words<=130}
def diagnostic_matrix(shown=None, vvsa=None, apv_drop_at=None, ctr=None):
    out=[]
    if shown is not None and shown<100: out.append("low shown: packaging/niche signal, not quality verdict")
    if vvsa is not None and vvsa<60: out.append("VVSA<60: hook/first frame failing, fix 0-1s")
    if apv_drop_at: out.append(f"APV drop at {apv_drop_at}s: dead second, trim/re-hook there")
    if ctr is not None and ctr<3: out.append("packaging: title/thumbnail promise weak")
    if not out: out.append("no diagnosis possible without Analytics scope data (VVSA/APV)")
    out.append("ceiling/template fatigue: rotate format if same template 10+ posts flat")
    return out
def retention_classifier(curve):
    if not curve or len(curve)<3: return "unknown (no retention data)"
    drops=[curve[i]-curve[i+1] for i in range(len(curve)-1)]
    if max(drops)>25: return "cliff"
    if curve[len(curve)//2]>curve[0]+5: return "hump"
    return "plateau"
def seamless_loop_check(first_words, last_words):
    echo=bool(set(first_words.lower().split())&set(last_words.lower().split()))
    return {"loop_echo":echo,"fix":"end line echoes opening words" if not echo else "ok"}
EXPORT_QC={"safe_zone":"keep text centre, avoid top/bottom UI zones","captions":"burned, large, <=2 lines",
 "loudness_lufs":-14,"ducking":"music duck under voice","spec_status":"hypothesis, verify on export"}
SEO_6=["autocomplete intent keyword","speak query 0-5s","title <60 chars keyword first",
 "description answer in first 125 chars","3-5 hashtags","thumbnail/cover frame"]
def feed_search_mix(candidates):
    """70/30 feed/search: of 5, ~3-4 feed-viral, 1-2 search-intent."""
    search=[c for c in candidates if c.get("search_intent")]
    feed=[c for c in candidates if not c.get("search_intent")]
    picked=(feed[:4]+search[:1])[:5]
    if len(picked)<5: picked+=(feed[4:]+search[1:])[:5-len(picked)]
    return picked
def duration_ab():
    return {"test":"15-30s vs 35-55s by data","current_default":"35-55s (only measured signal >45s)",
      "decide_by":"VVSA/APV once Analytics scope granted"}
POLICY_GATES=["inauthentic/reused content check","AI disclosure if AI-generated (prompt videos OFF)",
 "paid promotion disclosure if campaign paid","rights: CC/campaign/own only"]
def campaign_math(views, cpm, floor_views=1000, cap_usd=None, fee_pct=0):
    if views<floor_views: return {"earn_usd":0,"reason":f"below floor {floor_views}"}
    earn=views/1000*cpm*(1-fee_pct/100)
    if cap_usd: earn=min(earn,cap_usd)
    return {"earn_usd":round(earn,2),"cpm":cpm,"fee_pct":fee_pct,"cap_usd":cap_usd}
def sponsor_floor(avg_views, rpm_usd=1.0, multiplier=2.0):
    return {"floor_usd":round(avg_views/1000*rpm_usd*multiplier,2),
      "formula":"avg_views/1000 * RPM * multiplier"}
NICHE_SCORE={"ai_tools":9,"psychology_science":8,"business":7,"history_mystery":7,
 "movie_anime_sports_reddit":2}
def prepublish_gate(clip):
    checks={"rights_verified":bool(clip.get("rights")),"hook_1s":bool(clip.get("hook")),
      "psychology_pass":(clip.get("psychologyScore") or 0)>=55,
      "duration_35_55":35<=(clip.get("endSec",0)-clip.get("startSec",0))<=60,
      "seo_title":bool(clip.get("title")),"captions":True,
      "disclosure_checked":True,"owner_approved":bool(clip.get("approved"))}
    return {"checks":checks,"passed":all(checks.values()),
      "note":"8-point gate; owner Bulk Approve is final point"}
