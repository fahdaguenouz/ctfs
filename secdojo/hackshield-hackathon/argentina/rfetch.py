#!/usr/bin/env python3
"""Range-chunk HTTP fetcher — workaround for the Argentina VPN MTU black-hole.
Large responses from 10.8.0.100 stall (path MTU ~<1400), but small responses
pass, so pull any URL in ~900-byte Range slices and reassemble.

Usage:
  rfetch.py GET /path [--host VHOST] [--out FILE]
  rfetch.py POST /path --data '{"x":1}' [--ctype application/json] [--host VHOST]
  rfetch.py HEAD /path
Headers: repeat --header 'K: V'. Auth: --auth user:pass (Basic).
POST/PUT bodies are sent whole (request is usually small); only the RESPONSE
is range-pulled for GET. For POST we read the response normally (small).
"""
import sys, socket, base64, argparse, time

IP = "10.8.0.100"

def raw_http(method, path, host, headers, body=None, timeout=25):
    s = socket.socket(); s.settimeout(timeout)
    s.connect((IP, 80))
    hdr = [f"{method} {path} HTTP/1.1", f"Host: {host}", "User-Agent: curl/8",
           "Accept: */*", "Connection: close"]
    for k, v in headers.items():
        hdr.append(f"{k}: {v}")
    if body is not None:
        hdr.append(f"Content-Length: {len(body)}")
    raw = ("\r\n".join(hdr) + "\r\n\r\n").encode()
    if body is not None:
        raw += body if isinstance(body, bytes) else body.encode()
    s.sendall(raw)
    data = b""
    while True:
        try:
            c = s.recv(4096)
            if not c: break
            data += c
        except socket.timeout:
            break
    s.close()
    head, _, bd = data.partition(b"\r\n\r\n")
    return head.decode(errors="replace"), bd

def get_len(path, host, headers):
    head, _ = raw_http("HEAD", path, host, headers)
    cl = None
    for line in head.splitlines():
        if line.lower().startswith("content-length:"):
            cl = int(line.split(":",1)[1].strip())
    status = head.splitlines()[0] if head else ""
    return status, cl, head

def range_get(path, host, headers, chunk=900):
    status, cl, head = get_len(path, host, headers)
    if cl is None:
        # fall back: try a single small ranged read then give up
        h = dict(headers); h["Range"] = f"bytes=0-{chunk-1}"
        _, bd = raw_http("GET", path, host, h)
        return status, head, bd
    out = b""
    off = 0
    while off < cl:
        end = min(off + chunk - 1, cl - 1)
        h = dict(headers); h["Range"] = f"bytes={off}-{end}"
        for _ in range(4):
            _, bd = raw_http("GET", path, host, h)
            if bd:
                break
            time.sleep(0.3)
        out += bd
        off = end + 1
    return status, head, out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("method")
    ap.add_argument("path")
    ap.add_argument("--host", default="10.8.0.100")
    ap.add_argument("--out")
    ap.add_argument("--data")
    ap.add_argument("--ctype", default="application/json")
    ap.add_argument("--header", action="append", default=[])
    ap.add_argument("--auth")
    ap.add_argument("--chunk", type=int, default=900)
    a = ap.parse_args()
    headers = {}
    for h in a.header:
        k, _, v = h.partition(":")
        headers[k.strip()] = v.strip()
    if a.auth:
        headers["Authorization"] = "Basic " + base64.b64encode(a.auth.encode()).decode()
    if a.method.upper() == "GET":
        status, head, body = range_get(a.path, a.host, headers, a.chunk)
    elif a.method.upper() == "HEAD":
        status, cl, head = get_len(a.path, a.host, headers); body = b""
    else:
        if a.data is not None:
            headers["Content-Type"] = a.ctype
        head, body = raw_http(a.method.upper(), a.path, a.host, headers, a.data)
        status = head.splitlines()[0] if head else ""
    sys.stderr.write(f"[{status}] {len(body)} bytes\n")
    if a.out:
        open(a.out, "wb").write(body)
        sys.stderr.write(f"saved -> {a.out}\n")
    else:
        sys.stdout.buffer.write(body)

if __name__ == "__main__":
    main()
