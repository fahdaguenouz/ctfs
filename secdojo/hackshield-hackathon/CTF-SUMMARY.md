# HackShield Graduate Hackathon 2026 — CTF Challenge Summary

**Event:** HackShield Graduate Hackathon 2026
**Platform:** VPN-connected lab machines at 10.8.0.100
**Common pattern:** Each machine has a flag at `/home/<user>/local.txt` (some also have `/root/proof.txt`)
**VPN quirk:** MTU black-hole on the tunnel — TCP MSS must be clamped to 1300 via `setsockopt(IPPROTO_TCP, TCP_MAXSEG, 1300)` before connect.

---

## Challenge Overview

| Country | App | Difficulty | Status | Vulns Used |
|---------|-----|-----------|--------|------------|
| Canada | Work OS | Basic | SOLVED | SQLi, bcrypt crack, OS command injection |
| Russia | BeeMed | Basic/Inter | SOLVED | Cookie BAC, LLM guardrail bypass, MD5 crack, n8n credential reuse RCE |
| Argentina | InkDrop | Intermediate | SOLVED (2/2) | Auth bypass, PDF LFI, JWT forge, SSTI RCE, template arbitrary read |
| UAE | Dubai | Intermediate | SOLVED | WebSocket IP tunnel, command injection RCE |
| China | LaBelle | Intermediate | User flag only | Forgejo + Renovate postUpgradeTasks command injection |
| Australia | ShopNest | Intermediate | UNSOLVED | XSS confirmed, admin access not achieved |

---

## 1. Canada — Work OS (SOLVED)

**App:** Node/Express + Socket.IO SPA, SQLite backend, JWT auth (HS256), bcrypt passwords.
**Flag:** `flag_028f0322_0659_4545_807b_e5ce3be34d38` at `/home/local.txt`

### Vulnerability Chain
1. **SQL Injection in chat** — The Socket.IO chat feature had numeric SQLi. Used UNION-based injection to dump the `users` table including bcrypt password hashes.
2. **Bcrypt crack** — Cracked the admin's bcrypt hash to recover the admin password.
3. **OS Command Injection** — Admin panel had a command execution feature. Used it to get RCE as the application user and read the flag.

### Key Techniques
- `UNION SELECT` payloads through Socket.IO chat messages
- `char()` / `hex()` quote-less payloads to bypass input filters
- Mass assignment as an initial foothold

---

## 2. Russia — BeeMed Para-Pharmacy (SOLVED)

**App:** Next.js 15 (App Router) + FastAPI natural-language→SQL agent + n8n 1.116.2 on port 5678, SQLite DB.
**Flag:** `flag_ceebc808_e157_4aa4_bacf_956280dd25bb` at `/home/local.txt`

### Vulnerability Chain
1. **Client-side role cookie (BAC)** — Auth was client-controlled via `beemed_role` cookie. Setting it to `admin` granted admin access server-side.
2. **LLM SQL Agent guardrail bypass** — The FastAPI `/api/agent` endpoint used an LLM to generate SQL from natural language. Bypassed guardrails to make it dump `users.password_hash`.
3. **MD5 crack** — Admin password hash was MD5. Cracked to get `WaDeWaDe1!2@`.
4. **n8n credential reuse** — Same credentials worked on the n8n instance (port 5678).
5. **n8n Execute Command RCE** — n8n's built-in "Execute Command" node gave direct shell access. Read the flag.

### Key Techniques
- Cookie value manipulation (`beemed_role=client` → `beemed_role=admin`)
- LLM prompt injection to bypass SQL query restrictions
- Credential reuse across services

---

## 3. Argentina — InkDrop (SOLVED 2/2)

**App:** Flask + MongoDB + Redis SPA, cloud journal app. Vhost `app.journal.secdojo`. Downloadable Android APK.
**Flag 1 (user):** `flag_a7abaef4_0326_4a17_992d_badeffe4595c` at `/home/local.txt`
**Flag 2 (root):** `flag_e081503a_3add_4a33_aa54_e21d6e6d3151` at `/root/proof.txt`

### Vulnerability Chain (Flag 1 — User)
1. **Auth bypass via `defer_verification=true`** — Registration required email verification, but adding `defer_verification=true` parameter to the signup request bypassed it entirely.
2. **WeasyPrint PDF-export LFI** — The journal export-to-PDF feature used WeasyPrint. Injecting HTML/CSS in journal entries allowed reading local files via PDF rendering.
3. Read `/home/local.txt` through the PDF export.

### Vulnerability Chain (Flag 2 — Root)
4. **JWT forge (DB-role escalation)** — Extracted JWT secret from the app. Forged a token with admin role (from the MongoDB role field) to get admin access.
5. **Jinja2 SSTI RCE** — Admin functionality had a template rendering feature vulnerable to Server-Side Template Injection. Achieved RCE.
6. **ink-deployer template arbitrary read** — The `ink-deployer` service's `template` action allowed arbitrary file reads as root. Read `/root/proof.txt`.

### Key Techniques
- Hidden registration parameter (`defer_verification=true`)
- WeasyPrint PDF rendering exploitation for LFI
- JWT secret extraction and token forging
- Jinja2 SSTI payload for RCE

---

## 4. UAE — Dubai (SOLVED)

**App:** WebSocket service on port 8088, internal Werkzeug app on 10.0.0.8:8080.
**Flag:** `flag_b487c299_d96d_47d3_91fb_cfd39dbf0c9b` at `/home/local.txt` on 10.0.0.8

### Vulnerability Chain
1. **WebSocket IP tunnel** — Port 8088 exposed a WebSocket service that tunneled raw IP packets to an internal network (10.0.0.0/24).
2. **Internal network discovery** — Found Werkzeug debug app on 10.0.0.8:8080 through the tunnel.
3. **Command injection in `/admin?ip=`** — The admin endpoint's `ip` parameter was passed directly to a system command. Injected OS commands.
4. **RCE as root** — Command injection ran as root. Read the flag directly.

### Key Techniques
- WebSocket binary frame handling for IP packet tunneling
- Internal network scanning through the tunnel
- OS command injection (`; cat /home/local.txt`)

---

## 5. China — LaBelle node-utils (User Flag Only)

**App:** Forgejo 17.0.2 (Gitea fork), hosting `labelle/node-utils` with Renovate bot for dependency updates.
**Flag (user):** `flag_225c620b_7467_479a_8404_406269c145cb` at `/home/local.txt`
**Root:** Not completed (lead: `/opt/dev/scripts/healthcheck.py` via planted SSH key)

### Vulnerability Chain (User Flag)
1. **Forgejo raw-endpoint enumeration** — Discovered repo contents and Renovate configuration through Forgejo's raw file API.
2. **Renovate `postUpgradeTasks` command injection** — Renovate bot had `postUpgradeTasks` configured. Created a crafted `renovate.json` that executed arbitrary commands when Renovate processed dependency updates.
3. **RCE as `renovate` user** — The injected command ran as the `renovate` user. Read `/home/local.txt`.

### Key Techniques
- Forgejo API exploration with provided dev credentials (`dev-marc:D3vM4rc#2024!`)
- Renovate bot configuration exploitation
- `postUpgradeTasks` command injection in dependency update pipeline

---

## 6. Australia — ShopNest (UNSOLVED)

**App:** Java/JSP e-commerce (Tomcat 9.0.118) behind nginx. Express/Node.js analytics on vhost `analytics.shopnest.local`. HeadlessChrome bot visits reported URLs.
**Flag:** `/home/<user>/local.txt` — not retrieved
**SSH:** Port 22 open, key-only authentication (no passwords)

### What Was Found
- **Reflected XSS on register.jsp** — GET `username` parameter, injection via `"><script>...</script>`
- **Reflected XSS on analytics /collect** — `ref` parameter, JS string injection
- **Bot visits URLs** — HeadlessChrome/148 visits URLs submitted via /report.jsp within seconds
- **Admin panel at /admin/** — Returns 403 "Admin privileges required" for all users
- **Tomcat 9.0.118** — Vulnerable to CVE-2026-66422 (security-role-ref bypass, affects 9.0.25-9.0.120)
- **Bot is NOT authenticated** — No JSESSIONID, only cart_id cookie

### What Was Tested and Failed
- SQL injection, NoSQL injection on login (all failed)
- Mass assignment on registration (always creates "user" type)
- 60+ admin sub-path brute force (all 404)
- Path traversal on /static/, /static/img/, analytics, product.jsp (all blocked)
- Cookie/header manipulation for admin access (all 403)
- Bot login + admin access (bot logs in but still 403 — not IP-based)
- Relay server redirect to localhost (bot closes before redirect page JS executes)
- Chrome PNA blocks XHR from bot to 127.0.0.1
- Backup files, .git, hidden static files (all 404)
- CDP ports, internal port scan, SSRF (all dead)

### Likely Solution (Hypothesis)
The user hinted: XSS is the entry point, the trick is "simple", and an SSH key exists somewhere.
Most likely path: CVE-2026-66422 role-ref bypass or an undiscovered path traversal/endpoint that exposes the SSH private key. With the key, SSH to 10.8.0.100 and read `/home/<user>/local.txt`.

---

## Common Patterns Across Challenges

1. **Flag location**: Always `/home/local.txt` or `/home/<user>/local.txt`
2. **VPN MTU issue**: TCP MSS clamp to 1300 needed for all challenges
3. **Multiple service chains**: Each challenge requires chaining 2-4 vulnerabilities
4. **Credential reuse/cracking**: Password hashes (bcrypt, MD5) often need cracking
5. **Simple tricks as pivots**: Each challenge has one "aha moment" (cookie flip, hidden param, injection point)
6. **Standard ports**: SSH (22) + HTTP (80) are always present; occasional extra services (n8n:5678, WS:8088)

## Lessons Learned

- **Start simple**: The Australia challenge showed that overthinking wastes time. Try simple bypasses first (cookies, params, case tricks) before complex multi-step chains.
- **Read page source carefully**: Hidden parameters (Argentina's `defer_verification`) and client-side auth (Russia's cookie role) are easy to miss.
- **Check all services**: Credential reuse between services (Russia: app→n8n) is a common chain link.
- **LFI through rendering**: PDF/template engines (WeasyPrint, Jinja2) are powerful file-read primitives.
- **Bot-based XSS**: When a bot visits URLs, the attack surface depends heavily on what the bot can access (cookies, origins, network).
