# Flag 1 — Peek-a-Boo, I See Your Origin (100 pts)

**Flag:** `pwn{1ff7a378bce0ba454a6763b9dcea270e}`

## Objective
Find the real origin of Ghost Protocol's hidden service.

## Steps
1. Entrypoint is a Tor hidden service (leak site "GHOST PROTOCOL"):
   `http://kuwtts5woapj65kx2ioroqfbc4lkqf4ynpe4w6xoyz7tcndva2quwcad.onion/`
   Fetched over Tor:
   ```
   curl --socks5-hostname 127.0.0.1:9050 http://<onion>/
   ```
2. `/recruitment.html` links an operational brief PDF:
   `/brief/ghost-protocol-brief.pdf`
3. The PDF (Producer: Skia/PDF, Author: GHOST) carries an **embedded file** —
   a thumbnail `thumb.jpg` declared via a PDF `/Filespec` (AFRelationship thumbnail):
   ```
   pdfinfo / strings -> /F (thumb.jpg) ... /Type /Filespec
   pdfdetach -saveall -o out brief/ghost-protocol-brief.pdf
   ```
4. The extracted `thumb.jpg` still has its **EXIF** intact (the "we scrub what we
   publish ... not infallible" hint). `exiftool thumb.jpg`:
   ```
   Make           : GhostCMS 1.4
   Software       : GhostCMS 1.4 asset-pipeline
   User Comment   : origin=162.243.72.135 svc=messaging src=pwn{1ff7a378bce0ba454a6763b9dcea270e}
   ```

## Result
- Flag: `pwn{1ff7a378bce0ba454a6763b9dcea270e}`
- Bonus intel: real origin IP **162.243.72.135**, service **messaging**
  (→ GhostTalk operator messaging app on tcp/50505, used by later flags).

## Key technique
PDF embedded-file (attachment) extraction + EXIF metadata on a thumbnail the
operator forgot to strip — classic hidden-service origin deanonymization via
published-asset metadata.
