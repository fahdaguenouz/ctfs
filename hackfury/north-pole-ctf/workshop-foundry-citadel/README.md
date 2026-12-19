# Workshop → Foundry → Citadel

**Category:** Cryptography / Network Pivoting / Forensics  
**Platform:** HackFury — North Pole CTF  
**Status:** Partial — Q1 solved, Q2 incomplete (VPN expired)

---

## Overview

A three-stage VPN challenge chaining through three cities:

| Stage | Codename | Host | Service | Goal |
|---|---|---|---|---|
| 1 | **Beijing** (Workshop) | 172.18.0.3:9008 | Bitcoin Transaction Explorer | Recover ECDSA private key → authenticate → get shell credential |
| 2 | **Vegas** (Foundry) | 172.18.0.2:22 | SSH | Pivot as `ali`, find `keyser`'s credential |
| 3 | **Moscow** (Citadel) | 172.18.0.5:80, .6:445, .4:9001 | nginx (Basic auth), Samba, Tor | Recover deleted secret → get flag |

## Infrastructure

```
VPN → 10.9.0.0/16 tunnel
├── 172.18.0.3:9008  — beijing     (Flask web app: Bitcoin Transaction Explorer)
├── 172.18.0.2:22    — vegas       (SSH: Foundry line)
├── 172.18.0.5:80    — moscow-nginx (HTTP Basic auth: "Restricted")
├── 172.18.0.6:445   — moscow-samba (SMB)
└── 172.18.0.4:9001  — moscow-tor  (Tor relay)
```

---

## Stage 1 — Beijing: ECDSA Nonce Reuse (SOLVED)

### Q1: Recover the signer's private key and authenticate. What is the operator shell credential?

The Bitcoin Transaction Explorer at `172.18.0.3:9008` displays a single transaction with two signatures sharing the same `r` value — a textbook ECDSA nonce reuse vulnerability.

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

When two ECDSA signatures use the same nonce `k` (detectable because `r` is identical), the private key can be recovered algebraically on the secp256k1 curve:

```
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

k = (z1 - z2) * inverse(s1 - s2) mod n
priv = (s1 * k - z1) * inverse(r) mod n
```

### Exploit script

```python
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

r  = 0x74e160022179573a726fd6937d6e67a2c34d1dc040c7f4a4a2e30377566681af
s1 = 0xde91b88e895590cf6bb718069a62f92a2c1548472ce521c7276c4722ef6fd15f
s2 = 0x827d5197491de726f8e6a2a7fc97e2f8b9452f43dcee1bbad76fa66de801869d
z1 = 0x338f65d4f06930a941180f6e46dd16fe34c527eecea0787ade9ece1712cd905
z2 = 0x8e878720475ea58088c62ffae4ffaa7f523c76f3821b4d8cb4e4aa29c4404b70

ds = (s1 - s2) % n
dz = (z1 - z2) % n
k  = (dz * pow(ds, -1, n)) % n

priv = ((s1 * k - z1) * pow(r, -1, n)) % n
print(f"Private key: 0x{priv:064x}")

# Verify: recompute s1 from k and priv
s1_check = (pow(k, -1, n) * (z1 + r * priv)) % n
assert s1_check == s1, "Verification failed"
print("Verification passed")
```

**Recovered private key:** `0x98660592285b5c8e5a72912b8e5c2b7043d4b641037e080584fcf6fe36b50425`

### Authentication

The `/login` endpoint accepts `username` + `private_key` (hex with `0x` prefix) with a CSRF token. Submitting:
- Username: `ali`
- Private key: `0x98660592285b5c8e5a72912b8e5c2b7043d4b641037e080584fcf6fe36b50425`

The app authenticates and prints the operator shell credential.

### Answer

```
640qtB7kJST35NL
```

---

## Stage 2 — Vegas: Foundry Line (INCOMPLETE)

### Q2: Recover the credential that gets you to the next operator.

SSH into vegas as `ali` with the shell credential:

```bash
ssh ali@172.18.0.2    # password: 640qtB7kJST35NL
```

### Enumeration

**Users:** root, conpot (uid 1000), keyser (uid 1001), ali (uid 1002)

**Key files found:**
- `/home/ali/.local/bin/creds.vault` — 48-byte AES-256-CBC encrypted file (OpenSSL format with `Salted__` header)
- `/home/ali/.local/bin/vegas_vault.sh` — decryption script using `openssl enc -aes-256-cbc -salt -pbkdf2`

```
$ xxd creds.vault
00000000: 5361 6c74 6564 5f5f c3c9 331d f16e 5e24  Salted__..3..n^$
00000010: 2145 b01d 01e5 b612 f698 faea 5e00 9b32  !E..........^..2
00000020: d629 43ee d30d b7a8 4fa1 935d 3222 7ee6  .)C.....O..]2"~.
```

**Other observations:**
- Conpot (ICS/SCADA honeypot) is installed but not running — template error prevents startup
- Port 8800 (supposed Conpot HTTP) not listening
- `/home/keyser/` and `/home/conpot/` are locked down (mode 0700)
- No bash history, no SSH keys, no sudo access for ali
- No readable log files with credential hints

### Vault cracking attempts (all failed)

Tried 50+ master passwords:
- All crypto-derived values: private key (hex/raw/WIF), nonce k, r, z1, z2, s1, s2
- Transaction hex values: `616c69`, `6b6579736572`
- Shell credential: `640qtB7kJST35NL`
- Common/thematic words: ali, keyser, conpot, honeypot, foundry, workshop, bitcoin, etc.
- Standard defaults: password, admin, root, secret, vault, master, changeme

None produced valid plaintext — the master password likely comes from a source not yet discovered.

### Untried approaches

1. Conpot supervisor logs may contain credential data if the service ever ran
2. Samba on moscow (172.18.0.6:445) might be accessible without auth or with ali's creds
3. The vault may use different OpenSSL parameters than the script suggests
4. FTP-related paths (`/data/ftp/`) referenced in conpot config
5. Tor directory on moscow-tor (172.18.0.4:9030) may expose data

---

## Stage 3 — Moscow: Citadel (NOT STARTED)

Three hosts behind `keyser`'s credential:

| Host | Port | Service | Auth |
|---|---|---|---|
| moscow-nginx | 172.18.0.5:80 | HTTP | Basic auth (`WWW-Authenticate: Basic realm="Restricted"`) |
| moscow-samba | 172.18.0.6:445 | SMB | Unknown |
| moscow-tor | 172.18.0.4:9001,9030 | Tor relay | Unknown |

Goal: recover the secret the crew tried to delete, submit the protected value from the command web host.

---

## Key Techniques

- **ECDSA nonce reuse:** When two signatures share `r`, the nonce `k` is recoverable, then the private key follows algebraically
- **secp256k1 modular arithmetic:** All operations mod the curve order `n`
- **Hex-to-ASCII decoding:** From/To addresses encode operator names (`ali`, `keyser`)
- **OpenSSL AES-256-CBC vault:** Standard `Salted__` prefix, PBKDF2 key derivation
- **Multi-host pivoting:** VPN → web exploit → SSH → next credential → new hosts
