# Flag 5 — Zip It and Rip It (100 pts) — flag format pwn{password}

**Flag:** `pwn{babyghost1}`

## Objective
Recover the passphrase on the staged malware archive `hivebeacon.zip`
(the handlers said "zip is under the usual passphrase").

## Steps
1. Download the attachment from the admin `#builds` channel:
   ```
   GET /download/1   (tier=admin session)  -> hivebeacon.zip  (contains HiveBeacon.exe)
   ```
2. The ZIP entry is encrypted (traditional ZipCrypto, general-purpose flag bit 0x1):
   ```
   unzip -l hivebeacon.zip         # lists HiveBeacon.exe
   unzip -P x hivebeacon.zip       # "unable to get password"
   ```
3. No zip2john/jumbo or rockyou on PATH in the expected place; brute-forced
   ZipCrypto directly against rockyou with Python's `zipfile`, parallelised over
   all cores (`zipbrute_mp.py`):
   ```
   python3 zipbrute_mp.py 12       # -> FOUND: babyghost1
   ```
4. Extract:
   ```
   unzip -P babyghost1 hivebeacon.zip      # HiveBeacon.exe (PE32+ x64)
   ```

## Result
`pwn{babyghost1}`  (password = `babyghost1`)

## Key technique
ZipCrypto dictionary attack (rockyou), multiprocessing brute in pure Python when
the usual cracking tools weren't installed.
