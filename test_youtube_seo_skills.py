import youtube_seo_skills as ys, growth, json
assert len(ys.TOOLS)==4 and all(t["license"]=="MIT" for t in ys.TOOLS)
ac=ys.autocomplete("hindi funny story")
assert len(ac["suggestions"])>=5, ac
opp=ys.keyword_opportunity("hindi funny story",ac["suggestions"])
assert opp and opp[0]["volume"].startswith("unknown")
s=ys.seo_score("Wait for end hindi funny story twist","x "*60+"hindi funny story #Shorts #Hindi #Funny",ys.ordered_tags("hindi funny story",ac["suggestions"]),"hindi funny story")
assert s["score"]>=65, s
assert len(ys.title_variants("hindi funny story","Auto driver shortcut"))==3
rows=json.load(open("analytics-ledger.json")); rows=list(rows.values()) if isinstance(rows,dict) else rows
audit=ys.channel_audit(rows); assert audit["videos"]==50 and audit["plateau"] is True, audit
rescue=ys.batch_seo_rescue(rows); assert rescue["dry_run"] and len(rescue["items"])==10
assert "yt-analytics" in ys.analytics_scope_plan()["needed_for_retention"]
out=growth.applied_package({"hook":"Auto driver shortcut twist","text":"auto driver knew shortcut","duration":40,"start":0,"end":40,"seo_live":True})
assert out["applied"]["seo_skills"]["suggestions"], "live autocomplete in package"
assert out["applied"]["checklist"]["seo_title_variants"] is True
print("youtube seo skills 9/9, live suggestions:",len(ac["suggestions"]),"audit:",audit["total_views"],"views median",audit["median_views"])
