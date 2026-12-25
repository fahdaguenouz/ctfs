# Flag 8 — E.T. Phone C2 (300 pts) — flag format pwn{ip:port}

**Flag:** `pwn{162.243.90.43:44344}`

## Objective
Recover the beacon's C2 address **without letting it phone home** (whiterose:
"can you get the c2 without just letting it phone home ... does it survive a
sandbox").

## Analysis of HiveBeacon.exe
- PE32+ x64, 3 sections, tiny imports (`LoadLibraryA`, `GetProcAddress`,
  `VirtualProtect`) and entry point **inside `.data`** → a self-unpacking stub.
- Disassembly of the stub (capstone) showed an **aPLib** depacker: it decompresses
  `.data` (VA 0x18000) into `.text` (VA 0x1000) then does an E8/E9 call-fixup pass.
- Unpacked payload imports **BCrypt** (`BCryptCreateHash`, `BCryptDecrypt`) and
  strings `SHA256` / `ChainingModeCBC` → config is AES-256-CBC, key derived by SHA256.

## Machine-lock (anti-sandbox)
Emulating with Speakeasy, the beacon calls `GetComputerNameExA`, computes
`SHA256(computername)`, and on a mismatch **exits before any network activity**.
The `#builds` chat names the build host **MALDEV-MACHINE**, so the computer name
was spoofed to that value in the emulator:
```
GetComputerNameExA -> "MALDEV-MACHINE"
SHA256("MALDEV-MACHINE") = 1ceae79a23e3d2a2f1646c9c407186a6946bdb21882454038d853cc79aa25703  (AES key)
```

## Config decryption (captured in-emulator)
With the correct name, `BCryptDecrypt` (AES-256-CBC) yields the config:
```
[BCryptDecrypt] pt = b'162.243.90.43:44344\x00...'
```
The beacon then opens a raw TCP socket and `connect()`s to that address.

## Result
`pwn{162.243.90.43:44344}`  (C2 = 162.243.90.43 port 44344; confirmed open by nmap,
serving the "HOLLOWPOINT // operator access" C2 panel).

## Key technique
aPLib unpack via Unicorn emulation → identify BCrypt AES-CBC config crypto →
defeat the SHA256(hostname) machine-lock by spoofing GetComputerNameExA in
Speakeasy → read the decrypted C2 from BCryptDecrypt output (no live callback).
