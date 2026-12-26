"""Read every job with Patram 1.5 on a GPU and append raw text to readings.jsonl. Resumable.

  python run_patram.py --bundle DIR --out DIR [--dtype bf16|int8|nf4] [--limit N] [--only REGEX] [--cord N]

Needs HF_TOKEN with the model terms accepted. BF16 needs about 17 GB: one L4, or two T4s."""
import argparse, importlib.util, json, os, pathlib, re, statistics, sys, time, traceback

ap = argparse.ArgumentParser()
ap.add_argument("--bundle", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--dtype", default="bf16"); ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--only", default=""); ap.add_argument("--cord", type=int, default=0)
ap.add_argument("--hours", type=float, default=10.5)
a = ap.parse_args()
T0 = time.time()

import torch
from PIL import Image
from transformers import AutoConfig, AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig

spec = importlib.util.spec_from_file_location("prompts", pathlib.Path(a.bundle) / "prompts.py")
P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
MODEL, REV = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"
kw = dict(revision=REV, trust_remote_code=True, token=os.environ["HF_TOKEN"])
quant = None
if a.dtype != "bf16":
    # Only the text layers are compressed. Compressing the image part too made the page itself be cast to int8, and every read failed.
    with torch.device("meta"):
        shell = AutoModelForImageTextToText.from_config(AutoConfig.from_pretrained(MODEL, **kw), trust_remote_code=True, code_revision=REV)
    linear = [n for n, m in shell.named_modules() if isinstance(m, torch.nn.Linear)]
    keep = [n for n in linear if not re.search(r"(^|\.)layers\.\d+\.", n) or re.search("vis|merger|project", n)]
    print(len(linear), "linear layers,", len(keep), "kept in bf16, such as", keep[:3], keep[-2:], flush=True)
    quant = BitsAndBytesConfig(load_in_8bit=True, llm_int8_skip_modules=keep) if a.dtype == "int8" else BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, llm_int8_skip_modules=keep)
proc = AutoProcessor.from_pretrained(MODEL, **kw)
model = AutoModelForImageTextToText.from_pretrained(MODEL, torch_dtype=torch.bfloat16, quantization_config=quant,
                                                    device_map={"": 0} if quant else "auto", **kw).eval()
print("loaded in", round(time.time() - T0), "s; memory GB", [round(torch.cuda.memory_allocated(i) / 2**30, 1) for i in range(torch.cuda.device_count())], flush=True)


def ask(img, text, n):
    # Same calls as examples/hf_examples.py in the model repository: image first, then the request.
    msg = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": text}]}]
    chat = proc.tokenizer.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
    x = proc(text=chat, images=[img], return_tensors="pt").to(model.device)
    with torch.inference_mode():
        y = model.generate(**x, max_new_tokens=n, do_sample=False)
    new = y[0, x["input_ids"].shape[1]:]
    return proc.post_process_image_text_to_text(new[None])[0].strip(), len(new)


out = pathlib.Path(a.out) / f"readings-{a.dtype}.jsonl"
done = set()
if out.exists():
    done = {(r["id"], r["prompt"]) for r in map(json.loads, out.open(encoding="utf-8"))}
jobs = [json.loads(x) for x in open(pathlib.Path(a.bundle) / "jobs.jsonl", encoding="utf-8")]
if a.only:
    jobs = [j for j in jobs if re.search(a.only, j["id"] + "|" + j["prompt"])]
if a.cord:
    from datasets import load_dataset
    jobs = []
    for i, row in enumerate(load_dataset("naver-clova-ix/cord-v2", split="test", revision="7f0115a4b758a71d6473b8d085751692da2fef98")):
        if i < a.cord:                              # CC BY 4.0, NAVER Clova
            g = json.loads(row["ground_truth"])["gt_parse"]
            menu, total = g.get("menu") or [], g.get("total") or {}
            menu, total = menu if isinstance(menu, list) else [menu], total[0] if isinstance(total, list) else total
            truth = dict(total=total.get("total_price"), prices=[m.get("price") for m in menu if isinstance(m, dict)])
            jobs.append(dict(id=f"cord/{i:03d}", image=row["image"].convert("RGB"), prompt="CORD_JSON", truth=truth))
if a.limit:
    jobs = jobs[:a.limit]
jobs = [j for j in jobs if (j["id"], j["prompt"]) not in done]
print(len(jobs), "jobs", flush=True)

times, failures = {}, 0
with out.open("a", encoding="utf-8") as f:
    for n, j in enumerate(jobs):
        if time.time() - T0 > a.hours * 3600:
            print("time budget reached;", len(jobs) - n, "jobs left, rerun to resume"); break
        img = j.get("image") or Image.open(pathlib.Path(a.bundle) / "img" / j["file"]).convert("RGB")
        t = time.time()
        try:
            text, tokens = ask(img, P.PROMPTS[j["prompt"]], P.MAX_TOKENS[j["prompt"]])
        except Exception as e:                      # recorded as missing, never as an empty reading
            failures += 1
            if failures == 1:
                traceback.print_exc()
            print("FAILED", j["id"], j["prompt"], type(e).__name__, str(e)[:300], flush=True)
            torch.cuda.empty_cache()
            if failures > 5 and failures > n / 2:
                sys.exit("too many failures, stopping")
            continue
        s = time.time() - t
        times.setdefault(j["prompt"], []).append(s)
        f.write(json.dumps(dict(id=j["id"], prompt=j["prompt"], version=P.VERSION, revision=REV[:8], dtype=a.dtype,
                                seconds=round(s, 2), tokens=tokens, text=text, **({"truth": j["truth"]} if "truth" in j else {})), ensure_ascii=False) + "\n")
        f.flush()
        if n < 6 or n % 100 == 0:
            print(f"[{n}] {j['id']} {j['prompt']} {s:.1f}s {tokens} tok\n{text[:700]}\n", flush=True)
bench = dict(dtype=a.dtype, gpus=[torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())],
             peak_gb=[round(torch.cuda.max_memory_allocated(i) / 2**30, 2) for i in range(torch.cuda.device_count())],
             seconds={k: dict(n=len(v), median=round(statistics.median(v), 2), p95=round(sorted(v)[int(.95 * (len(v) - 1))], 2)) for k, v in times.items()},
             failures=failures, wall_s=round(time.time() - T0))
(pathlib.Path(a.out) / f"bench-{a.dtype}{'-cord' if a.cord else ''}.json").write_text(json.dumps(bench, indent=1))
print(json.dumps(bench), flush=True)
