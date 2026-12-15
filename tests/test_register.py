# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
from argparse import Namespace

from test_schlussstrich import Basis


def args(datei, **kw):
    d = dict(datei=datei, spalte_name=None, spalte_email=None,
             quelle="https://cppa.ca.gov/data_broker_registry")
    d.update(kw)
    return Namespace(**d)


class Register(Basis):
    def datei(self, text, bom=False):
        p = self.home / "register.csv"
        p.write_text(("\ufeff" if bom else "") + text, encoding="utf-8")
        return str(p)

    def test_importiert_nur_zeilen_mit_email(self):
        pfad = self.datei("Data Broker Name,Email Address,Website URL\n"
                          "Firma A,privacy [at] example.com,https://example.com\n"
                          "Firma B,,https://example.org\n"
                          "Firma C,\"Kontakt: privacy@example.net bitte\",https://example.net\n", bom=True)
        self.m.cmd_register(args(pfad))
        rows = self.m.db().execute("SELECT name,email,region,sprache,quelle FROM broker ORDER BY name").fetchall()
        self.assertEqual([r[:2] for r in rows],
                         [("Firma A", "privacy@example.com"), ("Firma C", "privacy@example.net")])
        self.assertTrue(all(r[2] == "us-ca" and r[3] == "en" and r[4].startswith("https://") for r in rows))

    def test_unbekannte_spalten_brechen_ab(self):
        pfad = self.datei("Spalte1,Spalte2\nx,y\n")
        with self.assertRaises(SystemExit):
            self.m.cmd_register(args(pfad))

    def test_spalten_koennen_angegeben_werden(self):
        pfad = self.datei("Firma,Kontakt\nFirma A,privacy@example.com\n")
        self.m.cmd_register(args(pfad, spalte_name="Firma", spalte_email="Kontakt"))
        self.assertEqual(self.m.db().execute("SELECT COUNT(*) FROM broker").fetchone()[0], 1)

    def test_ueberschreibt_vorhandene_nicht(self):
        c = self.m.db()
        c.execute("INSERT INTO broker(name,email,region,sprache,quelle) VALUES('Firma A','alt@example.com','eu','de','https://example.com/mein-beleg')")
        c.commit()
        pfad = self.datei("Data Broker Name,Email Address\nFirma A,neu@example.com\n")
        self.m.cmd_register(args(pfad))
        row = self.m.db().execute("SELECT email,region,quelle FROM broker WHERE name='Firma A'").fetchone()
        self.assertEqual(row, ("alt@example.com", "eu", "https://example.com/mein-beleg"))
