#!/usr/bin/env python3
"""24h viral clipping batch: every 3 hours find TOP 5 trendy/viral
CLIPPABLE links, clip them, leave pending owner approval.

Rights gate (hard): Creative Commons (status.license re-verified),
campaign-licensed (campaign-sources.json), or own. Trending copyrighted
= signals only, never downloaded. Free tools/data only (autocomplete SEO
proxy, no paid volume). Nothing auto-approved, nothing auto-posted:
owner bulk-approves + bulk-exports in dashboard, then posting queue
runs 5-minute sequence via existing 1-min scheduler.

Backfill: discovery returns a ranked POOL (not just top 5); cmd_batch
walks the pool until 5 sources are successfully clipped, the pool is
exhausted, or MAX_CLIP_ATTEMPTS is hit. Clip failures are recorded with
reasons and replaced by the next ranked candidate, so one bad download
no longer shrinks the batch below 5.

Quota math (YouTube Data API, 10,000 units/day default):
  per run: trending videos.list 1u x2 regions + CC search.list 100u x5
  (4 rotating queries + 1 trend-topic query, maxResults=25 each)
  + videos.list details <=3u (<=125 ids, 50/call) = ~505u/run
  8 runs/day = ~4,040u/day discovery (< 10,000, headroom left).
  Uploads (videos.insert 1,600u each) are owner-approved only and
  bounded by upload-history limit; scheduler already gates them.
CPU: top 3 clips/source x 5 sources = max 15 pending clips/batch.
"""
import argparse, json, math, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
IST = timezone(timedelta(hours=5, minutes=30))
BATCH_LEDGER = ROOT / "viral-batch-ledger.json"
TOP_N, CLIPS_PER_SOURCE, SEARCH_QUERIES_PER_RUN = 5, 3, 4
POOL_SIZE = 25          # ranked candidates kept for backfill
MAX_CLIP_ATTEMPTS = 12  # hard cap on clip tries per batch (CPU/time)
CC_MAX_RESULTS = 25     # per search.list call (quota cost is per call)
QUERY_POOL = ["hindi podcast interview", "science documentary",
              "history documentary", "business podcast india",
              "true crime documentary", "space documentary",
              "motivational speech hindi", "animal documentary",
              "comedy podcast india", "mystery documentary",
              "hindi documentary", "india history documentary",
              "startup founder podcast india", "cricket podcast hindi",
              "health podcast hindi", "money finance podcast india",
              "geography documentary", "wildlife documentary hindi",
              "technology documentary", "psychology documentary"]

def load_json(p, d):
    try: return json.loads(Path(p).read_text())
    except Exception: return d

def save_json(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=1))

def duration_fit(sec):
    """8-25 min sources clip best: enough moments, sane download/CPU."""
    m = (sec or 0) / 60
    if 8 <= m <= 25: return 10
    if 3 <= m < 8 or 25 < m <= 45: return 6
    if m <= 90: return 2
    return 0

def rank_candidates(cands, topics=None, seo_opp=None, seen=None):
    """Smart-algorithm ranking. Pure function (tested). Inputs already
    rights-verified; seen deduped here too. seo_opp: {word: 0-60} free
    autocomplete opportunity proxy. Returns sorted with score parts."""
    topics, seo_opp, seen = topics or {}, seo_opp or {}, seen or set()
    out = []
    for c in cands:
        if c.get("video_id") in seen or c.get("url") in seen: continue
        if c.get("rights") not in ("creative-commons", "campaign", "own"): continue
        vel = c.get("views_per_hour", 0) or 0
        views = c.get("views", 0) or 0
        title_words = set((c.get("title") or "").lower().split())
        parts = {
            "velocity": round(min(30, 8 * math.log10(vel + 1)), 1),
            "demand": round(min(25, 5 * math.log10(views + 10)), 1),
            "trend_match": round(min(15, sum(topics.get(w, 0) for w in title_words) / 3), 1),
            "seo_opportunity": round(min(12, max([seo_opp.get(w, 0) for w in title_words] or [0]) / 5), 1),
            "duration_fit": duration_fit(c.get("duration_sec", 0)),
            "captions": 12 if c.get("has_captions") else 0,
            "campaign_bonus": 25 if c.get("rights") == "campaign" else 0,
            "learned": round(max(-5, min(5, c.get("learned_boost", 0))), 1),
        }
        out.append({**c, "batch_score": round(sum(parts.values()), 1),
                    "score_parts": parts})
    return sorted(out, key=lambda x: -x["batch_score"])

def dedupe(cands, seen_ids, seen_urls):
    seen = set(seen_ids or []) | set(seen_urls or [])
    return [c for c in cands
            if c.get("video_id") not in seen and c.get("url") not in seen]

def posting_sequence(n, start=None, gap_min=5):
    """Owner rule: post directly, 5-min sequence. First ASAP (+2m so
    scheduler publishAt is safely future), then +5m each."""
    start = start or datetime.now(timezone.utc)
    return [(start + timedelta(minutes=2 + gap_min * i)).strftime("%Y-%m-%dT%H:%M:%SZ")
            for i in range(n)]

def quota_math(runs_per_day=8):
    # searches: rotating queries + 1 trend-topic query autopilot appends
    searches = SEARCH_QUERIES_PER_RUN + 1
    detail_calls = -(-(searches * CC_MAX_RESULTS) // 50)  # ceil, 50 ids/call
    per_run = 2 * 1 + searches * 100 + detail_calls
    return {"per_run_units": per_run, "runs_per_day": runs_per_day,
            "searches_per_run": searches,
            "discovery_units_per_day": per_run * runs_per_day,
            "daily_quota": 10000,
            "note": "uploads 1600u each, owner-approved only, scheduler-gated"}

def seo_opportunity_map(topics):
    """Free autocomplete opportunity for top trend topics (cached/day)."""
    cache_f = WORK / f"seo-opp-{datetime.now(IST):%Y-%m-%d}.json"
    cache = load_json(cache_f, {})
    try:
        from youtube_seo_skills import autocomplete, keyword_opportunity
        for topic in list(topics)[:3]:
            if topic in cache: continue
            sugg = autocomplete(topic)["suggestions"]
            opp = keyword_opportunity(topic, sugg)
            cache[topic] = opp[0]["opportunity"] if opp else 0
        save_json(cache_f, cache)
    except Exception as e:
        print(f"SEO autocomplete skipped: {e}")
    return cache

def discover_pool(pool_size=POOL_SIZE):
    """Ranked rights+language-gated candidate pool for backfill.

    Returns (pool, meta): pool is up to pool_size candidates, best first.
    cmd_batch clips from the head and backfills failures from the tail.
    """
    import autopilot as ap
    cfg = ap.config()
    # rotate search queries/run by 3h slot -> quota + variety
    slots = max(1, len(QUERY_POOL) // SEARCH_QUERIES_PER_RUN)
    slot = (datetime.now(IST).hour // 3 + datetime.now(IST).day) % slots
    cfg["cc_queries"] = QUERY_POOL[slot * SEARCH_QUERIES_PER_RUN:
                                   slot * SEARCH_QUERIES_PER_RUN + SEARCH_QUERIES_PER_RUN]
    cfg["cc_max_results"] = CC_MAX_RESULTS
    cfg["cc_max_queries"] = SEARCH_QUERIES_PER_RUN + 1  # + trend-topic query
    ledger = load_json(ROOT / "trend-ledger.json", {"seen_video_ids": [], "seen_urls": []})
    batch = load_json(BATCH_LEDGER, {"seen_video_ids": [], "seen_urls": [], "batches": []})
    seen = set(ledger.get("seen_video_ids", [])) | set(ledger.get("seen_urls", [])) \
        | set(batch.get("seen_video_ids", [])) | set(batch.get("seen_urls", []))
    svc = ap.yt_service()
    yt_sig, topics = ap.yt_trending(svc, cfg)
    cc = ap.yt_cc_candidates(svc, cfg, topics, seen)
    camp = ap.campaign_candidates(seen)
    weights = load_json(ROOT / "learned-weights.json", {})
    kw = weights.get("keyword_boost", {})
    for c in cc + camp:
        c["learned_boost"] = sum(kw.get(w, 0) for w in (c.get("title") or "").lower().split())
    seo = seo_opportunity_map([w for w, _ in topics.most_common(3)])
    # HARD owner gate: Hindi/English only, before ranking/clipping/queueing
    cc = [c for c in cc if language_allowed(c)]
    camp = [c for c in camp if language_allowed(c)]
    ranked = rank_candidates(camp + cc, dict(topics), seo, seen)
    try:
        import gemini_playbook as _gp
        for c in ranked: c["search_intent"]=bool(c.get("seo_opportunity",0)>=15)
        mixed = _gp.feed_search_mix(ranked)  # 70/30 mix for the head of 5
        head_ids = {id(c) for c in mixed}
        ranked = mixed + [c for c in ranked if id(c) not in head_ids]
    except Exception: pass
    pool = ranked[:pool_size]
    return pool, {"signals": len(yt_sig), "_signal_rows": yt_sig, "_topics_obj": topics, "cc_candidates": len(cc),
                             "campaign_candidates": len(camp),
                             "pool_size": len(pool),
                             "ranked_total": len(ranked),
                             "queries": cfg["cc_queries"],
                             "topics": [w for w, _ in topics.most_common(8)],
                             "quota": quota_math()}

def discover_top5():
    """Back-compat wrapper: head of the ranked pool."""
    pool, meta = discover_pool()
    return pool[:TOP_N], meta

def link_row(cand):
    """Manifest link entry: the 5 links + language/rights/score proof."""
    if not cand.get("language_detected"):
        language_allowed(cand)  # populates language_detected
    return {"url": cand.get("url"), "video_id": cand.get("video_id"),
            "title": (cand.get("title") or "")[:120],
            "language": cand.get("language_detected"),
            "rights": cand.get("rights"),
            "score": cand.get("batch_score")}

def clip_source(cand):
    if not language_allowed(cand):
        return {"ok": False, "error": f"language gate: {cand.get('language_detected')} not Hindi/English, refused"}
    rights = "campaign" if cand["rights"] == "campaign" else "permission"
    before = {p: p.stat().st_mtime for p in WORK.glob("*.clips.json")}
    # self-healing: reuse already-downloaded source; retry download fails
    existing = sorted((ROOT / "input").glob(f"{cand.get('video_id','')}*.mp4")) if cand.get("video_id") else []
    r = None
    for attempt in range(3):
        if existing:
            cmd = [sys.executable, "pipeline.py", "clips", str(existing[0]),
                   "--max-seconds", "55", "--top", "8", "--model", "tiny"]
        else:
            cmd = [sys.executable, "pipeline.py", "run", cand["url"],
                   "--rights", rights, "--confirm-rights", "--max-seconds", "55", "--model", "tiny"]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=2400)
        if r.returncode == 0: break
        existing = sorted((ROOT / "input").glob(f"{cand.get('video_id','')}*.mp4")) if cand.get("video_id") else []
        print(f"  attempt {attempt+1} failed, retrying (existing={bool(existing)})")
    if r is None or r.returncode != 0:
        return {"ok": False, "error": ((r.stdout[-800:] + r.stderr[-800:]).strip() if r else "no attempt")}
    changed = [p for p in WORK.glob("*.clips.json")
               if p.stat().st_mtime > before.get(p, 0)]
    if not changed:
        return {"ok": False, "error": "pipeline ok but no clips.json produced"}
    clips_file = max(changed, key=lambda p: p.stat().st_mtime)
    data = load_json(clips_file, {})
    clips = sorted(data.get("clips", []),
                   key=lambda c: -float(c.get("virality_score", 0)))[:CLIPS_PER_SOURCE]
    # NEVER auto-approve in batch mode: owner bulk-approves in dashboard.
    for c in clips:
        c["approved"] = False; c["auto_approved"] = False
    data["clips"] = clips
    save_json(clips_file, data)
    return {"ok": True, "clips_file": str(clips_file),
            "source_file": data.get("source"),
            "clips": [{"idx": c["id"], "startSec": c["start"], "endSec": c["end"],
                       "hook": (c.get("hook") or "")[:160],
                       "caption": ((c.get("applied") or {}).get("caption") or c.get("text") or "")[:2000],
                       "score": int(float(c.get("virality_score", 0))),
                       "grade": c.get("grade", "C"),
                       "transcript": (c.get("text") or "")[:2000],
                       "approved": False,
                       "psychologyScore": ((c.get("applied") or {}).get("psychology") or {}).get("score"),
                       "psychologyEmotion": ((c.get("applied") or {}).get("psychology") or {}).get("emotion")} for c in clips]}

def cmd_batch(a, _discover=None, _clip=None):
    """Clip from the ranked pool until TOP_N sources succeed.

    Failures (download/clip error, 0 clips, gate refusal, exception) are
    recorded with reasons and backfilled from the pool, up to
    MAX_CLIP_ATTEMPTS tries. Nothing is approved or posted here.
    _discover/_clip are injectable for tests.
    """
    pool, meta = (_discover or discover_pool)()
    clip = _clip or clip_source
    batch_id = datetime.now(IST).strftime("%Y%m%d-%H%M")
    print(f"Batch {batch_id}: pool={len(pool)} meta={ {k: v for k, v in meta.items() if not k.startswith('_')} }")
    results, failures, links = [], [], []
    attempted = clipped_sources = 0
    if a.discover_only:
        for cand in pool[:TOP_N]:
            print(f"[{cand.get('batch_score')}] {cand.get('language_detected')} "
                  f"{cand.get('rights')} {cand.get('views_per_hour', 0)}/h "
                  f"{(cand.get('title') or '')[:70]} {cand.get('url')}")
            results.append({"candidate": cand, "clipped": None})
        links = [link_row(c) for c in pool[:TOP_N]]
    else:
        for cand in pool:
            if clipped_sources >= TOP_N or attempted >= MAX_CLIP_ATTEMPTS:
                break
            attempted += 1
            print(f"attempt {attempted}/{MAX_CLIP_ATTEMPTS} "
                  f"[{cand.get('batch_score')}] {cand.get('language_detected')} "
                  f"{cand.get('rights')} {(cand.get('title') or '')[:70]} {cand.get('url')}")
            # hard gates re-checked at clip time (pool is pre-gated)
            if cand.get("rights") not in ("creative-commons", "campaign", "own"):
                res = {"ok": False, "error": f"rights gate: {cand.get('rights')} refused"}
            elif not language_allowed(cand):
                res = {"ok": False,
                       "error": f"language gate: {cand.get('language_detected')} not Hindi/English, refused"}
            else:
                try:
                    res = clip(cand)
                except Exception as e:  # one bad source must not kill batch
                    res = {"ok": False, "error": f"{type(e).__name__}: {e}"}
            if res.get("ok") and not res.get("clips"):
                res = {**res, "ok": False, "error": "clipped 0 clips"}
            print("  clipped:", res.get("ok"), len(res.get("clips", [])),
                  (res.get("error") or "")[:200])
            results.append({"candidate": cand, "clipped": res})
            if res.get("ok"):
                clipped_sources += 1
                links.append(link_row(cand))
            else:
                failures.append({**link_row(cand),
                                 "reason": (res.get("error") or "unknown failure")[:500]})
    competitor = competitor_outlier_research(meta.pop("_signal_rows", []), meta.pop("_topics_obj", {}))
    pending = sum(len(r["clipped"].get("clips", []))
                  for r in results if r.get("clipped") and r["clipped"].get("ok"))
    manifest = {"batch_id": batch_id, "competitor_research": competitor,
                "generated_at_ist": datetime.now(IST).isoformat(),
                "discover_only": bool(a.discover_only),
                "found": len(pool), "pool_size": len(pool),
                "attempted": attempted, "clipped": clipped_sources,
                "clipped_sources": clipped_sources,
                "pending": pending, "pending_approval_clips": pending,
                "target_sources": TOP_N,
                "max_clip_attempts": MAX_CLIP_ATTEMPTS,
                "links": links, "failures": failures,
                "meta": meta, "results": results,
                "rule": "pending owner bulk approve + bulk export; then 5-min posting sequence"}
    manifest["manager"] = manager_health_check(manifest)
    save_json(WORK / f"viral-batch-{batch_id}.json", manifest)
    save_json(WORK / "viral-batch-latest.json", manifest)
    if not a.discover_only:
        batch = load_json(BATCH_LEDGER, {"seen_video_ids": [], "seen_urls": [], "batches": []})
        for r in results:  # only successes are seen; failures retry next run
            if r.get("clipped") and r["clipped"].get("ok"):
                c = r["candidate"]
                if c.get("video_id"): batch["seen_video_ids"].append(c["video_id"])
                batch["seen_urls"].append(c["url"])
        batch["batches"].append({"batch_id": batch_id,
            "at_ist": manifest["generated_at_ist"],
            "found": len(pool), "attempted": attempted,
            "clipped_sources": clipped_sources,
            "failures": len(failures),
            "pending_clips": pending})
        batch["seen_video_ids"] = sorted(set(batch["seen_video_ids"]))
        batch["seen_urls"] = sorted(set(batch["seen_urls"]))
        save_json(BATCH_LEDGER, batch)
    print(json.dumps({"batch_id": batch_id, "found": len(pool),
                      "attempted": attempted, "clipped": clipped_sources,
                      "pending": pending, "failures": len(failures),
                      "links": links,
                      "manifest": str(WORK / f"viral-batch-{batch_id}.json")}, indent=1))
    return manifest

def main():
    p = argparse.ArgumentParser(description="3-hourly viral clipping batch")
    p.add_argument("--discover-only", action="store_true")
    a = p.parse_args(); cmd_batch(a)


# --- AI department (reel DhSvKI9zXuL @vanshh_ai, claims unverified) ---
# Stages: competitor/outlier research -> hook/script -> clip -> edit
# (growth applied) -> owner Bulk Approve (final approval) -> post.
# Video GENERATION stage OFF per owner quality rule: clips only.
# Manager agent: health check each run, auto-fix within rules, report.
def competitor_outlier_research(signals, topics):
    """Outliers = trending signals with velocity >> median. Their hook
    structures (not content) feed clip hooks/scripts."""
    vels = sorted(s.get("views_per_hour", 0) for s in signals if s.get("views_per_hour"))
    med = vels[len(vels)//2] if vels else 0
    outliers = [s for s in signals if med and s.get("views_per_hour", 0) >= 5 * med]
    hooks = []
    for s in outliers[:5]:
        t = s.get("title", "")
        hooks.append({"pattern": "number+stakes" if any(c.isdigit() for c in t)
                      else "curiosity-gap", "from_title": t[:80],
                      "views_per_hour": s.get("views_per_hour"),
                      "use": "structure only, never copy content/title verbatim"})
    try:
        import gemini_playbook as _gp
        decode=[{**_gp.seven_element_decode(x.get("title","")),
                 "outlier":_gp.outlier_score(x.get("views_per_hour",0),med)} for x in outliers[:5]]
    except Exception: decode=[]
    return {"median_velocity": med, "outliers": len(outliers), "seven_element_decode": decode,
            "hook_patterns": hooks,
            "top_topics": [w for w, _ in (topics.most_common(5) if hasattr(topics, "most_common") else [])]}

def manager_health_check(manifest=None, assessment_age_h=None, queue=None):
    """Detect + auto-fix within rules. Returns fixes/warnings; caller
    (cron agent) applies dashboard-side fixes (sync, retry next run)."""
    fixes, warnings = [], []
    # stale locks
    for name, max_age_min in ((".scheduler.lock", 10), (".viral-batch.lock", 120)):
        f = ROOT / name
        if f.exists():
            age_min = (datetime.now(timezone.utc).timestamp() - f.stat().st_mtime) / 60
            if age_min > max_age_min:
                f.unlink(); fixes.append(f"removed stale {name} ({age_min:.0f}m old)")
    if manifest:
        if "clipped" in manifest and "attempted" in manifest:
            # backfill manifest: short only if target missed after backfill
            if manifest.get("found", 0) == 0:
                warnings.append("empty batch: 0 candidates (CC pool/campaign empty)")
            elif not manifest.get("discover_only") and manifest["clipped"] < TOP_N:
                warnings.append(
                    f"batch short: clipped {manifest['clipped']}/{TOP_N} after "
                    f"{manifest['attempted']} attempts "
                    f"({len(manifest.get('failures', []))} failures recorded); "
                    "failures unseen, auto-retry next run")
        else:
            found = len(manifest.get("results", []))
            clipped = sum(1 for r in manifest["results"] if r.get("clipped") and r["clipped"].get("ok"))
            if found == 0: warnings.append("empty batch: 0 candidates (CC pool/campaign empty)")
            if found and clipped < found:
                warnings.append(f"{found-clipped}/{found} sources failed clip; unseen, auto-retry next run")
    if assessment_age_h is not None and assessment_age_h > 3:
        warnings.append(f"assessment stale {assessment_age_h:.1f}h; sync required this run")
    for post in (queue or []):
        if post.get("status") == "uploading":
            warnings.append(f"stuck uploading post {post.get('id')}; scheduler recovers >15m")
    try:
        import gemini_playbook as _gp; diag=_gp.diagnostic_matrix()
    except Exception: diag=[]
    return {"diagnostic": diag, "status": "healthy" if not warnings else "attention",
            "fixes": fixes, "warnings": warnings,
            "checked_at_ist": datetime.now(IST).isoformat(),
            "stages": {"competitor_research": "on", "hook_script": "on",
                       "video_generation": "OFF owner quality rule - clips only",
                       "editing": "growth applied on export",
                       "final_approval": "owner Bulk Approve",
                       "manager": "this check every run"}}

# --- Owner language rule: Hindi + English/Hinglish ONLY ---
import re, unicodedata as _ud
_OTHER_LANG_WORDS={"tamil","telugu","bengali","marathi","punjabi","kannada","malayalam","gujarati","odia","assamese","thai","indonesian","bahasa","spanish","arabic","urdu"}
def detect_language(title="", description="", caption_lang=None):
    if caption_lang:
        cl=caption_lang.lower()[:2]
        if cl in ("hi","en"): return cl
        return "other:"+cl
    text=f"{title} {description}"
    words=set(re.findall(r"[a-z]+",text.lower()))
    if words & _OTHER_LANG_WORDS: return "other"
    for ch in text:
        if ch.isalpha():
            name=_ud.name(ch,"")
            if "DEVANAGARI" in name: return "hi"
            if any(s in name for s in ("TAMIL","TELUGU","BENGALI","GURMUKHI","KANNADA","MALAYALAM","GUJARATI","ORIYA","THAI","ARABIC","CJK","HANGUL","HIRAGANA","KATAKANA","CYRILLIC")):
                return "other"
    hindi_words={"hai","kyun","kaise","sach","bhai","kya","nahi","wala","karo","hindi","kahani"}
    return "hi" if words & hindi_words else "en"
def language_allowed(cand):
    lang=detect_language(cand.get("title",""),cand.get("description",""),cand.get("caption_lang"))
    cand["language_detected"]=lang
    return lang in ("hi","en")

if __name__ == "__main__":
    main()
