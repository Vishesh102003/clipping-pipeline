# Operator Clipper — reverse-engineered (clean-room)
Reel DgVBFUKonrC @operatorlogs (Vikram Kandoriya), 259,786 plays, 20,744 comments.
Platform: theoperatorlogs/operator-clipper, GPL-3.0, 142 stars/35 forks, Python.
Evidence: reel transcript/on-screen text + theoperatorlogs.com/clipper + public README. No code/assets copied (GPL).
## Observed mechanism
Live/past streams (Twitch/YT/Kick via streamlink, rolling recording) -> candidate moments from chat spikes, loudness, laughter/screams/cheers, face expressions, motion, speech pace (MediaPipe local) -> Claude judge picks start/end, title/desc/tags/reaction text -> 9-dim brain score (hook emotion surprise humor clarity payoff talkability shareability rewatch) -> ffmpeg 1080x1920 layouts+captions (whisper.cpp optional) -> local review grid/swipe feed -> post YT Shorts+IG Reels per-account manual/auto, daily limit, spacing, quiet hours, min score -> watermark at post time per account, master clean -> niche packs (gaming/gta6/irl/podcast/events/custom) -> daily trend research (YT Data API) rewrites editable playbook fed to judge -> secrets in OS keychain, refuse overwrite login, heuristic fallback if AI fails, copyable posted links for campaigns.
Costs: free software; Claude/API usage + own quotas + always-on computer. Rights warning in README: own/permission/campaign only.
Claims check: reel 1,877 clips ready / 9,327 cut (inconsistent counters), 100% free (AI usage not free), setup 1-2h terminal. Comment CLIPPER = lead-gen funnel (20.7k comments).
## Ours already had
Trend radar, virality score, captions/zooms, scheduler exact, review dashboard, rights gate (stronger), story engine, learning loop, campaign economics.
## Adopted into growth.py (original code, verified)
reaction_signal_score (2+ signals), brain_score_9 (+talkability/rewatch), NICHE_PACKS/niche_pack, trend_playbook, posting_pacing_guard (warn+override, unlimited preserved), watermark_policy (campaign=clean), doctor_checklist.
## Not adopted / next build
Live stream watcher + chat ingestion + MediaPipe face/audio (needs always-on machine + streamlink; only for own/permission/campaign streams), IG posting (needs Meta app+professional account), swipe-feed review UI, keychain secrets. Multi-account farming rejected.
