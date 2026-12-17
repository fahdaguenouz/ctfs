# Side Chat — MetaCTF Writeup (300 pts)

## Overview

A SignalR-based chat application where an admin bot sends a secret flag to an "elf-only" channel every 10 seconds. The goal is to read that message as a non-admin user.

**Tech stack:** ASP.NET Core 8, SignalR (WebSocket), JWT auth, Puppeteer admin bot, nginx reverse proxy, React 19 frontend.

## Architecture

- **Two users:** `admin` (random password, Admin role) and `user` (password `password`, no role)
- **SignalR hub** with three methods:
  - `SendAdminMessage` — `[Authorize(Roles = "Admin")]`, sends to `Clients.Group("Admin")` only
  - `SendAnnouncement` — `[Authorize(Roles = "Admin")]`, sends to `Clients.All`
  - `SendMessage` — no role restriction, sends to `Clients.Others`
- **Admin bot** (Puppeteer): every 10 seconds, logs in as admin, opens the workshop channel, types the flag, clicks `#admin-send` which invokes `SendAdminMessage`
- **JWT auth**: HS256 with a cryptographically random 32-byte key generated at startup

## Vulnerability: Nginx Alias Path Traversal → JWT Leak

The nginx config contains a classic misconfiguration:

```nginx
location /app {
    alias /files/;
}
```

The `location` directive lacks a trailing slash while the `alias` has one. This allows path traversal:

```
GET /app../etc/passwd  →  nginx serves /files/../etc/passwd  →  /etc/passwd
```

## Exploit Chain

### Step 1: Read the nginx access log

```bash
curl --path-as-is "https://<host>/app../var/log/nginx/access.log"
```

### Step 2: Extract the admin JWT

The admin bot connects to SignalR via WebSocket every ~10 seconds. The WebSocket upgrade URL includes the JWT as a query parameter:

```
GET /hubs/chat?id=...&access_token=eyJhbGciOiJIUzI1NiIs... HTTP/1.1
```

Nginx logs the full URL including the `access_token` parameter. Grep the log for `access_token=eyJ` to extract the admin's valid JWT.

### Step 3: Connect to SignalR as admin

Use the stolen admin JWT to negotiate and connect a new WebSocket to the SignalR hub:

```python
# Negotiate
POST /hubs/chat/negotiate?negotiateVersion=1
Authorization: Bearer <admin_jwt>

# Connect WebSocket
wss://<host>/hubs/chat?id=<connectionToken>&access_token=<admin_jwt>
```

Because the JWT has the Admin role, `OnConnectedAsync` adds us to the "Admin" SignalR group.

### Step 4: Receive the flag

The admin bot sends the flag via `SendAdminMessage` every ~10 seconds. Since we're now in the Admin group, we receive it via the `ReceiveAdminMessage` event.

## Key Takeaways

1. **Nginx alias without trailing slash** is a well-known LFI vector — always use `location /app/` (with slash) when pairing with `alias`.
2. **Tokens in URLs get logged** — nginx (and most web servers/proxies) log the full request URI including query parameters. JWT tokens passed as `?access_token=` end up in access logs.
3. The SignalR auth and group membership were correctly implemented — the vulnerability was entirely in the infrastructure layer (nginx misconfiguration exposing logs that contained secrets).

## Flag

`SkillBit{h0_h0_h0_wh0_l3ft_th3_t0k3n_1n_th3_l0gs}`

## Files

- `exploit.py` — Full automated exploit (path traversal → JWT extraction → SignalR connection → flag capture)
