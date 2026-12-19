# Grinch in the Logs - HackFury CTF

**Category:** Log Correlation / Blue Team Forensics  
**Platform:** HackFury — North Pole CTF  
**Date:** 2026-12-18  
**Files:** `access.log` (web server, 7129 lines), `app.log` (application logs, 110 lines)  
**Flag:** `HackFury{gr1nch_l3ft_4_c4ll1ng_c4rd}`

---

## 1. Challenge Objective

Correlate the web (`access.log`) and application (`app.log`) logs to identify:

1. The attacker's IP address
2. The tool used for pre-login directory enumeration
3. How the attacker gained access
4. What data was exfiltrated
5. The message/flag left behind

---

## 2. Evidence

| File | Size | Description |
|------|------|-------------|
| `access.log` | ~1.6 MB | Apache/Nginx-style web access logs (7,129 lines) |
| `app.log` | ~14 KB | JSON-structured application logs (110 lines) |

Logs cover activity on **2026-12-18** on the portal `gifts.northpole.local`.

---

## 3. Step-by-Step Investigation

### Step 1 — Identify the Attacker IP

Scanning `app.log` for suspicious external activity revealed one IP outside the internal `10.12.x.x` range:

```
203.0.113.66
```

All other logins came from legitimate internal users:
- `pepper.minstix` (10.12.8.156)
- `wunorse.openslae` (10.12.1.59)
- `shinny.upatree` (10.12.3.96)
- `bushy.evergreen` (10.12.4.16)
- `sugarplum.mary` (10.12.7.11)
- `alabaster.snowball` (10.12.5.93)

**Attacker IP: `203.0.113.66`**

---

### Step 2 — Directory Enumeration (Pre-Login)

In `access.log`, the first activity from `203.0.113.66` at **14:02:10 UTC** was a burst of GET requests:

```
GET /admin      HTTP/1.1  302  "-" "gobuster/3.6"
GET /backup     HTTP/1.1  403  "-" "gobuster/3.6"
GET /login      HTTP/1.1  200  "-" "gobuster/3.6"
GET /config     HTTP/1.1  404  "-" "gobuster/3.6"
GET /api        HTTP/1.1  301  "-" "gobuster/3.6"
GET /.env       HTTP/1.1  404  "-" "gobuster/3.6"
GET /.git       HTTP/1.1  404  "-" "gobuster/3.6"
... (50 paths total)
```

Every request carried the User-Agent `gobuster/3.6`, systematically probing common directories and files.

**Enumeration tool: gobuster**

---

### Step 3 — Password Brute-Force

Immediately after enumeration, the attacker began POSTing to `/login`:

**Phase A — `santa` (8 attempts, 14:09:02–14:09:28)**
- All returned `401`
- `app.log`: `login_failed`, user=`santa`, reason=`unknown_user`

**Phase B — `jingle.admin` (39 attempts, 14:09:31–14:11:21)**
- All returned `401`
- `app.log`: `login_failed`, user=`jingle.admin`, reason=`invalid_password`

Total failed login attempts: **47**

Notably, `app.log` recorded:
```
account_lockout_skipped | user=jingle.admin | note="lockout policy disabled for role=admin"
```
This misconfiguration allowed unlimited brute-force attempts against the admin account without triggering a lockout.

---

### Step 4 — Successful Compromise

At **14:11:24 UTC**, the attacker's brute-force succeeded:

```
POST /login HTTP/1.1  302  "-" "python-requests/2.31.0"   (access.log)
login_success | user=jingle.admin | src_ip=203.0.113.66     (app.log)
```

**Compromised account: `jingle.admin`**  
**Successful login time: 2026-12-18 14:11:24 UTC**

The attacker then switched to a browser (Firefox/128.0) to interact with the admin panel manually.

---

### Step 5 — Admin Panel Abuse & Data Theft

After logging in, the attacker browsed the admin interface:

```
GET /admin                    200  (admin dashboard)
GET /admin/users              200  (user list)
GET /admin/export             200  (export feature)
GET /admin/export?file=../../../../etc/passwd   200  (path traversal attempt)
GET /admin/export?file=naughty_nice_list.csv    200  884213 bytes  (DATA STOLEN)
```

The application log confirmed:
```
export | user=jingle.admin | file=naughty_nice_list.csv | rows=7741
```

**File stolen: `naughty_nice_list.csv`** (7,741 rows, ~884 KB)

The path-traversal attempt on `/etc/passwd` returned data (200 OK, 2231 bytes) but the primary exfiltration target was the naughty/nice list.

---

### Step 6 — The Message Left Behind

Before logging out at 14:18:02 UTC, the attacker created a note:

```
POST /admin/notes?msg=VGhlIEdyaW5jaCB3YXMgaGVyZS4gVGhhbmtzIGZvciB0aGUgbGlzdCEgSGFja0Z1cnl7Z3IxbmNoX2wzZnRfNF9jNGxsMW5nX2M0cmR9 HTTP/1.1  201
```

Decoding the base64 parameter:

```
VGhlIEdyaW5jaCB3YXMgaGVyZS4gVGhhbmtzIGZvciB0aGUgbGlzdCEgSGFja0Z1cnl7Z3IxbmNoX2wzZnRfNF9jNGxsMW5nX2M0cmR9
```

**Decoded message:**
> "The Grinch was here. Thanks for the list! **HackFury{gr1nch_l3ft_4_c4ll1ng_c4rd}**"

---

## 4. Complete Attack Timeline (UTC, 2026-12-18)

| Time | Event | Source |
|------|-------|--------|
| 14:02:10–14:02:32 | Directory enumeration with `gobuster/3.6` (50 paths) | access.log |
| 14:09:02–14:09:28 | Brute-force `santa` — 8 failed attempts (`unknown_user`) | access.log + app.log |
| 14:09:31–14:11:21 | Brute-force `jingle.admin` — 39 failed attempts (`invalid_password`) | access.log + app.log |
| 14:11:24 | **Login success** as `jingle.admin` | access.log + app.log |
| 14:11:25 | `account_lockout_skipped` — admin lockout disabled | app.log |
| 14:13:13 | Browses `/admin/users` | access.log |
| 14:13:44 | Visits `/admin/export` | access.log |
| 14:14:06 | Path traversal attempt: `../../../../etc/passwd` | access.log |
| 14:14:53 | **Exfiltrates `naughty_nice_list.csv`** (7,741 rows, 884 KB) | access.log + app.log |
| 14:17:53 | Leaves base64-encoded note/flag | access.log |
| 14:18:02 | Logout | access.log |

---

## 5. Direct Answers

| Question | Answer |
|----------|--------|
| Attacker IP address | `203.0.113.66` |
| Directory enumeration tool | **gobuster** |
| Total failed login attempts | **47** |
| Compromised account | `jingle.admin` |
| Successful login time (UTC) | **2026-12-18 14:11:24 UTC** |
| File successfully stolen | `naughty_nice_list.csv` |
| Message / Flag | `HackFury{gr1nch_l3ft_4_c4ll1ng_c4rd}` |

---

## 6. Root Cause & Remediation

| Finding | Severity | Remediation |
|---------|----------|-------------|
| No account lockout for admin role | Critical | Enable account lockout after N failed attempts; apply to all roles including admin |
| Weak/guessable admin password | High | Enforce strong password policy; require MFA for admin accounts |
| Path traversal in export feature | High | Validate/sanitize `file` parameter; restrict exports to a safe directory |
| Excessive data export (7,741 rows) | Medium | Add rate limits and download size caps on admin exports |
| Directory enumeration possible | Low | Consider WAF rules to detect and block scanner user-agents |

---

## 7. Tools Used

- `py7zr` — extracted the `.7z` archive
- `grep` / shell — filtered logs by attacker IP
- `base64` — decoded the note/flag payload
- Manual log correlation — matched `access.log` timestamps with `app.log` events

---

**Flag:** `HackFury{gr1nch_l3ft_4_c4ll1ng_c4rd}`
