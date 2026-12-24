#!/usr/bin/env python3
"""Autopilot: daily trend discovery + learning loop + auto-clip.

WHAT RUNS ITSELF (no owner, no prompting):
  discover  YouTube trending (IN+US mostPopular) + Instagram following-feed /
            watchlist signals -> trending topics/hashtags. Then finds
            CLIPPABLE sources ONLY where rights are machine-verifiable:
            YouTube Creative Commons (status.license=creativeCommon,
            attribution auto-added) + campaign sources in
            campaign-sources.json (joined Content Rewards campaigns).
            Trending copyrighted videos are trend SIGNALS ONLY, never
            downloaded/clipped. Instagram has no Explore/trending API and
            no license field, so IG is signals-only too.
  learn     Pulls views/likes/comments for every posted Short, compares
            features (hook angle, grade, duration, niche keywords, slot),
            writes learned-weights.json with shrinkage so small samples
            can't swing it. growth.score_clip() reads those weights, so
            tomorrow's clip selection/hook choice literally changes.
  run       discover -> pick best unseen candidate (campaign first, then
            CC) -> download -> auto-select clips -> export auto-approved
            (captions/zooms/thumbnail/sidecar) -> write
            work/autopilot-ready.json manifest for the dashboard queue.
            1 source/day default (cadence + upload-limit safe).

HONEST LIMITS: CC pool is small vs all YouTube; most viral content is
copyrighted and stays signal-only. Campaign source footage/briefs live
behind Content Rewards login (browser), submission is on their site.
Pinned comment cannot be pinned via API. Viewed%/APV need Analytics API
scope not granted. Learning needs posted volume; shrinkage keeps it sane.
"""
import argparse, json, math, re, subprocess, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK, OUT = ROOT / "work", ROOT / "output"
IST = timezone(timedelta(hours=5, minutes=30))
CONFIG = ROOT / "autopilot-config.json"
DEFAULT_CONFIG = {
    "youtube_regions": ["IN", "US"],
    "cc_queries": ["hindi podcast interview", "business podcast india",
                   "science documentary", "history documentary"],
    "cc_max_age_days": 30, "cc_min_minutes": 3, "cc_max_minutes": 90,
    "instagram_account_id": "",  # set in autopilot-config.json (local)
    "instagram_watchlist": [],  # usernames whose reels = trend signals
    "sources_per_day": 1, "clips_per_source": 5,
}
STOP = set("the a an and or to of in is it i you he she we they my your his her "
           "this that with for on at be was are were have has had do did so but "
           "if then than too very can will just full video episode part new "
           "official trailer song hindi english".split())

def load_json(p, default):
    try: return json.loads(Path(p).read_text())
    except Exception: return default

def save_json(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=1))

def config():
    cfg = dict(DEFAULT_CONFIG); cfg.update(load_json(CONFIG, {})); return cfg

def words(t):
    return [w for w in re.findall(r"[a-z][a-z0-9']{2,}", (t or "").lower())
            if w not in STOP]

def parse_duration(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m: return 0
    h, mi, s = (int(x or 0) for x in m.groups()); return h * 3600 + mi * 60 + s

def age_hours(published):
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        return max(1.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600)
    except Exception: return 24 * 30.0

# ---------------------------------------------------------------- discovery
def yt_service():
    sys.path.insert(0, str(ROOT))
    from youtube_uploader import youtube_service
    return youtube_service()

def yt_trending(svc, cfg):
    """Trend signals only: mostPopular titles -> topic keywords + velocity."""
    signals, topics = [], Counter()
    for region in cfg["youtube_regions"]:
        try:
            resp = svc.videos().list(part="snippet,statistics", chart="mostPopular",
                                     regionCode=region, maxResults=25).execute()
        except Exception as e:
            signals.append({"source": "youtube_trending", "region": region,
                            "error": str(e)[:200]}); continue
        for it in resp.get("items", []):
            sn, st = it["snippet"], it.get("statistics", {})
            views = int(st.get("viewCount", 0))
            vel = views / age_hours(sn.get("publishedAt", ""))
            signals.append({"platform": "youtube", "kind": "trend_signal_only",
                            "region": region, "video_id": it["id"],
                            "title": sn["title"][:140], "channel": sn["channelTitle"],
                            "views": views, "views_per_hour": round(vel),
                            "url": f"https://youtube.com/watch?v={it['id']}",
                            "clippable": False,
                            "why_not": "copyrighted unless CC/campaign/own"})
            for w in words(sn["title"]): topics[w] += math.log10(vel + 10)
    return signals, topics

def yt_cc_candidates(svc, cfg, topics, seen):
    """Clippable: Creative Commons only, license re-verified per video."""
    queries = list(cfg["cc_queries"])
    hot = [w for w, _ in topics.most_common(6)]
    if hot: queries.append(" ".join(hot[:3]))
    published_after = (datetime.now(timezone.utc)
                       - timedelta(days=cfg["cc_max_age_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = {}
    # search.list = 100 quota units each; cap calls, not results per call
    for q in queries[:cfg.get("cc_max_queries", 5)]:
        try:
            resp = svc.search().list(part="snippet", q=q, type="video",
                                     regionCode="IN",
                                     relevanceLanguage="hi" if "hindi" in q.lower() else "en",
                                     videoLicense="creativeCommon",
                                     order="viewCount",
                                     maxResults=cfg.get("cc_max_results", 15),
                                     publishedAfter=published_after).execute()
        except Exception as e:
            print(f"CC search failed {q!r}: {e}"); continue
        for it in resp.get("items", []):
            ids[it["id"]["videoId"]] = q
    if not ids: return []
    from growth import niche_rpm, score_clip
    weights = load_json(ROOT / "learned-weights.json", {})
    kw_boost = weights.get("keyword_boost", {})
    out = []
    items = []
    id_list = list(ids)
    for i in range(0, len(id_list), 50):  # videos.list: 50 ids/call, 1u each
        resp = svc.videos().list(part="snippet,statistics,contentDetails,status",
                                 id=",".join(id_list[i:i + 50])).execute()
        items.extend(resp.get("items", []))
    for it in items:
        if it.get("status", {}).get("license") != "creativeCommon":
            continue  # search filter is not proof; status is
        if it["id"] in seen: continue
        sn, st = it["snippet"], it.get("statistics", {})
        dur = parse_duration(it["contentDetails"].get("duration", ""))
        if not (cfg["cc_min_minutes"] * 60 <= dur <= cfg["cc_max_minutes"] * 60):
            continue
        views = int(st.get("viewCount", 0))
        vel = views / age_hours(sn.get("publishedAt", ""))
        title = sn["title"]
        trend_overlap = sum(topics.get(w, 0) for w in words(title))
        learned = sum(kw_boost.get(w, 0) for w in words(title))
        score = round(min(100,
            9 * math.log10(views + 10)           # proven demand (max ~54 @1M)
            + 4 * math.log10(vel + 1)            # rising now
            + min(12, trend_overlap / 4)         # matches today's trends
            + niche_rpm(title)["rpm_score"] * 0.12
            + (6 if it["contentDetails"].get("caption") == "true" else 0)
            + max(-8, min(8, learned))), 1)
        out.append({"platform": "youtube", "kind": "clippable",
                    "rights": "creative-commons", "video_id": it["id"],
                    "title": title[:160], "channel": sn["channelTitle"],
                    "url": f"https://youtube.com/watch?v={it['id']}",
                    "views": views, "views_per_hour": round(vel),
                    "duration_sec": dur, "published_at": sn.get("publishedAt"),
                    "has_captions": it["contentDetails"].get("caption") == "true",
                    "query": ids[it["id"]], "candidate_score": score,
                    "attribution": (f"Source: {title} by {sn['channelTitle']} "
                                    f"(https://youtube.com/watch?v={it['id']}), "
                                    f"licensed under Creative Commons Attribution (CC BY).")})
    return sorted(out, key=lambda x: -x["candidate_score"])

def ig_signals(cfg):
    """Instagram trend signals. No Explore API, no license field -> never
    clippable. Following feed + optional watchlist usernames."""
    signals, topics = [], Counter()
    cli = "/opt/hatch/bin/instagram-cli"
    def call(args):
        r = subprocess.run([cli] + args, capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout)[:200])
        return json.loads(r.stdout)
    try:
        feed = call(["feed", "--account-id", cfg["instagram_account_id"],
                     "--variant", "following"])
        for p in feed.get("posts", []):
            cap = p.get("post_caption") or ""
            tags = re.findall(r"#(\w+)", cap)
            signals.append({"platform": "instagram", "kind": "trend_signal_only",
                            "username": p.get("username"), "url": p.get("url"),
                            "media_type": p.get("media_type"),
                            "hashtags": tags[:8], "clippable": False,
                            "why_not": "no license info on IG; copyright assumed"})
            for w in words(cap) + [t.lower() for t in tags]: topics[w] += 1
    except Exception as e:
        signals.append({"platform": "instagram", "error": str(e)[:200]})
    for user in cfg.get("instagram_watchlist", [])[:10]:
        try:
            res = call(["posts", "--account-id", cfg["instagram_account_id"],
                        "--username", user, "--limit", "10"])
            for p in res.get("posts", []):
                signals.append({"platform": "instagram", "kind": "trend_signal_only",
                                "username": p.get("username") or user,
                                "url": p.get("url"),
                                "play_count": p.get("play_count"),
                                "likes": p.get("likes"), "clippable": False,
                                "why_not": "watchlist signal only"})
                for w in words(p.get("post_caption") or ""): topics[w] += 1
        except Exception as e:
            signals.append({"platform": "instagram", "username": user,
                            "error": str(e)[:200]})
    return signals, topics

def campaign_candidates(seen):
    """Joined-campaign sources (money first). campaign-sources.json entries:
    {campaign, source_url, brief_tags, brief_handles, cpm, india_cpm,
     budget_remaining, budget_total, min_payout, cap, platforms}"""
    out = []
    for c in load_json(ROOT / "campaign-sources.json", []):
        if not c.get("source_url") or c["source_url"] in seen: continue
        from growth import campaign_score
        cs = campaign_score(c)
        if cs["hard_rejects"]: continue
        out.append({"platform": "campaign", "kind": "clippable",
                    "rights": "campaign", "url": c["source_url"],
                    "title": c.get("campaign", "campaign source"),
                    "campaign": c, "candidate_score": 100 + cs["score"],
                    "attribution": ""})
    return sorted(out, key=lambda x: -x["candidate_score"])

def cmd_discover(a):
    cfg = config(); WORK.mkdir(parents=True, exist_ok=True)
    ledger = load_json(ROOT / "trend-ledger.json", {"seen_video_ids": [],
                                                    "seen_urls": [], "days": {}})
    seen = set(ledger["seen_video_ids"]) | set(ledger["seen_urls"])
    svc = yt_service()
    yt_sig, yt_topics = yt_trending(svc, cfg)
    ig_sig, ig_topics = ig_signals(cfg)
    topics = yt_topics + ig_topics
    cc = yt_cc_candidates(svc, cfg, topics, seen)
    camp = campaign_candidates(seen)
    today = datetime.now(IST).strftime("%Y-%m-%d")
    report = {"date": today, "generated_at_ist": datetime.now(IST).isoformat(),
              "trending_topics": [{"topic": w, "weight": round(v, 1)}
                                  for w, v in topics.most_common(20)],
              "clippable_candidates": camp + cc,
              "trend_signals": yt_sig + ig_sig,
              "honest_limits": [
                  "Copyrighted trending videos are signals only, never clipped",
                  "Instagram: no Explore/trending API, no license field",
                  "CC pool is small; campaign sources outrank CC when present"]}
    save_json(WORK / f"trends-{today}.json", report)
    ledger["days"][today] = {"topics": [t["topic"] for t in report["trending_topics"][:10]],
                             "candidates": len(report["clippable_candidates"]),
                             "signals": len(report["trend_signals"])}
    save_json(ROOT / "trend-ledger.json", ledger)
    print(f"Trends {today}: topics={[t['topic'] for t in report['trending_topics'][:8]]}")
    print(f"Signals: {len(yt_sig)} YT + {len(ig_sig)} IG (signal-only)")
    print(f"Clippable candidates: {len(camp)} campaign + {len(cc)} Creative Commons")
    for c in report["clippable_candidates"][:5]:
        print(f"  [{c['candidate_score']}] {c['rights']} {c['title'][:70]} {c['url']}")
    return report

# ------------------------------------------------------------------ learning
def cmd_learn(a):
    """Feedback loop: posted Shorts stats -> feature performance ->
    learned-weights.json (shrinkage n/(n+5), bounded) -> growth.score_clip."""
    ledger = load_json(ROOT / "posted-ledger.json", {})
    features = load_json(ROOT / "posted-features.json", {})
    ids = [v["videoId"] for v in ledger.values() if v.get("videoId")]
    if not ids:
        print("No posted videos yet"); return {}
    svc = yt_service()
    resp = svc.videos().list(part="statistics,snippet,contentDetails",
                             id=",".join(ids[:50])).execute()
    rows = []
    for it in resp.get("items", []):
        st = it.get("statistics", {})
        views = int(st.get("viewCount", 0))
        f = features.get(it["id"], {})
        rows.append({"video_id": it["id"], "title": it["snippet"]["title"],
                     "views": views, "likes": int(st.get("likeCount", 0)),
                     "comments": int(st.get("commentCount", 0)),
                     "like_rate": round(int(st.get("likeCount", 0)) / max(views, 1), 4),
                     "duration_sec": parse_duration(it["contentDetails"].get("duration", "")),
                     "published_at": it["snippet"].get("publishedAt"),
                     "features": f})
    # Outcome = log views + engagement rates + velocity (age-normalised),
    # so a 2h-old clip is not judged against a 2-day-old one.
    from datetime import timezone as _tz
    for r in rows:
        age_h = 24.0
        try:
            pub = datetime.fromisoformat(r["published_at"].replace("Z", "+00:00"))
            age_h = max(1.0, (datetime.now(_tz.utc) - pub).total_seconds() / 3600)
        except Exception:
            pass
        r["age_hours"] = round(age_h, 1)
        r["views_per_hour"] = round(r["views"] / age_h, 2)
        r["comment_rate"] = round(r["comments"] / max(r["views"], 1), 4)
        r["outcome"] = round(math.log10(r["views"] + 10)
                             + 0.5 * math.log10(r["views_per_hour"] + 1)
                             + min(0.3, r["like_rate"] * 2)
                             + min(0.3, r["comment_rate"] * 10), 3)
    # RCA 2026-12-24: 1-view reused clips poison learning (noise boosts).
    # Only >=10-view videos teach weights; all rows still reported.
    learn_rows = [r for r in rows if r["views"] >= 10] or rows
    mean_out = sum(r["outcome"] for r in learn_rows) / len(learn_rows)
    def group(keyfn):
        g = defaultdict(list)
        for r in learn_rows:
            k = keyfn(r)
            if k: g[k].append(r["outcome"] - mean_out)
        return {k: {"n": len(v), "lift": round(sum(v) / len(v) * len(v) / (len(v) + 5), 3)}
                for k, v in g.items()}
    kw = defaultdict(list)
    for r in learn_rows:
        for w in set(words(r["title"])): kw[w].append(r["outcome"] - mean_out)
    keyword_boost = {w: round(max(-6, min(6, sum(v) / len(v) * 8 * len(v) / (len(v) + 5))), 2)
                     for w, v in kw.items() if len(v) >= 2}
    weights = {
        "updated_at_ist": datetime.now(IST).isoformat(), "videos_learned": len(learn_rows), "videos_total": len(rows), "learn_min_views": 10,
        "mean_log_views": round(mean_out, 3),
        "hook_angle_lift": group(lambda r: r["features"].get("hook_angle")),
        "grade_lift": group(lambda r: r["features"].get("grade")),
        "duration_bucket_lift": group(lambda r: ("<30s" if r["duration_sec"] < 30 else
                                                 "30-45s" if r["duration_sec"] <= 45 else ">45s")),
        "keyword_boost": keyword_boost,
        "niche_lift": group(lambda r: (r["features"].get("smart_signals") or {})
                            .get("niche", {}).get("niche")),
        "experiment_checkpoints_h": [2, 24, 72],
        "subscore_multipliers": _subscore_multipliers(learn_rows, mean_out),
        "note": "Shrinkage n/(n+5); lifts are log10-view units. Small n = small moves."}
    save_json(ROOT / "learned-weights.json", weights)
    save_json(ROOT / "analytics-ledger.json", {r["video_id"]: r for r in rows})
    print(f"Learned from {len(rows)} posted Shorts; mean log10 views {mean_out:.2f}")
    print(json.dumps({k: weights[k] for k in ("hook_angle_lift", "grade_lift",
                     "duration_bucket_lift", "subscore_multipliers")}, indent=1))
    return weights

def _subscore_multipliers(rows, mean_out):
    """If high-hook-score clips outperform, hook weight grows (bounded)."""
    mult = {}
    for sub in ("hook", "retention", "loop", "shareability"):
        pts = [(r["features"].get("subscores", {}).get(sub), r["outcome"] - mean_out)
               for r in rows if r["features"].get("subscores")]
        pts = [(x, y) for x, y in pts if x is not None]
        if len(pts) < 4:
            mult[sub] = 1.0; continue
        mx = sum(x for x, _ in pts) / len(pts)
        cov = sum((x - mx) * y for x, y in pts) / len(pts)
        mult[sub] = round(max(0.8, min(1.25, 1 + cov * len(pts) / (len(pts) + 5))), 3)
    return mult

# ---------------------------------------------------------------------- run
def cmd_run(a):
    cfg = config()
    report = cmd_discover(a)
    cmd_learn(a)
    ledger = load_json(ROOT / "trend-ledger.json", {"seen_video_ids": [], "seen_urls": []})
    ready = []
    for cand in report["clippable_candidates"][:cfg["sources_per_day"]]:
        print(f"\nAUTOPILOT source: {cand['title'][:80]} ({cand['rights']}) {cand['url']}")
        rights = "campaign" if cand["rights"] == "campaign" else "permission"
        r = subprocess.run([sys.executable, "pipeline.py", "run", cand["url"],
                            "--rights", rights, "--confirm-rights",
                            "--max-seconds", "45"],
                           cwd=ROOT, capture_output=True, text=True, timeout=3600)
        print(r.stdout[-1500:]); print(r.stderr[-500:], file=sys.stderr)
        if r.returncode != 0:
            print("Source failed; not marked seen, will retry tomorrow"); continue
        clips_files = sorted(WORK.glob("*.clips.json"),
                             key=lambda p: p.stat().st_mtime, reverse=True)
        if not clips_files: continue
        clips_file = clips_files[0]
        data = load_json(clips_file, {})
        auto = [c for c in data.get("clips", []) if c.get("auto_approved")]
        if not auto:
            print("No auto-approved A/B clip; left in dashboard for the owner")
            ledger.setdefault("seen_urls", []).append(cand["url"])
            continue
        r = subprocess.run([sys.executable, "pipeline.py", "export", str(clips_file)],
                           cwd=ROOT, capture_output=True, text=True, timeout=3600)
        print(r.stdout[-1500:]); print(r.stderr[-500:], file=sys.stderr)
        if r.returncode != 0: continue
        src_stem = Path(data["source"]).stem
        for c in auto[:1]:  # 1 strong/day cadence; rest stay approved in dashboard
            dst = OUT / f"{src_stem}-clip{c['id']:02d}-9x16.mp4"
            sidecar = Path(str(dst) + ".growth.json")
            if not dst.exists() or not sidecar.exists(): continue
            g = load_json(sidecar, {})
            if cand.get("attribution") and cand["attribution"] not in g.get("description", ""):
                g["description"] = (g["description"] + "\n\n" + cand["attribution"]).strip()
                save_json(sidecar, g)
            ready.append({"file": str(dst), "sidecar": str(sidecar),
                          "thumbnail": g.get("thumbnail"),
                          "title": g.get("title"), "hook": g.get("hook"),
                          "grade": g.get("grade"), "score": g.get("virality_score"),
                          "post_at_utc": g.get("post_at_utc"),
                          "post_at_ist": g.get("post_at_ist"),
                          "pinned_comment": g.get("pinned_comment"),
                          "source": cand, "status": "ready_to_queue"})
        ledger.setdefault("seen_urls", []).append(cand["url"])
        if cand.get("video_id"):
            ledger.setdefault("seen_video_ids", []).append(cand["video_id"])
    save_json(ROOT / "trend-ledger.json", ledger)
    manifest = {"generated_at_ist": datetime.now(IST).isoformat(), "ready": ready}
    save_json(WORK / "autopilot-ready.json", manifest)
    print(f"\nAutopilot done: {len(ready)} clip(s) ready_to_queue -> work/autopilot-ready.json")
    return manifest

def cmd_status(a):
    cfg = config()
    ledger = load_json(ROOT / "trend-ledger.json", {})
    weights = load_json(ROOT / "learned-weights.json", {})
    ready = load_json(WORK / "autopilot-ready.json", {"ready": []})
    print(json.dumps({"config": cfg, "seen_sources": len(ledger.get("seen_urls", [])),
                      "days_discovered": sorted(ledger.get("days", {}))[-7:],
                      "videos_learned": weights.get("videos_learned", 0),
                      "subscore_multipliers": weights.get("subscore_multipliers", {}),
                      "ready_to_queue": len(ready.get("ready", []))}, indent=1))

def main():
    p = argparse.ArgumentParser(description="Clipping autopilot")
    sub = p.add_subparsers(required=True)
    for name, fn in (("discover", cmd_discover), ("learn", cmd_learn),
                     ("run", cmd_run), ("status", cmd_status)):
        s = sub.add_parser(name); s.set_defaults(fn=fn)
    a = p.parse_args(); a.fn(a)

if __name__ == "__main__":
    main()
