# The Seeded - HackFury CTF

**Category:** Cryptography  
**Difficulty:** Easy-Medium  
**Flag:** `HackFury{a9bd8533f7e2b8ade1d3811e43b2f9fb}`

## Challenge

A North Pole "nice-list export service" encrypts nightly records using XOR with a key derived from a seed. Given the encryption source code and the ciphertext export, recover the seed and find the lead sleigh's master code.

**Questions:**
1. What seed value did the service use to encrypt this export?
2. Recover the lead sleigh's master code from the export and submit it as the flag.

## Files

- `nice_list_service.py` — The encryption service source code
- `encrypted_records.txt` — 1605 hex-encoded encrypted records

## Analysis

### Encryption scheme

The service uses a simple XOR cipher with a 32-byte key:

```python
def run_seed():
    return time.time_ns() % SEED_SPACE   # SEED_SPACE = 1_000_000

def key_for(seed):
    rng = random.Random(seed)
    salt = hashlib.sha256(f"salt-{seed}".encode()).digest()
    return bytes(rng.randrange(256) ^ salt[i] for i in range(KEY_SIZE))

def encrypt(data, key):
    return bytes(b ^ key[i % KEY_SIZE] for i, b in enumerate(data))
```

### The vulnerability

The seed is `time.time_ns() % 1_000_000`, meaning there are only **1,000,000 possible seeds**. This is trivially brute-forceable.

### Brute-force approach

For each candidate seed (0 to 999,999):
1. Derive the 32-byte key via `key_for(seed)`
2. Decrypt a sample ciphertext line
3. Check if the result is valid printable ASCII

Most records share the hex prefix `f0ebf9c6418f`, confirming they share common plaintext structure (all begin with `entry,`). Using a short record minimizes per-attempt cost.

### Solver

```python
for seed in range(1_000_000):
    key = key_for(seed)
    pt = decrypt(sample_ciphertext, key)
    if all(32 <= b < 127 for b in pt):
        # verify with a second sample
        ...
```

The correct seed was found in ~5 seconds: **470966**.

### Decrypted records

The 1605 records consist of:
- **Line 1:** Header — `#nicelist-export v3 2026-12-18 depot=oak-street`
- **Lines 2-1605:** Mostly `entry,<name>,<location>,NICE` records
- **Line 95:** `promo,FROST-GOLD-500,status=expired-2026-01-01`
- **Line 509:** `promo,WINTER-VIP-888,status=void-never-issued`
- **Line 1076:** `entry,sleigh-master,northpole,HackFury{a9bd8533f7e2b8ade1d3811e43b2f9fb}`

## Answers

1. **Seed value:** `470966`
2. **Flag:** `HackFury{a9bd8533f7e2b8ade1d3811e43b2f9fb}`

## Takeaways

- XOR encryption is only as strong as its key derivation
- A seed space of 1M is negligible — even a single-threaded Python brute force cracks it in seconds
- `time.time_ns() % N` for small N is not a cryptographically secure seed source
