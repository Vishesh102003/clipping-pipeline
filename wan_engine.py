#!/usr/bin/env python3
"""Wan 2.2 (Alibaba, Apache-2.0) creation route for the prompt pipeline.

Free model, commercial use allowed. BUT it is a GPU model:
  TI2V-5B 720p24: ~8GB VRAM min via ComfyUI offloading, 24GB ideal,
  16-32GB system RAM. Clips ~5s each; a 35s Short = 7 shots stitched.
This VM (no GPU, ~8GB RAM) and an 8GB M2 Mac cannot run it usefully,
so weights are NOT downloaded here. Run ComfyUI on an NVIDIA machine
(or a rented GPU), set COMFYUI_URL, and this module submits each shot,
downloads the clips, stitches them, and hands off to prompt_engine ingest.
Setup on the GPU machine: bash setup-wan22.sh
No owner's face: prompts must describe fictional characters only.
"""
import json, os, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMFYUI_URL = os.environ.get("COMFYUI_URL", "").rstrip("/")
FILES = {  # Comfy-Org repackaged TI2V-5B set, ~16.9GB total
    "diffusion_models/wan2.2_ti2v_5B_fp16.safetensors": 9.31,
    "text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors": 6.27,
    "vae/wan2.2_vae.safetensors": 1.31,
}

def doctor():
    gpu = shutil.which("nvidia-smi")
    vram = None
    if gpu:
        r = subprocess.run([gpu, "--query-gpu=memory.total", "--format=csv,noheader"],
                           capture_output=True, text=True)
        vram = r.stdout.strip()
    ram_gb = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1)
    comfy = None
    if COMFYUI_URL:
        try:
            with urllib.request.urlopen(COMFYUI_URL + "/system_stats", timeout=5) as r:
                comfy = json.loads(r.read()).get("system", {}).get("comfyui_version", "reachable")
        except Exception as e:
            comfy = f"unreachable: {e}"
    local_ok = bool(gpu)
    print(json.dumps({
        "model": "Wan2.2-TI2V-5B", "license": "Apache-2.0 (commercial OK)",
        "needs": "NVIDIA >=8GB VRAM (24GB ideal), 16-32GB RAM, ~17GB disk",
        "this_machine": {"gpu": vram or "none", "ram_gb": ram_gb},
        "comfyui_url": COMFYUI_URL or "not set", "comfyui": comfy,
        "verdict": ("ready" if comfy and "unreachable" not in str(comfy)
                    else "BLOCKED: no GPU here; run setup-wan22.sh on an NVIDIA "
                         "machine/rented GPU, start ComfyUI, set COMFYUI_URL"),
    }, indent=1))
    return local_ok

def workflow(prompt, negative="blurry, distorted, watermark, text, low quality",
             width=704, height=1280, frames=121, seed=42):
    """ComfyUI API workflow: Wan2.2 TI2V-5B text-to-video, vertical 720p."""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {
            "unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "wan2.2_vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": negative, "clip": ["2", 0]}},
        "6": {"class_type": "EmptyHunyuanLatentVideo", "inputs": {
            "width": width, "height": height, "length": frames, "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["4", 0], "negative": ["5", 0],
            "latent_image": ["6", 0], "seed": seed, "steps": 30, "cfg": 5.0,
            "sampler_name": "uni_pc", "scheduler": "simple", "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "9": {"class_type": "CreateVideo", "inputs": {"images": ["8", 0], "fps": 24}},
        "10": {"class_type": "SaveVideo", "inputs": {
            "video": ["9", 0], "filename_prefix": "wan22_shot", "format": "mp4",
            "codec": "h264"}},
    }

def _post(path, payload):
    req = urllib.request.Request(COMFYUI_URL + path,
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def generate_shot(prompt, out_path, seed=42, timeout_s=1800):
    if not COMFYUI_URL:
        sys.exit("BLOCKED: COMFYUI_URL not set. Wan 2.2 needs an NVIDIA GPU "
                 "(>=8GB VRAM). Run setup-wan22.sh on a GPU machine, start "
                 "ComfyUI there, then COMFYUI_URL=http://<host>:8188")
    pid = _post("/prompt", {"prompt": workflow(prompt, seed=seed)})["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        with urllib.request.urlopen(f"{COMFYUI_URL}/history/{pid}", timeout=30) as r:
            hist = json.loads(r.read())
        if pid in hist:
            for node in hist[pid].get("outputs", {}).values():
                for key in ("videos", "gifs", "images"):
                    for f in node.get(key, []):
                        q = (f"filename={f['filename']}&subfolder={f.get('subfolder','')}"
                             f"&type={f.get('type','output')}")
                        urllib.request.urlretrieve(f"{COMFYUI_URL}/view?{q}", out_path)
                        return out_path
            sys.exit(f"ComfyUI finished {pid} with no video output: {hist[pid]}")
        time.sleep(10)
    sys.exit(f"Timed out after {timeout_s}s waiting for ComfyUI {pid}")

def render_item(item, work_dir):
    """One ~5s Wan clip per shot, stitched to the prompt's duration."""
    work_dir = Path(work_dir); work_dir.mkdir(parents=True, exist_ok=True)
    shots = item.get("shots") or [{"visual": item["hook"]}]
    clips = []
    for i, s in enumerate(shots):
        p = work_dir / f"wan-{item['prompt_id']}-shot{i:02d}.mp4"
        if not p.exists():
            prompt = (s.get("visual") or s.get("shot_prompt") or item["hook"]) + \
                ", photorealistic, vertical 9:16, fictional character, no text"
            print(f"Wan shot {i+1}/{len(shots)}: {prompt[:90]}")
            generate_shot(prompt, p, seed=1000 + i)
        clips.append(p)
    lst = work_dir / f"wan-{item['prompt_id']}-concat.txt"
    lst.write_text("".join(f"file '{c}'\n" for c in clips))
    dst = work_dir / f"wan-{item['prompt_id']}-stitched.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c:v", "libx264", "-preset", "superfast",
                    "-crf", "22", "-pix_fmt", "yuv420p", "-profile:v", "high",
                    "-level", "4.0", "-movflags", "+faststart",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-c:a", "aac", "-shortest", str(dst)], check=True)
    return dst

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "workflow":
        print(json.dumps(workflow("a fictional man in a mustard hoodie, cafe, "
                                  "photorealistic, vertical"), indent=1))
    else:
        doctor()
