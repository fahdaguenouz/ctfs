# Flag 9 — A MySQL Story, Dig the Base (350 pts)

**Flag:** `pwn{e3a9002375ea50f365240af51c6048eb}`

## Objective
Get into the HOLLOWPOINT C2 panel's database (162.243.90.43:44344) and dig out
the flag.

## Recon
The C2 panel (Apache/2.4.54, PHP/7.4.33) exposes **Adminer 4.6.2** at
`/adminer.php` (found by guessing common DB-admin paths — `/phpmyadmin` 404,
`/adminer.php` **200**). The backing MySQL is **not** on localhost socket or
`127.0.0.1:3306` (both refused). Probing hostnames through Adminer's error
messages located it on the Docker service host **`db`**:
```
server=db      -> "Access denied for user 'root'@'172.18.0.3'"   (reachable!)
server=mysql   -> getaddrinfo failed                             (no such host)
```
`root` with common/themed passwords was denied, and Adminer tripped a global
brute-force lockout ("try again in N minutes"), so guessing was a dead end.

## The break — Adminer 4.6.2 arbitrary file read
Adminer ≤ 4.6.2 is a MySQL *client*; point it at an attacker-controlled MySQL
server and that server can issue a `LOCAL INFILE` request to read any file off
the Adminer host (`config.php` holds the real DB creds). Steps:

1. Rogue MySQL server (`rogue_mysql.py`) that answers the handshake, then for the
   first `COM_QUERY` replies with a `0xFB`+filename packet; the client returns the
   file contents.
2. Exposed it on a public TCP endpoint (SSH tunnel) so the panel could reach it.
3. In Adminer: System **MySQL**, Server = `<public-endpoint>`, user/pass anything.
   On connect Adminer runs `SET NAMES …`, and the rogue server grabs
   **`config.php`**:
   ```php
   return [
     'host' => 'db', 'port' => 3306, 'name' => 'c2panel',
     'user' => 'c2app', 'pass' => 'a3c15347c06374004a2a891e',
   ];
   ```

## Dig the base
Logged Adminer into the real DB (`db` / `c2app` / `a3c15347c06374004a2a891e` /
`c2panel`). Tables: `operators`, `beacons`, `relay_config`, `tasks`.
```sql
SELECT name, value FROM relay_config;
-- ingest_relay  https://cdn-sync-04.ghostpro.to/ingest
-- build_channel MALDEV-MACHINE
-- deploy_token  pwn{e3a9002375ea50f365240af51c6048eb}
-- rotate_days   30
```

## Result
`pwn{e3a9002375ea50f365240af51c6048eb}` (relay_config.deploy_token)

## Key techniques
Exposed Adminer 4.6.2 → arbitrary file read via rogue MySQL `LOCAL INFILE` →
`config.php` DB creds → authenticated DB dump. The same foothold (DB + source
read) chains into Flags 7, 10, 11, 12.
