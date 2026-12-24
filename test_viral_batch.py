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
q=vb.quota_math(); assert q["per_run_units"]==203 and q["discovery_units_per_day"]==1624<10000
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
