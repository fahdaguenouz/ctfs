# CTF Writeup: "Elf License Check" (toy_validator.js)

**Challenge Type:** Reverse Engineering / JavaScript Deobfuscation  
**Event:** Hack The Holidays 2026  
**Archive:** `elf-license-check.7z`  
**File:** `toy_validator.js`  
**Flag:** `HackFury{x0r_4nd_4dd_c4nt_st0p_th3_3lv3s}`

---

## 1. Challenge Overview

The challenge provides an obfuscated Node.js script (`toy_validator.js`) — a "North Pole Toy Factory License Validator v1.2". The script takes a license key as a command-line argument and validates it using XOR and modular arithmetic. The goal is to recover the correct license key, which contains the flag.

---

## 2. Initial Analysis

The script is heavily obfuscated using a common JavaScript string-array obfuscation pattern:

```js
var _0x4e1a=['aGV4','G1szMm1bK10g...','G1szMW1bLV0g...',...,'ZnJvbQ=='];
(function(_0x2b,_0x51){var _0x1c=function(_0x3f){while(--_0x3f){_0x2b['unshift'](_0x2b['pop']());}};_0x1c(++_0x51);}(_0x4e1a,0x5));
var _0x5d=function(_0x1a,_0x7e){_0x1a=_0x1a-0x0;var _0x9c=_0x4e1a[_0x1a];if(_0x7e)return _0x9c;return Buffer['from'](_0x9c,'\x62\x61\x73\x65\x36\x34')['toString']();};
```

### Obfuscation Techniques Used

1. **String Array Obfuscation**: All strings are stored in `_0x4e1a` as base64-encoded values.
2. **Array Rotation**: The array is rotated right by 5 positions via `unshift(pop())` repeated 6 times (pre-increment of `0x5`).
3. **Indirect Access**: A helper function `_0x5d(index, raw?)` accesses array elements, optionally base64-decoding them.
4. **Property Access via String**: Methods like `charCodeAt`, `length`, `argv`, `log`, `exit` are accessed through the obfuscated array rather than directly.

---

## 3. Deobfuscation

After rotating the array right by 5 and resolving all `_0x5d()` calls, the deobfuscated logic is:

### Resolved String References

| Obfuscated | Resolved | Purpose |
|------------|----------|---------|
| `_0x5d(0x0)` | `length` | String length property |
| `_0x5d(0x1)` | `charCodeAt` | Character code access |
| `_0x5d(0x2)` | `SNOW` | XOR key (4 bytes) |
| `_0x5d(0x3, raw)` | `645368b3...363b1` | Hex-encoded target (used raw) |
| `_0x5d(0x4)` | `from` | `Buffer.from` method |
| `_0x5d(0x5)` | `hex` | Hex encoding |
| `_0x5d(0x6)` | `[+] License accepted...` | Success message |
| `_0x5d(0x7)` | `[-] Invalid license...` | Failure message |
| `_0x5d(0x8)` | `Usage: ...` | Usage message |
| `_0x5d(0x9)` | `HackFury{n0t_th3_fl4g_k33p_r3v3rs1ng}` | **Decoy flag** |
| `_0x5d(0xa)` | `argv` | `process.argv` |
| `_0x5d(0xb)` | `base64` | (unused in final logic) |
| `_0x5d(0xc)` | `log` | `console.log` |
| `_0x5d(0xd)` | `exit` | `process.exit` |

---

## 4. License Validation Logic

The core validation function `_0x31f2(input)` works as follows:

### Target Buffer Construction

```js
var key = 'SNOW';                                          // XOR key
var targetHex = '645368b3b395ef46b1cf2e90720e2f0cfcad510c898b9a1fc7c9385d06275c5706f576e51315a363b1';
var target = Buffer.from(targetHex.split('').reverse().join(''), 'hex');
```

The hex string is reversed character-by-character, then decoded from hex to produce a 41-byte target buffer.

### Validation Algorithm

```js
function validate(input) {
    if (input.length !== target.length) return false;
    for (var i = 0; i < input.length; i++) {
        var xorResult = input.charCodeAt(i) ^ key.charCodeAt(i % 4);
        if (((xorResult + i * 7) & 0xff) !== target[i]) return false;
    }
    return true;
}
```

For each byte position `i`:
1. XOR the input character with the key character at `i % 4` (key cycles: S, N, O, W)
2. Add `i * 7` and mask to 8 bits (`& 0xff`)
3. Compare against `target[i]`

### Solving for the Input

Rearranging the equation:

```
input[i] = key[i % 4] XOR ((target[i] - i * 7) & 0xff)
```

---

## 5. Solution

The computed license key is:

```
HackFury{x0r_4nd_4dd_c4nt_st0p_th3_3lv3s}
```

### Verification

```
$ node toy_validator.js "HackFury{x0r_4nd_4dd_c4nt_st0p_th3_3lv3s}"
[+] License accepted. Welcome to the Toy Factory, elf!
Exit code: 0
```

### Additional Behavior Observed

| Input | Result | Exit Code | Notes |
|-------|--------|-----------|-------|
| `HackFury{x0r_4nd_4dd_c4nt_st0p_th3_3lv3s}` | Accepted | 0 | Correct flag |
| `HackFury{n0t_th3_fl4g_k33p_r3v3rs1ng}` | Invalid | 2 | **Decoy flag** — triggers "Grinch notified" |
| `wrong_key` | Invalid | 0 | Any incorrect key |
| (no argument) | Usage message | 1 | Missing argument |

The string `HackFury{n0t_th3_fl4g_k33p_r3v3rs1ng}` stored in the array is a **decoy** — the `_0x77c0()` function checks if the input equals this string and, if so, immediately rejects it (exit code 2, "Grinch has been notified").

---

## 6. Key Takeaways

- **Deobfuscation**: String-array obfuscation with array rotation and base64 encoding can be reversed by tracing the rotation count and resolving each `_0x5d()` call.
- **XOR + Addition Cipher**: The validation uses a rolling XOR with a 4-byte key (`SNOW`) combined with an index-dependent addition (`i * 7`), making simple frequency analysis ineffective.
- **Decoy Flags**: Malware and CTF challenges often include fake flags to mislead analysts — always verify by running the actual validation logic.

---

## 7. Final Answer

**Flag:** `HackFury{x0r_4nd_4dd_c4nt_st0p_th3_3lv3s}`
