import growth as g

def test_doc_pipeline_chapters():
    out=g.ai_doc_pipeline_plan("Ancient Egypt", chapters=10)
    assert out["chapters"]==10
    assert out["words_per_chapter"]==(450,600)
    assert "continuity" in " ".join(out["stages"]).lower()

def test_clip_batches_respect_limit():
    out=g.clip_batch_plan(20)
    assert out["per_message_max"]==6
    assert out["batches"]==4
    assert all(b<=6 for b in out["batch_sizes"])

def test_unlimited_claim_guard():
    out=g.unlimited_claim_audit("Unlimited AI video free")
    assert out["verdict"]=="do_not_claim_unlimited"
    assert out["ok"] is False

def test_honest_claim_ok():
    out=g.unlimited_claim_audit("Long AI documentary in batches, free tools")
    assert out["ok"] is True

def test_proof_demo_format():
    out=g.proof_demo_format()
    assert "output" in " ".join(out["structure"]).lower()
    assert out["deliver_guide_in_caption"] is True

def test_applied():
    ap=g.applied_package({"text":"Egypt documentary chapter one. But why? Nile secret.","start":0,"end":30,"hook":"Egypt ka 3000 saal purana secret?","rights":"own","transcript":"Egypt documentary chapter one. But why? Nile secret."})["applied"]
    assert "ai_doc" in ap
    assert "ai_doc_honest_limits" in ap["checklist"]
