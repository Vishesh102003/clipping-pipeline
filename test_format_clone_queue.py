import growth as g
from queue_sync import derive_status, queue_summary

def test_format_clone_legal():
    r=g.format_clone_scout(reference_channel="WOOF Bandits",niche="animal rescue shorts",
        outlier_views=10_000_000,channel_avg_views=500_000,own_angle="JD-style dog POV Hindi")
    assert r["outlier_ratio"]>=10 and r["verdict"]=="clone_format"
    assert any("never copy" in x.lower() for x in r["guardrails"])
    assert r["originality_gate"]["ok"]

def test_format_clone_weak():
    r=g.format_clone_scout(reference_channel="x",outlier_views=1000,channel_avg_views=900)
    assert r["verdict"]=="skip"

def test_format_clone_copy_content_blocked():
    r=g.format_clone_scout(reference_channel="x",outlier_views=10_000_000,
        channel_avg_views=100_000,copy_content=True)
    assert not r["originality_gate"]["ok"] and r["verdict"]=="blocked_copy"

def test_applied_has_format_clone():
    out=g.applied_package({"text":"He lost 10 lakh in 1 day secret nobody tells",
        "start":0,"end":35,"hook":"10 lakh gone in 1 day?","rights":"own",
        "reference_channel":"Skill Games","outlier_views":5000000,"channel_avg_views":200000})
    assert "format_clone" in out["applied"]
    assert "format_clone_original" in out["applied"]["checklist"]

def test_queue_realtime_derive():
    now="2026-12-24T02:00:00+05:30"
    assert derive_status({"status":"scheduled","scheduledAt":"2026-12-24T00:25:00+05:30"},now)=="posted"
    assert derive_status({"status":"scheduled","scheduledAt":"2026-12-24T03:00:00+05:30"},now)=="scheduled"
    assert derive_status({"status":"queued","scheduledAt":"2026-12-24T00:25:00+05:30"},now)=="queued"
    s=queue_summary([{"status":"scheduled","scheduledAt":"2026-12-24T00:25:00+05:30"},
                     {"status":"scheduled","scheduledAt":"2026-12-24T03:00:00+05:30"}],now)
    assert s["live"]==1 and s["upcoming"]==1 and s["next_at"].startswith("2026-12-24T03:00")
