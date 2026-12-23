"""Completely-free generation routes that actually work without a GPU.

Verified 2026-12-23 (see FREE-TOOLS.md):
- LOCAL video diffusion: none usable on CPU 8GB (Wan/LTX/CogVideoX all
  need NVIDIA VRAM; text encoder alone ~9.5GB). Do not download them here.
- FREE CLOUD video: Google Flow 50 credits/day (~5x8s Veo Lite, visible
  watermark in India); Kaggle 30 GPU-hr/week + Wan (Apache-2.0, clean);
  HF ZeroGPU Spaces ~5 GPU-min/day. Hosted free tiers (Kling/Runway/
  Pika/Luma/Hailuo/PixVerse/Vidu) are trial credits and/or
  non-commercial + watermarked: not for monetised Shorts.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def doctor() -> dict:
    return {
        "local_video_diffusion": False,  # no GPU; see FREE-TOOLS.md
        "free_cloud": ["google-flow-50cr/day", "kaggle-30gpu-hr/week+wan",
                       "hf-zerogpu-5min/day"],
    }


if __name__ == "__main__":
    import json
    print(json.dumps(doctor(), indent=1))
