# Wrapped Gift — MetaCTF

**Platform:** MetaCTF  
**Category:** Forensics / Scripting

## Scenario

We're given a password-protected `.7z` archive. The challenge description says it has been "wrapped, and wrapped again, more times than anyone thought to count."

## Walkthrough

### Step 1 — Inspect the archive

Listing the archive contents (without extracting) showed two files:
- `layer1.7z` — 16,753 bytes (the next layer)
- `wKu0esnqArhs1ASHlgws08Zf.txt` — 1 byte

The archive is AES-encrypted, so a password is needed.

### Step 2 — Discover the password pattern

Common passwords ("password", "gift", "christmas", etc.) all failed. The breakthrough: the random-looking `.txt` filename itself — `wKu0esnqArhs1ASHlgws08Zf` — is the password for that layer.

Using it to extract:
```
$ 7z x -p"wKu0esnqArhs1ASHlgws08Zf" wrapped-gift.7z
→ layer1.7z (16,753 bytes)
→ wKu0esnqArhs1ASHlgws08Zf.txt contains: "S"
```

The txt file holds one character. `layer1.7z` has the same structure — another nested archive with its own txt file whose name is its password.

### Step 3 — Automate the unwrapping

With 71 nested layers, manual extraction isn't practical. We wrote a Python script using `py7zr`:

```python
import py7zr, os

archive = 'wrapped-gift.7z'
flag_chars = []

while True:
    with py7zr.SevenZipFile(archive, 'r') as z:
        names = [f.filename for f in z.list()]

    txt_name = next((n for n in names if n.endswith('.txt')), None)
    next_7z = next((n for n in names if n.endswith('.7z')), None)
    if not txt_name:
        break

    password = txt_name.replace('.txt', '')

    with py7zr.SevenZipFile(archive, 'r', password=password) as z:
        z.extractall('out')

    flag_chars.append(open(f'out/{txt_name}').read())
    archive = f'out/{next_7z}' if next_7z else None
    if not archive or not os.path.exists(archive):
        break

print(''.join(flag_chars))
```

### Step 4 — Collect the flag

The script peeled through all 71 layers in seconds, collecting one character per layer. Concatenating them all produced the flag: `SkillBit{I_Unwrapped_Every_Last_Layer_2ec92c0cd38ffdb10cec810d8d1caa70}`

## Techniques

- **Archive forensics** — Listing contents before extracting to find the password pattern
- **Pattern recognition** — The random-looking txt filename is the decryption password for its layer
- **Scripted extraction** — Automating 71 nested layers of AES-encrypted 7z archives with `py7zr`

## Stats

- 71 nested layers total
- Each layer AES-encrypted with a unique random password
- Each layer contributes one character to the flag

## Flag

`SkillBit{I_Unwrapped_Every_Last_Layer_2ec92c0cd38ffdb10cec810d8d1caa70}`
