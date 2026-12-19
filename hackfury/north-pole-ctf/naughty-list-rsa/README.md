# Naughty List RSA

**Platform:** HackFury  
**Category:** Cryptography  
**Difficulty:** Medium  

## Challenge

A workshop "key ceremony" produced three 2048-bit RSA public keys (Santa, Alabaster, Bushy) and two intercepted ciphertexts. The ceremony notes reveal two mistakes: Santa's exponent was set to 3 with no padding, and Alabaster's and Bushy's keys were generated on a terminal with a frozen-clock RNG.

## Solution

### Attack 1 — Small-Exponent Cube Root (Santa)

Santa's key uses `e = 3` and the message was encrypted with **no padding** (textbook RSA). The ciphertext is only 979 bits — far below the 2048-bit modulus — meaning `m³ < n` and no modular reduction occurred. The plaintext is simply the integer cube root of the ciphertext.

```python
# Newton's method for exact integer cube root
def icbrt(n):
    x = 1 << ((n.bit_length() + 2) // 3)
    while True:
        y = (2 * x + n // (x * x)) // 3
        if y >= x:
            return x
        x = y

m = icbrt(ciphertext)
plaintext = m.to_bytes((m.bit_length() + 7) // 8, 'big')
```

**OAEP** padding would have prevented this by randomizing and expanding the plaintext to fill the full modulus space before encryption.

### Attack 2 — Shared-Prime GCD (Bushy)

Alabaster and Bushy generated keys on the same broken terminal whose RNG was seeded from a frozen clock. This caused both moduli to share one 1024-bit prime factor `p`. Computing `GCD(n_alabaster, n_bushy)` instantly reveals `p`, which factors both keys.

```python
import math

p = math.gcd(n_alabaster, n_bushy)   # 1024-bit shared prime
q_bushy = n_bushy // p
phi = (p - 1) * (q_bushy - 1)
d = pow(65537, -1, phi)
m = pow(ciphertext, d, n_bushy)
```

## Answers

| # | Question | Answer |
|---|----------|--------|
| 1 | Santa's public exponent e | `3` |
| 2 | Padding scheme that prevents the attack | `OAEP` |
| 3 | Santa's flag | `HackFury{cub3_r00t_0f_4_n4ughty_3xp0n3nt}` |
| 4 | What do Alabaster's and Bushy's moduli share? | They share one prime factor |
| 5 | Bushy's flag | `HackFury{sh4r3d_pr1m3s_m4k3_gcd_v3ry_n1c3}` |

## Key Concepts

- **Textbook RSA with small e** — when `m^e < n`, encryption is just exponentiation over the integers; the cube root reverses it without the private key
- **RSA-OAEP** — randomized padding that makes every plaintext fill the modulus, defeating small-exponent and deterministic attacks
- **GCD factoring** — if two RSA moduli share a prime factor, `gcd(n1, n2)` reveals it in microseconds, fully compromising both keys
- **RNG entropy** — deterministic or low-entropy seeds produce correlated primes across keys generated on the same system
