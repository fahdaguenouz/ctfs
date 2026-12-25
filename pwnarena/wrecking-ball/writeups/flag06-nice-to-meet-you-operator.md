# Flag 6 — Nice to Meet You operator (150 pts) — flag format pwn{username}

**Flag:** `pwn{Whiterose881}`

## Objective
Identify the operator behind the malware build.

## Steps
Static triage of the extracted `HiveBeacon.exe` (PE32+ x64). The toolchain left a
**PDB build path** in the binary:
```
strings -n 5 HiveBeacon.exe | grep -i pdb
C:\Users\Whiterose881\source\repos\HiveBeacon\HiveBeacon\x64\Release\HiveBeacon.pdb
```
The Windows build account / handle is **Whiterose881** — consistent with the
`#builds` chat ("that's the build off MALDEV-MACHINE") and the `whiterose` avatar
in the GhostTalk repo.

## Result
`pwn{Whiterose881}`

## Key technique
PDB path leakage in a release PE reveals the developer's Windows username.
