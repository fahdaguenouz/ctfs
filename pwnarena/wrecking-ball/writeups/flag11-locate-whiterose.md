# Flag 11 — Locate Whiterose (150 pts) — flag format pwn{city.country}

**Flag:** `pwn{Krakow.Poland}`

## Objective
Find the city/country whiterose operates from.

## Path
After forging the panel admin cookie (see Flag 10), `files.php` exposes an
**implant file browser** into the one `operator`-type beacon —
`whiterose-laptop` (bid `f0c7a2`) — rooted at `/opt/aydi-fs` (a mirror of her
Ubuntu laptop). Only that beacon returns a live tree; it also supports recursive
content search (`?b=f0c7a2&q=...`).

Browsing her laptop:
```
/etc/timezone                      -> Europe/Warsaw                (Poland)
/etc/NetworkManager/system-connections/
    FunBox-7A20.nmconnection       -> SSID FunBox-7A20 (Orange Poland router)
    hotel TRECIUS.nmconnection
    Klub RE.nmconnection           -> "Klub Re"  == club in Kraków, ul. św. Krzyża 4
    milonga.nmconnection           -> tango milonga (Kraków)
```
The saved Wi‑Fi networks pin the city: **Klub Re** is a well-known club in
**Kraków**, `milonga` and the hotel are local venues, `FunBox` is Orange Poland's
home-router brand, and the timezone is `Europe/Warsaw` (Poland). → **Kraków, Poland**.

## Result
`pwn{Krakow.Poland}`  (accepted; `Kraków.Poland` with diacritic was the fallback)

## Key techniques
Panel admin (PHP object-injection cookie) → implant file browser into the
operator's own workstation → geolocation from timezone + saved Wi‑Fi SSIDs.
