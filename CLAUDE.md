# CTF Repo — Claude Context

## Who I am
Offensive security practitioner and bug bounty hunter (Bugcrowd, HackerOne, Intigriti). This repo contains CTF writeups and challenge work.

## Repo structure
- `hackfury/north-pole-ctf/` — HackFury North Pole CTF (16 challenges, all solved)
- `metactf/skillbit-ctf/` — MetaCTF SkillBit CTF (6 challenges, all solved)
- `secdojo/hackshield-hackathon/` — SecDojo HackShield Hackathon (6 VPN lab challenges, 4 fully solved)
- `pwnarena/wrecking-ball/` — PwnArena Operation: Wrecking Ball (24h ransomware infra takedown)
- `intigriti/` — Intigriti monthly challenges
- `README.md` — master index with stats and links

## How I work during CTFs
- Each challenge gets its own folder with a `README.md` writeup.
- Writeups follow a consistent format: Overview → Recon → Exploitation (numbered steps) → Flag → Key Techniques.
- Include exact commands, raw requests/responses, and code snippets — no filler.
- Dead ends go in a table at the bottom so others can learn from them.
- Evidence files (screenshots, scripts, pcaps) go in an `evidence/` subfolder when needed.

## Technical environment
- Kali-style Linux (Debian-based), no sudo available in most cases.
- Python packages installed with `--break-system-packages` to user site-packages.
- When running Python scripts that use pip-installed packages (numpy, matplotlib, impacket, etc.), use `python3` without the `-I` flag — `-I` blocks user site-packages.
- VPN challenges often need MTU fix: `--tun-mtu 1300 --mssfix 1200`.
- When `smbclient` or other tools aren't installed, use Python equivalents (e.g., `impacket.smbconnection`).
- For tool installs without sudo: `apt download` + `dpkg -x` to local dir + `LD_LIBRARY_PATH`.

## Identity / OPSEC rules
- Never use "Claude" or "Anthropic" in user-agent strings, headers, or any request to CTF infrastructure.
- Use a generic browser UA: `Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36`
- Do not interact with other participants' machines or challenges.
- Do not add `Co-Authored-By` lines to git commits — sole authorship.

## Git workflow
- Remote: https://github.com/fahdaguenouz/ctfs.git
- Branch: main
- Commit messages: short, descriptive, no attribution lines.
- Push after completing a challenge writeup or at meaningful checkpoints.

## Solving approach
1. Recon first: enumerate services, read source, map the attack surface.
2. Form a hypothesis and test it. If it fails, log it as a dead end and move on.
3. When something works, reproduce it cleanly and document the exact steps.
4. Write the flag submission and writeup together.
5. Never present a guess or untested idea as a solution.

## Key techniques from past challenges
- **Crypto:** ECDSA nonce reuse, RSA small-exponent, weak seed brute-force, AES-CBC with PBKDF2
- **Stego:** Spectrogram text in audio, LSB extraction + XOR key, corrupted PNG repair
- **Web:** SQLi (UNION, blind), SSTI (Jinja2), LFI (WeasyPrint), auth bypass, cookie manipulation
- **Rev:** Go pclntab recovery, VM bytecode, WASM analysis, XOR/ROL keygen
- **Pwn:** Format string canary leak, buffer overflow, ret2calibration
- **Forensics:** Git orphan blob recovery, WIM extraction, log correlation
- **Pivoting:** VPN tunneling, SSH pivoting, SMB enumeration, WebSocket IP tunnels
- **AI/LLM:** Guardrail bypass for LLM-backed SQL agents
