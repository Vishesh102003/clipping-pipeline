import growth as g

ITEMS=[
 {"title":"Become A Storytelling Master In The Next 13 Minutes","channel":"Paritosh Anand","duration_s":828,"views":84000,"topic":"storytelling"},
 {"title":"How to Trick Your Brain Into Liking Discipline","channel":"Psyphoria","duration_s":1632,"views":6000000,"topic":"discipline"},
 {"title":"How to Stop Planning and Start Actually Doing","channel":"Aman Dhattarwal","duration_s":3124,"views":129000,"topic":"execution"},
 {"title":"If I Started Social Media In 2026, I'd Do This","channel":"GaryVee","duration_s":469,"views":241000,"topic":"social media"},
 {"title":"30 Day Plan to Master Your Communication","channel":"Vinh Giang","duration_s":712,"views":1200000,"topic":"communication"},
]

def test_swap_plan_structure():
    out=g.doomscroll_swap_plan("doomscrolling",ITEMS)
    assert out["hook"].lower().startswith("instead of doomscrolling")
    assert len(out["items"])==5
    assert out["cta_keyword"]

def test_audit_good_list():
    out=g.curated_playlist_audit(ITEMS)
    assert out["score"]>=70
    assert out["verdict"]=="postable"

def test_audit_bad_list():
    out=g.curated_playlist_audit(ITEMS[:1])
    assert out["score"]<70
    assert out["fixes"]

def test_funnel_delivers_not_gatekeeps():
    out=g.playlist_funnel_plan("🔥")
    assert out["deliver_in_caption"] is True
    assert "gatekeep" in out["rule"]

def test_learning_watchlist():
    out=g.learning_watchlist()
    topics=[x["topic"] for x in out]
    assert "storytelling" in topics and "communication" in topics
    assert all(x["status"]=="queued_to_consume" for x in out)

def test_applied():
    ap=g.applied_package({"text":"Instead of doomscrolling watch these. But why? Storytelling first.","start":0,"end":30,"hook":"Instead of doomscrolling, watch these 5","rights":"own","transcript":"Instead of doomscrolling watch these. But why? Storytelling first."})["applied"]
    assert "doomscroll_playlist" in ap
    assert "doomscroll_playlist" in ap["checklist"]
