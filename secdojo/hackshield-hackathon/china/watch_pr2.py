#!/usr/bin/env python3
# Gentle watcher: retry reading PR#2 (renovate/dotenv-16.x) file tree until the
# repo git-lock frees, then dump every file to scratchpad/pr2/ and exit.
import time, json, base64, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fj import req

REF = "renovate/dotenv-16.x"
OUT = "/tmp/claude-1000/s/520234675948/scratchpad/pr2"
os.makedirs(OUT, exist_ok=True)

def listdir(path=""):
    p = f"/api/v1/repos/labelle/node-utils/contents/{path}?ref={REF}"
    st, txt = req(p)
    return st, txt

def fetch_all(path=""):
    st, txt = listdir(path)
    if st != 200:
        return False
    items = json.loads(txt)
    for it in items:
        if it["type"] == "file":
            st2, raw = req(f"/api/v1/repos/labelle/node-utils/contents/{it['path']}?ref={REF}")
            if st2 == 200:
                d = json.loads(raw)
                content = base64.b64decode(d.get("content","")) if d.get("encoding")=="base64" else b""
                fp = os.path.join(OUT, it["path"])
                os.makedirs(os.path.dirname(fp) or OUT, exist_ok=True)
                with open(fp, "wb") as f:
                    f.write(content)
                print("SAVED", it["path"], len(content), "bytes")
        elif it["type"] == "dir":
            fetch_all(it["path"])
    return True

for i in range(60):
    st, txt = listdir()
    if st == 200:
        print(f"[{time.strftime('%T')}] LOCK FREE on attempt {i+1} — fetching tree")
        fetch_all()
        print("DONE")
        sys.exit(0)
    print(f"[{time.strftime('%T')}] attempt {i+1}: status={st} ({txt[:40]})")
    time.sleep(20)
print("EXHAUSTED — repo still locked after all attempts")
sys.exit(1)
