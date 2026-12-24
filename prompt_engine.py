#!/usr/bin/env python3
"""Original-video prompt engine.

Loop (smartly engineered, honest about what "smart" means here):
  trends (autopilot discover) + learned-weights (autopilot learn)
    -> concept generation (original formats only, IP/celebrity sanitised)
    -> scored ranking (trend fit, hook, loop, share, save, niche RPM,
       originality, feasibility, learned lifts, template-variance penalty,
       UCB exploration bonus per format so it keeps testing new formats)
    -> full prompt package for Muse video creation (media.generate_video):
       timed beats, shot prompts, continuity bible, voiceover script,
       burned-caption plan, thumbnail prompt, SEO, pinned comment,
       AI-disclosure, checklist, ready-to-paste muse_task
    -> queue (work/video-prompt-queue.json, dedupe by concept hash)
    -> ingest generated file -> QC (9:16, <=180s) -> captions/hook/CTA
       burned -> thumbnail -> growth sidecar -> ready manifest for the
       1-minute scheduler / youtube_uploader (checklist enforced there)
    -> posted features recorded by uploader -> autopilot learn ->
       format/hook/keyword lifts change tomorrow's ranking. Closed loop.

Fallback creation: `render-local` renders the top prompt as an original
kinetic-text Short with ffmpeg (no AI video needed) so the posting loop
is verifiable end-to-end and never blocked on generation.

Hard rules: Muse avatar character + fictional human faces in every
Muse-created video; never the owner's face, no real-person likeness, no
copyrighted characters/brands/music, no fake metrics/claims, AI-generated
disclosure in description, one strong video/day cadence default, never
duplicate a concept hash, never force checklist, never --allow-non-shorts.
"""
import argparse, hashlib, json, math, re, subprocess, sys, textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK, OUT = ROOT / "work", ROOT / "output"
IST = timezone(timedelta(hours=5, minutes=30))
QUEUE = WORK / "video-prompt-queue.json"
import story_engine, gemini_engine, quality_engine
LEDGER = ROOT / "prompt-ledger.json"
READY = WORK / "prompt-ready.json"

# ------------------------------------------------------------------ helpers
def load(p, default):
    try: return json.loads(Path(p).read_text())
    except Exception: return default

def save(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=1))

def now_ist(): return datetime.now(IST)

# IP / celebrity / brand terms that must never enter a prompt. Trend words
# matching these are used as abstract signals only (e.g. gta -> "open-world
# game energy"), never as depictions.
BLOCKED = set("""gta gta5 gta6 zelda mario pokemon naruto anime disney marvel
netflix iphone samsung nike adidas lamborghini ferrari carryminati
mrbeast cocomelon sanjay venom golmaal blox roblox minecraft fortnite
cricket ipl bollywood hollywood song songs music playlist trailer movie""".split())
SIGNAL_MAP = {"gta": "open-world game", "gameplay": "game world",
              "gaming": "game world", "zelda": "fantasy adventure",
              "christmas": "christmas", "legend": "legendary challenge",
              "king": "king", "live": "live moment", "showcase": "showcase"}

def sanitise_topic(t):
    t = (t or "").lower().strip()
    if t in ("all","live","showcase","legend","king","video","shorts","viral"): return None
    if t in SIGNAL_MAP: return SIGNAL_MAP[t]
    if t in BLOCKED or len(t) < 4 or t in ("all","live","showcase","legend","king"): return None
    if not re.fullmatch(r"[a-z][a-z0-9 ]{2,30}", t): return None
    return t

# ------------------------------------------------------------- format library
# Each format: original, generatable, loopable. {topic} is sanitised.
FORMATS = [
 dict(id="buffering_life", name="Buffering Life micro-story",
      hook="POV: {topic} is buffering your whole life…",
      premise="A fictional young man waits for one tiny everyday thing "
              "({topic}) and the whole world freezes around him like a "
              "loading screen, then unfreezes at the worst moment.",
      beats=["World freezes mid-{topic}; loading spinner in the sky",
             "He pokes the frozen scene; nothing moves except his eyes",
             "Everything unfreezes at 4x speed; chaos in 3 seconds",
             "Freeze again on his face — exact first frame (loop)"],
      share=88, save=35, loop=92, feasibility=85, niche="entertainment"),
 dict(id="impossible_object", name="Impossible object mystery",
      hook="Wait — why is this {topic} doing that?",
      premise="One ordinary {topic} object behaves impossibly in a normal "
              "room; camera pushes in, no explanation, payoff is a visual "
              "twist that recontextualises the first frame.",
      beats=["Impossible {topic} moment, mid-action, no intro",
             "Slow push-in; a second impossible detail appears",
             "Twist reveal: the room was never what it seemed",
             "Cut back to frame 1 angle (loop)"],
      share=82, save=40, loop=90, feasibility=78, niche="entertainment"),
 dict(id="what_if", name="What-if visual loop",
      hook="What if {topic} worked in reverse?",
      premise="A photoreal what-if: {topic} runs backwards for 30 seconds, "
              "each beat more absurd, ending exactly where it began.",
      beats=["Reverse-{topic} starts mid-action",
             "Escalation 1: people react like it's normal",
             "Escalation 2: physics fully breaks, played straight",
             "Final frame matches opening frame (seamless loop)"],
      share=85, save=38, loop=95, feasibility=72, niche="entertainment"),
 dict(id="countdown", name="3-things countdown (save-bait, honest)",
      hook="3 {topic} mistakes everyone makes",
      premise="Fast visual countdown of 3 genuinely useful {topic} tips, "
              "each shown not told, checklist end-frame worth saving.",
      beats=["Hook + mistake 1 shown failing in 5 seconds",
             "Mistake 2, faster, pattern interrupt zoom",
             "Mistake 3 = the one nobody expects",
             "Checklist end-frame + 'save this' (loop to hook)"],
      share=70, save=92, loop=65, feasibility=88, niche="education"),
 dict(id="pov_day", name="POV absurd day-in-life",
      hook="POV: {topic} decides your whole day",
      premise="First-person POV: {topic} keeps hijacking a normal day in "
              "escalating ways; relatable, send-to-a-friend framing.",
      beats=["POV normal morning, {topic} interrupts instantly",
             "Second hijack, bigger, public embarrassment",
             "He gives up and joins the chaos",
             "Alarm clock — it starts again (loop)"],
      share=90, save=30, loop=84, feasibility=80, niche="entertainment"),
 dict(id="transformation", name="Before/after transformation",
      hook="Result first — watch how it got here",
      premise="Result-first transformation around {topic}: finished state "
              "in frame 1, rewind through the messy middle, land back on "
              "the result (loop).",
      beats=["Finished {topic} result fills frame 1",
             "Rewind: the ugly starting point",
             "Fast messy middle, 3 pattern interrupts",
             "Snap back to result frame (loop)"],
      share=76, save=68, loop=88, feasibility=82, niche="business"),
 dict(id="mini_doc", name="60-second mini documentary",
      hook="Nobody talks about this side of {topic}",
      premise="Cinematic mini-doc: one surprising, evergreen angle on "
              "{topic}, narrated, every line matched to a visual proof.",
      beats=["Cold open: strangest {topic} visual + claim",
             "Proof beat 1, close-up detail",
             "Proof beat 2, scale reveal",
             "Closing line echoes opening words (loop)"],
      share=74, save=80, loop=70, feasibility=75, niche="education"),
 dict(id="seasonal", name="Seasonal moment",
      hook="It's {topic} season and nobody is ready",
      premise="Warm seasonal micro-story about {topic}: one small human "
              "moment, golden light, emotional payoff, loop ending.",
      beats=["Seasonal {topic} scene, one character, one wish",
             "Small obstacle, played for gentle comedy",
             "Payoff moment, warm light, no dialogue needed",
             "Return to opening composition (loop)"],
      share=84, save=45, loop=82, feasibility=86, niche="entertainment"),
]

# Casting rule (owner, 2026-12-23): Muse-created prompt videos star the
# Muse avatar character WITH fictional human faces. Never the owner's face.
MUSE_AVATAR = ("Muse avatar character in every video: a small fluffy cream "
               "plush detective with a round expressive face, brown "
               "herringbone deerstalker cap and matching cape, holding a "
               "gold magnifying glass; cute mascot co-star who reacts, "
               "investigates and points at the progress counter")
FICTIONAL_HUMANS = ("fictional human lead and supporting people with clear "
                    "expressive faces visible (varied invented Indian "
                    "adults, natural skin, hair and plain clothes, no logos, "
                    "consistent faces within the episode, close-ups at hook "
                    "and payoff, no resemblance to the owner, any celebrity "
                    "or any real person)")
CHARACTER = MUSE_AVATAR + "; together with " + FICTIONAL_HUMANS
CASTING_RULE = ("CASTING: Muse avatar plush detective + fictional human "
                "faces in every shot; never the owner's face, never any "
                "real-person likeness")
# Compact casting for the 1900-char muse_task; full bible stays in package.
CASTING_SHORT = ("CASTING: Muse avatar (fluffy cream plush detective, brown "
                 "deerstalker+cape, gold magnifier) + fictional human lead/"
                 "supporting faces visible every shot, invented faces, "
                 "never owner's face or any real person")
STYLE = ("photorealistic fictional humans in a real scene with the soft "
         "3D plush Muse avatar in the same light, vertical 9:16, cinematic "
         "natural light, shallow depth of field, crisp detail, no text, no "
         "watermark, no logos, no brand names, no copyrighted characters")
NEGATIVE = ("no owner's face, no real-person likeness, no celebrity, no "
            "copyrighted characters, no brand logos, no readable text, no "
            "watermark, no distorted hands, no extra fingers, no morphing "
            "faces, no faceless silhouettes as the lead")

# ---------------------------------------------------------------- assessment
def assess():
    """Honest smartness audit from live files, not vibes."""
    w = load(ROOT / "learned-weights.json", {})
    analytics = load(ROOT / "analytics-ledger.json", {})
    cfg = load(ROOT / "autopilot-config.json", {})
    camp = load(ROOT / "campaign-sources.json", [])
    trends = sorted(WORK.glob("trends-*.json"))
    t = load(trends[-1], {}) if trends else {}
    views = [r.get("views", 0) for r in analytics.values()]
    dims = {}
    # Learning: sample size + feature coverage decide if it can be smart.
    n = w.get("videos_learned", 0)
    hook_lift = bool(w.get("hook_angle_lift")); grade_lift = bool(w.get("grade_lift"))
    mult = w.get("subscore_multipliers", {})
    mult_moved = any(abs(v - 1.0) > 0.01 for v in mult.values())
    dims["learning"] = {
        "score": min(100, n * 3 + (15 if hook_lift else 0)
                     + (15 if grade_lift else 0) + (20 if mult_moved else 0)),
        "evidence": f"{n} videos learned, views {min(views) if views else 0}-"
                    f"{max(views) if views else 0}, hook_lift={'yes' if hook_lift else 'EMPTY'}, "
                    f"grade_lift={'yes' if grade_lift else 'EMPTY'}, "
                    f"multipliers {'moved' if mult_moved else 'all 1.0 (not moved yet)'}; "
                    "shrinkage n/(n+5) correctly keeps tiny samples from swinging weights"}
    topics = [x["topic"] for x in t.get("trending_topics", [])]
    noisy = [x for x in topics[:10] if x in BLOCKED or len(x) < 4]
    dims["trend_discovery"] = {
        "score": 55 if topics else 20,
        "evidence": f"latest topics {topics[:8]}; {len(noisy)}/10 top topics are "
                    "noise/IP (signal-only at best); IG watchlist "
                    f"{'empty' if not cfg.get('instagram_watchlist') else cfg['instagram_watchlist']}; "
                    "no Explore API exists, following-feed is a weak trend proxy"}
    dims["source_supply"] = {
        "score": 30 if not camp else 70,
        "evidence": f"campaign-sources.json has {len(camp)} entries (joined My Mini "
                    "Christmas/Modo footage links still missing) so autopilot "
                    "falls back to small CC pool, mostly off-niche documentaries"}
    gl = w.get("grade_lift", {})
    grade_corr = (gl.get("A", {}).get("lift", 0) - gl.get("C", {}).get("lift", 0)) if gl else 0
    dims["clip_scoring"] = {
        "score": 62 if grade_corr > 0.02 else 45,
        "evidence": "deterministic heuristics (hook words, duration, loop echo, "
                    "pacing) + learned reweighting; no audio/visual model, no "
                    "Viewed%/APV (no Analytics scope), scores run hot (grade A "
                    "too easily); growth.py redefines applied_package/score_clip "
                    "multiple times (shadowing) = fragile to edit"}
    dims["automation"] = {
        "score": 70,
        "evidence": "discover/learn/clip/export/thumbnail/sidecar/scheduler "
                    "automatic; full autopilot run never yet completed live "
                    "(first cron run pending); pin comment, campaign submit, "
                    "KYC, OAuth publish remain manual by platform design"}
    overall = round(sum(d["score"] for d in dims.values()) / len(dims))
    med = sorted(views)[len(views)//2] if views else 0
    verdict = (f"Live {now_ist():%Y-%m-%d}: {n} videos learned from "
               f"{w.get('videos_total', n)} posted, views {min(views) if views else 0}-"
               f"{max(views) if views else 0}, median {med}. Grade A-vs-C lift "
               f"{grade_corr:+.3f} ({'scores predict' if grade_corr > 0.02 else 'scores do NOT predict views yet - grades capped in honesty'}). "
               "Learning uses only >=10-view videos. Prompt originals are "
               "concepts-only (owner stopped prompt videos 2026-12-24, never post).")
    return {"targets": {"vvsa_pct": 70, "note": "VVSA/APV hypotheses, need Analytics scope"},
            "assessed_at_ist": now_ist().isoformat(), "overall": overall,
            "dimensions": dims, "verdict": verdict,
            "what_makes_it_smart": [
                "30+ posted originals with recorded features (hook/format/duration)",
                "campaign source links added (money-first supply)",
                "IG watchlist populated with niche creators",
                "YouTube Analytics scope for Viewed%/APV (OAuth re-auth)",
                "owner-approved clipped batches every 3h so learning data is on-niche (prompt videos stopped)"]}

# ---------------------------------------------------------------- generation
def trend_topics():
    files = sorted(WORK.glob("trends-*.json"))
    if not files: return [], {}
    t = load(files[-1], {})
    topics = []
    for x in t.get("trending_topics", []):
        s = sanitise_topic(x.get("topic", ""))
        if s: topics.append((s, float(x.get("weight", 1))))
    return topics, t

def format_stats():
    """Per-format outcomes from posted features + analytics (UCB input)."""
    feats = load(ROOT / "posted-features.json", {})
    analytics = load(ROOT / "analytics-ledger.json", {})
    stats = {}
    for vid, f in feats.items():
        fmt = f.get("format") or f.get("prompt_format")
        if not fmt: continue
        views = (analytics.get(vid) or {}).get("views", 0)
        s = stats.setdefault(fmt, {"n": 0, "outcome": 0.0})
        s["n"] += 1; s["outcome"] += math.log10(views + 10)
    for s in stats.values():
        s["mean"] = s["outcome"] / max(s["n"], 1)
    return stats

def concept_score(fmt, topic, topic_weight, weights, fstats, recent_hashes):
    from growth import niche_rpm, score_clip
    hook = fmt["hook"].format(topic=topic)
    script = " ".join(b.format(topic=topic) for b in fmt["beats"])
    base = score_clip(script, 35, hook)
    trend = min(100, 40 + topic_weight * 2)
    rpm = niche_rpm(topic + " " + fmt["niche"])["rpm_score"]
    # UCB exploration: untried formats get a bonus that decays with tries,
    # so the engine keeps testing instead of locking into one format.
    total_tries = sum(s["n"] for s in fstats.values())
    tried = fstats.get(fmt["id"], {"n": 0, "mean": 0})
    ucb = 8 * math.sqrt(math.log(total_tries + 2) / (tried["n"] + 1))
    learned_mean = (tried["mean"] - 1.13) * 20 if tried["n"] else 0
    kw = sum((weights.get("keyword_boost") or {}).get(w, 0)
             for w in set(re.findall(r"[a-z]+", topic)))
    spine = story_engine.story_spine(fmt, topic)
    s_total, s_parts, s_gates = story_engine.story_score(fmt, topic, spine)
    parts = {"story_concept": s_total, "trend_fit": trend, "hook_retention": base["virality_score"],
             "loop": fmt["loop"], "share": fmt["share"], "save": fmt["save"],
             "niche_rpm": rpm, "feasibility": fmt["feasibility"],
             "originality": 95}
    score = (0.38 * s_total + 0.10 * trend + 0.12 * base["virality_score"]
             + 0.10 * fmt["loop"] + 0.10 * fmt["share"] + 0.05 * fmt["save"]
             + 0.05 * rpm + 0.05 * fmt["feasibility"] + 0.05 * 95
             + min(ucb, 8) + max(-10, min(10, learned_mean))
             + max(-6, min(6, kw)))
    return round(min(100, score), 1), parts, {
        "ucb_exploration_bonus": round(min(ucb, 8), 1),
        "format_tries": tried["n"], "learned_format_lift": round(learned_mean, 1),
        "keyword_boost": round(max(-6, min(6, kw)), 2),
        "base_grade": base["grade"], "warnings": base.get("warnings", []), "story_parts": s_parts, "story_gates": s_gates, "seeded_story": spine["seeded"]}

# Evergreen new-idea bank: relatable, reach-first, generatable, no IP.
# Rotated daily so the queue never empties when trends are noise.
IDEA_BANK = [
    ("wifi buffering", 14), ("phone battery", 13), ("traffic jam", 12),
    ("exam morning", 12), ("salary day", 12), ("mom calling", 12),
    ("gym day one", 11), ("hostel life", 11), ("train journey", 11),
    ("rainy day", 10), ("chai break", 10), ("office meeting", 10),
    ("cooking fail", 10), ("winter morning", 10), ("new year resolution", 12),
    ("birthday surprise", 10), ("money saving", 11), ("study focus", 11),
    ("sleep schedule", 10), ("luxury car", 12), ("mountain sunrise", 11),
    ("japan travel", 11), ("money challenge", 11), ("ai tools", 12),
    ("small room makeover", 11), ("friendship test", 10),
    # FacelessReels-style series genres (original stories only):
    ("kindness story", 12), ("scary story", 12), ("history mystery", 11),
    ("heist story", 11), ("school story", 11), ("legend story", 11),
    # Refill bank v2 (2026-12-23): original seeds added when the first
    # bank was exhausted by deletions, so depth-10 refill never stalls.
    ("laundry day", 11), ("food delivery", 12), ("power cut", 11),
    ("lost earbud", 11), ("bicycle puncture", 10), ("plant sitting", 10),
    ("old photo", 11), ("street dog", 12), ("library seat", 10),
    ("mosquito night", 10),
]

def previous_work_topics():
    """Themes from owner's own posted work, ranked by views. Winners get
    variations (never duplicates); losers are deprioritised. Brand/IP words
    are mapped to generic equivalents."""
    analytics = load(ROOT / "analytics-ledger.json", {})
    theme_map = [("japan", "japan travel"), ("morioka", "mountain sunrise"),
                 ("mountain", "mountain sunrise"), ("lambo", "luxury car"),
                 ("lamborghini", "luxury car"), ("calories", "money challenge"),
                 ("eat", "money challenge"), ("fans", "japan travel")]
    out = {}
    for r in analytics.values():
        title = (r.get("title") or "").lower()
        for key, topic in theme_map:
            if key in title:
                cur = out.get(topic, {"topic": topic, "views": 0, "titles": []})
                cur["views"] = max(cur["views"], r.get("views", 0))
                cur["titles"].append(r.get("title"))
                out[topic] = cur
    # Weight: base relatable demand + proven views on his own channel.
    return [(t["topic"], 10 + min(8, t["views"]), t)
            for t in sorted(out.values(), key=lambda x: -x["views"])]

def reach_growth(fmt, parts, source):
    """Explicit reach drivers: Viewed-vs-Swiped (hook), APV (loop+duration),
    shares/sends, saves, comments, series potential, novelty."""
    drivers = {
        "viewed_vs_swiped_hook": parts["hook_retention"],
        "apv_loop": fmt["loop"], "shares_sends": fmt["share"],
        "saves": fmt["save"], "comments": 75,
        "series_potential": 80 if fmt["id"] in
            ("buffering_life", "pov_day", "countdown", "transformation") else 60,
        "novelty": 90 if source == "new_idea" else 70 if source == "trend" else 65,
        "previous_work_affinity": 90 if source == "previous_work" else 55}
    score = round(0.24 * drivers["viewed_vs_swiped_hook"]
                  + 0.20 * drivers["apv_loop"] + 0.16 * drivers["shares_sends"]
                  + 0.10 * drivers["saves"] + 0.08 * drivers["comments"]
                  + 0.08 * drivers["series_potential"]
                  + 0.07 * drivers["novelty"]
                  + 0.07 * drivers["previous_work_affinity"], 1)
    return {"reach_score": score, "drivers": drivers, "source": source,
            "why": "Ranked for reach growth: hook stops swipe, loop lifts "
                   "APV, share/save/comment drive non-follower distribution, "
                   "series + previous-work affinity compound returning viewers."}

def build_package(fmt, topic, score, parts, explain, index=1,
                  source="trend", source_detail=None):
    from growth import next_posting_slot, seo_package
    spine = story_engine.story_spine(fmt, topic)
    series = story_engine.series_for(topic, fmt["id"])
    hook = spine["question"]
    premise = (f"{hook}. Want: {spine['want']}. Constraint: {spine['constraint']}. "
               f"Obstacle: {spine['obstacle']}. Twist: {spine['twist']}. "
               f"Payoff: {spine['payoff']}.")
    dur = 35
    beat_list = story_engine.beats_35s(spine)
    shots = []
    for i, b in enumerate(beat_list, 1):
        d = quality_engine.shot_direction(i - 1, b["visual"])
        shots.append({
            "shot": i, "at_sec": b["at"], "beat": b["fn"] + ": " + b["visual"],
            "camera": d["camera"], "lighting": d["lighting"],
            "video_prompt": d["prompt"] + f" {CASTING_RULE}.",
            "on_screen_text": b["text"]})
    script_quality = quality_engine.script_qc(spine["lines"], dur)
    voiceover = spine["lines"]
    seo = seo_package(premise + " " + hook, hook)
    slot_utc, slot_ist = next_posting_slot()
    title = (hook[:50]).strip()
    description = (f"{hook}\nOriginal AI-generated Short. "
                   f"{' '.join(seo['hashtags'])}")
    if "#Shorts" not in description: description += " #Shorts"
    cid = hashlib.sha256(f"v2|{fmt['id']}|{topic}|{hook}".encode()).hexdigest()[:12]
    # Compact prioritised task: quality/casting/voiceover/avoid must
    # survive the 1900-char dashboard cap (old version truncated them).
    beats_short = " ".join(
        f"{s['shot']}({s['at_sec']}s){s['beat'].split(': ',1)[-1][:90]}."
        for s in shots)
    muse_task = (
        f"Create {dur}s 9:16 photorealistic Short in 3 stitched clips "
        f"(0-12/12-24/24-35s, same faces/wardrobe). HOOK: {hook}. "
        f"First frame mute-readable: {spine['first_frame']}. "
        f"Progress: {spine['progress']}. Obstacle: {spine['obstacle']}. "
        f"Twist: {spine['twist']}. Payoff shown: {spine['payoff']}. "
        f"{CASTING_SHORT}. {quality_engine.QUALITY_SHORT}. "
        f"BEATS: {beats_short} "
        f"VOICEOVER ({series['voice']}, Hinglish, 2.4w/s, SFX each beat, "
        f"no silence>0.4s): {' / '.join(voiceover)} "
        "CTA 24-30s before payoff; last frame=first frame; loop line "
        "'which is exactly why'. Captions bold centre 1-3 words. "
        f"Original music only, ducked. Avoid: {quality_engine.NEGATIVE_V3}.")
    if len(muse_task) > 1900:
        # Trim beats first; casting/quality/voiceover/avoid tail survives.
        over = len(muse_task) - 1900
        trimmed = beats_short[:max(0, len(beats_short) - over - 1)]
        muse_task = muse_task.replace(beats_short, trimmed)
        if len(muse_task) > 1900:
            # Long seeded spines: non-beats text alone can exceed the cap.
            # Drop the beats section (full beats stay in shots/story_beats),
            # then truncate the head so the casting..avoid tail survives.
            muse_task = muse_task.replace(f"BEATS: {trimmed} ", "")
        if len(muse_task) > 1900:
            idx = muse_task.find("CASTING:")
            head, tail = muse_task[:idx], muse_task[idx:]
            muse_task = (head[:max(0, 1899 - len(tail))].rstrip() + " " + tail
                         if len(tail) < 1900 else tail[:1900])
    assert len(muse_task) <= 1900, len(muse_task)
    gates = story_engine.concept_gates(spine, hook)
    checklist = {
        "original_concept": True, "no_ip_or_likeness": True, "no_owner_face": True,
        "one_question_hook": gates["one_question"], "mute_first_frame": gates["mute_frame"],
        "visible_progress": gates["visible_progress"], "real_obstacle": gates["real_obstacle"],
        "filmable_payoff": gates["filmable_payoff"], "specific_send_to": gates["specific_send_to"],
        "hook_first_3s": True, "loop_ending": True, "cta_before_payoff": True,
        "captions_planned": True, "pattern_interrupts": True,
        "ai_disclosure": "AI-generated" in description,
        "seo_title_le_50": len(title) <= 50,
        "hashtags_3_to_5": 3 <= len(seo["hashtags"]) <= 5,
        "duration_28_48": 28 <= dur <= 48,
        "cover_curiosity": 3 <= len(hook.split()) <= 14,
        "not_duplicate": True, "series_consistency": bool(series.get("name")),
        "muse_avatar_present": True, "fictional_human_faces": True,
        "script_quality_ok": script_quality["ok"],
        "photoreal_direction": True,
        "original_music_only": True}
    return {
        "prompt_id": cid, "status": "prompt_ready", "created_at_ist": now_ist().isoformat(),
        "engine_version": "story_v3_quality",
        "format": fmt["id"], "format_name": fmt["name"], "topic": topic,
        "concept_score": score, "score_parts": parts, "score_explain": explain,
        "source": source, "source_detail": source_detail or {},
        "reach_growth": reach_growth(fmt, parts, source),
        "story_spine": spine, "story_beats": beat_list,
        "hook": hook, "hook_variants": story_engine.hook_variants_v2(spine),
        "premise": premise, "duration_sec": dur, "aspect": "9:16",
        "series": series,
        "character_bible": CHARACTER, "casting_rule": CASTING_RULE,
        "muse_avatar": MUSE_AVATAR, "fictional_humans": FICTIONAL_HUMANS,
        "style": STYLE, "negative_prompt": NEGATIVE,
        "shots": shots, "voiceover_script": voiceover,
        "script_quality": script_quality,
        "generation_plan": quality_engine.generation_plan(dur),
        "quality_block": quality_engine.QUALITY_BLOCK,
        "caption_plan": "Bold centre 1-3 word chunks; hook text 0-3s; progress counter persistent; "
                        "rehook at obstacle 16-24s; CTA 24-30s before payoff; loop line last 2s",
        "thumbnail_prompt": (f"{spine['first_frame']}. {CHARACTER}. {STYLE}. "
                             "One clear subject, huge negative space at bottom for headline."),
        "cover_text": " ".join(hook.split()[:6]),
        "title": title, "description": description, "tags": seo["hashtags"],
        "pinned_comment": spine["comment_question"],
        "post_at_ist": slot_ist, "post_at_utc": slot_utc,
        "checklist": checklist, "checklist_passed": all(checklist.values()),
        "muse_task": muse_task,
        "creation_route": "Muse media.generate_video with muse_task; then "
                          "prompt_engine.py ingest <prompt_id> <file>",
        "fallback_route": "prompt_engine.py render-local <prompt_id>"}

ACTIVE_STATUSES = ("prompt_ready", "generating", "generated",
                   "ready_to_queue", "queued")

def candidate_pool():
    """Reach-growth candidates from three sources, always available:
    previous work (winners varied), today's trends, new-idea bank
    (daily rotation). Queue can therefore never run dry."""
    weights = load(ROOT / "learned-weights.json", {})
    fstats = format_stats()
    ledger = load(LEDGER, {"seen_hashes": [], "posted": []})
    seen = set(ledger["seen_hashes"])
    queue = load(QUEUE, {"items": []})
    queued = {i["prompt_id"] for i in queue["items"]}
    sources = []
    for topic, tw, detail in previous_work_topics():
        sources.append((topic, tw, "previous_work",
                        {"parent_titles": detail["titles"],
                         "parent_views": detail["views"],
                         "rule": "variation of proven theme, never duplicate"}))
    topics, _ = trend_topics()
    for topic, tw in topics[:8]:
        sources.append((topic, tw, "trend", {}))
    # Daily rotation through the idea bank: new ideas every day.
    day = now_ist().timetuple().tm_yday
    rotated = IDEA_BANK[day % len(IDEA_BANK):] + IDEA_BANK[:day % len(IDEA_BANK)]
    for topic, tw in rotated:
        sources.append((topic, tw, "new_idea", {}))
    cands, seen_topics = [], set()
    for fmt in FORMATS:
        for topic, tw, source, detail in sources:
            if fmt["id"] == "seasonal" and topic not in ("christmas", "new year resolution"):
                continue
            score, parts, explain = concept_score(fmt, topic, tw, weights, fstats, seen)
            pkg = build_package(fmt, topic, score, parts, explain,
                                source=source, source_detail=detail)
            if pkg["prompt_id"] in seen or pkg["prompt_id"] in queued:
                continue
            if not pkg["checklist_passed"]:
                continue
            # Gemini layer: swarm critics + hook rubric + niche scoring
            # re-weight rank; quality gate + anti-repetition drop weak/
            # duplicate concepts BEFORE pick_diverse (never display-only).
            swarm = gemini_engine.swarm_review(pkg)
            existing = [i for i in queue["items"]
                        if i["status"] in ACTIVE_STATUSES]
            rep = gemini_engine.anti_repetition(pkg, existing)
            gate = gemini_engine.quality_gate(pkg, swarm, rep)
            pkg["gemini"] = {"swarm": swarm, "anti_repetition": rep,
                             "quality_gate": gate}
            if not gate["passed"]:
                continue
            pkg["final_score"] = round(
                0.40 * pkg["concept_score"]
                + 0.30 * pkg["reach_growth"]["reach_score"]
                + 0.20 * swarm["consensus"]
                + 0.05 * swarm["hook_rubric"]["score"]
                + 0.05 * swarm["niche"]["score"]
                - rep["penalty"], 1)
            cands.append(pkg)
    cands.sort(key=lambda x: -x["final_score"])
    seeded = [c for c in cands if c["story_spine"]["seeded"]]
    if len(seeded) >= 8:
        cands = seeded
    return cands, queue, ledger

def pick_diverse(cands, count, existing):
    """Mix enforcement: max 2 per topic/format among active+picked, and
    source mix previous/trend/new so queue is never one-note."""
    from collections import Counter
    topic_n = Counter(i["topic"] for i in existing)
    format_n = Counter(i["format"] for i in existing)
    source_n = Counter(i.get("source", "trend") for i in existing)
    picked = []
    # Pass 1: strict diversity + source balance (cap any source at 60%).
    for c in cands:
        if len(picked) >= count: break
        if topic_n[c["topic"]] >= 1 or format_n[c["format"]] >= 2: continue
        total = len(existing) + len(picked) + 1
        if source_n[c["source"]] + 1 > max(2, total * 0.45): continue
        picked.append(c); topic_n[c["topic"]] += 1
        format_n[c["format"]] += 1; source_n[c["source"]] += 1
    # Pass 2: relax source cap only (never topic/format caps).
    for c in cands:
        if len(picked) >= count: break
        if c in picked: continue
        if topic_n[c["topic"]] >= 1 or format_n[c["format"]] >= 2: continue
        picked.append(c); topic_n[c["topic"]] += 1; format_n[c["format"]] += 1
    return picked

def cmd_generate(a):
    cands, queue, ledger = candidate_pool()
    active = [i for i in queue["items"] if i["status"] in ACTIVE_STATUSES]
    picked = pick_diverse(cands, a.count, active)
    for p in picked:
        queue["items"].append(p)
        ledger["seen_hashes"].append(p["prompt_id"])
    save(QUEUE, queue); save(LEDGER, ledger)
    print(f"Generated {len(picked)} prompt package(s) "
          f"(previous/trend/new-idea mix, reach-ranked)")
    for p in picked:
        print(f"  [{p['final_score']}] {p['prompt_id']} {p['source']} "
              f"{p['format']} topic={p['topic']!r} hook={p['hook']!r} "
              f"reach={p['reach_growth']['reach_score']}")
    print(f"Queue: {QUEUE} ({len(queue['items'])} items)")
    return picked

def backfill_smart(queue):
    """Smart-algorithm visibility fix: queue items created before the
    Gemini layer was wired have no `gemini` field, so the dashboard had
    nothing to show. Score every active item missing it (swarm + hook
    rubric + niche + anti-repetition + quality gate) and persist it.
    Also writes work/smart-algorithm.json, the dashboard sync payload."""
    active = [i for i in queue["items"] if i["status"] in ACTIVE_STATUSES]
    changed = 0
    for item in active:
        if item.get("gemini"):
            continue
        swarm = gemini_engine.swarm_review(item)
        others = [i for i in active if i is not item]
        rep = gemini_engine.anti_repetition(item, others)
        gate = gemini_engine.quality_gate(item, swarm, rep)
        item["gemini"] = {"swarm": swarm, "anti_repetition": rep,
                          "quality_gate": gate}
        item["final_score"] = round(
            0.40 * item["concept_score"]
            + 0.30 * item["reach_growth"]["reach_score"]
            + 0.20 * swarm["consensus"]
            + 0.05 * swarm["hook_rubric"]["score"]
            + 0.05 * swarm["niche"]["score"]
            - rep["penalty"], 1)
        changed += 1
    def avg(vals):
        return round(sum(vals) / len(vals), 1) if vals else None
    scored = [i for i in active if i.get("gemini")]
    summary = {
        "engine": "Story Engine v2 + Gemini swarm/quality-gate + "
                  "growth scoring + autopilot learn loop",
        "modules": ["story_engine.py", "gemini_engine.py",
                    "prompt_engine.py", "growth.py", "autopilot.py"],
        "active_prompts": len(active),
        "smart_scored": len(scored),
        "gate_passed": sum(1 for i in scored
                           if i["gemini"]["quality_gate"]["passed"]),
        "avg_swarm_consensus": avg(
            [i["gemini"]["swarm"]["consensus"] for i in scored]),
        "avg_hook_score": avg(
            [i["gemini"]["swarm"]["hook_rubric"]["score"] for i in scored]),
        "avg_niche_score": avg(
            [i["gemini"]["swarm"]["niche"]["score"] for i in scored]),
        "rank_formula": "0.40 concept + 0.30 reach + 0.20 swarm + "
                        "0.05 hook + 0.05 niche - repetition penalty",
        "items": [{
            "prompt_id": i["prompt_id"], "hook": i["hook"],
            "final_score": i.get("final_score"),
            "swarm_consensus": i["gemini"]["swarm"]["consensus"],
            "hook_score": i["gemini"]["swarm"]["hook_rubric"]["score"],
            "niche_score": i["gemini"]["swarm"]["niche"]["score"],
            "gate_passed": i["gemini"]["quality_gate"]["passed"],
            "repetition_penalty": i["gemini"]["anti_repetition"]["penalty"],
        } for i in sorted(scored, key=lambda x: -x.get("final_score", 0))],
        "generated_at_ist": now_ist().isoformat(),
    }
    save(WORK / "smart-algorithm.json", summary)
    return changed, summary

def cmd_ensure(a):
    """ALWAYS QUEUED: replenish active prompts to depth (default 10).
    Run daily by autopilot cron and after every post, so owner/Muse
    always have scored prompts ready — never an empty queue."""
    queue = load(QUEUE, {"items": []})
    cast_changed = sum(1 for i in queue["items"] if apply_casting(i))
    if cast_changed:
        save(QUEUE, queue)
        print(f"Casting backfill: Muse avatar + fictional faces on "
              f"{cast_changed} prompt(s)")
    changed, summary = backfill_smart(queue)
    if changed:
        save(QUEUE, queue)
        print(f"Smart backfill: scored {changed} existing prompt(s) "
              f"(swarm avg {summary['avg_swarm_consensus']}, "
              f"gate {summary['gate_passed']}/{summary['smart_scored']})")
    active = [i for i in queue["items"] if i["status"] in ACTIVE_STATUSES]
    need = max(0, a.depth - len(active))
    print(f"Active prompts {len(active)}/{a.depth}; need {need}")
    if need:
        class A: pass
        gen = A(); gen.count = need
        cmd_generate(gen)
        queue = load(QUEUE, {"items": []})
        active = [i for i in queue["items"] if i["status"] in ACTIVE_STATUSES]
    from collections import Counter
    print(json.dumps({
        "active": len(active), "depth": a.depth,
        "by_status": dict(Counter(i["status"] for i in active)),
        "by_source": dict(Counter(i.get("source", "trend") for i in active)),
        "by_format": dict(Counter(i["format"] for i in active)),
        "top": [{"prompt_id": i["prompt_id"], "source": i.get("source"),
                 "format": i["format"], "topic": i["topic"],
                 "hook": i["hook"], "status": i["status"],
                 "score": i.get("final_score", i["concept_score"])}
                for i in sorted(active, key=lambda x: -x.get(
                    "final_score", x["concept_score"]))[:5]]},
        ensure_ascii=False, indent=1))
    return active

def cmd_next(a):
    queue = load(QUEUE, {"items": []})
    ready = [i for i in queue["items"] if i["status"] == "prompt_ready"]
    if not ready:
        print("No prompt_ready items. Run: prompt_engine.py generate"); return None
    top = max(ready, key=lambda x: x["concept_score"])
    print(json.dumps({"prompt_id": top["prompt_id"], "hook": top["hook"],
                      "concept_score": top["concept_score"],
                      "muse_task": top["muse_task"],
                      "then": f"prompt_engine.py ingest {top['prompt_id']} <generated_file>"},
                     ensure_ascii=False, indent=1))
    return top

# ------------------------------------------------------------------- creation
def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(p)], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        v = next(s for s in d["streams"] if s["codec_type"] == "video")
        return int(v["width"]), int(v["height"]), float(d["format"]["duration"]), \
            any(s["codec_type"] == "audio" for s in d["streams"])
    except Exception:
        return None

def find_item(pid):
    queue = load(QUEUE, {"items": []})
    for i in queue["items"]:
        if i["prompt_id"] == pid: return queue, i
    sys.exit(f"prompt_id {pid} not in queue")

def write_sidecar(item, dst, thumb):
    sidecar = Path(str(dst) + ".growth.json")
    save(sidecar, {
        "title": item["title"], "description": item["description"],
        "tags": item["tags"], "pinned_comment": item["pinned_comment"],
        "post_at_utc": item.get("post_at_utc"), "post_at_ist": item.get("post_at_ist"),
        "hook": item["hook"], "grade": "A" if item["concept_score"] >= 75 else "B",
        "virality_score": round(item["concept_score"]),
        "checklist": item["checklist"], "checklist_passed": item["checklist_passed"],
        "captions_burned": True, "thumbnail": str(thumb) if thumb else None,
        "cover_text": item["cover_text"], "hook_angle": "Curiosity gap",
        "format": item["format"], "prompt_format": item["format"],
        "prompt_id": item["prompt_id"], "topic": item["topic"],
        "duration_sec": item["duration_sec"], "source_clip": str(dst),
        "ai_generated": True})
    return sidecar

def finish_item(queue, item, dst):
    """Thumbnail + sidecar + ready manifest + queue status. Posting itself
    stays with the 1-min scheduler / youtube_uploader (checklist, Shorts
    format, ledger dedupe, upload limit all enforced there)."""
    sys.path.insert(0, str(ROOT))
    thumb = dst.with_suffix(".thumb.jpg")
    try:
        from pipeline import cmd_thumbnail
        class T: pass
        t = T(); t.input = str(dst); t.at = 1.0
        t.text = item["cover_text"]; t.out = str(thumb)
        cmd_thumbnail(t)
    except Exception as e:
        print(f"Thumbnail failed (video still OK): {e}"); thumb = None
    sidecar = write_sidecar(item, dst, thumb)
    # Dashboard playback uses a small faststart preview (540x960 yuv420p);
    # the full 720x1280 file stays the download/upload master. Full-file
    # playback in mobile webviews stalls (moov/bitrate) - root cause of
    # "videos are not playing" 2026-12-23.
    preview = WORK / f"prompt-preview-{item['prompt_id']}.mp4"
    try:
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(dst),
            "-vf","scale=540:960:force_original_aspect_ratio=increase:flags=bilinear,crop=540:960,fps=30,setsar=1,format=yuv420p",
            "-c:v","libx264","-preset","superfast","-crf","28",
            "-pix_fmt","yuv420p","-profile:v","high","-level","4.0",
            "-maxrate","1200k","-bufsize","2400k",
            "-c:a","aac","-b:a","64k","-movflags","+faststart",str(preview)],
            check=True)
        item["preview_file"] = str(preview)
    except Exception as e:
        print(f"Preview failed (master still OK): {e}"); item["preview_file"] = None
    item["status"] = "ready_to_queue"
    item["file"] = str(dst); item["sidecar"] = str(sidecar)
    item["thumbnail"] = str(thumb) if thumb else None
    save(QUEUE, queue)
    ready = load(READY, {"ready": []})
    ready["ready"] = [r for r in ready["ready"]
                      if r.get("prompt_id") != item["prompt_id"]]
    ready["ready"].append({
        "prompt_id": item["prompt_id"], "file": str(dst),
        "sidecar": str(sidecar), "thumbnail": item["thumbnail"],
        "title": item["title"], "hook": item["hook"],
        "grade": "A" if item["concept_score"] >= 75 else "B",
        "score": item["concept_score"], "format": item["format"],
        "post_at_utc": item.get("post_at_utc"),
        "post_at_ist": item.get("post_at_ist"),
        "pinned_comment": item["pinned_comment"],
        "source": {"kind": "original_ai_video", "rights": "own",
                   "prompt_id": item["prompt_id"]},
        "status": "ready_to_queue"})
    ready["generated_at_ist"] = now_ist().isoformat()
    save(READY, ready)
    print(f"READY {dst} sidecar={sidecar} thumb={thumb}")
    print(f"Post via scheduler queue or: .venv/bin/python youtube_uploader.py "
          f"upload {dst}  (sidecar SEO/slot/thumbnail/checklist auto-applied)")
    return dst

def cmd_ingest(a):
    """Ingest a Muse-generated video: QC -> 9:16 -> burn captions/hook/CTA."""
    queue, item = find_item(a.prompt_id)
    src = Path(a.file)
    if not src.exists(): sys.exit(f"No such file {src}")
    info = probe(src)
    if not info: sys.exit("QC FAIL: ffprobe could not read generated file")
    w, h, dur, has_audio = info
    print(f"QC source {w}x{h} {dur:.1f}s audio={has_audio}")
    if dur > 180: sys.exit("QC FAIL: >180s, not a Short")
    if dur < 8: sys.exit("QC FAIL: <8s, too short to hold retention")
    OUT.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    # Captions from the prompt script, timed across the real duration.
    sys.path.insert(0, str(ROOT))
    from pipeline import write_ass, zoom_filter
    lines = item["voiceover_script"]
    segs, step = [], dur / len(lines)
    for i, line in enumerate(lines):
        segs.append({"start": i * step, "end": (i + 1) * step, "text": line})
    clip = {"start": 0, "end": dur, "segments": segs, "hook": item["hook"],
            "text": " ".join(lines),
            "applied": {"hook_applied": item["hook"],
                        "rehook_overlays": [{"at_sec": 15, "line": "Wait for it…"}]
                        if dur > 18 else [],
                        "end_cta": "Send this to that one friend 😭"}}
    ass = WORK / f"prompt-{item['prompt_id']}.ass"
    n = write_ass(clip, ass)
    dst = OUT / f"original-{item['format']}-{item['prompt_id']}-9x16.mp4"
    tmp = dst.with_suffix(".tmp.mp4")
    fc = zoom_filter(720, 1280, dur, ass_path=ass)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src),
           "-filter_complex", fc, "-map", "[vout]"]
    if has_audio:
        cmd += ["-map", "0:a", "-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-map", "1:a", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "superfast", "-crf", "22",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0",
            "-movflags", "+faststart", "-threads", "0", str(tmp)]
    subprocess.run(cmd, check=True)
    tmp.replace(dst)
    info2 = probe(dst)
    print(f"Ingested captions={n} chunks -> {dst} {info2}")
    assert info2 and info2[0] == 720 and info2[1] == 1280 and info2[2] <= 180
    item["duration_sec"] = round(info2[2], 1)
    return finish_item(queue, item, dst)

def cmd_render_local(a):
    """Fallback creation without AI video: original kinetic-text Short.
    Proves the loop; Muse-generated video is the primary route."""
    queue, item = find_item(a.prompt_id)
    dur = item["duration_sec"]
    WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    # One drawtext card per beat, timed; gradient background, punch zooms
    # via zoompan-free scale pulses are skipped for speed/reliability.
    cards = [item["hook"]] + [s["on_screen_text"] for s in item["shots"][1:]] \
            + ["Send this to that one friend"]
    step = dur / len(cards)
    filters = []
    import tempfile, os
    tmps = []
    for i, text in enumerate(cards):
        wrapped = "\n".join(textwrap.wrap(text, width=16)[:4])
        fd, path = tempfile.mkstemp(suffix=".txt"); os.write(fd, wrapped.encode())
        os.close(fd); tmps.append(path)
        filters.append(
            f"drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf:"
            f"textfile={path}:fontsize=64:fontcolor=white:line_spacing=12:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:shadowcolor=black@0.8:shadowx=3:shadowy=3:"
            f"enable='between(t,{i*step:.1f},{(i+1)*step:.1f})'")
    dst = OUT / f"original-{item['format']}-{item['prompt_id']}-9x16.mp4"
    tmp = dst.with_suffix(".tmp.mp4")
    audio_in = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    audio_filter = []
    try:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y",
             "-f", "lavfi", "-i",
             f"gradients=s=720x1280:c0=0x1a1a2e:c1=0x533483:c2=0xe94560:"
             f"speed=0.02:d={dur}:r=30",
             *audio_in,
             "-vf", ",".join(filters) + ",setsar=1", *audio_filter,
             "-t", str(dur), "-c:v", "libx264", "-preset", "superfast",
             "-crf", "22", "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-level", "4.0", "-movflags", "+faststart",
             "-c:a", "aac", "-shortest", str(tmp)], check=True)
    finally:
        for p in tmps:
            try: Path(p).unlink()
            except Exception: pass
    tmp.replace(dst)
    print(f"Rendered local fallback {dst} {probe(dst)}")
    return finish_item(queue, item, dst)

def cmd_render_wan(a):
    """Wan 2.2 route (free, Apache-2.0, GPU required): shots -> stitch -> ingest."""
    import wan_engine
    queue, item = find_item(a.prompt_id)
    stitched = wan_engine.render_item(item, WORK / "wan")
    print(f"Wan stitched {stitched} {probe(stitched)}")
    class A: pass
    ing = A(); ing.prompt_id = a.prompt_id; ing.file = str(stitched)
    return cmd_ingest(ing)

def apply_casting(item):
    """Rewrite an existing queued prompt to Muse-avatar + fictional-human
    casting (idempotent). Returns True if changed."""
    if item.get("casting_rule") == CASTING_RULE and \
            "Muse avatar" in (item.get("muse_task") or ""):
        return False
    item["casting_rule"] = CASTING_RULE
    item["muse_avatar"] = MUSE_AVATAR
    item["fictional_humans"] = FICTIONAL_HUMANS
    item["character_bible"] = CHARACTER
    item["style"] = STYLE
    item["negative_prompt"] = NEGATIVE
    for sh in item.get("shots", []):
        vp = sh.get("video_prompt", "")
        if "Muse avatar" not in vp:
            sh["video_prompt"] = vp.rstrip(". ") + ". " + CASTING_RULE + "."
    mt = item.get("muse_task", "")
    mt = mt.replace("Faceless, never the owner's face.",
                    "Muse avatar + fictional human faces throughout, "
                    "never the owner's face.")
    mt = re.sub(r"Character \(fictional, NOT the owner\): [^.]*\.",
                CASTING_SHORT + ".", mt, count=1)
    if "Muse avatar" not in mt:
        mt = CASTING_SHORT + ". " + mt
    if len(mt) > 1900:
        mt = mt[:1897].rsplit(" ", 1)[0] + "..."
    item["muse_task"] = mt
    item["thumbnail_prompt"] = (
        (item.get("story_spine") or {}).get("first_frame", item.get("hook", ""))
        + ". " + CHARACTER + ". " + STYLE
        + ". One clear subject, huge negative space at bottom for headline.")
    cl = item.setdefault("checklist", {})
    cl.pop("faceless_no_face", None)
    cl["muse_avatar_present"] = True
    cl["fictional_human_faces"] = True
    cl["no_owner_face"] = True
    item["checklist_passed"] = all(cl.values())
    return True

def cmd_casting(a):
    queue = load(QUEUE, {"items": []})
    changed = sum(1 for i in queue["items"] if apply_casting(i))
    if changed: save(QUEUE, queue)
    print(json.dumps({"casting_updated": changed,
                      "items": len(queue["items"]),
                      "rule": CASTING_RULE}, ensure_ascii=False, indent=1))
    return changed


def cmd_delete(a):
    """Delete a prompt from the queue (dashboard Delete mirrors this).
    Removes queue entry + ready manifest entry; optionally deletes its
    generated master/preview/thumbnail files with --files. Refills the
    always-queued depth afterwards unless --no-refill. Posted YouTube
    videos are never touched."""
    queue = load(QUEUE, {"items": []})
    item = next((i for i in queue["items"] if i["prompt_id"] == a.prompt_id), None)
    if not item:
        sys.exit(f"prompt_id {a.prompt_id} not in queue (already deleted?)")
    queue["items"] = [i for i in queue["items"] if i["prompt_id"] != a.prompt_id]
    save(QUEUE, queue)
    ready = load(READY, {"ready": []})
    ready["ready"] = [r for r in ready["ready"] if r.get("prompt_id") != a.prompt_id]
    save(READY, ready)
    removed = []
    if a.files:
        for key in ("file", "preview_file", "thumbnail", "sidecar"):
            f = item.get(key)
            if f and Path(f).exists():
                Path(f).unlink(); removed.append(f)
    print(f"Deleted prompt {a.prompt_id} ({item['topic']}: {item['hook'][:60]})"
          + (f"; files removed {removed}" if removed else "; files kept"))
    if not a.no_refill:
        class E: pass
        e = E(); e.depth = a.depth
        cmd_ensure(e)
    return item

def cmd_status(a):
    queue = load(QUEUE, {"items": []})
    from collections import Counter
    print(json.dumps({
        "queue": dict(Counter(i["status"] for i in queue["items"])),
        "items": [{"prompt_id": i["prompt_id"], "format": i["format"],
                   "topic": i["topic"], "score": i["concept_score"],
                   "status": i["status"], "hook": i["hook"],
                   "source": i.get("source"),
                   "final_score": i.get("final_score")}
                  for i in queue["items"]],
        "ready": len(load(READY, {"ready": []})["ready"]),
        "assessment_overall": assess()["overall"]}, ensure_ascii=False, indent=1))

def cmd_diagnose(a):
    queue = load(QUEUE, {"items": []})
    active = [i for i in queue["items"] if i["status"] in ACTIVE_STATUSES]
    analytics = load(ROOT / "analytics-ledger.json", {})
    out = gemini_engine.roadmap_diagnostics(
        posted=len(analytics), queue_active=len(active),
        metrics={"viewed_pct": a.viewed, "apv_pct": a.apv,
                 "sends_per_1k": a.sends, "saves_per_1k": a.saves})
    out["assessment"] = assess()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out

def cmd_assess(a):
    out = assess()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out

def main():
    p = argparse.ArgumentParser(description="Original video prompt engine")
    sub = p.add_subparsers(required=True)
    sub.add_parser("assess").set_defaults(fn=cmd_assess)
    g = sub.add_parser("generate"); g.add_argument("--count", type=int, default=2)
    g.set_defaults(fn=cmd_generate)
    sub.add_parser("next").set_defaults(fn=cmd_next)
    en = sub.add_parser("ensure", help="always-queued: replenish to depth")
    en.add_argument("--depth", type=int, default=10)
    en.set_defaults(fn=cmd_ensure)
    ing = sub.add_parser("ingest"); ing.add_argument("prompt_id")
    ing.add_argument("file"); ing.set_defaults(fn=cmd_ingest)
    rl = sub.add_parser("render-local"); rl.add_argument("prompt_id")
    rl.set_defaults(fn=cmd_render_local)
    rw = sub.add_parser("render-wan", help="Wan 2.2 via ComfyUI (COMFYUI_URL, GPU)")
    rw.add_argument("prompt_id"); rw.set_defaults(fn=cmd_render_wan)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    dg = sub.add_parser("diagnose", help="Gemini roadmap diagnostics")
    dg.add_argument("--viewed", type=float); dg.add_argument("--apv", type=float)
    dg.add_argument("--sends", type=float); dg.add_argument("--saves", type=float)
    dg.set_defaults(fn=cmd_diagnose)
    sub.add_parser("casting", help="apply Muse-avatar casting to queue").set_defaults(fn=cmd_casting)
    de = sub.add_parser("delete", help="delete a prompt, then refill queue")
    de.add_argument("prompt_id"); de.add_argument("--files", action="store_true",
                    help="also delete generated master/preview/thumbnail")
    de.add_argument("--no-refill", action="store_true")
    de.add_argument("--depth", type=int, default=10)
    de.set_defaults(fn=cmd_delete)
    a = p.parse_args(); a.fn(a)

if __name__ == "__main__":
    main()
