# Store Jingle (Audio Steganography)

**Platform:** HackFury - North Pole CTF  
**Category:** Steganography / Audio  
**Difficulty:** Medium  

## Challenge

> A short word is hidden in the first (left) channel of this clip, not in anything you can hear. Recover it and submit that word.

> Recover the staff reward the contractor hid in the audio and submit it as the flag.

**Files:** `store_jingle.7z` containing `store_jingle.wav`

## Recon

Basic file analysis:

```
store_jingle.wav
  Format:    WAV (PCM signed 16-bit little-endian)
  Channels:  2 (stereo)
  Rate:      44100 Hz
  Frames:    330750 (7.5 seconds)
```

The WAV metadata (LIST/INFO/ICMT chunk) contains:

```
in-store promo FROSTYFIVE expired 2026-12-01 do not reissue
```

The left channel is ~25x quieter than the right across all frequencies (spectral ratio ~0.04), which immediately suggests the left channel carries a separate embedded signal rather than normal audio content.

## Solution

### Q1: Hidden word in the left channel

The key insight is that "not in anything you can hear" points to **spectrogram steganography** -- text painted into the frequency domain, invisible to the ear but visible when the audio is plotted as a spectrogram.

Generating a spectrogram of the left channel:

```python
import numpy as np
import wave
import matplotlib.pyplot as plt

with wave.open("store_jingle.wav", "rb") as w:
    raw = w.readframes(w.getnframes())

samples = np.frombuffer(raw, dtype=np.int16)
left = samples[0::2].astype(np.float64)

fig, ax = plt.subplots(figsize=(24, 10))
ax.specgram(left, NFFT=2048, Fs=44100, noverlap=1900, cmap='inferno')
ax.set_ylim(0, 15000)
plt.savefig("spectrogram_left.png", dpi=200)
```

Result:

![Left channel spectrogram](spectrogram_left.png)

The word **SLEIGH** is clearly visible in the spectrogram between 1.3s and 3.1s, painted across the 2000-5000 Hz frequency band.

**Answer:** `SLEIGH`

### Q2: Staff reward (flag) -- LSB steganography with XOR key

The flag is hidden using **LSB steganography** in the left channel samples, XOR'd with the key from Q1.

**Step 1:** Extract the least significant bit (bit 0) of every 16-bit sample in the left channel, packing them MSB-first into bytes:

```python
import wave, struct

with wave.open("store_jingle.wav", "rb") as w:
    raw = w.readframes(w.getnframes())
    nframes = w.getnframes()

left_lsbs = []
for i in range(nframes):
    sample = struct.unpack_from('<h', raw, i * 4)[0]
    left_lsbs.append(sample & 1)

# Pack into bytes (MSB-first)
raw_bytes = bytearray()
for i in range(len(left_lsbs) // 8):
    byte = 0
    for b in range(8):
        byte = (byte << 1) | left_lsbs[i*8 + b]
    raw_bytes.append(byte)
```

**Step 2:** XOR the extracted bytes with the repeating key `SLEIGH` (the hidden word from Q1):

```python
key = b'SLEIGH'
decoded = bytearray(len(raw_bytes))
for i in range(len(raw_bytes)):
    decoded[i] = raw_bytes[i] ^ key[i % len(key)]

print(decoded[:50])
# b'HackFury{b47263b6c5cc3d6371cdbd7a7ea6156f}'
```

The flag appears immediately at byte 0.

**Flag:** `HackFury{b47263b6c5cc3d6371cdbd7a7ea6156f}`

### Bonus: Right channel spectrogram

The right channel also contains spectrogram-painted text: **NOEL 2026** is visible between ~4.0s and 6.0s.

![Right channel spectrogram](spectrogram_right_zoom.png)

## Dead Ends

| Approach | Result |
|----------|--------|
| FROSTYFIVE from metadata | Red herring / decoy (expired promo code in ICMT chunk) |
| Raw LSB extraction (no XOR) | Garbage -- need the SLEIGH XOR key from Q1 |
| Frequency-to-letter mapping | 100ms blocks too coarse; frequencies didn't map to alphabet |
| steghide extraction | No passphrase worked (not steghide format) |
| LSB bitmap at various widths | No readable text pattern |
| XOR with FROSTYFIVE / NOEL2026 | Wrong keys -- only SLEIGH works |

## Techniques Used

### Spectrogram Steganography
Text painted into the frequency domain, invisible to the ear but visible in a time-frequency spectrogram plot. Tools: `matplotlib.pyplot.specgram()`, Audacity spectrogram view, `sox`.

### LSB Steganography with XOR
Data embedded in the least significant bits of audio samples, then XOR'd with a repeating key. The two challenges are chained: solving Q1 (spectrogram) gives the decryption key (SLEIGH) needed for Q2 (LSB extraction). This is a common CTF pattern where one layer's answer unlocks the next.

Key indicators:
- One channel significantly quieter than the other (carrying the embedded signal)
- Challenge hints about data being "not audible" or "not in what you can hear"
- Raw LSB extraction producing noise suggests XOR or other encoding on top
