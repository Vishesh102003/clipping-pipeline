#!/usr/bin/env python3
"""Speaker-tracking 9:16 resize (ClipsAI + Pyannote), token-safe.

Token source (never committed, never printed):
  1. env HF_TOKEN / HUGGINGFACE_TOKEN
  2. secrets/hf_token.txt  (gitignored via secrets/, keep chmod 600)

One-time Hugging Face setup (browser, account owner):
  - Sign in / sign up at https://huggingface.co/join (Google = Gmail works)
  - Accept gated terms (same account as the token):
      https://huggingface.co/pyannote/speaker-diarization-3.1
      https://huggingface.co/pyannote/segmentation-3.0
  - Create a READ token: https://huggingface.co/settings/tokens
  - Save it ONLY to secrets/hf_token.txt (or HF_TOKEN env). Never commit.

Compatibility shims for pyannote-audio 4.x vs clipsai 0.2.1 (written for 3.x):
  - Pipeline.from_pretrained(use_auth_token=...) -> token=...
  - pipeline(...) returning DiarizeOutput -> unwrap .speaker_diarization
"""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCAL_DIARIZATION = ROOT / "work" / "models" / "speaker-diarization-3.1"
GATED_MODELS = [
    "pyannote/speaker-diarization-3.1",
    "pyannote/segmentation-3.0",
]
SETUP_STEPS = """Hugging Face speaker-tracking setup (one-time, ~2 min):
  1. https://huggingface.co/join  (continue with Google / Gmail)
  2. Accept terms: https://huggingface.co/pyannote/speaker-diarization-3.1
  3. Accept terms: https://huggingface.co/pyannote/segmentation-3.0
  4. Create READ token: https://huggingface.co/settings/tokens
  5. Save token to secrets/hf_token.txt (chmod 600) or export HF_TOKEN.
     Never commit it (.gitignore covers secrets/ and .env*).
  6. Verify: .venv/bin/python pipeline.py doctor
             .venv/bin/python pipeline.py speaker-resize input/clip.mp4 --out output/clip-speaker-9x16.mp4"""


def load_hf_token():
    for name in ("HF_TOKEN", "HUGGINGFACE_TOKEN", "HUGGING_FACE_HUB_TOKEN"):
        v = os.environ.get(name, "").strip()
        if v:
            return v
    p = ROOT / "secrets" / "hf_token.txt"
    if p.exists():
        v = p.read_text().strip()
        if v:
            return v
    return None


def _patch_pyannote4():
    """Translate clipsai's pyannote-3.x calls to pyannote-audio 4.x."""
    from pyannote.audio import Pipeline
    if getattr(Pipeline, "_clipping_patched", False):
        return
    # pyannote 4.x loads community-1 PLDA even for AgglomerativeClustering,
    # where it is unused. Skip it so local gated models run offline.
    try:
        import pyannote.audio.pipelines.speaker_diarization as _sd
        _sd.get_plda = lambda *a, **k: None
    except Exception:
        pass
    orig = Pipeline.from_pretrained.__func__

    class _Wrapped:
        def __init__(self, pipe):
            self._pipe = pipe

        def to(self, device):
            self._pipe = self._pipe.to(device)
            return self

        @property
        def device(self):
            return getattr(self._pipe, "device", None)

        def __call__(self, *args, **kwargs):
            # torchcodec cannot decode with FFmpeg 9: preload waveform via ffmpeg.
            if args and isinstance(args[0], dict) and isinstance(args[0].get("audio"), (str, Path)):
                import numpy as np, torch
                raw = subprocess.run(
                    ["ffmpeg", "-v", "error", "-i", str(args[0]["audio"]),
                     "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                    capture_output=True, check=True).stdout
                wave = torch.from_numpy(np.frombuffer(raw, dtype=np.float32).copy()).unsqueeze(0)
                args = ({"waveform": wave, "sample_rate": 16000},) + args[1:]
            out = self._pipe(*args, **kwargs)
            # pyannote 4.x: DiarizeOutput(speaker_diarization=Annotation, ...)
            return getattr(out, "speaker_diarization", out)

    @classmethod
    def from_pretrained(cls, checkpoint, use_auth_token=None, token=None, **kw):
        local = LOCAL_DIARIZATION
        if checkpoint == "pyannote/speaker-diarization-3.1" and (local / "config.yaml").exists():
            # Offline: gated models fetched via Secure Vault HF connector.
            return _Wrapped(orig(cls, str(local), token=None, **kw))
        return _Wrapped(orig(cls, checkpoint, token=token or use_auth_token, **kw))

    Pipeline.from_pretrained = from_pretrained
    Pipeline._clipping_patched = True


def speaker_crops(video_path, token=None, device="cpu"):
    """Run ClipsAI resize(); returns crops dict. Raises with setup help."""
    token = token or load_hf_token()
    if not token and (LOCAL_DIARIZATION / "config.yaml").exists():
        token = "local-models"  # placeholder, never sent: local checkpoint override
    if not token:
        raise RuntimeError("No Hugging Face token found.\n" + SETUP_STEPS)
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # xet endpoint fails via proxy
    _patch_pyannote4()
    from clipsai import resize
    try:
        crops = resize(str(Path(video_path).resolve()),
                       pyannote_auth_token=token, device=device)
    except Exception as e:
        msg = str(e)
        if any(s in msg for s in ("401", "403", "gated", "restricted", "agree")):
            raise RuntimeError(
                f"Pyannote gated-model access denied ({type(e).__name__}). "
                "Accept terms with the SAME account that made the token:\n"
                + "\n".join(f"  https://huggingface.co/{m}" for m in GATED_MODELS)
            ) from e
        raise
    return crops.to_dict()


def _axis_expr(segments, axis, default):
    expr = str(int(default))
    for s in reversed(segments):
        expr = (f"if(between(t,{float(s['start_time']):.3f},"
                f"{float(s['end_time']):.3f}),{int(s[axis])},{expr})")
    return expr


def render_crops(video_path, crops, out_path, w=720, h=1280):
    """Render speaker-tracked crop segments to a 9:16 MP4 via FFmpeg."""
    segs = crops.get("segments") or []
    cw, ch = int(crops["crop_width"]), int(crops["crop_height"])
    ow, oh = int(crops["original_width"]), int(crops["original_height"])
    x = _axis_expr(segs, "x", max(0, (ow - cw) // 2))
    y = _axis_expr(segs, "y", max(0, (oh - ch) // 2))
    vf = (f"crop={cw}:{ch}:x='{x}':y='{y}',"
          f"scale={w}:{h}:flags=bilinear,fps=30,setsar=1")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video_path), "-vf", vf,
         "-c:v", "libx264", "-preset", "superfast", "-crf", "22",
         "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0",
         "-movflags", "+faststart", "-c:a", "aac", "-b:a", "128k",
         str(out_path)], check=True)
    return out_path


def doctor(deep=False):
    checks = []
    def add(name, ok, detail):
        checks.append({"check": name, "ok": ok if ok is None else bool(ok), "detail": detail})

    add("ffmpeg", bool(_which("ffmpeg")), _which("ffmpeg") or "missing")
    try:
        import magic
        add("libmagic (python-magic)", True, magic.from_file(__file__))
    except Exception as e:
        add("libmagic (python-magic)", False,
            f"{type(e).__name__}: {e} — apt install libmagic1 / brew install libmagic, pip install python-magic")
    cache = Path(os.environ.get("HF_HOME", Path.home() / ".cache/huggingface")) / "hub"
    for model in ("tiny", "base", "small"):
        d = cache / f"models--Systran--faster-whisper-{model}"
        size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file()) if d.exists() else 0
        incomplete = list(d.rglob("*.incomplete")) if d.exists() else []
        add(f"whisper-{model} cached", size > 10_000_000 and not incomplete,
            f"{size/1e6:.0f} MB" + (f", {len(incomplete)} incomplete" if incomplete else ""))
    tok = load_hf_token()
    p = ROOT / "secrets" / "hf_token.txt"
    local_ok = (LOCAL_DIARIZATION / "config.yaml").exists()
    add("HF token present", bool(tok) or local_ok,
        "env/secrets (value not shown)" if tok else
        "Secure Vault connector, gated models local (offline)" if local_ok else "missing — see setup steps")
    if p.exists():
        add("secrets/hf_token.txt perms", oct(p.stat().st_mode)[-3:] == "600",
            oct(p.stat().st_mode)[-3:])
    for m in GATED_MODELS:
        add(f"gated terms {m}", None if not tok else "probe with speaker-resize",
            f"https://huggingface.co/{m} (accept with token's account)")
    if deep:
        try:
            _patch_pyannote4()
            from clipsai import resize  # noqa: F401
            add("clipsai resize import", True, "ok (pyannote4 shim applied)")
        except Exception as e:
            add("clipsai resize import", False, f"{type(e).__name__}: {e}")
    return checks


def _which(x):
    from shutil import which
    return which(x)


if __name__ == "__main__":
    print(json.dumps(doctor(deep="--deep" in sys.argv), indent=1))
    if not load_hf_token():
        print("\n" + SETUP_STEPS)
