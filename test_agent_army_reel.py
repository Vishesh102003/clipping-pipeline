import growth as g

def test_registry():
    r=g.agent_army_registry()
    names=[x["name"] for x in r]
    assert "Muse" in names and "Codex" in names and "Antigravity" in names
    assert all("role" in x and "cost_rule" in x for x in r)

def test_route_free_first():
    out=g.agent_route("clipping_pipeline_code")
    assert out["chosen"]["cost_usd"]==0
    assert out["fallback"]

def test_token_guard_blocks_expired_trick():
    out=g.token_budget_guard(used_pct=35,additional_tokens="30B",source="expired_trick")
    assert out["verdict"]=="do_not_chase"
    assert out["ok"] is False

def test_token_guard_ok_official():
    out=g.token_budget_guard(used_pct=35,source="official_free_plan")
    assert out["ok"] is True and out["headroom_pct"]==65

def test_gatekeep_audit():
    out=g.gatekeep_bait_audit(comments=42711,likes=10505,plays=589858,method_disclosed=False)
    assert out["comment_like_ratio"]>3
    assert "comment bait" in out["verdict"]

def test_applied():
    ap=g.applied_package({"text":"Why free? But wait secret never told.","start":0,"end":30,"hook":"30 billion free tokens?","rights":"own","transcript":"Why free? But wait secret never told."})["applied"]
    assert "agent_army" in ap
    assert "agent_army_free_first" in ap["checklist"]
