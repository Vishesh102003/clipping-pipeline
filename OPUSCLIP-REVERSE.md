# OpusClip — clean-room REA (public sources only, 2026-12-23)

Observed (help.opus.pro, opus.pro, Dec-2026 pricing reviews): ClipAnything
multimodal prompt/topic clipping any genre; Virality Score 0-99
(hook/flow/value/trend, paid); animated captions 20+ langs, emoji/keyword
highlight, speaker colours; brand templates + vocabulary, logo, intro/outro;
filler/pause removal; reframe 9:16 (1:1/4:5/16:9 Pro) + subject tracking;
AI/stock B-roll, AI voiceover, dubbing 25 langs, eye-contact, AI upscale,
speech enhance, colour cleanup, motion graphics, Recipes, transcript/timeline
editor, scheduler 9 networks, Premiere/DaVinci XML+SRT, API/MCP.
Pricing: Free 60 credits/mo watermark 3-day export; Starter $15/150cr;
Pro $29 or $14.50/yr-billed /300cr. 1 credit = 1 source minute.
Inferred: server-side multimodal models; exact scoring unknown.
Unknown: model internals, true virality accuracy (sorting aid, not forecast).

## Gap vs our pipeline → implemented free (opus_parity.py)
Already had: virality/grade, burned captions+hook, speaker reframe,
loudnorm, punch-zoom, SEO, thumbnail, YT scheduler, signal fusion, niche
gate, autopilot, prompt-video loop.
Added: prompt/topic-to-clip + genre boost (`pipeline.py prompt-clip`),
0-99 virality, caption style presets + keyword highlights + brand vocab/kit,
filler/pause cleanup plan, transcript edit ops, B-roll + motion-graphics
plans, multi-aspect reframe + speech enhance + colour + upscale-sharpen +
logo + own-file B-roll insert (`pipeline.py opus-edit`), Recipes,
Premiere/DaVinci XML+SRT (`pipeline.py nle-export`), bulk schedule plan.
Wired into growth.applied_package as `opus_parity`.

## Honest not-free / not done
AI dubbing/voice-clone, eye-contact correction, true AI video B-roll and
AI upscale need GPU/paid models — not faked. Local sharpen/upscale and
own/CC0 B-roll instead. TikTok posting n/a India. No Opus code/assets copied.

## Deep audit v2 (2026-12-23, help.opus.pro llms index, 612 lines)
Full matrix in code: `pipeline.py opus-features` — **88 features: 71 implemented
free-local, 9 already had, 8 not-free**. Missed in v1 and now added: OpusSearch,
auto-import RSS plan, own-SRT import, custom Recipe CRUD, narrative templates,
reprompt variations, timeframe/sort/duplicate variants, layouts (fit-blur,
split-2-speaker, screen+face), background/expand blur-pad, manual focal reframe,
timeline anchoring, bad-take removal, censor/bleep, snap editing, auto headline,
viral-hook/overlay/transition/intro-outro/music-ducking/SFX plans, emoji map,
collections, bulk-download manifest, 4K preset, social copy, VTT/TXT transcript,
AI Producer chat-edit parser + comments + version restore + style-from-reference
+ multi-clip concat + quality tiers + camera movement, Labs plans (Motion Studio,
audio-to-scenes, product ad/launch, multi-angle, live clipping chunking),
Agent story-mode plan, local API/MCP/Zapier job payloads.
Not free (honest): AI dubbing/voice-clone, AI voiceover clone (also owner banned
Kokoro), eye-contact, generative AI B-roll/expand/scene-restyle, true AI
upscale, TikTok posting in India. Plans rechecked Dec 2026: Free 60cr watermark
3-day export; Starter $15/150cr; Pro $29 ($14.50 annual)/300cr; 1cr=1 source min.
Ours: $0, unlimited local minutes, no watermark.
