import gemini_playbook as g
assert g.outlier_score(10000,1000)["outlier"]
assert len(g.seven_element_decode("x"))==7
assert g.kallaway_hook("t","s")["dopamine_ladder"]
assert g.hoyos_arc()["shock"] and g.zack_script_spec(100)["pass"]
assert any("VVSA" in d for d in g.diagnostic_matrix(vvsa=50))
assert g.retention_classifier([100,90,40,30])=="cliff"
assert g.seamless_loop_check("wait why","that is why")["loop_echo"]
assert len(g.SEO_6)==6 and g.EXPORT_QC["loudness_lufs"]==-14
mix=g.feed_search_mix([{"id":i,"search_intent":i==9} for i in range(10)])
assert len(mix)==5 and any(c["search_intent"] for c in mix)
assert g.campaign_math(500,2)["earn_usd"]==0 and g.campaign_math(10000,2,fee_pct=10)["earn_usd"]==18
assert g.sponsor_floor(100000)["floor_usd"]==200
assert g.NICHE_SCORE["ai_tools"]>g.NICHE_SCORE["movie_anime_sports_reddit"]
assert not g.prepublish_gate({"rights":"permission","hook":"h","psychologyScore":86,"startSec":0,"endSec":45,"title":"t"})["passed"]
print("gemini playbook 13/13")
