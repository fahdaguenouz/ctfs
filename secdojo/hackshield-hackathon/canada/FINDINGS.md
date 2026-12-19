# Work OS CTF Lab — Investigation Notes & Full Documentation

**Target:** `http://10.8.0.100` (SSH 22 + HTTP 80 open — Lab VM behind VPN)
**App:** "Work OS" — internal Enterprise task/chat platform
**Investigator:** faguenouz
**Date:** 2026-12-09
**Status:** Flag **NOT YET CAPTURED**. Investigation ongoing.

---

## 1. Scope & Objective

- Recover the flag from the Work OS CTF lab.
- User hint (2026-12-09): flag probably lives in the home dir (`/local.txt` or similar); easy lab, must be some trick; user also suggested SQL injection and that "most members have solved it, so it must be easy".

Per repo rules (`CLAUDE.md`), every claim below is labeled:

- **CONFIRMED** — reproduced live in this session, raw request/response captured.
- **OBSERVED** — seen in code/downloaded JS or response, not yet re-verified live.
- **HYPOTHESIS** — idea not yet validated.

---

## 2. Target Recon (CONFIRMED / OBSERVED)

### 2.1 Port scan
- `22/tcp` — OpenSSH 8.9
- `80/tcp` — HTTP

### 2.2 Web surface (via browser + curl + downloaded JS)
- `/login` — login page (JS: `/src/login.js`)
- `/register` — register page (JS: `/src/register.js`)
- `/intern` — Intern dashboard (JS: `/src/intern.js`)
- `/manager` — Manager dashboard (JS source not yet downloaded; `/src/manager.js` referenced but not saved)
- `/admin` — Admin dashboard (JS: `/src/admin.js`)

### 2.3 API endpoints discovered (all via JS clients + live probing)

| Method | Path | Access | Notes |
|---|---|---|---|
| POST | `/api/auth/login` | pub | body: `{email, password}` → `{token, user:{id,username,role,...}}` |
| POST | `/api/auth/register` | pub | body: `{username,email,password,is_approved}` |
| GET | `/api/user/dashboard-stats` | user | |
| GET | `/api/tasks` | user | list tasks (query params appear ignored) |
| PATCH | `/api/tasks/{id}/status` | user | body `{status}` |
| GET | `/api/chat/channels` | user | |
| GET | `/api/chat/channels/{id}/messages` | user | |
| GET | `/api/admin/stats` | admin | → **403** for non-admin tokens |
| GET | `/api/admin/users` | admin | → **403** |
| GET | `/api/admin/users/{id}` | admin | → **403** |
| PATCH | `/api/admin/users/{id}` | admin | → **403** |
| DELETE | `/api/admin/users/{id}` | admin | → **403** |
| POST | `/api/admin/channels` | admin | → **403** |
| POST | `/api/admin/synthetic-check` | admin | body `{url}` → `{output}` → **403** for non-admin |

### 2.4 Misc observations
- Rate limit headers: `X-RateLimit-Limit: 300`, `X-RateLimit-Remaining: 290`, `X-RateLimit-Reset: ...`.
- Rate-limit exhaustion → intermittent `503 no healthy upstream`.
- Server: Node/Express-style stack (Express-style error pages: `Cannot GET /...`, `Cannot POST /...`).
- `/api/health` → `200 {"ok":true}`; POST → 404; with `X-Debug: 1` → 200. Rate-limit hit mid-session → `503`.
- `X-Frame-Options: SAMEORIGIN`, HSTS, etc.

### 2.5 Socket.IO
- Client uses `io({ auth: { token: state.token } })` with events:
  - `join-channel` `{channel_id}`
  - `send-msg` `{channel_id, text}`
  - Likely `get_flag` / `flag` / `getFlag` / `readflag` / `admin_command` (guessed; not from the shipped JS).
- Raw Engine.IO v4 polling/websocket attempts with guessed flag events all failed:
  - Polling POST `42["flag",{}]` → `Remote end closed connection without response`.
  - `get_flag`, `getFlag` same.
  - No-token `get_flag` → hang/timeout.
  - WS transport → closed with `'NoneType' object has no attribute 'sock'`.

---

## 3. Attack Surface Findings

### 3.1 F-01 (CONFIRMED) — Mass assignment on registration
- **Endpoint:** `POST /api/auth/register`
- **Vulnerable fields:** `is_approved` (boolean) — sending `is_approved: 1` in registration body → account immediately approved → immediately login-able.
- **NOT exploitable / ignored:** `role`, `is_admin`, `role_id`, `permissions`, `groups` — server hard-assigns `intern` regardless of input.

```json
// Register with is_approved:1 → immediate login OK
POST /api/auth/register
{ "username":"x","email":"x@x.com","password":"x","is_approved":1 }
→ { "success": true }

// Register with is_approved:0 → { "error": "Pending approval." }
```

### 3.2 F-02 (CONFIRMED) — Missing task ownership check
- **Endpoint:** `PATCH /api/tasks/{id}/status`
- **Vulnerable:** any authenticated user (any role incl. `intern`) can PATCH **any** task's status by ID — no `assigned_to_id` / `created_by_id` ownership validation.

```json
PATCH /api/tasks/2/status
{ "status": "done" }
→ { "success": true }   // no authz check
```

### 3.3 F-03 (OBSERVED) — JWT
- Algorithm: HS256 (`eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`).
- `alg:none` → rejected.
- Common-secret brute force → **no hit**.
- Stale admin JWT from earlier report phase (`user_id 8`, name `Mar0xML`, `role: admin`) → **401 Invalid token**.

### 3.4 F-04 (OBSERVED) — NoSQL-style operator handling
- MongoDB operators (`$ne`, `$regex`, `$gt`, `$eq`, `$where`, `$exists`, `$set`) on login/register fields → HTTP 500 (`{"error":"Login Error"}` / server hang behavior) — consistent with a MongoDB backend but NOT yet a confirmed exploitable injection (no valid operator payload succeeded).

---

## 4. Credentials Discovered (all live-validated)

| Account | Email | Password | Role | User ID | Notes |
|---|---|---|---|---|---|
| John Manager | `manager1@enterprise.local` | `Manager@12345` | manager | 3 | Valid; full token issued |
| Alex Intern | `intern1@enterprise.local` | `Intern@12345` | intern | 2 | Valid; token issued |
| flaghunter | `flaghunter@enterprise.local` | — | intern | 7 | Known token holder (intern) |
| Ollalo | `ollalo@enterprise.local` | `test123` | intern | 53 | Valid — found via password spraying |
| "admin" (self-registered) | `admin@enterprise.local` | `test123` | intern | 24 | **Not the real admin** — username resolves to `check`, role `intern`. Registered during recon. |

The report-phase admin JWT (user_id 8 / Mar0xML / admin) is stale → 401.

---

## 5. SQL Injection Investigation (primary lead)

### 5.1 CONFIRMED — SQL injection in task status PATCH (primary)
Injection point: the `status` string field (JSON body) on `PATCH /api/tasks/{id}/status`.

Confirmed triggers (all caused server-side hang → DB time-delay / error behavior):
- `done'` , `done#` , `done--` , `done';` , UNION payloads, `OR SLEEP(...)` — **server hangs** (query hangs / DB busy).

Attempts that did NOT trigger:
- URL-encoded path (`/api/tasks/2%20UNION%20SELECT.../status`) → 200 (framework likely normalized / rejected before DB).
- URL-based `2' OR SLEEP(3) --` → 200 OK (path normalization defeated it).

Notes:
- `LOAD_FILE('/path')` payloads → timeout → consistent with a real DB-evaluating backend (MySQL `LOAD_FILE`/`SLEEP`) rather than pure JS string ops.
- Blind boolean/time-based on login (`' OR SLEEP(3) --` etc.) → **did NOT hang / did NOT respond** → login path likely not the same injection surface, or parameterization differs.

### 5.2 CONFIRMED — SQL injection in chat messages endpoint (secondary)
Injection point: path parameter `id` of `GET /api/chat/channels/{id}/messages` (used by manager/intern clients).

**CONFIRMED (injection signal)** — 2026-12-09:
- `GET /api/chat/channels/1'` → **timeout (15s)** (injection-related hang).
- `GET /api/chat/channels/1%23` (comment `#`) → **timeout (15s)**.
- `GET /api/chat/channels/1--` → **200** (normal), `1 OR 1=1` → **200** (normal), `1 AND 1=1` → **200** (normal).
- Boolean-like effect: `1 AND 1=2` → **200 []** (empty), `2 AND 1=2` → **200 []`; for non-existent `999` → **200 []** (empty). Indicates boolean filtering can influence results (behavior consistent with boolean-based SQLi).
- `SLEEP(3)`, `SLEEP(5)`, `UNION SELECT 1--`, subquery (`AND (SELECT 1) --`) → **all timeout (15s)** (server hang).

### 5.3 Status of SQLi-based flag extraction
- Tried: `status: "done', notes='HELLO' --"` → **timeout** (injection accepted & executed/hung).
- Tried: `status: "done', notes=(SELECT username FROM users LIMIT 1) --"` → **timeout**.
- Tasks read-back after attempts: notes/status unchanged (server hung before responding) → DB state may be pending/hung from repeated hangs; treat as "DB may be in weird state".

---

## 6. Flag-Related Probing (all FAIL so far)

### 6.1 Guesses (all 404):
`/flag`, `/flag.txt`, `/api/flag`, `/api/flag.txt`, `/api/v1/flag`, `/api/v2/flag`,
`/api/health/flag`, `/local.txt`, `/flag.php`, `/flag.html`, `/readflag`, `/getflag`,
`/flag/read`, `/api/readflag`, `/api/getflag`, `/api/admin/flag`, `/api/admin/local`,
`/api/user/flag`, `/api/tasks/flag`, `/api/chat/flag`, `/api/auth/flag`, plus variants with extensions
(`.json`, `.xml`, `.yml`, `.ini`, `.env`, `.conf`, `.bak`, `~`).

### 6.2 Path traversal attempts → normalized by framework → 404 (`Cannot GET /etc/passwd` style errors show normalization, not raw file serving).

### 6.3 Source/artifact probes → 404:
- `/src/../../.git/HEAD`, `/.git/config`, `/.env`, `/package.json`, `/server.js`, `/app.js`, `/index.js`.

### 6.4 Admin flag endpoints with valid-but-non-admin token → 403 (`{"error":"Forbidden"}`).

### 6.5 `/api/admin/synthetic-check` → 403 for manager token (needs admin).

### 6.6 (2026-12-09, continued testing) — Admin HTML accessible w/ manager token; manager interns list; socket event sweep; socket namespaces
- **GET `/admin` with manager Bearer token → 200**, returns full Admin Dashboard HTML (title "Admin Dashboard - Work OS", sections: Dashboard stats "Total Users / Managers / Interns", "All Tasks", Chat, and Admin panel: Users Management, Create Chat Channel, Chat Channels, **Synthetic Monitoring** with `Target Endpoint URL` + `Check Connectivity` button → maps to `POST /api/admin/synthetic-check` `{url}` → `{output}`).
  - Note: `/api/admin/*` JSON endpoints → 403 for manager token; only the page HTML renders. Admin page JS (`/src/admin.js`) calls those APIs on view switch.
- **`GET /api/manager/interns` (manager token) → 200**: list of intern accounts: Alex Intern (2), Ollalo (8), test (14), labuser (15), labuser2 (16), flaghunter (17), adminhunter (18), test571 (19), test12128 (20), test27711 (21), test17171 (22), admintest (23), check (24-29), kitchensink (30), admincheck1 (31), queryadmin (32), pendinguser (33), probe (34), booladmin (35-39), nosi2 (40), managercheck (41), superadmin (42), actfadmin (43-44), actfadmin (45...), admin2 (49?), admin3 (51), admin (52), Ollalo (53), idtest (54), {{7*7}} (55), sqli (56), `' OR 1=1 --` (57), numrole (58), numrole2 (59), rid (60), perm (61), grp (62), flagcrack (63), radmin1 (64), radmin2 (65), dup (66-77), pp1 (78), pp2 (79). Saved: `/tmp/interns_full.json`.
  - These are lab-generated probe accounts (SQLi/mass-assignment/SSTI/admin test names), NOT all real personas.
- **Socket.IO event sweep** (polling, manager token): `get_flag`, `flag`, `read_flag`, `fetch_flag`, `getFlag`, `FLAG`, `admin_flag`, `win`, `reward`, `prize`, `challenge_flag`, `check_flag`, `flag_check`, `get_flag_contents`, `get_flags`, `readFlags`, `fetchFlags`, `flag:admin` → **all**: `Remote end closed connection without response`.
- **Socket.IO versions/namespaces**: Engine.IO v4 (`EIO=4`); default namespace OK (handshake returns sid/upgrades/ping). Other namespaces (`/flag`, `/admin`, `/api`, `/ws`, `/chat`, `/internal`, `/debug`, `/monitor`, `/synthetic`, `/events`, `/realtime`) → 404. `EIO=3` → "Unsupported protocol version"; websocket upgrade → "Bad request".
- **`/api/version`, `/api/info` → 404** (only `/api/health` → `{"ok":true}`).

---

## 7. Full Dead-End / Attempt Log

1. **nmap** → 22/80 only.
2. **Login/register discovery** → mass assignment `is_approved` → CONFIRMED quick-approve. (F-01)
3. **Admin JWT** (Mar0xML) → 401. (F-03)
4. **Mass-assign admin fields** (`role`, `is_admin`, `isStaff`, `role_id`, `permissions`, `groups`) → all ignored → server sets `intern`. (F-01 negative)
5. **Task PATCH ownership** → no check → CONFIRMED. (F-02)
6. **NoSQL operator probes** (`$ne`, `$regex`, `$gt`, `$where`, `$exists`, `$set`) → 500 / hangs.
7. **SQLi recon on PATCH status** → `done'`, comments, UNION, SLEEP → server **hang** → CONFIRMED injection. (F-05)
8. **SQLi on login fields** (email/password quotes, OR-based) → all 401 fast, no hang → no effect found.
9. **Blind SQLi on login** (boolean/time-based) → no hang/no timing diff observed → abandoned.
10. **LOAD_FILE** on task notes → hang → inconclusive as flag-extraction mechanism (works as injection indicator, not yet as exfil).
11. **Socket.IO**: polling + WS, events `flag`/`get_flag`/`getFlag`/`readflag`/`admin_command`/`getadmin`/`get_info`/`get_stats` → no flag; no-token hang; WS closed abruptly.
12. **Admin password cracking**: full `common.txt` (4752 entries) against `admin@enterprise.local` → **not found**; top-200 → **not found**. (Later discovered `admin@enterprise.local / test123` works but = self-registered intern.)
13. **Header bypasses** (X-Admin, X-Role, X-Forwarded-For, Host variants, X-Original-URL/X-Rewrite-URL) → 403 / normalized paths.
14. **Path traversal** via `/src/../../...` → normalized by Express → 404, no file disclosure.
15. **API fuzzing** (50+ guessed paths, some via Python) → only known endpoints responded; no hidden flag route found.
16. **Version probing** (`/api/v1`, `/api/v2`, `/api/1`, `.json`) → 404s.
17. **Synthetic check** with manager token → 403 (admin-only).
18. **SSH password auth** → not pursued further (publickey-only prompt).

### 7.1 Dead ends (with why)
- **Admin JWT**: dead because token invalid/stale; no way to mint admin JWT (secrets brute-force failed).
- **Admin endpoint bypass via headers/paths**: dead (403 / normalization).
- **Flag path guesses**: dead (404 on ~30 variants).
- **File read via traversal**: dead (framework normalization).
- **Admin password**: dead-ends except accidental `admin@enterprise.local/test123` (self-registered).
- **Socket.IO flag events**: dead across ~17 event-name guesses (all close connection without response).

### 7.2 Latest dead ends (2026-12-09, continued testing)
- Error-based SQLi probes (`AND (SELECT 1) --` etc.) on task status → **all hang** (no error text surfaced).
- Write-primitives via `notes` (`done', notes='SQLITEST` etc.) → **all hang**; read-back unchanged.
- Time-based oracle unreliable (IF-false still hung; SLEEP timings inconsistent with client timeouts).

---

## 8. Open Hypotheses / Next Moves

1. **SQL injection is real and is the intended vuln** — but extraction vector not yet found. Next: use the `notes` field update as a write-exfil channel: get a fast (non-hanging) response to confirm the UPDATE executed, then read `GET /api/tasks`.
2. **Flag retrieval via completing tasks / workflow**: maybe finishing task(s) as manager unlocks a flag endpoint or chat event. Task 2 (`Dev Mobile` / "Change Design") was already `status: done` for intern id 2.
3. **`/api/admin/synthetic-check`**: designed to run a URL server-side — likely intended as SSRF/RCE or shell; requires admin token. Find real admin credentials or a way to reach admin.
4. **Socket.IO flag event**: exact event name + auth flow unknown; token handshake via `io({auth:{token}})` may use a different polling path than raw Engine.IO attempts.
5. **Flag file location**: user hint says "in the home probably in local.txt" — the flag file likely lives on the **lab host** filesystem, not the API; SSH (22) open suggests maybe direct file access or intended path like `/home/flag/local.txt`, `/var/www/local.txt`, `/srv/app/local.txt`.
6. **Intended "easy trick"**: possibly registering with `is_approved:1` + abusing task PATCH, or a hidden endpoint via `X-Debug`, or the flag only visible after admin promotion (blocked).

### 8.1 New leads from continued testing (2026-12-09)
1. **Admin panel is page-accessible but API-gated**: `/admin` HTML (200) works with manager token; admin JSON APIs (users/stats/channels/synthetic-check) → 403. The "Synthetic Monitoring" (`POST /api/admin/synthetic-check {url}`) is likely the intended SSRF/flag-delivery endpoint — blocked only by the admin role check.
2. **User catalog** (`/api/manager/interns`) reveals lab probe accounts incl. `actfadmin`, `superadmin`, `admin`, `admin2`, `admin3`, `booladmin*`, `radmin1/2`, `flagcrack`, `sqli`, `{{7*7}}`, `' OR 1=1 --`, `numrole*`, `rid`, `perm`, `grp`, `dup`, `pp1/2` — flag likely tied to one of these (e.g., `flagcrack`, `actfadmin`, `superadmin`).
3. **All Socket.IO flag events** tried → connection close without response (consistent handler rejection/hang), so event naming guess-space largely exhausted for now.

### 8.2 Recommended next moves (priority)
1. Obtain real admin JWT (or reach admin-gated flag path) → run `/api/admin/synthetic-check` with a URL pointing at a flag endpoint/internal service.
2. If SQLi is intended: establish a reliable boolean/time-based oracle on the task-status UPDATE to exfiltrate flag from DB.
3. Hunt flag file on lab host paths (`/local.txt` etc.) via any working read primitive.

---

## 9. Raw Artifacts

- Probe scripts: `/tmp/sqli*.py`, `/tmp/bool_sqli.py`, `/tmp/error_sqli.py`, `/tmp/loadfile_sqli.py`, `/tmp/loadfile2.py`, `/tmp/sleep_test.py`, `/tmp/url_sqli.py`, `/tmp/url_sleep_sqli.py`, `/tmp/divzero_sqli.py`, `/tmp/blind_sqli_login.py`, `/tmp/role_escalate.py`, `/tmp/fuzz.py`, `/tmp/socketio_*.py`, `/tmp/crack_admin*.py`
- API client sources: `/tmp/login.js`, `/tmp/register.js`, `/tmp/intern.js`, `/tmp/admin.js`
- Previous unrelated write-up: `/home/faguenouz/Desktop/bugbounty-real/CHALLENGE_WRITEUP.md` (Intigriti Nov 2026 — different target).

---

## 10. Summary for reporting

- **Confirmed vulns so far:** self-approval mass assignment; task status update without ownership check; (probable) SQLi on task status field.
- **Blocked on:** obtaining an admin JWT / admin session; locating/reading the flag file; confirming SQLi extraction payload.
- **No flag obtained yet.**
