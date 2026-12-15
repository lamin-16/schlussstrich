# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import os
from argparse import Namespace
from unittest import mock

from test_schlussstrich import Basis, PROFIL


class Auskunft(Basis):
    def b(self, **kw):
        d = dict(name="Firma X", email="d@example.com", region="eu", sprache="de")
        d.update(kw)
        return d

    def test_brief_deutsch(self):
        s, t, frist = self.m.brief(PROFIL, self.b(), auskunft=True)
        self.assertIn("Art. 15 DSGVO", s)
        self.assertIn("Kopie", t)
        self.assertIn("Art. 12 Abs. 3", t)
        self.assertEqual(frist, 30)

    def test_brief_englisch(self):
        _, t, _ = self.m.brief(PROFIL, self.b(sprache="en"), auskunft=True)
        self.assertIn("Art. 15 GDPR", t)

    def test_nur_eu_und_nur_mit_quelle_und_nur_einmal(self):
        self.m.cmd_import(Namespace(datei=self.csv([
            "Eu Mit,a@example.com,eu,de,https://example.com/r",
            "Eu Ohne,b@example.com,eu,de,",
            "Kalifornien,c@example.com,us-ca,en,https://example.com/r"]), streng=False))
        os.environ["SCHLUSSSTRICH_SMTP_PASS"] = "x"
        args = Namespace(limit=0, echt=True, pause=0)
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp, mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_auskunft(args)
            self.assertEqual(smtp.return_value.send_message.call_count, 1)
            self.m.cmd_auskunft(args)
            self.assertEqual(smtp.return_value.send_message.call_count, 1)
        arten = self.m.db().execute("SELECT broker,art FROM log").fetchall()
        self.assertEqual(arten, [("Eu Mit", "auskunft")])

    def test_probelauf_sendet_nichts(self):
        self.m.cmd_import(Namespace(datei=self.csv(["A,a@example.com,eu,de,https://example.com/r"]), streng=False))
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp:
            self.m.cmd_auskunft(Namespace(limit=0, echt=False, pause=0))
            smtp.assert_not_called()
