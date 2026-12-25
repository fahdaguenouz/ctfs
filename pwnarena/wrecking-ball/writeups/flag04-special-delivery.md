# Flag 4 — Special Delivery (50 pts)

**Flag:** `pwn{380cfaa77a5278c5cec2aea8b217a389}`

## Objective
Reach the handler-only `#builds` channel ("agent drops"), where the staged
malware build ("special delivery") is posted.

## Path
After escalating to `admin` (Flag 3), the admin-gated `/builds` view is reachable:
```python
@app.get("/builds")
def builds():
    if not sess or rank(sess["tier"]) < TIER_RANK["admin"]: abort(403)
    ...
    return render_template("builds.html", ..., flag_builds=_flags()["L3"])
```
```
GET /builds   (with the tier=admin session)  -> 200
```
The `#builds` thread "agent drops" contains the handler conversation and the
staged attachment `hivebeacon.zip`. whiterose's message carries the marker:
```
whiterose: ... handoff marker: pwn{380cfaa77a5278c5cec2aea8b217a389}
```

## Result
`pwn{380cfaa77a5278c5cec2aea8b217a389}`

## Key technique
Admin-only channel reached via the Flag 3 privilege escalation; the "special
delivery" (the agent drop) carries the flag as its handoff marker.
