# UAE CTF — "dubai" (HackShield Graduate Hackathon 2026)

**Category:** Offensive | **Difficulty:** Intermediate | **Machine:** sydney → dubai  
**Target:** 10.8.0.100 | **Flag:** 1 home flag | **Status:** SOLVED

## TL;DR

WebSocket IP tunnel on port 8088 → raw IP packets reach internal network 10.0.0.0/24 → discover Werkzeug app on 10.0.0.8:8080 → command injection in `/admin?ip=` parameter → RCE as root → read flag.

## Flag

```
flag_b487c299_d96d_47d3_91fb_cfd39dbf0c9b
```
Found at `/home/local.txt` on 10.0.0.8.

---

## Detailed Walkthrough

### Step 1 — External Reconnaissance

Port scan through the VPN (with TCP MSS clamped to 1300 to avoid MTU black-hole):

| Port | Service | Notes |
|------|---------|-------|
| 21   | vsFTPd 3.0.5 | No anonymous login, no weak creds |
| 22   | OpenSSH 8.9p1 Ubuntu | Standard SSH, no quick wins |
| 8088 | Go HTTP server | Single endpoint: `/link` |

Port 8088 is the interesting one. A plain HTTP GET to `/link` returns:

```
Failed to assign the X-Username header
```

Adding `?username=anything` and upgrading to WebSocket succeeds:

```
ws://10.8.0.100:8088/link?username=admin
```

The server responds with a JSON welcome message:

```json
{"Message": "Welcome to WSVPN: Host Details on http://10.0.0.8"}
```

### Step 2 — Understanding the WebSocket VPN

This is an **IP-over-WebSocket tunnel**: the WebSocket carries raw IP packets as binary frames. Any IP packet we send is forwarded into the internal 10.0.0.0/24 network, and responses come back the same way.

To use this, I built a custom Python client ([ws_tunnel.py](ws_tunnel.py)) that:
1. Constructs raw IP + TCP headers from scratch (checksums, sequence numbers, etc.)
2. Performs a full TCP three-way handshake through the tunnel
3. Sends HTTP requests and reassembles fragmented responses
4. Handles WebSocket frame splitting (the tunnel splits large IP packets across multiple WS frames)

**Key technical gotcha:** The VPN has MTU constraints. TCP connections that negotiate a large MSS will stall because large segments get silently dropped. The fix is to clamp MSS to 1300 bytes using `setsockopt(IPPROTO_TCP, TCP_MAXSEG, 1300)` before connecting. This was solved project-wide with [france/mss_forward.py](../france/mss_forward.py), a local TCP port forwarder that applies the MSS clamp transparently.

### Step 3 — Internal Host Discovery

Sent an ICMP echo through the tunnel to `10.0.0.8` — host is alive.

Port scan through the tunnel found only **port 8080** open (despite the welcome message mentioning port 80). The service identifies as **Werkzeug/3.0.4 (Python 3.12.6)** — a Flask/Python web app.

### Step 4 — Internal Web Application

The internal app requires an `X-Username` header on every request (without it → 403 Forbidden). Any value works.

Endpoint enumeration:

| Endpoint | Response |
|----------|----------|
| `GET /` | "Welcome To The Administrator Page" |
| `GET /api` | `{"message": "This is an API used to check the local machine availability"}` |
| `GET /admin` | 400: "No IP address provided!" |
| `GET /admin?ip=127.0.0.1` | Executes `ping -c 2 127.0.0.1` and returns output |

The `/admin?ip=` endpoint runs `ping` on user input — classic command injection vector.

### Step 5 — Command Injection → RCE

The `ip` parameter is passed directly to a shell command with no sanitization. Multiple injection characters work:

```
GET /admin?ip=127.0.0.1|id
```
```
uid=0(root) gid=0(root) groups=0(root),1(bin),2(daemon),3(sys),4(adm),6(disk),10(wheel),11(floppy),20(dialout),26(tape),27(video)
```

Running as **root** inside a Docker container (Alpine Linux, BusyBox utilities).

### Step 6 — Capture the Flag

```
GET /admin?ip=127.0.0.1|cat+/home/local.txt
```
```
flag_b487c299_d96d_47d3_91fb_cfd39dbf0c9b
```

---

## Attack Chain Summary

```
VPN (10.8.0.100)
  │
  ├─ Port 8088: Go WS server
  │   └─ /link?username=X → WebSocket IP tunnel
  │
  └─ Internal network: 10.0.0.0/24
      │
      └─ 10.0.0.8:8080 (Werkzeug/Python)
          ├─ GET /         → "Administrator Page"
          ├─ GET /api      → API description
          └─ GET /admin?ip=127.0.0.1|COMMAND
              └─ OS command injection (root)
                  └─ cat /home/local.txt → FLAG
```

## Tools Built

- **[ws_tunnel.py](ws_tunnel.py)** — Raw IP-over-WebSocket tunnel client. Builds IP/TCP headers, handles 3-way handshake, reassembles fragmented responses across WS frames.
- **[tunnel_http.py](tunnel_http.py)** — Higher-level HTTP client on top of the tunnel. Handles endpoint enumeration and request/response parsing through the WS VPN.

## Lessons Learned

1. **WebSocket tunnels can carry anything** — the protocol just frames bytes. This one carried full IP packets, turning a WebSocket endpoint into a VPN.
2. **MTU/MSS matters** — TCP over tunnels that impose size limits will silently drop segments. Clamping MSS before `connect()` is the reliable fix (not setting interface MTU, which doesn't always propagate).
3. **Welcome messages can mislead** — the banner said "http://10.0.0.8" (port 80), but the actual service was on port 8080. Always scan rather than trust hints.
4. **Internal services assume safety** — the internal Werkzeug app had zero input sanitization and ran as root. Classic "it's behind a firewall so it's fine" antipattern.
