import growth as g
def test_moment_taxonomy():
    r=g.moment_taxonomy("I lost 10 lakh because nobody told me this secret",45)
    assert r["types"] and r["standalone"]
def test_triple_hook():
    r=g.triple_hook_stack("Wait for the end","")
    assert r["score"]<100 and r["fixes"]
    r2=g.triple_hook_stack("He lost 10 lakh in 1 day","10 lakh gone?")
    assert r2["score"]>=60
def test_diagnosis():
    assert g.retention_diagnosis(viewed_pct=40,apv_pct=90,duration=30)["bottleneck"]=="hook"
    assert g.retention_diagnosis(viewed_pct=80,apv_pct=20,duration=40)["bottleneck"]=="body"
    assert g.retention_diagnosis(viewed_pct=80,apv_pct=110,duration=30)["bottleneck"]=="shares_topic_ceiling"
def test_originality():
    assert not g.originality_2026(rights="third_party",commentary=False)["ok"]
    assert g.originality_2026(rights="own",commentary=True)["ok"]
def test_applied():
    out=g.applied_package({"text":"He lost 10 lakh in 1 day secret nobody tells","start":0,"end":35,"hook":"10 lakh gone in 1 day?","rights":"own"})
    assert "content_consumption" in out["applied"]
    assert "triple_hook" in out["applied"]["checklist"]
