# CTF Writeup: "Sleigh Lock"

**Challenge Type:** Quantum Computing / State Vector Decoding  
**Event:** HackFury — North Pole CTF  
**Archive:** `challenge (1).7z`  
**Files:** `password.txt`, `sleigh_lock.npy`, `capital of .7z` (contains `guide.md`)  
**Flag:** `HackFury{477fdb5058e447ba21515a953a0047a3}`

---

## 1. Challenge Objective

Two questions:

1. How many distinct state vectors appear in `sleigh_lock.npy`?
2. Recover the nice-list code the lock was holding and submit it as the flag.

---

## 2. Evidence

| File | Description |
|------|-------------|
| `password.txt` | Historical riddle about the Purépecha Empire; answer is the password for `capital of .7z` |
| `capital of .7z` | 7z-encrypted archive containing `guide.md` |
| `sleigh_lock.npy` | NumPy array of shape (336, 2) containing qubit state vectors |

---

## 3. Step-by-Step Investigation

### Step 1 — Unlock the Guide Archive

`password.txt` describes the Purépecha Empire:
> "the seat of the Cazonci... five great keyhole-shaped pyramids, known as yácatas... known simply as the 'Place of the Hummingbirds.'"

This refers to **Tzintzuntzan**, the capital of the Purépecha Empire.

Using `tzintzuntzan` (lowercase) as the password for `capital of .7z`, we extract `guide.md`.

### Step 2 — Read the Guide

`guide.md` explains the encoding:

> "The workshop lock encodes a short code one bit at a time. Each bit is loaded as a single qubit and run through the lock's gate circuit, and the resulting state vector is written to the dump. The lock pushes each finished qubit onto a stack before saving, so the dump holds the states most recent first."

> "The lock uses two standard single-qubit gates: Pauli-X (bit flip) and Hadamard (superposition)."

Key insight: **The dump is in stack order (most recent first)**, so the bit string must be reversed to recover the original code.

### Step 3 — Analyze the State Vectors

Loading `sleigh_lock.npy` (shape 336×2, float64):

```python
import numpy as np
arr = np.load('sleigh_lock.npy')
```

The array contains exactly **2 distinct state vectors**:

| State Vector | Frequency | Interpretation |
|-------------|-----------|----------------|
| `[0.70710678, 0.70710678]` | ~168 rows | `H|0⟩` → bit `0` |
| `[-0.70710678, 0.70710678]` | ~168 rows | `XH|1⟩` → bit `1` |

The first column sign determines the bit: positive → `0`, negative → `1`.

**Answer to Q1: 2 distinct state vectors.**

### Step 4 — Recover the Code

The dump is in stack order (most recent first), so we reverse the bit string before decoding:

```python
# Extract bits from first column sign
bits = ['0' if row[0] > 0 else '1' for row in arr]

# Reverse (stack → chronological order)
bit_string = ''.join(bits)[::-1]

# Convert 8-bit chunks to ASCII
flag = ''.join(chr(int(bit_string[i:i+8], 2)) for i in range(0, len(bit_string), 8))
```

**Result:** `HackFury{477fdb5058e447ba21515a953a0047a3}`

---

## 4. Direct Answers

| Question | Answer |
|----------|--------|
| Distinct state vectors | **2** |
| Nice-list code (flag) | `HackFury{477fdb5058e447ba21515a953a0047a3}` |

---

## 5. Flag

**`HackFury{477fdb5058e447ba21515a953a0047a3}`**
