# Clipping Pipeline — yt-dlp + WhisperX + ClipsAI

Free, local pipeline: **download (own/permission/campaign only) → transcribe (WhisperX) → segment (ClipsAI) → human approval → 9:16 export (FFmpeg)**.
No reposting others' videos. No auto-posting. No Pozy / account-farming. Export stops at local files; posting is a separate human decision.

## Installed on Muse VM (22 Dec 2026)
- Path: `~/workspace/clipping-pipeline/` · venv: `.venv/` · Python 3.12.3
- FFmpeg 9.1 (system `/usr/bin/ffmpeg`) · yt-dlp 2026.12.12
- torch 2.8.0+cpu, torchaudio 2.8.0+cpu, torchvision 0.23.0+cpu (WhisperX pins torch 2.8; CPU-only, no CUDA)
- WhisperX 3.8.6, ClipsAI 0.2.1 — imports tested OK. Total folder 3.5 GB.
- VM note: /tmp is only 512 MB — set TMPDIR inside workspace for pip installs.
- Full list: `versions.txt`
- Activate: `cd ~/workspace/clipping-pipeline && source .venv/bin/activate`

## Usage (Muse VM / Mac / Windows — same commands)
```bash
# 1) Download ONLY own / permission / paid-campaign content (gate enforced)
python pipeline.py download "URL" --rights permission --confirm-rights
#    or skip download and put your own file in input/

# 2) Transcribe (WhisperX, word timestamps). CPU: small model, int8
python pipeline.py transcribe input/myvideo.mp4 --model small --language en
#    Hindi: --language hi   (alignment model may be absent; segment times kept)

# 3) Find clips (ClipsAI) -> work/<name>.clips.json, all approved=false
python pipeline.py clips input/myvideo.mp4
#    Fallback if ClipsAI import fails (chunk transcript 30-60s):
python pipeline.py clips input/myvideo.mp4 --fallback \
  --transcript work/myvideo.transcript.json --max-seconds 60

# 4) HUMAN GATE: open work/<name>.clips.json, watch source at start/end,
#    set "approved": true only for winners (best 3/day, not 50).

# 5) Export approved only -> output/*-9x16.mp4 (1080x1920 center crop)
python pipeline.py export work/myvideo.clips.json
python pipeline.py export work/myvideo.clips.json --approve 1,3   # explicit override
python pipeline.py export work/myvideo.clips.json --captions work/myvideo.srt

# All-in-one (stops at approval gate, never exports/posts):
python pipeline.py run "URL" --rights own --confirm-rights
```

## Install on Mac / Windows
Prereqs: Python 3.11 preferred (3.10–3.12; ClipsAI/WhisperX wheels lag new Pythons), FFmpeg.
- Mac: `brew install ffmpeg python@3.11` · Windows: `winget install Gyan.FFmpeg Python.Python.3.11`
```bash
mkdir clipping-pipeline && cd clipping-pipeline
python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -U pip
# CPU torch (Mac: plain `pip install torch torchaudio` for MPS; Windows CPU:)
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install yt-dlp whisperx clipsai
# copy pipeline.py here, then use commands above
```
Disk: expect ~2–4 GB (torch + deps + Whisper model cache on first run).
Speed: CPU transcription of 60 min ≈ tens of minutes with `small`; use shorter
source videos or `base`/`tiny` for tests. GPU/Mac MPS is much faster.

## Known blockers / notes
- **Speaker-tracking resize** (`speaker_track.py`, wired 2026-12-23):
  `pipeline.py speaker-resize input/clip.mp4 --out output/clip-speaker-9x16.mp4`
  runs ClipsAI `resize()` (diarization + face tracking) and renders the
  per-speaker crop segments to 720x1280. Includes pyannote-audio 4.x
  compatibility shim (clipsai 0.2.1 targets 3.x). Render path verified on a
  synthetic two-segment crop; live diarization still needs the one-time HF
  setup below. Default export remains FFmpeg center-crop.
  One-time setup (account owner, browser): sign in at
  https://huggingface.co/join (Google/Gmail), accept gated terms at
  https://huggingface.co/pyannote/speaker-diarization-3.1 and
  https://huggingface.co/pyannote/segmentation-3.0, create a READ token at
  https://huggingface.co/settings/tokens, save ONLY to
  `secrets/hf_token.txt` (chmod 600) or `HF_TOKEN` env. Never commit it
  (.gitignore covers `secrets/`, `.env*`, `*hf_token*`).
  Check anytime: `pipeline.py doctor` (add `--deep` to import clipsai).
- **libmagic: FIXED on VM (2026-12-23)** — system `libmagic1t64` present and
  `python-magic` 0.4.27 in venv (now explicit in requirements.txt);
  `pipeline.py doctor` verifies `magic.from_file`. Mac: `brew install libmagic`.
- **Copyright**: downloading + reposting others' content = reused content,
  demonetization/strike risk even with captions/crop. Own, explicit
  permission, or paid-campaign content only; add your own commentary/hook.
- **Models: cached (2026-12-23)** — Whisper tiny/base/small all in
  `~/.cache/huggingface` (small completed, 464 MB; note `HF_HUB_DISABLE_XET=1`
  was required — the xet endpoint fails through the VM proxy, and
  speaker_track.py sets it automatically).
- Test files: `work/synthetic-own-test.*` + `output/*clip01*` are a
  synthetic FFmpeg-generated test (no one's content), safe to delete.

## YouTube uploader
`youtube_uploader.py` — official Data API v3, OAuth offline, channel-verified
**Shorts enforced:** upload refuses any file that
doesn't probe vertical 9:16 and <=180s, and appends `#Shorts` to the
description if missing — uploads classify as Shorts, not regular videos
(`--allow-non-shorts` = deliberate long-form only, `--dry-run` = validate only).
Note: a fresh upload can show as a regular video until YouTube finishes
processing (duration `P0D` via API); it moves to Shorts once processed.
```bash
.venv/bin/python youtube_uploader.py auth-url     # open URL, approve as channel owner
.venv/bin/python youtube_uploader.py auth-code '<redirect URL or code>'
.venv/bin/python youtube_uploader.py verify
.venv/bin/python youtube_uploader.py upload output/clip-9x16.mp4 --title "Test #Shorts"
```
Secrets in `secrets/` (gitignored, chmod 600). Testing-mode refresh tokens expire in 7 days.

## Fast defaults (22 Dec)
720p cap, `--section HH:MM:SS-HH:MM:SS`, captions-first (skip WhisperX),
transcript cache in work/, model cache ~/.cache/huggingface (tiny cached;
HF_HOME=models/hf relocates), base model, section caption-offset corrected,
export veryfast 720x1280 (`--full` 1080x1920). ClipsAI slow path: `--clipsai`.

## Export speed (benchmarked 2026-12-22, 20s clip, this VM: 1.5 CPU, no GPU)
- Old 1080x1920 superfast: 22.2s | 720x1280 veryfast: 15.8s
- **Default now 720x1280 superfast crf22 bilinear fps30: 10.3s** (SSIM 0.986 vs veryfast)
- `--fast` 540x960 superfast crf20: 7.6s | ultrafast: 6.0s but 1.8x file size (slower upload) - not default
- Already-vertical H.264 source: stream-copy, 0.3s, zero re-encode
- Parallel exports: no gain (CPU quota), sequential gets clip #1 ready sooner
- Downloads prefer AVC+AAC over AV1 (cheaper decode, audio stream-copy)
- Real check: 55s clip = 28.4s default, 20.9s --fast

## Growth rules (Stop Uploading Daily Shorts — https://youtu.be/rq1jsPjFtnY)
- Algorithm: YouTube test-pushes to a small pool (~1-1.2k views is where weak
  Shorts stall); it expands only if Viewed-vs-Swiped-Away (first-3s hook) and
  AVD/APV (retention/loops) hold. Idea/hook/story > quantity.
- Cadence: don't flood 2-3 weak/day. 1 strong, wait 24h, read Studio, improve.
  Dashboard cadence guard enforces 24h between posts (explicit override only).
- Targets (creator heuristics, NOT official pass marks): Viewed-vs-Swiped
  >=70%, APV >=80%, loop >100%. Low viewed% = fix hook/idea; low APV = pacing.
- Script/story before hook; 3 hook variants per clip, pick strongest (picker
  in dashboard). First 3s payoff/curiosity/number/question, no intro/filler.
- 30-45s sweet spot (default 45 everywhere), mid re-hook, end loops to start.
- Title <=50 chars curiosity+keyword, no clickbait mismatch. 3-5 niche
  hashtags + one comment-inviting question.
- growth.py score_clip(): virality 0-100, grade A post-first / B good /
  C fix-hook / D skip, reasons + warnings (weak hook, filler, >60s, title).
  clips.json ranked best-first; dashboard mirrors the same scoring in TS,
  sorts best first, and recomputes when the hook is edited. Score ranks,
  human approves, nothing guarantees views.

## Growth engine v2 (all controllable algorithms)
`growth.py growth_package()` per clip in clips.json + dashboard: subscores
(hook/retention/loop/share/save/comment/SEO), 6 A/B hook angles, loop-ending
check, pattern-interrupt timestamps (visual 3-5s, verbal re-hook 15s),
centre captions 1-3 words, pinned comment prompt, share/save framing,
series/playlist plan, SEO title/description/3-5 hashtags, trending-audio
suggestion (verify live in Studio/IG - no invented trend names), IST posting
windows (best 18:30), pre-post checklist, analytics feedback diagnosis.
CLI: `python pipeline.py growth --text "..." --duration 40 --hook "..."`
and `python pipeline.py analytics --viewed-pct 48 --apv-pct 55 --views 1000`.
Honest limit: ranking is personalised ML; this optimises inputs + iteration,
never guarantees views.

## Growth APPLIED (not display-only) — 22 Dec
`pipeline.py clips` now sliding-window scores every candidate, NMS-picks top
5 best moments (not fixed chunks), auto-approves top-3 A/B checklist-passing,
chooses best hook, trims filler start/outro end/loop-echo end.
`pipeline.py export` (default) enforces checklist (refuses on fail;
--force-checklist overrides), burns hook overlay 0-2.5s + centre bold 1-3
word captions (ASS from transcript segments), renders alternating 1.0x/1.14x
punch-zoom pattern interrupts every ~4s, writes `<clip>.growth.json` sidecar
(SEO title/description/tags, pinned comment, next prime IST slot 18:30/21:00).
`youtube_uploader.py upload <file>` auto-consumes sidecar: SEO metadata,
publishAt slot (--post-now overrides), checklist refusal, prints pinned
comment (YouTube API cannot pin — pin manually after publish).
--no-growth on export/upload = plain legacy path. --chunk = legacy chunking.
Verified on real CarryMinati clip: selected 194.9-238.4s grade A/83,
loop-trim applied, 37 caption chunks + hook burned (frames checked),
zooms rendered, 720x1280 43.5s, uploader dry-run applied sidecar+slot,
tampered checklist correctly refused.

## IG carousel lessons applied (2026-12-22)
Sources: @hustlephill DhFzWeFklVu (typing sites + faceless AI pages, comment START)
and @razvanpb DhNruJZlhYk (faceless YouTube: high-RPM niche, competitor titles,
script, voiceover, assembly, curiosity thumbnail, comment PDF).
Applied in growth.py: niche_rpm scoring, competitor_title_patterns,
listicle_hooks, keyword_cta (auto in upload description, only with real
deliverable), cover_curiosity (enforced checklist item), faceless_workflow.
Rejected: unverified income claims, celebrity/shock covers, comment-bait
without fulfilment, paid-tool dependence, typing-site list (low pay, known).

## Clipping-money loophole (mussy.02 reel Dc8Vx-yRc3d, 2026-12-22)
Not a glitch: brand/creator-funded CPM campaigns (Content Rewards/Whop, Vyro).
Brand pays ~$1/1k verified views (median, Nov 2026) because 500 fan pages =
cheap organic-looking distribution vs ads. Clipper needs no followers/no YPP.
Agency owners keep retainer ($2.5-15k/mo) minus clipper CPM. Volume = lottery:
most clips $0 (below ~$3 median min payout, rejected, budget gone), capped
winners pay. Reel hides: 10% fee, cap, budget race, brief rejection, 30-min
submit window, one-post-one-campaign, India-$0 campaigns (~2%), Crayo caps
(Hobby ~120 exports/mo, so "100/day" needs Pro + still hits posting limits),
aggregator penalties. "$36k if all flop" = retainer math; flop CPM = $0.
India: ~98% campaigns pay full rate for Indian views (Nov/Dec 2026 checks),
YT/IG only (TikTok banned), payout via Whop KYC.
Applied: growth.campaign_score/economics/brief_compliance/originality_guard/
distribution_plan/agency_margin; CLI `pipeline.py campaign --cpm 1.5
--india-cpm 1.5 --budget-remaining 4000 --budget-total 5000 ...`;
clip.campaign in applied_package enforces checklist (India-$0/dead budget/
brief miss = export refused). Rejected: account farming, duplicate posting,
bot views, watermark removal, no-permission reposting, ban evasion.

## Deeper loopholes beyond Content Rewards (2026-12-22)
Stack, not glitch: (1) multi-platform: one clean edit -> YT+IG+X posts,
each separate submission/min/cap (caps multiply; TikTok banned India);
(2) format premium: UGC face median ~$2.25 vs clipping ~$1.15, slideshow
~$1.50, per-post flat removes lottery; (3) geo-qualified: some briefs need
40-70% Tier1 (US/UK/CA/AU) viewers or pay US $2.50 vs ROW $0.75 - viewer
geo, VPN myth rejected; (4) high-LTV niche: finance/crypto median $2,
forex $3.50, SaaS/health $3 vs entertainment $1 (compliance!);
(5) marketplaces: Vyro, clipping.net (team captain 5-10%), Clipster,
Ssemble, Picsart, Kick-funded via streamer/agency (no public Kick rate);
(6) legit double-dip = CPM + allowed affiliate (+#ad); same post to
multiple campaigns prohibited; (7) speed race fresh source/new campaign/
budget; (8) transformative commentary = originality/YPP path, captions/
crop/mirror/speed alone = reused; (9) funnel affiliate/product/course -
guru money is course/agency, not clips.
Applied: growth.stack_plan/geo_qualified/format_premium/niche_ltv/
speed_race/double_dip_guard/marketplace_router/transformative_upgrade/
loophole_stack; applied_package checklist fails geo-miss, double-campaign,
TikTok stack. CLI campaign now prints loophole_stack.
Rejected: farming, bots, VPN geo, mirror/speed evasion, watermark removal,
identical duplicates, ban evasion.

## Autopilot: daily trends + learning loop (2026-12-22)
Answer to "do algorithms work automatically or manually?": clip selection,
hook choice, trims, captions, zooms, re-hooks, end CTA, SEO, series,
posting slot, checklist, thumbnail (now auto-generated at export and
auto-attached by uploader from sidecar) and upload scheduling were already
automatic. Manual leftovers were: finding sources, approving/queueing,
thumbnail attach, analytics entry, campaign checks, pinned comment.
Now automated via `autopilot.py` + daily cron `clipping-autopilot-daily`
(~10:30-11:00 IST, goal clipping-pipeline):
- `autopilot.py discover`: YT trending IN+US + IG following-feed/watchlist
  = trend SIGNALS; clippable candidates ONLY Creative Commons
  (status.license re-verified, CC BY attribution auto-added to description)
  + `campaign-sources.json` campaign footage (outranks CC). Copyrighted
  trending content is never downloaded. IG has no Explore/trending API and
  no license field, so IG is signals-only. Config: `autopilot-config.json`
  (queries, IG watchlist usernames, 1 source/day).
- `autopilot.py learn`: posted Shorts views/likes/comments -> feature lifts
  (hook angle, grade, duration, keywords, subscore multipliers) with
  shrinkage n/(n+5) -> `learned-weights.json`; `growth.score_clip()` and
  `best_hook()` read it, so selection changes daily. Uploader records
  `posted-features.json` per upload. Viewed%/APV still unavailable (no
  Analytics API scope).
- `autopilot.py run`: discover+learn -> best unseen source -> download ->
  auto-select -> export auto-approved -> `work/autopilot-ready.json`;
  daily cron queues top clip in dashboard for the 1-min scheduler.
- Keyword CTA now only when `deliverable_ready` (was auto-added without
  fulfilment = comment-bait; fixed).
- Bug fixed: httplib2 ignored VM proxy CA (SSL_CERT_FILE) ->
  CERTIFICATE_VERIFY_FAILED on all YT API calls; uploader now passes
  ca_certs. Verify/discover/learn re-tested live 2026-12-22: 49 YT + 5 IG
  signals, 23 CC candidates, learned from 7 posted Shorts.
Still manual by platform design: pinning comment (API cannot pin),
Content Rewards join/source-link/submit (browser, 30-min window),
trending-audio selection (Studio/IG library only), Whop KYC/payout,
OAuth secret rotation + app publish before Testing token expiry.

## Social-proof format (ecom reaction reel, 2026-12-22)
Reel pattern (@marksvszn): clothing brand + Shopify store built/optimised
with Claude Code, Meta Ads driving traffic, phone showing "2,000 people
currently on your online store" + notification flood, raw reaction,
caption "it's that easy". No method taught; no ad spend, product,
conversion, revenue or profit shown - visitors are not sales.
Legit part implemented: `growth.social_proof_hook()` - result-first proof
format (real dashboard frame 1, stack overlay, live scroll, loop/honest
cause) gated on verified own metric; unverified/faked numbers refused,
traffic!=sales and undisclosed-spend money claims flagged.
Client-work read: same stack is a service offer (Shopify/landing page
built fast with AI + Meta Ads) for the $5k goal, not a clipping trick.

Variant (2026-12-23, @ishansurii, co-founder @scrubsy.in): phone flooded
with Shopify order notifications in Bali, title "What 7 years of grind
sounds like", friend asks if he's playing the sound, orders ~every
second and "not even peak time". Orders (stronger than visitors) but
still no revenue/profit/ad spend/product shown. Legit part implemented:
`growth.notification_sound_proof()` - sound-as-hook, duration contrast,
skeptic-disproved-live, peak-time open loop; gated on verified own
orders, fake sounds/staged skeptic refused, orders!=profit flagged.

Variant (2026-12-23, @aiandashish "Episode 1 Claude Superpowers"):
Claude Max holiday 2x-usage hook, then StoryShort.ai affiliate dashboard
- 30% of every referred payment for life, 21,633 visitors / 693 signups
/ 152 paying / $2,448.90 paid + $1,291.68 ready, "comment affiliate" for
a guide. Funnel math: 3.2% visitor->signup, 21.9% signup->paying,
~$0.17 gross per visitor, ~$24.61 gross per paying customer. Real
mechanism = recurring commission stacked on audience trust, not the
tool itself; gross != profit (subscription/ads/time undisclosed),
survivorship (audience built over months). Legit part implemented:
`growth.affiliate_recurring_proof()` - episode series + own-output demo
+ dashboard funnel walk + recurring math, gated on verified own numbers,
disclosure / uses-tool / guide-ready warnings, borrowed dashboards
refused. Do not buy StoryShort (paid) just to promote it; affiliate
layer only for tools genuinely used, payout rail checked for India first.

## Smart algorithm assessment + original-video prompt loop (2026-12-23)
Honest assessment (`prompt_engine.py assess`, overall 48/100): NOT smart
enough yet. Learning 21 (7 videos, 0-10 views, hook/grade lifts empty,
multipliers all 1.0 — shrinkage correctly prevents tiny-sample swings),
trend discovery 55 (5/10 top topics noise/IP, IG watchlist empty, no
Explore API), source supply 30 (campaign-sources.json empty, CC fallback
off-niche), clip scoring 62 (deterministic heuristics, no Viewed%/APV,
scores run hot, growth.py function shadowing is fragile), automation 70
(full autopilot run not yet completed live). It gets smart by posting
originals daily with recorded features; 30+ posts is the threshold where
lifts start meaning something.

`prompt_engine.py` — the prompt supply loop:
- `generate`: trends (sanitised, IP/celebrity blocked, signal-mapped) +
  learned weights + 8 original formats -> scored concepts (trend fit,
  hook/retention, loop, share, save, niche RPM, feasibility, originality,
  UCB exploration bonus per format, learned format/keyword lifts, dedupe
  by concept hash) -> full packages: timed beats, shot video prompts,
  character continuity bible, voiceover script, caption plan, thumbnail
  prompt, SEO, pinned comment, AI disclosure, checklist, ready muse_task.
- `next`: top prompt's muse_task for Muse video creation
  (media.generate_video). Docs limits (~/docs/media.md): short clips with
  synthesized sound, at most 6 generated clips per user message, longer
  videos = stitch several clips, no preflight availability check, output
  is fresh generation not frame-exact storyboard animation.
- `ingest <prompt_id> <file>`: QC (ffprobe, <=180s, >=8s), convert
  720x1280, burn hook/captions/re-hook/share CTA, punch zooms, thumbnail,
  growth sidecar (AI disclosure, checklist, prime slot) ->
  work/prompt-ready.json for scheduler/uploader. Posting stays with the
  1-minute scheduler / youtube_uploader (Shorts enforcement, ledger
  dedupe, upload limit). Uploader records format features ->
  autopilot learn -> tomorrow's ranking changes. Closed loop.
- `render-local <prompt_id>`: ffmpeg kinetic-text fallback creation so
  the loop never blocks on generation. Verified 2026-12-23: countdown
  prompt rendered 720x1280/35s, uploader --dry-run passed (slot
  2026-12-23 18:30 IST, thumbnail attached, checklist passed); ingest
  verified on synthetic 20s file (captions burned, QC passed), test
  artifacts removed, top transformation prompt left status=generating
  with its video_id recorded.
- Daily cron clipping-autopilot-daily now also generates prompts,
  creates one original video, ingests, queues one strong post/day total,
  syncs dashboard Prompts tab.

## Fix-before-posting AUTO-FIX (2026-12-23)
Warnings are no longer display-only. growth.auto_fix_clip runs inside
applied_package: weak hook rewritten to strongest variant (hook word
guaranteed), filler intro/outro trimmed and loop-trimmed via
adjusted_start/adjusted_end (pipeline export respects them), over-60s
trimmed to <=48s at segment boundary, slow pacing export speed_factor
1.15 (setpts+atempo in pipeline), low emotion gets send-to-friend end
CTA + either/or pinned comment, cover rewritten 3-5 curiosity words,
title shortened <=50. Applied fixes listed in applied.auto_fixes +
sidecar; only remaining_warnings stay yellow (e.g. under-20s, which
cannot be invented without source context). Verified: CoComelon-style
weak clip auto-fixed 4 warnings (under-20s remained honestly);
filler+95s clip trimmed 5.0-45.0s, all warnings fixed.

## Always-queued prompts (2026-12-23)
`prompt_engine.py ensure --depth 10` keeps 10 active prompts at all
times (prompt_ready/generating/ready_to_queue/queued). Sources, reach-
growth ranked (final = 55% concept + 45% reach: hook/Viewed-vs-Swiped,
loop/APV, shares/sends, saves, comments, series, novelty, previous-work
affinity): previous work (posted themes by views — mountain sunrise,
luxury car, japan travel, money challenge; winners varied, never
duplicated, brands mapped generic), today's sanitised trends, and a
26-topic new-idea bank rotated daily (wifi buffering, salary day, mom
calling, gym day one, hostel life...). Diversity caps: max 2 per topic,
2 per format, any source <=45% of queue. Daily cron runs ensure before
creation and again after ingest/posting. Verified 2026-12-23: queue
2 ready videos + 8 prompt_ready = 10 active (4 previous_work, 4
new_idea, 2 trend); second ensure is a no-op (10/10, need 0).

## Story Engine v2 (2026-12-23)
Concept/story is now the main scoring factor. See STORY-ENGINE-V2.md.
`story_engine.py` holds seeded micro-stories + 7-beat retention beats;
`prompt_engine.py` ranks by story rubric, gates, seeded-first, one story
per topic, CTA before payoff, loop bridge, no real-person face ever.

## FacelessReels series system + playback fix (2026-12-23)
Checked facelessreels.com + IG ad post DgxbG9Pg6nU (@facelessreels_app):
choose niche -> art style/voice/captions/music -> daily auto-post
TikTok/IG/YouTube; genres mythology, school gossip, scary, history,
kindness, biblical, anime, heists. Paid (~$19-69/mo reported, no free
tier), "viral/auto-pilot/2.3M users" unverified.
ADOPTED (legitimate): series-first pillars in story_engine.SERIES_PILLARS
(Buffering Life, Kindness Twist, Mystery Minute, History Secret,
Heist Plan, School Story) with fixed art/voice/caption/music per series,
episode rules, 6 new original seeded stories, series in every prompt
package + checklist (series_consistency/faceless_no_face/
original_music_only). REJECTED: paying, TikTok (India banned), copying
showcase content, religious/mythology claims as fact, real-person gossip,
mass templating (inauthentic-content risk), copyrighted/trending music.
No real-person face anywhere.

PLAYBACK ROOT CAUSE "videos are not playing": prompt videos were attached
as full masters; countdown was yuv444p High 4:4:4 (iOS cannot decode),
both lacked faststart (moov at end, 13.9MB stall). FIX: every encode now
yuv420p High@4.0 +faststart (pipeline export/preview, prompt ingest/
render-local); finish_item auto-makes 540x960 faststart preview
(work/prompt-preview-<id>.mp4) for dashboard playback, master stays
download/upload. Existing 2 ready masters re-encoded web-safe + previews
generated and verified (moov before mdat, yuv420p).

## muse_task sync + top video (2026-12-23)
Sync error cause: Story v2 muse_task ~2500 chars (v1 ~1300) exceeded
dashboard sync field; shots also doubled. Fix: compact muse_task capped
1900 chars, compact shot prompts, existing queue rebuilt in place (same
prompt_ids), dashboard-prompts-v2.json regenerated (10 items, max 1899).
Top prompt_ready wifi story 14e43b35c454 sent to Muse video generation;
ingest on completion -> web-safe master + dashboard preview.

## Delete option (2026-12-23)
Dashboard: Delete on every Prompts + clip card with confirm dialog;
removes row/media, cancels queued posts, never deletes posted YouTube
videos. Pipeline: `prompt_engine.py delete <prompt_id> [--files]`
removes queue+ready entries and refills always-queued depth 10.

## Colin & Samir x Raj Shamani + getVeevz (2026-12-23)
Reel Dd08p9zT5y2 (@aryan_kole/getVeevz, 594,914 plays): POV 500M views
from clipping, Thinkschool case. Podcast identified: The Colin and
Samir Show, "How Raj Shamani Built YouTube's #1 Podcast" (Figuring Out).
Adopted in growth.py: distribution_shelf (every surface/clip pre-end
roll/end-card = separate sponsor shelf, bulk-clip tier, India RPM trap),
packaging_reframe (negative->positive, audience-context packaging,
width vs depth), insecurity_aspiration, not_to_do_list (refuse
gossip/astrology/betting/tobacco -> aligned brands pay more),
episode_movie_launch (every video = movie launch across owned surfaces,
volume only in your edge, ride platform's next format early),
clipping_case_economics (203M views/$12,837/1800 videos = $0.06 CPM
claimed). REJECTED: 16 IG pages + 16 YT channels / 700 fan pages /
63k posts-mo = account farming; 1.6B clips/mo unaudited self-claim.

## Operator Clipper reverse (2026-12-23)
See OPERATOR-CLIPPER-REVERSE.md. Adopted clean-room in growth.py: reaction signals, brain_score_9, niche packs, trend playbook, pacing guard, watermark policy, doctor.

## Gemini plan layer (2026-12-23)
`gemini_engine.py`, wired into `prompt_engine.candidate_pool()` (not display-only):
- **Hook rubric** 100pt: clarity/curiosity/stakes/specificity/mute/emotion.
- **Niche scoring**: demand/RPM/saturation/series/Tier-1 per niche+series.
- **Swarm review**: 6 deterministic critics (hook/retention/share/money/
  originality/production), weighted consensus, disagreement penalty, vetoes.
- **Quality gate**: checklist + veto + consensus>=60 + hook>=55 + payoff;
  failures dropped before queueing.
- **Anti-repetition**: n-gram/Jaccard vs active queue, >=0.62 blocked,
  penalty from 0.30, topic/format cooldown load.
- **Roadmap diagnostics**: `prompt_engine.py diagnose --viewed 48 --apv 55
  --sends 2` -> phase 0-30/31-60/61-90 + bottleneck + next actions.
Final rank = .40 concept + .30 reach + .20 swarm + .05 hook + .05 niche
- repetition penalty. Verified: weak concept killed (consensus 35.9),
duplicate blocked (sim 1.0), 81 candidates all gate-passed, queue 10/10.

## Wan 2.2 route (free model, GPU required)
Alibaba Wan2.2-TI2V-5B, Apache-2.0 (commercial OK), 720p24, ~5s clips.
Needs NVIDIA >=8GB VRAM via ComfyUI offloading (24GB ideal), 16-32GB RAM,
~17GB weights. CPU-only VM / 8GB Mac cannot run it usefully — weights are
intentionally not downloaded there. On a GPU machine: `bash setup-wan22.sh`,
start ComfyUI on :8188, then
`COMFYUI_URL=http://<host>:8188 python prompt_engine.py render-wan <prompt_id>`
(one clip per shot, stitched, then normal ingest/QC/sidecar). Doctor:
`python wan_engine.py`. Fictional characters only, AI disclosure stays.

## Casting (2026-12-23)
Muse-created prompt videos star the **Muse avatar character** (fluffy cream
plush detective, brown deerstalker + cape, gold magnifying glass) together
with **fictional human faces** (invented lead/supporting people, clear
expressive faces, hook + payoff close-ups). Never the owner's face, never
any real-person likeness. Enforced in `prompt_engine.py` CASTING_RULE /
CASTING_SHORT, every shot prompt, thumbnail prompt and checklist
(`muse_avatar_present`, `fictional_human_faces`, `no_owner_face`); existing
queue backfilled via `prompt_engine.py casting` (also auto-run in `ensure`).
model load, so UI shows a generating state). Local fallback already narrates

## Smart signals + quality v3 (2026-12-23, REA vs paid/OSS clippers)
Evidence: paid tools (Opus ClipAnything hook/flow/value/trend + visual/
audio/sentiment; Submagic hook/emotion/story/shareability; Descript/
Submagic silence+filler removal+loudness) win on multimodal moment
signals + pacing cleanup + queue/analytics, not caption templates.
Local gap found: text-only scoring, repeated "Wait for the end:" hooks,
random off-pillar niches (kids/celebrity/luxury) teaching YouTube no
audience, views-only learning, prompts saying "photorealistic" with no
camera/light/skin/continuity direction and muse_task truncation cutting
voiceover/avoid tail.
Implemented clean-room, free/CPU:
- `smart_signals.py`: ffmpeg silence/loudness/dynamic-range/scene-cut/
  first-frame signals, retention proxy, niche/pillar fit gate, hook-
  template risk, posting-mix guard, experiment checkpoints/scale-kill.
  Wired into growth.applied_package checklist (niche_fit,
  hook_not_templated, retention_proxy_ok) + templated-hook auto-fix.
- Export loudness normalisation -14 LUFS (pipeline.py) + smart_signals
  in growth sidecar.
- Autopilot learn: age-normalised views/hour + like/comment rates +
  niche lift (was raw views only).
- `quality_engine.py`: script QC (pace/concrete/turns/filler), camera
  grammar per beat (35mm ECU->reaction), motivated lighting, skin/pore/
  hair realism, motion physics, continuity lock, audio design, negative
  v3, 3-clip generation plan + reject criteria. Wired into
  prompt_engine build_package (story_v3_quality): shots carry camera/
  lighting/full prompt, checklist script_quality_ok+photoreal_direction,
  muse_task rebuilt compact so casting+quality+voiceover+avoid survive
  the 1900-char cap. Muse avatar + fictional faces, no owner face,
  no Kokoro.
Honest: scores/proxies are heuristics until Viewed%/APV data (~30 posts);
off-pillar reused clips will now fail checklist unless campaign/
permission rights or own commentary - that is intentional.

## OpusClip parity (clean-room, free)
`opus_parity.py` + `OPUSCLIP-REVERSE.md`: prompt/topic-to-clip
(`pipeline.py prompt-clip --prompt "..."`), 0-99 virality, caption styles,
brand kit/vocab, filler/pause cleanup plan, transcript edits, B-roll +
motion-graphics plans, Recipes (`pipeline.py recipe`), multi-aspect
9:16/1:1/4:5/16:9 + speech enhance/colour/upscale-sharpen/logo/B-roll
(`pipeline.py opus-edit`), Premiere/DaVinci XML+SRT (`pipeline.py nle-export`).
Wired into growth.applied_package. AI dubbing/eye-contact/true AI upscale
not free-local — not faked.
