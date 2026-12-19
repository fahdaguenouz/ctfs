# Australia CTF — ShopNest / Sydney

**Target:** 10.8.0.100 (VPN, MSS-clamped proxy at localhost:18080)
**Goal:** Read `/home/<user>/local.txt` (1 flag)
**Hint:** XSS → system access → SSH key → flag; "normal user is also an admin"; "simple trick"

## Recon

| Service | Detail |
|---------|--------|
| Port 22 | OpenSSH 10.2p1 — **key-only auth** (no passwords) |
| Port 80 | nginx → Apache Tomcat 9.0.118 (ShopNest Java/JSP e-commerce) |
| VHost   | `analytics.shopnest.local` — Express/Node.js analytics service |

No other ports open (8009/AJP, 8080, 9222/CDP, etc. all closed).

## Application Map

- `/` — homepage, 6 products
- `/register.jsp` — registration (username, email, password, confirm_password)
- `/login.jsp` — login
- `/account.jsp` — shows username, Account Type ("user"), fake orders
- `/product.jsp?id=N` — product detail (1-6)
- `/api/cart.jsp` — cart
- `/report.jsp` — submit URL for bot to visit (POST: url, reason, details)
- `/admin/` — **403 "Admin privileges required"**
- `/logout.jsp`
- `/robots.txt` — Disallow /api/ and /admin/
- Analytics: `analytics.shopnest.local/collect` (tracking pixel + beacon to /t)

Cookies: JSESSIONID (HttpOnly), cart_id (not HttpOnly, 24-char hex)

## CONFIRMED Findings

1. **Reflected XSS on register.jsp** via GET `username` parameter
   - Injection: `"><script>CODE</script><x x="`
   - Bot (HeadlessChrome/148) visits reported URLs within seconds

2. **Reflected XSS on analytics /collect** via `ref` parameter
   - Injection in JS string: `";CODE;//`

3. **Bot characteristics**:
   - User-Agent: HeadlessChrome/148.0.0.0
   - Cookies: only `cart_id` (NOT authenticated — no JSESSIONID)
   - CAN reach: 10.8.0.100, analytics.shopnest.local, 10.8.0.3 (us)
   - CANNOT reach: localhost, 127.0.0.1, shopnest.local
   - Sync XHR works from XSS; async fetch callbacks may not fire before nav

4. **Tomcat 9.0.118** — affected by CVE-2026-66422 (role-ref bypass, 9.0.25-9.0.120)

## Dead Ends (exhaustive)

| Test | Result |
|------|--------|
| SQLi on login/product/cart | No effect |
| Mass assignment on register (role, is_admin, admin, type, etc.) | Always creates "user" |
| Path traversal on product.jsp | Blocked |
| JNDI/Log4Shell in all params | No callbacks |
| Command injection in email/report | No callbacks |
| SSTI/EL injection | No evaluation |
| Brute force admin password (17+ common passwords) | All failed |
| Stored XSS via report URL/details | No callbacks after 6+ minutes |
| Bot credential phishing | Bot doesn't autofill |
| Prototype pollution on analytics | No RCE |
| file:// from XSS | Chrome blocks: "TypeError: Failed to fetch" |
| nginx alias traversal on /static/ | 404/400 |
| Tomcat examples webapp | 404 (not deployed) |
| SSH password brute force | Key-only, no password auth |
| Chrome DevTools Protocol (CDP) ports | All closed (9222, 9223, 9229, 9515, etc.) |
| CDP on 127.0.0.1 from XSS | "Failed to load" |
| Internal port scan via bot | All error (3000, 8080, 8443, etc.) |
| Virtual host enumeration | Only analytics.shopnest.local responds |
| Admin panel path bypass (30+ patterns) | Only %2e%2e reaches parent (homepage) |
| Admin with role headers/params | 403 |
| Register as "admin"/"Admin"/"ADMIN" | "Username not available" |
| SSRF via report URL (file://) | Accepted but only browser visits, no server fetch |
| Analytics /events endpoint | 403 from nginx (even from XSS same-origin) |
| /WEB-INF/web.xml | 404 |
| AJP port 8009 | Closed |

## Additional Dead Ends (continued testing)

| Test | Result |
|------|--------|
| Bot login + admin access via XSS | Bot logs in (200), but /admin/ STILL 403. Not IP-based |
| Relay server (XSS→our server→redirect to localhost) | Bot hits relay but JS doesn't execute (bot closes too fast) |
| Host header manipulation on /admin/ | All 403 |
| Case variations (/Admin/, /ADMIN/) | 404 (case-sensitive) |
| HTTP methods (POST, PUT, OPTIONS, HEAD, PATCH) | POST/HEAD=403, PUT/PATCH=405, OPTIONS=200 empty |
| NoSQL injection on login ($ne, $gt, $regex, JSON) | All failed |
| Cookie manipulation (role=admin, is_admin=true, etc.) | All 403 |
| SQLi targeting admin user (admin' --, OR 1=1) | All failed |
| IDOR on account.jsp (?username=admin, ?id=1) | Always own account |
| Basic Auth with regular user (CVE-2026-66422) | Still 403 |
| Path traversal on /static/, /static/img/ (many variants) | All 404/400 |
| Analytics endpoint scan | Only / and /events (both 403) |
| Hidden static files, backup files, .git | All 404 |

## UNSOLVED — Event Time Expired

Attack chain: XSS (confirmed) → find SSH key → SSH → read /home/\<user\>/local.txt

The SSH key location was never found. Admin panel (/admin/) returns 403 for all users.
User hinted: "simple trick", possibly path traversal or CVE-2026-66422.
