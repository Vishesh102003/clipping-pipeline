import growth as g

def test_pipelines_registry():
    p=g.production_pipelines()
    names={x["name"] for x in p}
    assert {"clip_factory","documentary_montage","cinematic","podcast_repurpose"}<=names
    assert len(p)>=10
    cf=[x for x in p if x["name"]=="clip_factory"][0]
    assert cf["free_local"] is True

def test_output_profiles():
    prof=g.platform_output_profiles()
    assert prof["youtube_shorts"]["width"]==1080 and prof["youtube_shorts"]["height"]==1920
    assert prof["cinematic"]["width"]==2560

def test_reference_driven():
    r=g.reference_driven_plan(reference="https://youtube.com/watch?v=x")
    assert any("transcript" in s for s in r["steps"])
    assert r["concepts"]==3 and r["differentiated"] is True

def test_provider_free_first_and_spend_gate():
    r=g.provider_selection(task="text_to_video",budget_usd=0)
    assert r["chosen"]["cost_usd"]==0
    r2=g.provider_selection(task="text_to_video",budget_usd=5,approved=False)
    assert r2["spend_gate"]=="approval_required_before_any_paid_call"
    assert r2["chosen"]["cost_usd"]==0  # never auto-spend

def test_stage_plan_gates():
    s=g.pipeline_stage_plan("clip_factory")
    assert s["stages"][:2]==["research","proposal"]
    assert "proposal" in s["approval_gates"]

def test_avatar_no_owner_face():
    p=[x for x in g.production_pipelines() if x["name"]=="avatar_spokesperson"][0]
    assert "owner face" in p["guard"].lower()

def test_applied_has_openmontage():
    out=g.applied_package({"text":"He lost 10 lakh in 1 day secret nobody tells",
        "start":0,"end":35,"hook":"10 lakh gone in 1 day?","rights":"own"})
    assert "openmontage" in out["applied"]
    assert out["applied"]["checklist"]["openmontage_free_first"] is True
