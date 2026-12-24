import viral_batch as vb
from datetime import datetime, timezone
cands=[
 {"video_id":"a","url":"u/a","rights":"creative-commons","title":"christmas science documentary","views":500000,"views_per_hour":2000,"duration_sec":900,"has_captions":True},
 {"video_id":"b","url":"u/b","rights":"creative-commons","title":"random old video","views":100,"views_per_hour":1,"duration_sec":3600},
 {"video_id":"c","url":"u/c","rights":"copyrighted","title":"mrbeast viral","views":99999999,"views_per_hour":99999,"duration_sec":900},
 {"video_id":"d","url":"u/d","rights":"campaign","title":"campaign source","views":0,"views_per_hour":0,"duration_sec":600},
]
r=vb.rank_candidates(cands,{"christmas":30},{"science":50},seen=set())
assert [x["video_id"] for x in r]==["a","d","b"], r  # copyrighted excluded, campaign boosted
assert r[0]["score_parts"]["trend_match"]>0 and r[0]["score_parts"]["seo_opportunity"]>0
r2=vb.rank_candidates(cands,{},{},seen={"a"})
assert "a" not in [x["video_id"] for x in r2]
assert vb.dedupe(cands,["a"],["u/b"])[0]["video_id"]=="c"
seq=vb.posting_sequence(3,datetime(2026,12,24,10,0,tzinfo=timezone.utc))
assert seq==["2026-12-24T10:02:00Z","2026-12-24T10:07:00Z","2026-12-24T10:12:00Z"], seq
q=vb.quota_math(); assert q["per_run_units"]==505 and q["discovery_units_per_day"]==4040<10000, q
assert vb.POOL_SIZE>=20 and vb.MAX_CLIP_ATTEMPTS==12 and vb.SEARCH_QUERIES_PER_RUN==4
assert vb.duration_fit(900)==10 and vb.duration_fit(7200)==0
assert vb.TOP_N==5 and vb.CLIPS_PER_SOURCE==3
print("viral batch 8/8")
sig=[{"title":"I Survived 50 Hours","views_per_hour":100000},{"title":"normal","views_per_hour":100},{"title":"normal2","views_per_hour":200}]
co=vb.competitor_outlier_research(sig,{})
assert co["outliers"]==1 and co["hook_patterns"][0]["pattern"]=="number+stakes"
mh=vb.manager_health_check({"results":[{"clipped":{"ok":True}},{"clipped":{"ok":False}}]},assessment_age_h=5,queue=[{"id":1,"status":"uploading"}])
assert mh["status"]=="attention" and len(mh["warnings"])==3 and "OFF" in mh["stages"]["video_generation"]
print("ai-department manager 4/4")
assert vb.detect_language("Hindi kahani sach hai")=="hi"
assert vb.detect_language("Temple door documentary")=="en"
assert vb.detect_language("คดีผี มนุษย์หมาป่า")=="other"
assert vb.detect_language("Tamil movie scene")=="other"
assert vb.language_allowed({"title":"Sehwag destroyed Mendis"})
assert not vb.language_allowed({"title":"PODCAST CENTER BAHAS INDIA","description":"bahasa indonesian"})
print("language hi/en only 6/6")

# --- backfill: clip failures replaced from ranked pool until 5 clipped ---
import tempfile, types
from pathlib import Path as _P
def _pool(n):
    return [{"video_id": f"v{i}", "url": f"https://youtube.com/watch?v=v{i}",
             "rights": "creative-commons",
             "title": f"hindi kahani episode {i}" if i % 2 else f"science documentary episode {i}",
             "views": 100000 - i, "views_per_hour": 1000 - i,
             "duration_sec": 900, "has_captions": True,
             "batch_score": 90 - i} for i in range(n)]
def _run_batch(pool, clip_fn, discover_only=False):
    tmp = _P(tempfile.mkdtemp())
    old_work, old_ledger, old_mgr = vb.WORK, vb.BATCH_LEDGER, vb.manager_health_check
    vb.WORK, vb.BATCH_LEDGER = tmp, tmp / "ledger.json"
    vb.manager_health_check = lambda m=None, **k: {"status": "healthy", "warnings": []}
    try:
        m = vb.cmd_batch(types.SimpleNamespace(discover_only=discover_only),
                         _discover=lambda: (pool, {"pool_size": len(pool)}),
                         _clip=clip_fn)
        ledger = vb.load_json(tmp / "ledger.json", {})
        return m, ledger
    finally:
        vb.WORK, vb.BATCH_LEDGER, vb.manager_health_check = old_work, old_ledger, old_mgr
_calls = {"n": 0}
def _flaky(cand):
    _calls["n"] += 1
    if _calls["n"] == 1: return {"ok": False, "error": "download failed: 403"}
    if _calls["n"] == 2: raise RuntimeError("ffmpeg exploded")
    if _calls["n"] == 3: return {"ok": True, "clips": []}  # 0 clips = failure
    return {"ok": True, "clips": [{"idx": j, "approved": False} for j in range(3)]}
m, ledger = _run_batch(_pool(12), _flaky)
assert m["found"] == 12 and m["attempted"] == 8, m
assert m["clipped"] == 5 and m["pending"] == 15, m  # still 5 despite 3 failures
assert len(m["links"]) == 5 and len(m["failures"]) == 3, m
assert all(l["language"] in ("hi", "en") and l["rights"] == "creative-commons"
           and l["score"] is not None and l["url"] for l in m["links"]), m["links"]
assert [f["reason"][:12] for f in m["failures"]] == ["download fai", "RuntimeError", "clipped 0 cl"], m["failures"]
assert ledger["seen_video_ids"] == ["v3", "v4", "v5", "v6", "v7"], ledger  # failures unseen
assert ledger["batches"][0]["attempted"] == 8 and ledger["batches"][0]["failures"] == 3
# attempt cap: everything fails -> stop at MAX_CLIP_ATTEMPTS, honest short batch
m2, _ = _run_batch(_pool(20), lambda c: {"ok": False, "error": "nope"})
assert m2["attempted"] == vb.MAX_CLIP_ATTEMPTS == 12 and m2["clipped"] == 0
assert len(m2["failures"]) == 12 and m2["links"] == [] and m2["pending"] == 0
# pool exhausted before cap
m3, _ = _run_batch(_pool(3), lambda c: {"ok": False, "error": "nope"})
assert m3["attempted"] == 3 and m3["clipped"] == 0 and m3["found"] == 3
# discover-only: no clipping, top-5 links only
m4, ledger4 = _run_batch(_pool(9), _flaky, discover_only=True)
assert m4["attempted"] == 0 and m4["clipped"] == 0 and m4["pending"] == 0
assert m4["found"] == 9 and len(m4["links"]) == 5 and ledger4 == {}
print("backfill pool 12/12")
