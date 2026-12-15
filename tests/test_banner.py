# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import contextlib, io, os
from unittest import mock

from test_schlussstrich import Basis


class Banner(Basis):
    def tty(self, wert):
        fake = mock.MagicMock()
        fake.stdout.isatty.return_value = wert
        return mock.patch.object(self.m, "sys", fake)

    def test_ohne_terminal_keine_farbcodes(self):
        with self.tty(False):
            self.assertEqual(self.m.farbe("x", self.m.GOLD), "x")

    def test_im_terminal_mit_farbcodes(self):
        with self.tty(True), mock.patch.dict(os.environ):
            os.environ.pop("NO_COLOR", None)
            text = self.m.farbe("x", self.m.GOLD)
        self.assertTrue(text.startswith("\033[") and text.endswith(self.m.RESET) and "x" in text)

    def test_no_color_wird_beachtet(self):
        with self.tty(True), mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            self.assertEqual(self.m.farbe("x", self.m.GOLD), "x")

    def test_banner_zeigt_name_und_version(self):
        puffer = io.StringIO()
        with contextlib.redirect_stdout(puffer):
            self.m.banner()
        self.assertIn("SCHLUSSSTRICH", puffer.getvalue())
        self.assertIn(self.m.__version__, puffer.getvalue())

    def test_start_ohne_argumente_zeigt_banner_und_hilfe(self):
        puffer = io.StringIO()
        with mock.patch.object(self.m.sys, "argv", ["schlussstrich"]), contextlib.redirect_stdout(puffer):
            self.m.main()
        text = puffer.getvalue()
        self.assertIn("SCHLUSSSTRICH", text)
        self.assertIn("usage", text.lower())
