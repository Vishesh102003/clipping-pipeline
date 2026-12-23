# Completely free video tools — what works here (verified 2026-12-23)

Hardware: VM 4 cores / 7.8GB RAM / no GPU; Mac M2 8GB. No NVIDIA PC.

## Local video diffusion: NONE usable here
Wan 2.1/2.2, LTX, CogVideoX, Hunyuan, Mochi, FramePack, SkyReels,
Open-Sora: all need NVIDIA VRAM (8–60GB). Their text encoder alone
is ~9.5GB — bigger than total RAM. "Runs on 8GB" always means 8GB
*VRAM* + 16–32GB system RAM. AnimateDiff-Lightning (SD1.5) technically
runs on CPU: 16 frames, 512px, 30min–3h on VM, 2023 morphing quality.
ModelScope/Zeroscope run but are CC-BY-NC — illegal for monetised Shorts.
**Do not download any of these here.**

## Free cloud video (no card)
1. **Google Flow** — 50 credits/day = ~5× 8s Veo Lite 720p vertical
   clips/day, native audio, India supported. Visible watermark forced
   in India; peak block 7:30–10:30pm IST; commercial rights not
   explicit. Best daily hero-clip route. Generate before evening.
2. **Kaggle Notebooks + Wan** — ~30 GPU-hr/week free (2×T4, phone
   verification, no card), 29GB RAM. Wan Apache-2.0 = commercial,
   no watermark. Batch overnight, minutes per clip. Cleanest rights.
3. **HF ZeroGPU Spaces** — ~5 GPU-min/day free = a few ~3s Wan clips
   at 480×832. Backup/B-roll only, queues, Spaces vanish.
4. Colab free T4 — same models, quota unpublished/unpredictable.

Hosted free tiers that are NOT usable for monetised Shorts:
Kling/Runway/Hailuo (one-time trial credits), Pika (0 free credits),
Luma (no free plan), PixVerse/Vidu/Wan-hosted (540p, watermark,
non-commercial terms). Gemini app video is paid (Plus ₹399/mo).

## Local stack that DOES work here (wired + tested)
- Local narration engine was removed per owner instruction; fallback
  render-local uses captions/music only. See `free_engine.py`.
- **FFmpeg kinetic-text/Ken Burns** render-local: ~1x realtime 720×1280.
- Next upgrade if wanted: LCM DreamShaper stills (MIT, 4-step SD1.5,
  ~25–60s/image CPU est.) + Ken Burns = AI-scene Shorts in ~4–10 min.
  Not installed yet — RAM headroom on VM is thin (~400MB free).
- Remotion: free for solo creator (≤3 people), commercial included;
  caption-animation layer only, concurrency 2–3 on this VM.
- Pixabay API: free commercial stock, 100 req/min. Pexels new keys
  reportedly paused Oct 2026.

## Honest bottom line
No free + no-card + watermark-free + commercial + daily hosted
generator exists. Practical combo: Flow daily (accept watermark) +

## Signal fusion (2026-12-23)
`signal_fusion.py`: 0.5s grid, robust z-scores, moment ranking,
escalation QC. Football Drama is an on-pillar fictional series.
