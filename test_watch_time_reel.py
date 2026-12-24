import growth as g
def test_target_30s():
    p=g.watch_time_reach_plan(30)
    assert p["target_avg_watch_s"][0]>=25 and p["target_avg_watch_s"][1]<=27.5
    assert p["target_ratio"]>=0.83
def test_shorter_easier():
    assert g.watch_time_reach_plan(20)["difficulty"]=="easier"
    assert g.watch_time_reach_plan(60)["difficulty"]=="hard"
def test_hook_audit():
    weak=g.hook_absurdity_audit("Hello guys welcome to my video today")
    strong=g.hook_absurdity_audit("Tanmay Bhatt got me 75 million views?!")
    assert strong["score"]>weak["score"]
def test_diagnosis():
    d=g.watch_time_diagnosis(30, avg_watch_s=12, viewed_pct=45)
    assert "hook" in d["fix"].lower()
    d2=g.watch_time_diagnosis(30, avg_watch_s=26, viewed_pct=75)
    assert d2["verdict"]=="reach_ready"
def test_wired():
    out=g.applied_package({"text":"Why did he vanish? Car at airport but where? Vegas wedding secret","start":0,"end":30,"hook":"Why did he vanish?","rights":"own","transcript":"Why did he vanish? Car at airport, but where? Vegas wedding."})
    assert "watch_time" in out["applied"]
    assert "watch_time_reach" in out["applied"]["checklist"]
