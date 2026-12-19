# Grotto VM - HackFury CTF

**Category:** Reverse Engineering  
**Difficulty:** Hard  
**Flag:** `HackFury{8e4825da470bf6611d9ddcf938e5c468}`

## Challenge

A stripped, statically-linked Go ELF binary (`grotto-vm`) implements a kiosk with an embedded stack-based virtual machine. Three questions:

1. How many distinct operation codes does the VM dispatch handle (counting HALT, not the default reject)?
2. What is the unlock key the VM accepts?
3. What is the flag?

## Analysis

### Binary identification

```
$ file grotto-vm
grotto-vm: ELF 64-bit LSB executable, x86-64, statically linked, Go, stripped
```

Go BuildID extracted via strings. The binary is 1.78 MB, compiled with Go 1.20+.

### Recovering function names via .gopclntab

Since the binary is stripped, function names were recovered from Go's `.gopclntab` section (pclntab at vaddr `0x4ee108`). By parsing the pclntab header and cross-referencing function name offsets (`nameOff`) against `_func` structs in the pcln data, the following key functions were mapped:

| Function | Virtual Address |
|---|---|
| `main.run` | `0x4a32c0` |
| `main.reveal` | `0x4a37e0` |
| `main.main` | `0x4a3920` |
| `main.tryBackdoor` | `0x44b8e0` |
| `main.rotl` | (inlined) |

### VM dispatch (main.run)

The function `main.run` at `0x4a32c0` implements a byte-code interpreter with a stack-based architecture. The dispatch is a chain of `cmp`/`jne` comparisons on the opcode byte:

| Opcode | Mnemonic | Description |
|---|---|---|
| `0x01` | PUSH imm8 | Push next byte onto stack |
| `0x02` | LOAD idx | Push `input[idx]` onto stack |
| `0x03` | XOR | Pop two, XOR, push result |
| `0x04` | ADD | Pop two, ADD, push result |
| `0x06` | ROTL imm8 | Pop top, 8-bit rotate left by imm8, push |
| `0x07` | CMP imm8 | Pop top, compare with imm8; clear success flag on mismatch |
| `0xFF` | HALT | Return success flag |

Any other opcode (including `0x00` and `0x05`) falls through to the default reject path at `0x4a3736` which returns 0.

**Answer: 7 distinct opcodes.**

### Command-line modes (main.main)

The binary accepts three flags:
- `--demo`: prints demo text and exits
- `--legacy`: prints legacy info and exits
- `--maint <key>`: compares key against hardcoded string `"maintenance"` (at `0x4dd642`), then runs a 13-byte bytecode that only checks input[0]

Without flags, it reads from stdin, requires exactly 24 bytes, and runs the main 289-byte bytecode.

### Main bytecode disassembly

The 289-byte bytecode at `0x5a56a0` processes each of the 24 input bytes independently with the same pattern:

```
LOAD input[i]      ; push input byte
PUSH xor_key       ; push XOR constant
XOR                ; tmp = input[i] ^ xor_key
PUSH add_val       ; push addition constant
ADD                ; tmp = tmp + add_val (mod 256)
ROTL rot_amt       ; tmp = rotate_left_8(tmp, rot_amt)
CMP expected       ; check tmp == expected
```

This repeats 24 times (for indices 0-23), followed by HALT.

### Solving for the key

Each constraint is independently reversible:

```
input[i] = rotr8(expected, rot) - add_val) ^ xor_key   (all mod 256)
```

The 24 constraints and their solutions:

| i | XOR | ADD | ROT | Expected | Char |
|---|---|---|---|---|---|
| 0 | 0x97 | 0x59 | 7 | 0x94 | G |
| 1 | 0x99 | 0xb6 | 5 | 0x30 | R |
| 2 | 0x83 | 0x52 | 5 | 0xa0 | 0 |
| 3 | 0x29 | 0xb0 | 5 | 0xa5 | T |
| 4 | 0xe3 | 0x2e | 2 | 0x97 | T |
| 5 | 0x60 | 0x7a | 2 | 0x2b | 0 |
| 6 | 0x75 | 0x80 | 5 | 0x1b | - |
| 7 | 0xfc | 0x9c | 1 | 0x96 | S |
| 8 | 0x54 | 0xf4 | 5 | 0x81 | L |
| 9 | 0x30 | 0xcc | 7 | 0xe7 | 3 |
| 10 | 0x64 | 0x47 | 2 | 0x72 | 1 |
| 11 | 0x76 | 0xd2 | 6 | 0xc0 | G |
| 12 | 0x4f | 0xf5 | 3 | 0xe7 | H |
| 13 | 0x97 | 0x1f | 2 | 0x67 | - |
| 14 | 0x7d | 0x3a | 7 | 0x38 | K |
| 15 | 0xbd | 0xe1 | 4 | 0xf6 | 3 |
| 16 | 0x19 | 0xb3 | 1 | 0xe7 | Y |
| 17 | 0xdb | 0xff | 7 | 0xfa | - |
| 18 | 0x02 | 0x6d | 5 | 0x37 | N |
| 19 | 0xb4 | 0x1c | 2 | 0x00 | P |
| 20 | 0xf8 | 0x67 | 4 | 0x13 | 2 |
| 21 | 0x52 | 0x8f | 1 | 0xe3 | 0 |
| 22 | 0x77 | 0x16 | 3 | 0xda | 2 |
| 23 | 0x9f | 0x85 | 3 | 0x71 | 6 |

**Unlock key: `GR0TT0-SL31GH-K3Y-NP2026`**

### Flag recovery (main.reveal)

When the VM returns success, `main.reveal` is called with the validated key. It:

1. Computes SHA-256 of the 24-byte key
2. XORs 42 bytes of encrypted data (at global `0x5a4920`) with the 32-byte hash (repeating)
3. Returns the decrypted string

```
SHA-256("GR0TT0-SL31GH-K3Y-NP2026") = 5ef7d9100bf5523588bd4bf9c3aa81cdcc4bf8e660a9adf39c31c8dbcc8b0c8b
Encrypted: 1696ba7b4d80204cf3852ecdfb98b4a9ad7fcfd602cf9bc5ad00ace2a8ef6fed67c4e1753e966603b0c0
Decrypted: HackFury{8e4825da470bf6611d9ddcf938e5c468}
```

## Answers

1. **Distinct opcodes:** 7
2. **Unlock key:** `GR0TT0-SL31GH-K3Y-NP2026`
3. **Flag:** `HackFury{8e4825da470bf6611d9ddcf938e5c468}`
