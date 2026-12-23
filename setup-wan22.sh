#!/usr/bin/env bash
# Wan 2.2 TI2V-5B setup — run on an NVIDIA GPU machine (>=8GB VRAM, 24GB ideal,
# 16-32GB RAM, ~25GB free disk). Free model, Apache-2.0. NOT for CPU-only/8GB Mac.
set -euo pipefail
command -v nvidia-smi >/dev/null || { echo "No NVIDIA GPU found. Wan 2.2 will not run usefully here."; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv
[ -d ComfyUI ] || git clone https://github.com/comfyanonymous/ComfyUI
cd ComfyUI
python3 -m venv .venv && . .venv/bin/activate
pip install -U pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
base=https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files
mkdir -p models/diffusion_models models/text_encoders models/vae
curl -L --fail -o models/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors \
  "$base/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors"
curl -L --fail -o models/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors \
  "$base/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"
curl -L --fail -o models/vae/wan2.2_vae.safetensors \
  "$base/vae/wan2.2_vae.safetensors"
echo "Done. Start: .venv/bin/python main.py --listen 0.0.0.0 --port 8188"
echo "Then in the pipeline: COMFYUI_URL=http://<this-host>:8188 python prompt_engine.py render-wan <prompt_id>"
