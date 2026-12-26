import glob, json, os, re, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
print(subprocess.run("apt-get install -y -q tesseract-ocr tesseract-ocr-hin 2>&1 | tail -2; tesseract --version | head -1", shell=True, capture_output=True, text=True).stdout)
J = glob.glob("/kaggle/input/**/jobs.jsonl", recursive=True)
B = os.path.dirname(J[0]) if J else "/tmp/bundle"
if not J: shutil.unpack_archive(glob.glob("/kaggle/input/**/bundle.zip", recursive=True)[0], B)
jobs = [j for j in map(json.loads, open(B + "/jobs.jsonl")) if j["prompt"] == "PLAIN" and j["id"].startswith("central-")]
def go(a):
    j, lang = a
    r = subprocess.run(["tesseract", f"{B}/img/{j['file']}", "-", "-l", lang, "--psm", "6"], capture_output=True, text=True, timeout=300)
    return dict(id=j["id"], lang=lang, code=r.returncode, text=r.stdout)
os.environ["OMP_THREAD_LIMIT"] = "1"
with ThreadPoolExecutor(4) as ex:
    out = list(ex.map(go, [(j, l) for j in jobs for l in ("eng", "hin+eng")]))
json.dump(out, open("/kaggle/working/tesseract.json", "w"), ensure_ascii=False)
print(len(jobs), "pages,", sum(o["code"] != 0 for o in out), "errors,", sum(len(o["text"]) for o in out), "characters")