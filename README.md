# CTF Writeups

Detailed writeups from Capture The Flag competitions and security challenges. Each writeup includes the full vulnerability chain, exploitation steps, and key techniques used.

## Challenges

### HackFury — [North Pole CTF](hackfury/north-pole-ctf/)

| Challenge | Category | Techniques |
|---|---|---|
| [Elf License Check](hackfury/north-pole-ctf/elf-license/) | Reverse Engineering | JS deobfuscation, XOR/add cipher reversal |
| [Frosted Pixels](hackfury/north-pole-ctf/frosted-pixels/) | Steganography | LSB extraction from PNG |
| [Grinch in the Logs](hackfury/north-pole-ctf/grinch-in-the-logs/) | Blue Team / Forensics | Log correlation, attack timeline reconstruction |
| [Grotto VM](hackfury/north-pole-ctf/grotto-vm/) | Reverse Engineering | Stripped Go binary, pclntab recovery, VM bytecode reversal, SHA-256 XOR decrypt |
| [Krampus Delivery](hackfury/north-pole-ctf/krampus-delivery/) | Phishing / Malware | Email header analysis, HTA/VBScript/PowerShell deobfuscation, XOR config decrypt |
| [Naughty List RSA](hackfury/north-pole-ctf/naughty-list-rsa/) | Cryptography | RSA small-exponent attack (e=3), shared-prime GCD factoring |
| [Santa's Private Vault](hackfury/north-pole-ctf/santas-private-vault/) | Blockchain | Solidity storage layout, `eth_getStorageAt`, short-string encoding |
| [The Seeded](hackfury/north-pole-ctf/the-seeded/) | Cryptography | Weak seed brute-force (1M keyspace), XOR cipher |
| [Gift Card Resellers](hackfury/north-pole-ctf/gift-card-resellers/) | OSINT / Credential Dump | Base64 decoding, breach correlation, source code leak |
| [Sleigh Lock](hackfury/north-pole-ctf/sleigh-lock/) | Quantum / Crypto | Qubit state vector decoding, Pauli-X/Hadamard gates, stack reversal |
| [Lost at the Staff](hackfury/north-pole-ctf/lost-at-the-staff/) | Forensics / Steganography | Corrupted PNG repair, QR code extraction |
| [Parcel Track](hackfury/north-pole-ctf/parcel-track/) | Android Malware Analysis | Base64 C2 recovery, XOR key decryption, SMS trojan reverse engineering |
| [Label Printer](hackfury/north-pole-ctf/label-printer/) | Pwn | Format string canary leak, stack buffer overflow, ret2calibration |
| [Sleigh License](hackfury/north-pole-ctf/sleigh-license/) | Reverse Engineering | Stripped Go binary, pclntab recovery, ROL/XOR keygen reversal |
| [Store Jingle](hackfury/north-pole-ctf/store-jingle/) | Steganography / Audio | Spectrogram text recovery, LSB extraction, XOR key decryption |
| [Workshop → Foundry → Citadel](hackfury/north-pole-ctf/workshop-foundry-citadel/) | Crypto / Pivoting / Forensics | ECDSA nonce reuse, Conpot HTTP header leak, AES vault, SMB + WIM + git orphan blob recovery |

### MetaCTF — [SkillBit CTF](metactf/skillbit-ctf/)

| Challenge | Category | Techniques |
|---|---|---|
| [Address Line](metactf/skillbit-ctf/address-line/) | Pwn | Buffer overflow, flag leak via label printer |
| [Counterstamp](metactf/skillbit-ctf/counterstamp/) | Web / Crypto | Release stamp forgery |
| [Kringle Phishing](metactf/skillbit-ctf/kringle-phishing/) | OSINT / Phishing | Email header forensics |
| [Side Chat](metactf/skillbit-ctf/sidechat/) | Web | Token leak in logs |
| [Snow Globe](metactf/skillbit-ctf/snow-globe/) | Reverse Engineering | WASM binary analysis |
| [Wrapped Gift](metactf/skillbit-ctf/wrapped-gift/) | Misc / Scripting | 71-layer nested encoding |

### SecDojo — [HackShield Hackathon](secdojo/hackshield-hackathon/)

Full-stack exploitation challenges on VPN-connected lab machines. Each requires chaining 2-5 vulnerabilities for RCE.

| Challenge | App | Status | Vuln Chain |
|---|---|---|---|
| [Canada](secdojo/hackshield-hackathon/canada/) | Work OS | Solved | SQLi → bcrypt crack → OS command injection |
| [Russia](secdojo/hackshield-hackathon/russia/) | BeeMed | Solved | Cookie BAC → LLM guardrail bypass → MD5 crack → n8n credential reuse → RCE |
| [Argentina](secdojo/hackshield-hackathon/argentina/) | InkDrop | Solved (2/2) | Auth bypass → WeasyPrint LFI → JWT forge → Jinja2 SSTI → template read |
| [UAE](secdojo/hackshield-hackathon/uae/) | Dubai | Solved | WebSocket IP tunnel → Werkzeug → command injection RCE |
| [China](secdojo/hackshield-hackathon/china/) | LaBelle | User flag | Forgejo + Renovate postUpgradeTasks command injection |
| [Australia](secdojo/hackshield-hackathon/australia/) | ShopNest | Unsolved | XSS confirmed, admin escalation not achieved |

### PwnArena — [Operation: Wrecking Ball](pwnarena/wrecking-ball/)

24h ransomware infra takedown operation (25 Dec 2026, 21:00 GMT).

| Challenge | Category | Techniques |
|---|---|---|
| *In progress* | | |

### Intigriti

| Challenge | Category | Status |
|---|---|---|
| [Challenge 1126](intigriti/challenge-1126.md) | Binary / Web | In progress |

## Stats

- **Total challenges:** 29
- **Solved:** 26
- **Categories covered:** Cryptography, Reverse Engineering, Web, Blockchain, Forensics, Steganography, Phishing/Malware, Pwn, OSINT

## About

Offensive security practitioner focused on web application security, bug bounty hunting, and CTF competitions. Active on Bugcrowd, HackerOne, and Intigriti.
