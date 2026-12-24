import growth
assert growth.shadowban_bypass_audit("residential proxy + ixBrowser")["ok"] is False
assert growth.shadowban_bypass_audit("buy aged cold channel")["verdict"]=="blocked_ban_evasion"
assert growth.shadowban_bypass_audit("original Hindi stories")["ok"] is True
d=growth.low_views_diagnosis(); assert d["stats"]["total_views"]==107 and "shadowban" in d["verdict"]
p=growth.views_rescue_plan(); assert p["phase_3_test_batch"]["videos"]==10
assert "2-3/day" in p["phase_2_one_identity"]["cadence"]
out=growth.applied_package({"hook":"Auto driver shortcut","text":"auto driver knew shortcut not on map twist end","duration":40,"start":0,"end":40})
assert out["applied"]["views_rescue"]["bypass_audit"]["ok"] is True
assert out["applied"]["checklist"]["no_ban_evasion"] is True
print("views rescue 7/7")
