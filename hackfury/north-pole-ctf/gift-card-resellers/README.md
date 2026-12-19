# CTF Writeup: "Gift Card Resellers"

**Challenge Type:** OSINT / Credential Dump Correlation / Source Leak  
**Event:** HackFury — North Pole CTF  
**Archive:** `evidence.7z`  
**Files:** `market_listings.html`, `breach_accounts.csv`, `repo_snapshot/cardcheck.py`, `repo_snapshot/config.json.bak`  
**Flag:** `HackFury{46355f87f663af9bbd7432acb50c6e8f}`

---

## 1. Challenge Objective

Three-part chain:

1. Find the seller offering the **largest gift-card lots** who **hides their contact** instead of posting it plainly; recover the contact email.
2. Find that exact email in the leaked credential dump (`breach_accounts.csv`) and identify the tied **username**.
3. That username published a tool (`cardcheck.py`) on a code host; recover the **campaign recovery token** committed in it. Submit as the flag.

---

## 2. Step 1 — Largest-Lots Seller & Hidden Contact

### Market listings (`market_listings.html`)

| Seller | Lots / Price | Contact hidden? |
|--------|-------------|-----------------|
| `xmaslights` | **$600+ lots** | **Yes** (base64 in `data-enc`) |
| `santa_prime` | $20-100 | No (plain text) |
| `tinselfast` | $10-50 | No (plain text) |
| `holly_resale` | n/a (not a seller) | Yes (base64, but "Refund helper") |
| `cocoa_codes` | $100-300 | No (plain text) |

**`xmaslights`** offers the largest lots (`$600+`) and encodes the contact in a base64 `data-enc` attribute on the `<p class="bio">` tag:

```html
<p class="bio" data-enc="base64">d2hvbGVzYWxlIGdpZnQgY2FyZHMsIGJ1bGsgb25seS4gY29udGFjdCBrLmtyaXN0b2ZmLnJlc2FsZUBtYWlsLmV4YW1wbGUuIG5vIHJlZnVuZHMsIG5vIGNoYXQsIGVtYWlsIGZpcnN0Lg==</p>
```

### Decoding

```
d2hvbGVzYWxlIGdpZnQgY2FyZHMsIGJ1bGsgb25seS4gY29udGFjdCBrLmtyaXN0b2ZmLnJlc2FsZUBtYWlsLmV4YW1wbGUuIG5vIHJlZnVuZHMsIG5vIGNoYXQsIGVtYWlsIGZpcnN0Lg==
```

**Decoded:**
> "wholesale gift cards, bulk only. contact k.kristoff.resale@mail.example. no refunds, no chat, email first."

**Contact email:** `k.kristoff.resale@mail.example`

---

## 3. Step 2 — Email in Breach Dump

Searching `breach_accounts.csv` for `k.kristoff.resale@mail.example`:

```
k.kristoff.resale@mail.example,kris_k,685afdd94941e0a51099cf8324568f63d9c6dbf2,codepark.example,2026-11-26
```

| Field | Value |
|-------|-------|
| Email | `k.kristoff.resale@mail.example` |
| **Username** | **`kris_k`** |
| Hash | `685afdd94941e0a51099cf8324568f63d9c6dbf2` |
| Source | `codepark.example` |
| Date | 2026-11-26 |

**Username tied to the email:** `kris_k`

(Note: `kris_k` also appears with a second email `kristoffer.olsen@mail.example` tied to `shopcart.example`, but the exact email from the listing maps to `kris_k`.)

---

## 4. Step 3 — Recovery Token in Committed Tool

The username `kris_k` published `cardcheck.py`. The repo snapshot confirms authorship:

**`GITLOG.txt`:**
```
commit a1f by kris_k 2026-11-20  init cardcheck
commit b2e by kris_k 2026-11-22  add config
commit c3d by kris_k 2026-11-28  move recovery token out of config
commit d4c by kris_k 2026-12-01  update api host
note: config.json.bak still in tree from before the token move
```

**`README.md`:**
> config.json has the api creds. there is a config.json.bak from before i moved
> the recovery token out, forgot to delete it. kris_k

**`config.json`** (current, token removed):
```json
{
  "api": "https://balance.shopcart.example",
  "api_key": "sk_live_notreal_placeholder"
}
```

**`config.json.bak`** (leftover, token still present):
```json
{
  "api": "https://balance.shopcart.example",
  "api_key": "sk_live_notreal_placeholder",
  "recovery_token": "HackFury{46355f87f663af9bbd7432acb50c6e8f}"
}
```

The developer moved the recovery token out of `config.json` but forgot to delete `config.json.bak`, leaving the token committed in the tree.

---

## 5. Complete Chain Summary

| Step | Finding | Source |
|------|---------|--------|
| 1 | Largest-lots seller | `xmaslights` ($600+ lots) |
| 1 | Hidden contact encoding | base64 in `data-enc` attribute |
| 1 | Contact email | `k.kristoff.resale@mail.example` |
| 2 | Breach-dump username | `kris_k` |
| 3 | Published tool | `cardcheck.py` (code host `codepark.example`) |
| 3 | Leftover file with token | `config.json.bak` |
| 3 | **Flag / recovery token** | `HackFury{46355f87f663af9bbd7432acb50c6e8f}` |

---

## 6. Flag

**`HackFury{46355f87f663af9bbd7432acb50c6e8f}`**
