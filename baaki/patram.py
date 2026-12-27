"""Patram 1.5 client. One function, three backends, chosen by BAAKI_BACKEND:

cache         replay outputs recorded in results/raw (no GPU)
vllm          an OpenAI-compatible vLLM server at PATRAM_URL
transformers  load the weights in this process (20 GB+ of GPU memory, or 4-bit)
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import pathlib
import re
from functools import lru_cache

import cv2
import numpy as np

from .prompts import MAX_TOKENS, PROMPTS, VERSION

MODEL = "bharatgenai/Patram1.5-7B"
REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"
RAW = pathlib.Path(__file__).parents[1] / "results" / "raw"


class ReaderUnavailable(RuntimeError):
    """The model cannot be reached, or this page was never recorded. Never answered with a guess."""


def backend() -> str:
    return os.environ.get("BAAKI_BACKEND", "cache")


def file_id(data: bytes) -> str | None:
    """The recorded id of an uploaded sample file, matched by content; None for anything new."""
    return _samples().get(hashlib.sha256(data).hexdigest())


@lru_cache(maxsize=1)
def _samples() -> dict[str, str]:
    d = RAW.parents[1] / "data" / "payslips" / "img"
    return {hashlib.sha256(f.read_bytes()).hexdigest(): f"slip/{f.stem}" for f in d.glob("*.jpg")}


@lru_cache(maxsize=1)
def recorded() -> dict[tuple, dict]:
    """Recorded text by (id, prompt, dtype). Only this prompt version and model revision count."""
    out = {}
    for f in sorted(RAW.glob("*.jsonl")):
        for line in f.open(encoding="utf-8"):
            r = json.loads(line)
            if (r["version"], r["revision"]) == (VERSION, REVISION[:8]):
                out[r["id"], r["prompt"], r["dtype"]] = r
    return out


def read(img: np.ndarray | None, prompt: str, id: str | None = None, dtype: str = "bf16") -> str:
    """Patram's raw text for one image and one named prompt. `id` finds a recorded reading. Greedy decoding."""
    if id and (hit := recorded().get((id, prompt, dtype))):
        return hit["text"]
    b = backend()
    if b == "cache":
        raise ReaderUnavailable("no recorded reading for this image; start a GPU backend to read new pages")
    if b == "vllm":
        return _vllm(img, prompt)
    if b == "transformers":
        return _transformers(img, prompt)
    raise ValueError(f"unknown BAAKI_BACKEND {b!r}")


def ready() -> bool:
    if backend() != "vllm":
        return backend() == "transformers"
    import httpx
    try:
        return httpx.get(os.environ["PATRAM_URL"].rstrip("/") + "/health", timeout=3, headers=_auth()).status_code == 200
    except (httpx.HTTPError, KeyError):
        return False


def _auth() -> dict:
    k = os.environ.get("PATRAM_API_KEY")
    return {"Authorization": f"Bearer {k}"} if k else {}


def _vllm(img, prompt) -> str:
    import httpx
    url = os.environ.get("PATRAM_URL")
    if not url:
        raise ReaderUnavailable("PATRAM_URL is not set")
    ok, buf = cv2.imencode(".png", img[:, :, ::-1])
    body = {"model": MODEL, "temperature": 0, "max_tokens": MAX_TOKENS[prompt], "messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf).decode()}},
        {"type": "text", "text": PROMPTS[prompt]}]}]}
    err = None
    for _ in range(3):                      # first try plus two retries
        try:
            r = httpx.post(url.rstrip("/") + "/v1/chat/completions", json=body, headers=_auth(), timeout=180)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"] or ""
        except (httpx.HTTPError, KeyError, IndexError) as e:
            err = type(e).__name__
    raise ReaderUnavailable(f"the reader did not answer ({err})")


@lru_cache(maxsize=1)
def load(dtype: str = os.environ.get("PATRAM_DTYPE", "bf16")):
    """Weights are gated: accept the terms on the model page and set HF_TOKEN."""
    import torch
    from transformers import AutoConfig, AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig
    if not (os.environ.get("HF_TOKEN") or pathlib.Path("~/.cache/huggingface/token").expanduser().exists()):
        raise ReaderUnavailable("HF_TOKEN is not set. Accept the terms at https://huggingface.co/" + MODEL)
    kw = dict(revision=REVISION, trust_remote_code=True)
    quant = None
    if dtype != "bf16":                     # as in notebooks/run_patram.py: only the text layers are compressed, never the image part
        with torch.device("meta"):
            shell = AutoModelForImageTextToText.from_config(AutoConfig.from_pretrained(MODEL, **kw), trust_remote_code=True, code_revision=REVISION)
        keep = [n for n, m in shell.named_modules() if isinstance(m, torch.nn.Linear) and (not re.search(r"(^|\.)layers\.\d+\.", n) or re.search("vis|merger|project", n))]
        quant = {"int8": BitsAndBytesConfig(load_in_8bit=True, llm_int8_skip_modules=keep),
                 "nf4": BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, llm_int8_skip_modules=keep)}[dtype]
    model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="auto", quantization_config=quant, **kw)
    return model.eval(), AutoProcessor.from_pretrained(MODEL, **kw)


def _transformers(img, prompt) -> str:
    import torch
    from PIL import Image
    model, proc = load()
    msg = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": PROMPTS[prompt]}]}]
    chat = proc.tokenizer.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
    x = proc(text=chat, images=[Image.fromarray(img)], return_tensors="pt").to(model.device)
    with torch.inference_mode():
        y = model.generate(**x, max_new_tokens=MAX_TOKENS[prompt], do_sample=False)
    return proc.post_process_image_text_to_text(y[:, x["input_ids"].shape[1]:])[0].strip()
