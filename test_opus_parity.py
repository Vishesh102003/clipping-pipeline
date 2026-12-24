import json, opus_parity as op
SEGS=[{"start":0,"end":8,"text":"um welcome back guys today pricing strategy for startups"},
{"start":9,"end":20,"text":"The secret pricing trick doubled revenue in 30 days because value beats discount"},
{"start":25,"end":35,"text":"uh football goal celebration crowd went crazy"}]
def test_prompt(): 
 r=op.prompt_to_clip(SEGS,"pricing revenue",top=2); assert r and "pricing" in r[0]["text"].lower()
def test_cleanup():
 p=op.speech_cleanup_plan(SEGS); assert p["removed_sec"]>0 and p["keep_ranges"]
def test_styles_brand():
 assert op.caption_style("hormozi")["keyword_highlight"]
 assert op.apply_brand_vocab("muse ai rocks",{"muse ai":"Muse AI"})=="Muse AI rocks"
def test_aspects_recipes():
 assert op.ASPECTS["1:1"]==(1080,1080) and "clean_up" in op.RECIPES
def test_nle_srt():
 assert "<xmeml" in op.nle_xml("clip.mp4",SEGS) and "-->" in op.to_srt(SEGS)
def test_broll_motion():
 assert op.broll_plan("pricing revenue growth 30 days")
 assert op.motion_graphics_plan("Revenue hit 30 days and 5000 rupees")
def test_edit_ops():
 r=op.transcript_edit(SEGS,[{"op":"delete_phrase","phrase":"football"}]); assert all("football" not in x["text"] for x in r)
if __name__=="__main__":
 for n,f in sorted(globals().items()):
  if n.startswith("test_"): f(); print("PASS",n)

def test_deep_matrix():
 m=op.FEATURE_MATRIX; assert len(m)>=60
 assert all(v["status"] in ("implemented","already","not_free") for v in m.values())
 assert m["ai_dubbing_voice_clone"]["status"]=="not_free"
def test_search_srt_recipe(tmp_path=None):
 import tempfile,os
 hits=op.opus_search([{"id":"a","segments":SEGS}],"pricing")
 assert hits and hits[0]["project"]=="a"
 segs=op.parse_srt_text("1\n00:00:01,000 --> 00:00:03,500\nHello pricing\n")
 assert segs[0]["end"]==3.5
 p=os.path.join(tempfile.mkdtemp(),"r.json")
 op.save_recipe(p,"mine",{"steps":["captions"]}); op.duplicate_recipe(p,"mine","mine2")
 assert "mine2" in op.load_recipes(p); op.delete_recipe(p,"mine2")
def test_layout_censor_snap():
 assert "blur" in op.layout_filter("fit_blur",720,1280)
 c=op.censor_plan([{"start":1,"end":2,"text":"damn pricing"}])
 assert c["caption_masked"][0]["text"].startswith("d***") and c["bleep_ranges"]
 assert op.snap_time(1.12,[0,1.0,2.0])==1.0
 assert op.emoji_for("money pricing goal")
def test_producer_chat_versions():
 cmds=op.parse_chat_edit("smaller captions higher up, fewer zooms, lower music, no broll")
 assert cmds["caption_scale"]<1 and cmds["zoom"]=="fewer" and cmds["music_db"]<0
 v=op.VersionHistory(); v.save({"a":1}); v.save({"a":2}); assert v.restore(0)=={"a":1}
def test_collections_social_live():
 col=op.Collection("best"); col.add("c1"); assert col.export_manifest()["clips"]==["c1"]
 assert "#Shorts" in op.social_copy("pricing secret","youtube")["hashtags"]
 assert op.live_clipping_plan("https://youtube.com/live/x",chunk_min=10)["chunks_per_hour"]==6
 assert op.expand_filter(720,1280)  # AI-expand blur-pad free equivalent
