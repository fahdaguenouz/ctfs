# CTF Writeup: "Lost at the Staff" (Tannenbaum & Co USB)

**Challenge Type:** USB Drop Analysis / Image Forensics / QR Code Decoding  
**Event:** HackFury — North Pole CTF  
**Archive:** `usb_dump.7z`  
**Files:** `loyalty_card.png`, `order_receipts.txt`, `picking_list.csv`, `staff_chat_export.txt`, `README_FIRST.txt`  
**Flag:** `HackFury{d4994e79deb6cbb7062e5f81560346b6}`

---

## 1. Challenge Objective

Recover the one-off prize code printed on the owner's loyalty card and submit it as the flag.

---

## 2. Evidence

| File | Description |
|------|-------------|
| `README_FIRST.txt` | Context about the USB contents |
| `loyalty_card.png` | Corrupted digital nice-list card (won't open) |
| `order_receipts.txt` | Click-and-collect slips |
| `picking_list.csv` | Floor team picking list |
| `staff_chat_export.txt` | Oak Street party thread chat |

---

## 3. Investigation

### Step 1 — Understanding the USB Contents

`README_FIRST.txt` describes the USB as property of the Oak Street store, containing:
- `order_receipts.txt` — click-and-collect slips
- `picking_list.csv` — what the floor team pulls
- `staff_chat_export.txt` — party thread
- `loyalty_card.png` — "my digital nice-list card, it went weird after I copied it off the kiosk, it will not open any more"

The loyalty card is the key file — it's corrupted and won't open.

### Step 2 — Fixing the Corrupted PNG

The `loyalty_card.png` file had its first 8 bytes (PNG signature) zeroed out:

```
00000000: 0000 0000 0000 000d 4948 4452  ............IHDR
```

A valid PNG starts with the signature: `\x89PNG\r\n\x1a\n` (`89 50 4E 47 0D 0A 1A 0A`).

**Fix:** Replaced the first 8 bytes with the correct PNG signature.

Result: `loyalty_card_fixed.png` — valid PNG, 360x360, 1-bit grayscale.

### Step 3 — Decoding the QR Code

The fixed image contained a QR code. Using `pyzbar` to decode:

```
Type: QRCODE
Data: HackFury{d4994e79deb6cbb7062e5f81560346b6}
Rect: Rect(left=33, top=33, width=294, height=294)
```

The QR code occupies most of the card (from offset 33,33 to 327,327) and encodes the flag directly.

---

## 4. Flag

**`HackFury{d4994e79deb6cbb7062e5f81560346b6}`**

---

## 5. Tools Used

- `py7zr` — extracted the `.7z` archive
- Python PIL/Pillow — analyzed and repaired the corrupted PNG
- `pyzbar` — decoded the QR code from the loyalty card
