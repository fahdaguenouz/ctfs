# Workshop → Foundry → Citadel

**Category:** Cryptography / Network Pivoting / Forensics  
**Platform:** HackFury — North Pole CTF  
**Status:** Solved (all 3 stages)

---

## Overview

Three-stage VPN challenge chaining through three cities:

| Stage | Codename | Service | Goal |
|---|---|---|---|
| 1 | **Beijing** (Workshop) | Web :9008 | ECDSA nonce reuse → shell credential |
| 2 | **Vegas** (Foundry) | SSH :22 + Conpot :8800 | Vault decrypt → keyser credential |
| 3 | **Moscow** (Citadel) | SMB :445 + nginx :80 | Deleted file recovery → protected value → flag |

## Infrastructure

```
VPN → 10.64.0.0/24 tunnel
├── 10.64.0.3:9008  — beijing       (Flask: Bitcoin Transaction Explorer)
├── 10.64.0.2:22    — vegas         (SSH + Conpot HTTP :8800)
├── 10.64.0.4:80    — moscow-nginx  (HTTP Basic auth: "Restricted")
├── 10.64.0.5:445   — moscow-samba  (SMB file host)
└── 10.64.0.6:9001  — moscow-tor   (Tor relay)
```

**VPN note:** Requires `--tun-mtu 1300 --mssfix 1200` flags to avoid MTU black-hole.

---

## Stage 1 — Beijing: ECDSA Nonce Reuse

### Q1: Recover the signer's private key and authenticate. What is the operator shell credential?

The Bitcoin Transaction Explorer at `:9008` displays a single transaction with two signatures sharing the same `r` value — textbook ECDSA nonce reuse.

### Transaction data

| Field | Value |
|---|---|
| r | `0x74e160022179573a726fd6937d6e67a2c34d1dc040c7f4a4a2e30377566681af` |
| s1 | `0xde91b88e895590cf6bb718069a62f92a2c1548472ce521c7276c4722ef6fd15f` |
| s2 | `0x827d5197491de726f8e6a2a7fc97e2f8b9452f43dcee1bbad76fa66de801869d` |
| z1 | `0x338f65d4f06930a941180f6e46dd16fe34c527eecea0787ade9ece1712cd905` |
| z2 | `0x8e878720475ea58088c62ffae4ffaa7f523c76f3821b4d8cb4e4aa29c4404b70` |
| From | `0x616c69` → ASCII `ali` |
| To | `0x6b6579736572` → ASCII `keyser` |

### The attack

When two ECDSA signatures use the same nonce `k` (detectable because `r` is identical), the private key can be recovered algebraically on secp256k1:

```python
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

k    = (z1 - z2) * pow(s1 - s2, -1, n) % n
priv = (s1 * k - z1) * pow(r, -1, n) % n

# verify
assert (pow(k, -1, n) * (z1 + r * priv)) % n == s1
```

**Recovered private key:** `0x98660592285b5c8e5a72912b8e5c2b7043d4b641037e080584fcf6fe36b50425`

### Authentication

The `/login` endpoint accepts `username` + `private_key` (hex with `0x` prefix) with a CSRF token. Logging in as `ali` with the recovered key prints the shell credential.

**Answer:** `640qtB7kJST35NL`

---

## Stage 2 — Vegas: Foundry Line

### Q2: Use the Workshop shell credential to log in to the Foundry line over SSH, then recover the credential that gets you to the next operator.

```bash
sshpass -p '640qtB7kJST35NL' ssh ali@10.64.0.2
```

### Key files in ali's home

```
/home/ali/.local/bin/creds.vault      48 bytes, OpenSSL Salted__ AES-256-CBC
/home/ali/.local/bin/vegas_vault.sh   decrypt script
```

The vault script uses:

```bash
openssl enc -aes-256-cbc -d -salt -pbkdf2 -in "$VAULT_FILE" -pass pass:"$MASTER"
```

**The script points at `/data/ftp/creds.vault` — this path does not exist.** The real vault is at `/home/ali/.local/bin/creds.vault`.

### Finding the master password

The hint: *"Look at what the operator left in their home directory, and at what the Foundry status web service puts in its HTTP responses."*

Conpot (ICS/SCADA honeypot) is running on port 8800. No `curl` or `wget` on the box, so use Python:

```python
python3 -c "
import http.client
conn = http.client.HTTPConnection('127.0.0.1', 8800, timeout=5)
conn.request('GET', '/index.html')
resp = conn.getresponse()
for h in resp.getheaders():
    print(h[0] + ': ' + h[1])
"
```

```
Date: Sat, 19 Dec 2026 22:57:20 GMT
Last-Modified: Tue, 19 May 1993 09:00:00 GMT
Content-Type: text/html
Set-cookie: path=/
Key: rx2wnu1c0idd7aypb3efiq2rm0xfeq
Content-Length: 628
```

**The custom `Key:` HTTP response header holds the vault master password.** Without `-i` or inspecting headers programmatically, you never see it.

### Decrypt the vault

```bash
openssl enc -aes-256-cbc -d -salt -pbkdf2 \
  -in /home/ali/.local/bin/creds.vault \
  -pass pass:'rx2wnu1c0idd7aypb3efiq2rm0xfeq'
```

Output:

```
keyser:KnQSnQIQBTlnwfl
```

**Answer:** `KnQSnQIQBTlnwfl`

---

## Stage 3 — Moscow: Citadel

### Q3: Recover the deleted document from the backup host and authenticate to the command web host. Submit the flag.

### SMB enumeration

The `keyser` credential works on the Samba file host:

```bash
smbclient -L //10.64.0.5 -U 'keyser%KnQSnQIQBTlnwfl'
```

```
Sharename    Type   Comment
---------    ----   -------
guest        Disk
IPC$         IPC    IPC Service (Samba 4.12.15)
```

The `guest` share contains a single hidden file:

```
smb: \> ls
  .           D        0  Sat Dec 19 20:18:00 2026
  ..          D        0  Sat Dec 19 22:56:57 2026
  .git.wim    H   204830  Sat Dec 19 20:18:00 2026
```

### Extract the WIM backup

`.git.wim` is a Windows Imaging (WIM) archive containing a full `.git/` repository:

```bash
# Download from SMB
smbclient //10.64.0.5/guest -U 'keyser%KnQSnQIQBTlnwfl' -c 'get .git.wim'

# Extract (requires wimtools)
wimapply .git.wim 1 wim_out/
```

### Git forensics — recover the deleted document

```bash
cd wim_out
cat .git/config
# [user]
#     name = ethan
#     email = ethan@moscow.mil
```

Only one commit exists (`Initial commit`), but the object store contains **orphan blobs** never referenced by any commit:

```bash
git --git-dir=.git cat-file --batch-all-objects --batch-check
```

```
08dbc294... commit   233
244ad93d... blob   93155   ← filled PDF (larger)
3d67bf53... blob   83328   ← blank template PDF
4b1d5719... commit   191
4b825dc6... tree     0
556893...   tree    47
86a94de9... commit   163    (Initial commit)
97f932...   tree    47
```

Extract the large blobs:

```bash
git --git-dir=.git cat-file -p 244ad93d > blob1.pdf   # 93KB filled
git --git-dir=.git cat-file -p 3d67bf53 > blob2.pdf   # 83KB template
```

Both are PDFs of a **military escort order**. The template (`blob2.pdf`) is the filled version signed by Colonel Artem Yegorov, Northern 52 Battalion, Atlanta Intelligence Base. At the bottom:

```
pdftotext blob2.pdf -
```

```
Signed,
Colonel Artem Yegorov, Northern 52 Battalion, Atlanta Intelligence Base

Dq3ZnElR1lrM77dKYcdluWMzCIOts7OVaddZIjbi
```

### Authenticate to the command web host

The git config reveals the operator's username: **`ethan`**. The protected value from the PDF is the password.

```bash
curl -u 'ethan:Dq3ZnElR1lrM77dKYcdluWMzCIOts7OVaddZIjbi' http://10.64.0.4/
```

```
HackFury{d781fe2ce6aa3a963c9851999574d09e}
```

**Flag:** `HackFury{d781fe2ce6aa3a963c9851999574d09e}`

---

## The Complete Chain

```
Stage 1  ECDSA nonce reuse             →  ali shell:    640qtB7kJST35NL
Stage 2  Conpot HTTP Key: header       →  vault master: rx2wnu1c0idd7aypb3efiq2rm0xfeq
         vault decrypt                 →  keyser:       KnQSnQIQBTlnwfl
Stage 3  SMB guest → .git.wim          →  orphan PDF    Dq3ZnElR1lrM77dKYcdluWMzCIOts7OVaddZIjbi
         nginx Basic auth ethan:<val>  →  HackFury{d781fe2ce6aa3a963c9851999574d09e}
```

---

## Key Techniques

| Technique | Stage |
|---|---|
| ECDSA nonce reuse (secp256k1 algebra) | 1 |
| CSRF-token POST + hex private key auth | 1 |
| Conpot HTTP response header (`Key:`) as vault master password | 2 |
| OpenSSL AES-256-CBC + PBKDF2 vault decrypt | 2 |
| SMB share enumeration with chained credentials | 3 |
| Hidden file (`H` attribute) in SMB share | 3 |
| WIM backup extraction (`wimapply`) | 3 |
| Git orphan blob recovery (`cat-file --batch-all-objects`) | 3 |
| PDF text extraction (`pdftotext`) | 3 |
| HTTP Basic auth with username from git config + password from deleted document | 3 |

## Dead Ends

| Attempt | Why it failed |
|---|---|
| Brute-forcing vault with 50+ passwords (crypto values, common words) | Master password was in Conpot HTTP header, not derivable from Stage 1 |
| `vegas_vault.sh` script path `/data/ftp/creds.vault` | Decoy path — real vault is at `~/.local/bin/creds.vault` |
| John the Ripper on the vault | False positives — OpenSSL enc format has no MAC for verification |
| `git log` on the extracted repo | Only shows "Initial commit" — the PDFs are orphan blobs, never committed |
| Looking for the flag in the PDFs directly | The PDF contains the *password*, not the flag — you must authenticate to nginx |
