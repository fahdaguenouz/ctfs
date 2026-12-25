# Flag 7 — Do Roses Leak Their Email? (150 pts) — flag format pwn{email}

**Flag:** `pwn{Vincent.Moss@ghostpro.to}`

## Objective
Find the real email of the operator behind the handle **whiterose**.

## Why the obvious guesses were wrong
The laptop and C2 artifacts only ever exposed:
- `whiterose@proton.me` — the laptop `.gitconfig` identity (**rejected**)
- `whiterose881@ghostpro.to` / `whiterose@ghostpro.to` — handle-based guesses (**rejected**)

None of those is the leak. The challenge name is the hint: a *rose* leaks its email
**publicly**, not on the box.

## Recon → the leak
Two identifiers were already pinned to the operator:
- **Flag 6:** the HiveBeacon PDB path gave the Windows handle **`Whiterose881`**
  (`C:\Users\Whiterose881\source\repos\HiveBeacon\...`).

Pivoting that handle to GitHub finds the operator's public repo:

**`https://github.com/Whiterose881/vault`** — *"port-knocking gate"*, created 2026-12-19.

The repo code isn't the point — the **git commit author metadata** is. Listing the
commit authors (GitHub REST API) shows the account normally commits through the web
UI (noreply address), **except the initial commit**, which was pushed from a local
clone and therefore carries the author's real `user.email`:

```bash
curl -s https://api.github.com/repos/Whiterose881/vault/commits?per_page=100 \
 | jq -r '.[] | "\(.sha[0:10]) \(.commit.author.name) <\(.commit.author.email)>"'
# c9799ff4a7  Vincent Moss <Vincent.Moss@ghostpro.to>   <- Initial commit
# 58f7770096  Vincent Moss <Vincent.Moss@ghostpro.to>   <- Merge
# 39bd35d69a  Whiterose <86237279+Whiterose881@users.noreply.github.com>  (web edit)
# ...
```

The operator's true identity and email leak straight out of the `Initial commit`:
**Vincent Moss `<Vincent.Moss@ghostpro.to>`**.

## Result
`pwn{Vincent.Moss@ghostpro.to}`

## Key techniques
OSINT handle pivot (`Whiterose881` → GitHub) → **git commit-author metadata leak**:
a web-UI account's one local commit exposes the real `user.email`. Author metadata
is never scrubbed by `.gitconfig` changes made after the fact.
