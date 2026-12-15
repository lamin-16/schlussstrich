# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import gc, importlib.util, json, os, re, shutil, sqlite3, tempfile, unittest
from argparse import Namespace
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


def lade(home):
    os.environ["SCHLUSSSTRICH_HOME"] = str(home)
    spec = importlib.util.spec_from_file_location("schlussstrich", ROOT / "schlussstrich.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PROFIL = {"name": "Max Muster", "daten": {"E-Mail": "max@example.com"},
          "smtp": {"host": "smtp.example.org", "port": 587, "user": "max"}}


class Basis(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        (self.home / "profil.json").write_text(json.dumps(PROFIL), encoding="utf-8")
        self.m = lade(self.home)

    def tearDown(self):
        gc.collect()
        shutil.rmtree(self.home, ignore_errors=True)

    def csv(self, zeilen):
        p = self.home / "b.csv"
        p.write_text("name,email,region,sprache,quelle\n" + "\n".join(zeilen) + "\n", encoding="utf-8")
        return str(p)


class Briefe(Basis):
    def b(self, **kw):
        d = dict(name="Firma X", email="d@example.com", region="eu", sprache="de")
        d.update(kw)
        return d

    def test_deutsch_eu(self):
        s, t, frist = self.m.brief(PROFIL, self.b())
        self.assertIn("DSGVO", t)
        self.assertIn("30 Tagen", t)
        self.assertIn("Firma X", t)
        self.assertIn("Max Muster", s)
        self.assertEqual(frist, 30)

    def test_englisch_kalifornien(self):
        _, t, frist = self.m.brief(PROFIL, self.b(region="us-ca", sprache="en"))
        self.assertIn("CCPA", t)
        self.assertIn("45 days", t)
        self.assertEqual(frist, 45)

    def test_unbekannte_region_faellt_zurueck(self):
        _, t, frist = self.m.brief(PROFIL, self.b(region="zz"))
        self.assertIn("geltende Datenschutzgesetze", t)
        self.assertEqual(frist, 30)

    def test_brief_verlangt_keinen_ausweis(self):
        _, t, _ = self.m.brief(PROFIL, self.b())
        self.assertIn("Ausweisdokumente übermittle ich nicht", t)

    def test_leere_felder_fehlen_im_brief(self):
        p = dict(PROFIL, daten={"E-Mail": "max@example.com", "Telefon": ""})
        _, t, _ = self.m.brief(p, self.b())
        self.assertNotIn("Telefon", t)


class Daten(Basis):
    def test_import_streng_ueberspringt_ohne_quelle(self):
        pfad = self.csv(["A,a@example.com,eu,de,", "B,b@example.com,eu,de,https://example.com/r"])
        self.m.cmd_import(Namespace(datei=pfad, streng=True))
        n = self.m.db().execute("SELECT COUNT(*) FROM broker").fetchone()[0]
        self.assertEqual(n, 1)

    def test_pruefen_exit_code(self):
        self.m.cmd_import(Namespace(datei=self.csv(["A,a@example.com,eu,de,"]), streng=False))
        with self.assertRaises(SystemExit) as r:
            self.m.cmd_pruefen(Namespace())
        self.assertEqual(r.exception.code, 1)

    def test_pruefen_ok_mit_quelle(self):
        self.m.cmd_import(Namespace(datei=self.csv(["A,a@example.com,eu,de,https://example.com/r"]), streng=False))
        with self.assertRaises(SystemExit) as r:
            self.m.cmd_pruefen(Namespace())
        self.assertEqual(r.exception.code, 0)

    def test_ungueltige_email_wird_ignoriert(self):
        self.m.cmd_import(Namespace(datei=self.csv(["A,keine-mail,eu,de,https://example.com/r"]), streng=False))
        self.assertEqual(self.m.db().execute("SELECT COUNT(*) FROM broker").fetchone()[0], 0)

    def test_migration_alter_datenbank(self):
        db = self.home / "verlauf.db"
        c = sqlite3.connect(db)
        c.execute("CREATE TABLE broker(name TEXT PRIMARY KEY, email TEXT NOT NULL, region TEXT, sprache TEXT)")
        c.execute("INSERT INTO broker VALUES('Alt','x@example.com','eu','de')")
        c.commit(); c.close()
        cols = [r[1] for r in self.m.db().execute("PRAGMA table_info(broker)")]
        self.assertIn("quelle", cols)

    def test_offen_ohne_bereits_gesendete(self):
        self.m.cmd_import(Namespace(datei=self.csv(
            ["A,a@example.com,eu,de,https://example.com/r", "B,b@example.com,eu,de,https://example.com/r"]), streng=False))
        c = self.m.db()
        c.execute("INSERT INTO log(broker,art,am,frist) VALUES('A','erstanfrage','2026-01-01','2026-01-31')")
        c.commit()
        namen = [b["name"] for b in self.m.offen(c, Namespace(limit=0))]
        self.assertEqual(namen, ["B"])


class Senden(Basis):
    def test_echt_senden_nur_mit_quelle(self):
        self.m.cmd_import(Namespace(datei=self.csv(
            ["Ohne,o@example.com,eu,de,", "Mit,m@example.com,eu,de,https://example.com/r"]), streng=False))
        os.environ["SCHLUSSSTRICH_SMTP_PASS"] = "x"
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp, mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_senden(Namespace(limit=0, echt=True, pause=0))
            srv = smtp.return_value
            self.assertEqual(srv.send_message.call_count, 1)
            self.assertEqual(srv.send_message.call_args[0][0]["To"], "m@example.com")
        rows = self.m.db().execute("SELECT broker,frist FROM log").fetchall()
        self.assertEqual([r[0] for r in rows], ["Mit"])
        self.assertEqual(rows[0][1], (date.today() + timedelta(days=30)).isoformat())

    def test_probelauf_sendet_nichts(self):
        self.m.cmd_import(Namespace(datei=self.csv(["A,a@example.com,eu,de,https://example.com/r"]), streng=False))
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp:
            self.m.cmd_senden(Namespace(limit=0, echt=False, pause=0))
            smtp.assert_not_called()
        self.assertEqual(self.m.db().execute("SELECT COUNT(*) FROM log").fetchone()[0], 0)


class Hygiene(unittest.TestCase):
    ERLAUBT = {"example.com", "example.org", "example.net", "bfdi.bund.de", "users.noreply.github.com"}

    def test_keine_privaten_daten_im_repo(self):
        mail = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
        tel = re.compile(r"\+\d{8,}")
        for pfad in ROOT.rglob("*"):
            if not pfad.is_file() or ".git" in pfad.parts:
                continue
            if pfad.suffix not in {".py", ".go", ".md", ".csv", ".sql", ".sh", ".yml", ".json", ".txt"}:
                continue
            text = pfad.read_text(encoding="utf-8", errors="ignore")
            for m in mail.finditer(text):
                self.assertIn(m.group(1).lower(), self.ERLAUBT, f"{pfad.name}: {m.group(0)}")
            self.assertIsNone(tel.search(text), f"Telefonnummer in {pfad.name}")


if __name__ == "__main__":
    unittest.main()
