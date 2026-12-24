import growth as g
def test_chain_structure():
    c=g.open_loop_chain(["brother missing","car at airport","one-way ticket","married in Vegas"])
    assert c["loops"]==3 and c["rule"]
    assert all("opens" in s and "closes" in s for s in c["steps"])
def test_audit_flags_dead_lines():
    a=g.open_loop_audit(["He went missing for two days.","The weather was nice today.","His car was at the airport, but why?"])
    assert a["dead_lines"]>=1 and a["score"]<100
def test_audit_good():
    a=g.open_loop_audit(["Why did he vanish?","His car was at the airport — but where did he fly?","One-way to Vegas, to marry someone that week."])
    assert a["score"]>=60
def test_rewrite_plan():
    p=g.open_loop_rewrite_plan("football comeback")
    assert p["beats"] and "never" in p["ethics"].lower()
def test_wired():
    out=g.applied_package({"text":"Why did he vanish? Car at airport but where? Vegas wedding secret","start":0,"end":35,"hook":"Why did he vanish?","rights":"own","transcript":"Why did he vanish? Car at airport, but where? Vegas wedding."})
    assert "open_loops" in out["applied"]
    assert "open_loop_chain" in out["applied"]["checklist"]
