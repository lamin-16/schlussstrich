# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KENNUNG = "SPDX-License-Identifier: Apache-2.0"


class Lizenzkopf(unittest.TestCase):
    def test_jede_quelldatei_hat_lizenzkopf(self):
        fehlt = []
        for p in sorted(ROOT.rglob("*")):
            if ".git" in p.parts or not p.is_file() or p.suffix not in {".py", ".go", ".sh", ".sql", ".zig", ".d", ".cr", ".v", ".adb", ".nim", ".ml", ".hs", ".chpl"}:
                continue
            if KENNUNG not in p.read_text(encoding="utf-8")[:300]:
                fehlt.append(str(p.relative_to(ROOT)))
        self.assertEqual(fehlt, [])

    def test_lizenzdatei_ist_apache(self):
        text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("Apache License", text)
        self.assertIn("Version 2.0, January 2004", text)
        self.assertIn("END OF TERMS AND CONDITIONS", text)
        self.assertTrue((ROOT / "NOTICE").is_file())
