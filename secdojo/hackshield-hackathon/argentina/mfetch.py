#!/usr/bin/env python3
"""MSS-clamped HTTP client — the real fix for the Argentina VPN MTU black-hole.
Path MTU is ~1380 but the interface is 1500, so the server's full-size segments
get dropped. We lower the client's advertised MSS via TCP_MAXSEG (no privilege
needed), so the server never sends an oversized segment. Full reads just work.

Usage:
  mfetch.py METHOD /path [--host VHOST] [--out FILE] [--data STR]
            [--ctype CT] [--header 'K: V']... [--auth u:p] [--bearer TOKEN]
"""
import sys, socket, base64, argparse

IP = "10.8.0.100"; MSS = 1300

def http(method, path, host, headers, body=None, timeout=60):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_MAXSEG, MSS)
    except OSError:
        pass
    s.settimeout(timeout)
    s.connect((IP, 80))
    lines = [f"{method} {path} HTTP/1.1", f"Host: {host}", "User-Agent: curl/8",
             "Accept: */*", "Connection: close"]
    for k, v in headers.items():
        lines.append(f"{k}: {v}")
    if body is not None:
        lines.append(f"Content-Length: {len(body)}")
    raw = ("\r\n".join(lines) + "\r\n\r\n").encode()
    if body is not None:
        raw += body if isinstance(body, bytes) else body.encode()
    s.sendall(raw)
    data = b""
    while True:
        try:
            c = s.recv(65535)
            if not c: break
            data += c
        except socket.timeout:
            break
    s.close()
    head, _, bd = data.partition(b"\r\n\r\n")
    # de-chunk
    htxt = head.decode(errors="replace")
    if "transfer-encoding: chunked" in htxt.lower():
        out = b""; rest = bd
        while rest:
            ln, _, rest = rest.partition(b"\r\n")
            try: n = int(ln.strip(), 16)
            except ValueError: break
            if n == 0: break
            out += rest[:n]; rest = rest[n+2:]
        bd = out
    return htxt, bd

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("method"); ap.add_argument("path")
    ap.add_argument("--host", default="10.8.0.100")
    ap.add_argument("--out"); ap.add_argument("--data")
    ap.add_argument("--ctype", default="application/json")
    ap.add_argument("--header", action="append", default=[])
    ap.add_argument("--auth"); ap.add_argument("--bearer")
    ap.add_argument("--showhead", action="store_true")
    a = ap.parse_args()
    headers = {}
    for h in a.header:
        k, _, v = h.partition(":"); headers[k.strip()] = v.strip()
    if a.auth:
        headers["Authorization"] = "Basic " + base64.b64encode(a.auth.encode()).decode()
    if a.bearer:
        headers["Authorization"] = "Bearer " + a.bearer
    if a.data is not None:
        headers["Content-Type"] = a.ctype
    head, body = http(a.method.upper(), a.path, a.host, headers, a.data)
    status = head.splitlines()[0] if head else "(no response)"
    sys.stderr.write(f"[{status}] {len(body)} bytes\n")
    if a.showhead:
        sys.stderr.write(head + "\n")
    if a.out:
        open(a.out, "wb").write(body); sys.stderr.write(f"saved -> {a.out}\n")
    else:
        sys.stdout.buffer.write(body)

if __name__ == "__main__":
    main()
