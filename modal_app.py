"""Hosted demo: the app and Patram 1.5 in one L4 container that sleeps when idle.
NOT YET DEPLOYED OR TESTED. It costs money while awake: about $0.74 an hour at the price listed in December 2026.

  modal secret create huggingface HF_TOKEN=...      (your own token, terms accepted)
  modal deploy modal_app.py
Set a spending limit in the Modal dashboard first."""
import modal

MODEL, REV = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"
SECRET = modal.Secret.from_name("huggingface")


def fetch():
    from huggingface_hub import snapshot_download
    snapshot_download(MODEL, revision=REV)


image = (modal.Image.debian_slim(python_version="3.12")
         .uv_pip_install("torch==2.10.0", "torchvision", "transformers==4.57.6", "accelerate", "einops", "fastapi", "httpx", "jinja2", "numpy", "opencv-python-headless", "pillow", "pymupdf", "python-multipart")
         .run_function(fetch, secrets=[SECRET], timeout=3600)
         .env({"BAAKI_BACKEND": "transformers"})
         .add_local_dir("baaki", "/app/baaki")
         .add_local_dir("data", "/app/data", ignore=["orders/pdf/**"])
         .add_local_dir("results", "/app/results"))
app = modal.App("baaki", image=image)


# One container only: uploads wait in its memory, so a second one could not find them.
@app.function(gpu="L4", secrets=[SECRET], scaledown_window=300, max_containers=1, timeout=900)
@modal.concurrent(max_inputs=50)
@modal.asgi_app()
def web():
    import sys
    sys.path.insert(0, "/app")
    from baaki import patram
    from baaki.app import app as api
    patram.load()
    return api
