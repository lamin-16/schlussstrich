# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import os
from argparse import Namespace
from pathlib import Path
from unittest import mock

from test_schlussstrich import Basis


class Beweis(Basis):
    def sende(self, zeilen):
        self.m.cmd_import(Namespace(datei=self.csv(zeilen), streng=False))
        os.environ["SCHLUSSSTRICH_SMTP_PASS"] = "x"
        with mock.patch.object(self.m.smtplib, "SMTP"), mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_senden(Namespace(limit=0, echt=True, pause=0))

    def test_eintraege_sind_verkettet_und_intakt(self):
        self.sende(["A,a@example.com,eu,de,https://example.com/r", "B,b@example.com,eu,de,https://example.com/r"])
        rows = self.m.db().execute("SELECT kette,inhalt_hash FROM log ORDER BY id").fetchall()
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(len(r[0]) == 64 and len(r[1]) == 64 for r in rows))
        self.assertNotEqual(rows[0][0], rows[1][0])
        self.m.cmd_pruefkette(Namespace())

    def test_veraenderung_wird_erkannt(self):
        self.sende(["A,a@example.com,eu,de,https://example.com/r", "B,b@example.com,eu,de,https://example.com/r"])
        c = self.m.db()
        c.execute("UPDATE log SET am='2020-01-01' WHERE broker='A'")
        c.commit()
        with self.assertRaises(SystemExit) as r:
            self.m.cmd_pruefkette(Namespace())
        self.assertIn("unterbrochen", str(r.exception))

    def test_geloeschter_eintrag_wird_erkannt(self):
        self.sende(["A,a@example.com,eu,de,https://example.com/r", "B,b@example.com,eu,de,https://example.com/r"])
        c = self.m.db()
        c.execute("DELETE FROM log WHERE broker='A'")
        c.commit()
        with self.assertRaises(SystemExit):
            self.m.cmd_pruefkette(Namespace())

    def test_alte_eintraege_ohne_kette_werden_ignoriert(self):
        c = self.m.db()
        c.execute("INSERT INTO log(broker,art,am,frist) VALUES('Alt','erstanfrage','2026-01-01','2026-01-31')")
        c.commit()
        self.m.cmd_pruefkette(Namespace())

    def test_beschwerdeentwurf(self):
        self.sende(["Firma X,a@example.com,eu,de,https://example.com/r"])
        ziel = self.home / "b.md"
        self.m.cmd_beschwerde(Namespace(broker="Firma X", ausgabe=str(ziel)))
        text = Path(ziel).read_text(encoding="utf-8")
        letzter = self.m.db().execute("SELECT kette FROM log").fetchone()[0]
        for erwartet in ("Art. 77 DSGVO", "Firma X", "Max Muster", "Löschungsverlangen", letzter):
            self.assertIn(erwartet, text)
        self.assertIn("nicht vor", text)

    def test_beschwerde_nur_fuer_eu(self):
        self.sende(["Kalifornien,a@example.com,us-ca,en,https://example.com/r"])
        with self.assertRaises(SystemExit):
            self.m.cmd_beschwerde(Namespace(broker="Kalifornien", ausgabe=str(self.home / "x.md")))

    def test_beschwerde_ohne_eintraege(self):
        with self.assertRaises(SystemExit):
            self.m.cmd_beschwerde(Namespace(broker="Gibt es nicht", ausgabe=None))
