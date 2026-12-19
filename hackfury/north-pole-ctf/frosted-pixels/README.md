# Frosted Pixels

**Platform:** HackFury  
**Category:** Steganography  
**Difficulty:** Easy  

## Challenge

A holiday greeting card PNG is provided. Answer three questions: which PNG chunk type holds the comment and author, who the author is, and extract the hidden flag.

## Solution

### 1 — PNG Metadata (tEXt chunks)

Parsing the PNG chunks reveals three `tEXt` entries:

| Key     | Value                                                                                  |
|---------|----------------------------------------------------------------------------------------|
| Title   | North Pole Holiday Card 2026                                                           |
| Author  | Elf Pixelina                                                                           |
| Comment | Season's greetings! Some secrets are only visible to those who look at the least of things. |

The comment hints at **least significant bits**.

### 2 — LSB Steganography

The flag is hidden in the least significant bit of every pixel byte in the image. Extracting those bits, packing them into bytes, and reading until a null terminator reveals the plaintext flag.

```python
import zlib, struct

with open("frosted_card.png", "rb") as f:
    data = f.read()

# Decompress IDAT chunks, undo PNG row filters, collect LSBs
# ... (standard LSB extraction on raw pixel bytes)
```

## Answers

| # | Question | Answer |
|---|----------|--------|
| 1 | Which PNG chunk type holds comment and author? | `tEXt` |
| 2 | Who is the author? | `Elf Pixelina` |
| 3 | What is the flag? | `HackFury{fr0st3d_l34st_s1gn1f1c4nt_b1ts}` |

## Key Concepts

- **PNG tEXt chunks** — uncompressed key-value metadata stored alongside image data
- **LSB steganography** — embedding data in the lowest bit of pixel bytes; invisible to the eye but trivially extractable
