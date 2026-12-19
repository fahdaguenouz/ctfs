# Sleigh License

**Category:** Reverse Engineering  
**Platform:** HackFury — North Pole CTF  
**Flag:** `HackFury{a1e8df935654441bbd150dd4345f6f0b}`

## Challenge

> Work out how the tool derives the expected license from the device serial, and produce the valid license key for the serial the binary reports.
> Recover the activation code the tool reveals once it accepts a valid license. Submit it as the flag.

## Files

- [sleigh-license.7z](sleigh-license.7z) — original challenge archive containing a stripped Go ELF binary

## Analysis

The binary is a statically linked, stripped Go ELF64 executable:

```
sleigh-license: ELF 64-bit LSB executable, x86-64, statically linked, Go BuildID=..., stripped
```

Running it prints a hardcoded device serial and prompts for a license key:

```
Tannenbaum & Co - Sleigh License Manager
Device serial: NP26-4F7A-9C13-2E88
Enter license key:
```

### Identifying key functions

Since the binary is stripped, function names were recovered from Go's `.gopclntab` section (pclntab). The relevant functions:

| Function | Role |
|---|---|
| `main.main` | Entry point — prints serial, reads input, validates |
| `main.expected` | Derives the expected license key from the serial |
| `main.rotl8` | 8-bit rotate left helper |
| `main.reveal` | Prints the activation code on success |

### Reversing `main.expected`

Disassembling the function at `0x4a32c0` reveals a straightforward derivation:

```asm
; Loop i = 0 to 0x13 (19 = len("NP26-4F7A-9C13-2E88"))
4a32e4: lea  rdx,[rip+0x3be77]    ; rdx = &serial ("NP26-4F7A-9C13-2E88")
4a32eb: movzx esi, BYTE [rax+rdx] ; sil = serial[i]
4a32ef: lea  rdi,[rax+0x5a]       ; edi = i + 0x5A
4a32f3: rol  sil, 0x3             ; rotate left 3 bits
4a32f7: xor  esi, edi             ; XOR with (i + 0x5A)
4a32f9: mov  [rsp+rax+0x18], sil  ; store result
4a32fe: inc  rax
4a3301: cmp  rax, 0x13
4a3305: jl   0x4a32e4
```

Then each transformed byte is hex-encoded (high nibble, low nibble) using the standard `0123456789abcdef` table at `0x4de662`, producing a 38-character license key.

### Algorithm

```
For each byte serial[i] (i = 0..18):
    1. Rotate left 3 bits:  rotated = ROL8(serial[i], 3)
    2. XOR with offset:     result  = rotated ^ (i + 0x5A)
    3. Hex-encode the byte
Concatenate all hex pairs → 38-char license key
```

### Decoy

The string `DEMO-ACTIVATION-77887c11aa5390e2b4ff00d9` appears in the binary's `.rodata` but is not the flag — it's a static decoy. The real activation code is only printed at runtime after a valid license is accepted.

## Solution

```python
serial = b"NP26-4F7A-9C13-2E88"

license_key = ""
for i, b in enumerate(serial):
    rotated = ((b << 3) | (b >> 5)) & 0xFF
    xored = rotated ^ (i + 0x5A)
    license_key += f"{xored:02x}"

print(license_key)  # 28d9cdec37fe52d8680aad7feffe01f840aaad
```

```
$ echo "28d9cdec37fe52d8680aad7feffe01f840aaad" | ./sleigh-license
Tannenbaum & Co - Sleigh License Manager
Device serial: NP26-4F7A-9C13-2E88
Enter license key: License accepted. Activation code:
HackFury{a1e8df935654441bbd150dd4345f6f0b}
```

## Key Techniques

- **Go binary reversing:** Recovering function names from stripped binary via `.gopclntab` section
- **ROL/XOR keygen:** 8-bit rotate-left combined with index-offset XOR — a classic license scheme
- **Decoy recognition:** Ignoring the hardcoded `DEMO-ACTIVATION-*` string in favor of runtime output
