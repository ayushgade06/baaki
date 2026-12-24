"""Hosted demo on Modal: a small CPU container serves the site, and Patram 1.5 runs in an L4 container that
sleeps when idle. Pages and the sample slips never wait for the GPU; only a new upload wakes it.
The L4 costs about $0.74 an hour while awake (price listed in December 2026).

  uvx modal token new                               (signs this computer in)
  uvx modal secret create huggingface HF_TOKEN=...  (your own token, terms accepted)
  uvx modal deploy modal_app.py                     (set BAAKI_GPU=0 first to deploy the site without the GPU)
Modal needs a payment method before it runs an L4. Set a workspace budget in its dashboard first."""
import os

import modal

MODEL, REV = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"
GPU = os.environ.get("BAAKI_GPU", "1")
SECRET = modal.Secret.from_name("huggingface")


def fetch():
    from huggingface_hub import snapshot_download
    snapshot_download(MODEL, revision=REV)


def with_code(image):
    return (image.env({"BAAKI_BACKEND": "transformers" if GPU == "1" else "cache", "BAAKI_GPU": GPU, "PYTHONPATH": "/app"})
            .add_local_dir("baaki", "/app/baaki", ignore=["**/__pycache__"])
            .add_local_dir("data", "/app/data", ignore=["orders/pdf/**"])
            .add_local_dir("results", "/app/results"))


base = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
    "fastapi", "httpx", "jinja2", "numpy", "opencv-python-headless", "pillow", "pymupdf", "python-multipart")
app = modal.App("baaki")

if GPU == "1":
    gpu_image = with_code(base.uv_pip_install("torch==2.10.0", "torchvision", "transformers==4.57.6", "accelerate", "einops")
                          .run_function(fetch, secrets=[SECRET], timeout=3600))

    @app.cls(image=gpu_image, gpu="L4", secrets=[SECRET], scaledown_window=300, max_containers=1, timeout=900)
    class Reader:
        @modal.enter()
        def start(self):
            from baaki import patram
            patram.load()

        @modal.method()
        def read(self, img, prompt: str) -> str:
            from baaki import patram
            return patram._transformers(img, prompt)


# One container only: uploads wait in its memory, so a second one could not find them.
@app.function(image=with_code(base), scaledown_window=900, max_containers=1, timeout=900)
@modal.concurrent(max_inputs=50)
@modal.asgi_app()
def web():
    from baaki import patram
    from baaki.app import app as api
    if GPU == "1":
        patram._transformers = lambda img, prompt: Reader().read.remote(img, prompt)
    return api
