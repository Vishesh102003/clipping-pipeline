import campaign_autoapply as ca

def test_registry_covers_reel_and_india():
    names={p["name"] for p in ca.PLATFORMS}
    assert {"Vyro","Content Rewards","Whop Campaigns","Musubi","INDclipping","Ssemble Clip Rewards"} <= names
    whop=[p for p in ca.PLATFORMS if p["name"]=="Whop Campaigns"][0]
    assert whop["india_pays"] and whop["join_fee"]==0 and "ContentRewards" in whop["note"]
    assert all(p["join_fee"]==0 for p in ca.PLATFORMS if p["tier"]=="join_now")

def test_gate_blocks_pay_and_india_zero():
    assert ca.eligibility({"join_fee":10,"india_pays":True})["ok"] is False
    assert ca.eligibility({"join_fee":0,"india_pays":False})["ok"] is False
    assert ca.eligibility({"join_fee":0,"india_pays":True,"kyc":"owner"})["action"]=="browser_join_owner_kyc"

def test_queue_ranked_and_dedupes_joined():
    q=ca.build_queue(joined={"Content Rewards"})
    assert q and q[0]["score"]>=q[-1]["score"]
    assert all(x["platform"]!="Content Rewards" for x in q)
    assert all(x["next_step"] for x in q)

def test_campaign_decision_uses_floor():
    d=ca.decide_campaign({"cpm":1.0,"india_cpm":1.0,"budget_remaining":1000,"budget_total":1000,"min_views":5000,"cap":1000,"platforms":["youtube","instagram"]},expected_views=3000)
    assert d["verdict"]=="SKIP"  # below Vyro-style floor = $0
    d2=ca.decide_campaign({"cpm":1.0,"india_cpm":1.0,"budget_remaining":1000,"budget_total":1000,"min_views":5000,"cap":1000,"platforms":["youtube"]},expected_views=20000)
    assert d2["ev_usd"]>0
