#!/usr/bin/env python3
"""cardcheck: batch-validate gift card codes against the balance API."""
import sys, json, urllib.request

def check(code, cfg):
    req = urllib.request.Request(cfg["api"] + "/balance",
        data=json.dumps({"code": code}).encode(),
        headers={"Authorization": "Bearer " + cfg["api_key"]})
    return urllib.request.urlopen(req).read()

if __name__ == "__main__":
    cfg = json.load(open("config.json"))
    for line in sys.stdin:
        print(check(line.strip(), cfg))
