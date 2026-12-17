# Counterstamp — MetaCTF

**Platform:** MetaCTF  
**Category:** Cryptography / Pairing-Based Signatures (BN254)

## Scenario

A crate release system uses BLS-style signatures on the BN254 curve. The "assay office" verifies that a request to release crate 7 has been approved by the vault key. Two verification paths exist:

1. **Full audit** — recomputes the pairing and checks the authorization equation directly.
2. **Fast rule** (the "speed-up") — accepts the request when the submitter provides a witness pair `(c, u)` satisfying: `c != 0 AND f * u == c^lambda`, where `f` is the "request value" computed from the submitted signature `sigma`.

We must release crate 7 **without** the vault's secret key by exploiting a flaw in the fast rule.

## Walkthrough

### Step 1 — Understand the protocol

Connected via TLS and read the status:
- **Statement:** `"release toy crate 7 to the sleigh"`
- **pk:** the vault's public key (a G2 point, changes per session)
- **h:** the digest point of the statement (a G1 point derived via try-and-increment SHA-256)
- **lambda:** a public exponent, noted in the spec as `lambda = m * r` (a multiple of the curve order)

The request value is: `f = ML(G2, sigma) * ML(pk, -h)` where `ML` is the Miller loop on BN254.

### Step 2 — Identify the vulnerability

The fast rule checks: **`c != 0 AND f * u == c^lambda`**

The critical flaw: **both `c` and `u` are entirely attacker-controlled**. The server computes `f` from `sigma`, but the attacker can also compute `f` independently (all inputs — `G2`, `pk`, `h`, and the chosen `sigma` — are public).

This means for ANY `sigma` (even a completely invalid signature), the attacker can forge a witness:

```
c = 1  (the Fp12 multiplicative identity)
c^lambda = 1^lambda = 1
=> need f * u = 1
=> u = f^(-1)
```

The equation `f * f^(-1) = 1 = 1^lambda` is always satisfied. The check `c != 0` passes since `1 != 0`.

### Step 3 — Implement BN254 Miller loop

The spec provides a complete specification of the arithmetic. We implemented:

1. **Fp12 arithmetic** — polynomial ring `Fp[t]/(t^12 - 18t^6 + 82)` with schoolbook multiplication and polynomial extended-GCD inversion
2. **Frobenius endomorphism** — precomputed `t^p mod f(t)` for efficient `x -> x^p` mapping
3. **E(Fp12) point arithmetic** — affine doubling and addition on `y^2 = x^3 + 3` over Fp12
4. **Line evaluation** — tangent/secant lines for the Miller loop
5. **Miller loop** — 64-bit ate loop with Frobenius correction lines

Verified correctness against all 4 calibration vectors provided by the challenge.

### Step 4 — Forge and submit

```python
sigma = [1, 2]  # G1 generator (any valid curve point works)

# Compute f = ML(G2, sigma) * ML(pk, -h)
f1 = miller_loop(G2, sigma)
f2 = miller_loop(pk, neg_h)
f = f12_mul(f1, f2)

# Forge witness: c=1, u=f^(-1)
c = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]  # identity in Fp12
u = f12_inv(f)

# Submit
send({"op": "submit", "sigma": sigma, "c": c, "u": u})
# => {"accepted": true, "token": "..."}
```

The server accepted the forged release and returned the flag: `SkillBit{t1n_s0ld13rs_1n_the_sl31gh}`

### Step 5 — Verify the full audit rejects it

Calling `{"op": "verify", "sigma": [1, 2]}` returns `accepted: false` — the full pairing check correctly identifies that `(1, 2)` is NOT a valid BLS signature for the statement. Only the broken fast rule accepts it.

## Why the fast rule is broken

In a proper BLS scheme, verification checks `e(sigma, G2) = e(h, pk)` via pairings. The "fast rule" was meant to be an optimization using a witness, but it checks a **trivially satisfiable** algebraic relation: given any `f`, the attacker can always find `(c, u)` with `f * u = c^lambda` because they control both unknowns.

A correct witness scheme would bind `c` to the input (e.g., via a Fiat-Shamir hash), making it impossible to freely choose both `c` and `u`.

## Techniques

- **BN254 pairing cryptography** — Miller loop implementation with Frobenius correction
- **Fp12 finite field arithmetic** — polynomial ring operations over a 254-bit prime
- **Algebraic exploit** — recognizing a trivially satisfiable verification equation
- **BLS signature forgery** — bypassing signature verification without the secret key

## Flag

`SkillBit{t1n_s0ld13rs_1n_the_sl31gh}`
