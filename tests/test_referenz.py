# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import importlib.util
import os
import shutil
import subprocess
import sys
import unittest
from argparse import Namespace
from datetime import date
from pathlib import Path
from unittest import mock

from test_schlussstrich import Basis

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "referenz"


def lade(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Referenz(Basis):
    def setUp(self):
        super().setUp()
        self.gen = lade("erzeuge_testdaten", REF / "erzeuge_testdaten.py")
        self.pruefer = lade("pruefkette_ref", REF / "python" / "pruefkette.py")

    def sende(self):
        self.m.cmd_import(Namespace(datei=self.csv([
            "A,a@example.com,eu,de,https://example.com/r",
            "Müller GmbH,b@example.com,eu,de,https://example.com/r"]), streng=False))
        os.environ["SCHLUSSSTRICH_SMTP_PASS"] = "x"
        with mock.patch.object(self.m.smtplib, "SMTP"), mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_senden(Namespace(limit=None, echt=True, pause=0))

    def test_testdaten_stimmen_mit_hauptprogramm_ueberein(self):
        for name, soll in self.gen.erzeuge().items():
            with open(REF / "testdaten" / name, encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), soll, name)

    def test_pruefer_ergebnisse_auf_testdaten(self):
        d = REF / "testdaten"
        self.assertEqual(self.pruefer.pruefe(d / "gut.tsv"), ("intakt", 3))
        self.assertEqual(self.pruefer.pruefe(d / "manipuliert.tsv"), ("unterbrochen", 2))
        self.assertEqual(self.pruefer.pruefe(d / "kaputt.tsv"), ("ungueltig", 2))

    def test_export_wird_vom_pruefer_akzeptiert(self):
        self.sende()
        ziel = self.home / "kette.tsv"
        self.m.cmd_kettenexport(Namespace(datei=str(ziel)))
        self.assertEqual(self.pruefer.pruefe(ziel), ("intakt", 2))

    def test_manipulierter_export_wird_erkannt(self):
        self.sende()
        ziel = self.home / "kette.tsv"
        self.m.cmd_kettenexport(Namespace(datei=str(ziel)))
        with open(ziel, encoding="utf-8", newline="") as f:
            text = f.read()
        with open(ziel, "w", encoding="utf-8", newline="") as f:
            f.write(text.replace(date.today().isoformat(), "2020-01-01", 1))
        self.assertEqual(self.pruefer.pruefe(ziel), ("unterbrochen", 1))

    @unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "braucht bash")
    def test_pruefen_sh_mit_python_pruefer(self):
        r = subprocess.run(["bash", str(REF / "pruefen.sh"), sys.executable, str(REF / "python" / "pruefkette.py")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
