# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
"""Referenz-Prüfer in Python. Nutzung: python3 pruefkette.py DATEI"""
import hashlib
import sys


def pruefe(pfad):
    prev, n = "", 0
    with open(pfad, encoding="utf-8", newline="") as f:
        text = f.read()
    for zeile in text.split("\n"):
        zeile = zeile.rstrip("\r")
        if not zeile:
            continue
        felder = zeile.split("\t")
        if len(felder) != 6:
            return "ungueltig", n + 1
        n += 1
        broker, art, am, frist, inhalt, kette = felder
        roh = "|".join([prev, broker, art, am, frist, inhalt])
        if hashlib.sha256(roh.encode("utf-8")).hexdigest() != kette:
            return "unterbrochen", n
        prev = kette
    return "intakt", n


def main():
    if len(sys.argv) != 2:
        print("Nutzung: pruefkette DATEI", file=sys.stderr)
        return 2
    status, n = pruefe(sys.argv[1])
    print(status, n)
    return {"intakt": 0, "unterbrochen": 1}.get(status, 2)


if __name__ == "__main__":
    sys.exit(main())
