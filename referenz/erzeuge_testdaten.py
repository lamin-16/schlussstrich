# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
"""Erzeugt die Testdaten für die Referenz-Prüfer aus der Kettenformel des Hauptprogramms."""
import hashlib
import importlib.util
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parent

EINTRAEGE = [
    ("Beispiel A", "erstanfrage", "2026-01-05", "2026-02-04"),
    ("Beispiel B", "auskunft", "2026-01-06", "2026-02-05"),
    ("Müller Datenhandel GmbH", "erstanfrage", "2026-01-07", "2026-02-06"),
]


def hauptprogramm():
    spec = importlib.util.spec_from_file_location("schlussstrich", ROOT / "schlussstrich.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def zeilen():
    m = hauptprogramm()
    prev, out = "", []
    for i, (broker, art, am, frist) in enumerate(EINTRAEGE, 1):
        inhalt = hashlib.sha256(f"Betreff {i}\nText {i}".encode("utf-8")).hexdigest()
        kette = m._kette(prev, broker, art, am, frist, inhalt)
        out.append([broker, art, am, frist, inhalt, kette])
        prev = kette
    return out


def erzeuge():
    z = zeilen()
    gut = "".join("\t".join(r) + "\n" for r in z)
    man = [r[:] for r in z]
    man[1][2] = "2020-01-01"
    manipuliert = "".join("\t".join(r) + "\n" for r in man)
    kaputt = "\t".join(z[0]) + "\n" + "\t".join(z[1][:5]) + "\n"
    return {"gut.tsv": gut, "manipuliert.tsv": manipuliert, "kaputt.tsv": kaputt}


if __name__ == "__main__":
    ziel = HIER / "testdaten"
    ziel.mkdir(exist_ok=True)
    for name, text in erzeuge().items():
        with open(ziel / name, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print("geschrieben:", ziel / name)
