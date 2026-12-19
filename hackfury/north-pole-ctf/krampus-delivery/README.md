# Krampus Delivery

**Platform:** HackFury  
**Category:** Malware Analysis / Phishing  
**Difficulty:** Medium  

## Challenge

A phishing email (`Elf_Bonus_Notice.eml`) targeting an elf was intercepted. Statically analyse the delivery chain: email headers, the malicious attachment, the encoded PowerShell loader, and its encrypted configuration. Extract the IOCs.

## Solution

### Stage 0 — Email Headers

The `Received` header reveals the true sending IP:

```
Received: from mail.n0rthpole-hr.invalid (unknown [198.51.100.77])
    by mx1.northpole.local (Postfix) ...
```

The `Authentication-Results` header shows SPF explicitly failed:

```
spf=fail (domain of n0rthpole-hr.invalid does not designate 198.51.100.77 as permitted sender)
```

DKIM was absent (`dkim=none`) and DMARC failed (`dmarc=fail`).

### Stage 1 — HTA Double Extension

The attachment is named `Elf_Bonus_2026.pdf.hta` — a double-extension trick. The real extension is `.hta` (HTML Application), which Windows runs via `mshta.exe`. Base64-decoding the MIME attachment reveals an `<HTA:APPLICATION>` tag and VBScript.

### Stage 2 — VBScript → PowerShell

The VBScript concatenates `"po" & "wer" & "sh" & "ell" & ".exe"` and launches it with:

```
powershell.exe -NoP -NonI -W Hidden -Exec Bypass -enc <base64>
```

PowerShell's `-EncodedCommand` expects **Base64 of UTF-16LE text**.

### Stage 3 — PowerShell Loader

Decoding the base64 (UTF-16LE) produces the full loader script:

1. **Anti-sandbox check** — exits unless `C:\NorthPole\Workshop\sleigh.cfg` exists
2. **Config decryption** — a base64 blob is decoded then XOR'd byte-by-byte with key `0x4b`, producing JSON:

```json
{
  "c2": "https://krampus-sleigh.invalid",
  "campaign": "HackFury{kr4mpus_d3l1v3rs_c04l_4nd_m4lw4r3}",
  "sleep": 3600,
  "jitter": 0.2
}
```

3. **Payload drop** — downloads `coal.bin` from the C2 to `%APPDATA%\Microsoft\SantaSync\santasync.exe`
4. **Persistence** — creates registry Run value `SantaSync` at `HKCU:\Software\Microsoft\Windows\CurrentVersion\Run`
5. **Beacon loop** — POSTs host/user info to `/gate.php` every ~3600s (with ±20% jitter), User-Agent `KrampusLoader/0.3`

## Answers

| # | Question | Answer |
|---|----------|--------|
| 1 | IP that delivered the message | `198.51.100.77` |
| 2 | Auth check that flagged the IP | `SPF` |
| 3 | Real file type of the attachment | `.hta` — HTML Application, run by mshta.exe |
| 4 | Format of PowerShell -EncodedCommand | Base64 of UTF-16LE text |
| 5 | File that must exist to detonate | `C:\NorthPole\Workshop\sleigh.cfg` |
| 6 | Registry Run value name | `SantaSync` |
| 7 | C2 domain | `krampus-sleigh.invalid` |
| 8 | Flag (campaign ID) | `HackFury{kr4mpus_d3l1v3rs_c04l_4nd_m4lw4r3}` |

## IOC Summary

| Type | Value |
|------|-------|
| Sender IP | 198.51.100.77 |
| Sender domain | n0rthpole-hr.invalid |
| Attachment | Elf_Bonus_2026.pdf.hta (HTA) |
| Drop path | %APPDATA%\Microsoft\SantaSync\santasync.exe |
| Registry persistence | HKCU\...\Run\SantaSync |
| C2 domain | krampus-sleigh.invalid |
| C2 beacon path | /gate.php |
| C2 drop path | /drop/coal.bin |
| User-Agent | KrampusLoader/0.3 |

## Key Concepts

- **Email header analysis** — Received headers trace the actual delivery path; Authentication-Results shows SPF/DKIM/DMARC verdicts
- **Double-extension social engineering** — `.pdf.hta` appears as a PDF but Windows executes the final `.hta` extension
- **Living-off-the-land** — VBScript → PowerShell `-enc` chain avoids dropping script files to disk
- **XOR config encryption** — single-byte XOR (key 0x4b) over base64-encoded JSON; trivially reversible but evades static string signatures
- **Registry Run persistence** — classic autorun mechanism under HKCU requiring no elevation
