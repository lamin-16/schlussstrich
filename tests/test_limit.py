# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import contextlib, io, os
from argparse import Namespace
from unittest import mock

from test_schlussstrich import Basis


class Standardlimit(Basis):
    def viele(self, n=25):
        zeilen = [f"B{i:02d},b{i}@example.com,eu,de,https://example.com/r" for i in range(n)]
        self.m.cmd_import(Namespace(datei=self.csv(zeilen), streng=False))
        os.environ["SCHLUSSSTRICH_SMTP_PASS"] = "x"

    def test_senden_echt_ohne_limit_sendet_hoechstens_20(self):
        self.viele()
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp, mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_senden(Namespace(limit=None, echt=True, pause=0))
            self.assertEqual(smtp.return_value.send_message.call_count, 20)

    def test_auskunft_echt_ohne_limit_sendet_hoechstens_20(self):
        self.viele()
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp, mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_auskunft(Namespace(limit=None, echt=True, pause=0))
            self.assertEqual(smtp.return_value.send_message.call_count, 20)

    def test_ausdrueckliches_limit_gilt(self):
        self.viele()
        with mock.patch.object(self.m.smtplib, "SMTP") as smtp, mock.patch.object(self.m.time, "sleep"):
            self.m.cmd_senden(Namespace(limit=3, echt=True, pause=0))
            self.assertEqual(smtp.return_value.send_message.call_count, 3)

    def test_probelauf_ohne_limit_zeigt_alle(self):
        self.viele()
        puffer = io.StringIO()
        with contextlib.redirect_stdout(puffer):
            self.m.cmd_senden(Namespace(limit=None, echt=False, pause=0))
        self.assertIn("25 Anfragen", puffer.getvalue())
