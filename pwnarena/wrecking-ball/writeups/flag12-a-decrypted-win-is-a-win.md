# Flag 12 — A Decrypted Win is a Win (200 pts)

**Flag:** `pwn{b8788b7a5a6c22d0bb29739c755f2a41}`

## Objective
Decrypt the provided `WIN.txt.enc` (256 bytes) — a single RSA-2048 ciphertext
block.

## Recon
- `WIN.txt.enc` is exactly **256 bytes** → one RSA-2048 block (ciphertext of a
  short plaintext, no AES payload).
- The ransomware's **public** key was recovered from whiterose's laptop via the
  panel admin file browser (see Flag 11 for the foothold):
  `/home/whiterose/dev/release/vault_pub.pem` — RSA-2048, `e=65537`.
- No private key exists anywhere on the laptop (`q=.pem`, `q=vault`,
  `q=PRIVATE` all return only the public key). So the key had to be broken.

## The weakness — close primes (Fermat)
The modulus factors in a few thousand Fermat iterations → **p and q are too
close**, a textbook weak-keygen flaw. No private key needed.

```python
import math
n = 0x83C3B770...3F61   # from vault_pub.pem
a = math.isqrt(n) + 1
while True:
    b2 = a*a - n
    b = math.isqrt(b2)
    if b*b == b2:        # found within ~1e5 steps
        p, q = a-b, a+b
        break
    a += 1
```

## Reconstruct the key and decrypt
```python
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.rsa import (
    RSAPrivateNumbers, RSAPublicNumbers)

e = 65537
d  = pow(e, -1, (p-1)*(q-1))
dp, dq, qi = d % (p-1), d % (q-1), pow(q, -1, p)
key = RSAPrivateNumbers(p, q, d, dp, dq, qi,
                        RSAPublicNumbers(e, n)).private_key()

ct = open('attachments/WIN.txt.enc', 'rb').read()
pt = key.decrypt(ct, padding.OAEP(
        mgf=padding.MGF1(hashes.SHA1()),
        algorithm=hashes.SHA1(), label=None))
print(pt)   # b'pwn{b8788b7a5a6c22d0bb29739c755f2a41}'
```
Padding was **RSA-OAEP (SHA-1)** (OAEP-SHA256 and PKCS#1 v1.5 both failed).

## Result
`pwn{b8788b7a5a6c22d0bb29739c755f2a41}`

## Key techniques
RSA with close primes → Fermat factorization → rebuild private key from (p, q, e)
→ OAEP-SHA1 decrypt. The "unbreakable vault" fell to a weak key generator.
