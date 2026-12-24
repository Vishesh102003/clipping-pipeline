import growth
good=growth.psychology_audit({"hook":"Wait, why did he lose everything?","text":"but then it got worse and finally sach batao tum hote toh kya karte "+"word "*30,"duration":45})
assert good["score"]>=85 and good["emotion"], good
bad=growth.psychology_audit({"hook":"hello guys welcome","text":"subscribe pls","duration":120})
assert bad["score"]<55 and bad["fixes"]
out=growth.applied_package({"hook":"Wait why secret twist end?","text":"but then finally sach batao "+"story "*30,"duration":45,"start":0,"end":45})
assert "psychology" in out["applied"] and "psychology" in out["applied"]["checklist"]
assert len(growth.CREATOR_PLAYBOOK)>=3
print("psychology 4/4",good["score"],bad["score"])
