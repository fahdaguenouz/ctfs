#!/usr/bin/env python3
# Forgejo API client for labelle/node-utils via Host header on 10.8.0.100
import sys, json, base64, urllib.request, urllib.error

IP = "10.8.0.100"
HOST = "forgejo.farce.dojo"
USER = "dev-marc"
PW = "D3vM4rc#2024!"
AUTH = "Basic " + base64.b64encode(f"{USER}:{PW}".encode()).decode()

def req(path, method="GET", body=None, ctype="application/json"):
    url = f"http://{IP}{path}"
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Host", HOST)
    r.add_header("Authorization", AUTH)
    if data is not None:
        r.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(r, timeout=25) as resp:
            return resp.status, resp.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")
    except Exception as e:
        return 0, f"ERR {e}"

if __name__ == "__main__":
    method = "GET"; body = None
    args = sys.argv[1:]
    if args and args[0] in ("GET","POST","PATCH","PUT","DELETE"):
        method = args.pop(0)
    path = args[0] if args else "/api/v1/user"
    if len(args) > 1:
        body = json.loads(args[1])
    st, txt = req(path, method, body)
    print("STATUS", st)
    try:
        print(json.dumps(json.loads(txt), indent=2)[:4000])
    except Exception:
        print(txt[:4000])
