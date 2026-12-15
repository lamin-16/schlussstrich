# SPDX-License-Identifier: MIT
# Copyright (c) 2026 lamin-16
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Lizenzkopf(unittest.TestCase):
    def test_jede_quelldatei_hat_lizenzkopf(self):
        fehlt = []
        for p in sorted(ROOT.rglob("*")):
            if ".git" in p.parts or not p.is_file() or p.suffix not in {".py", ".go", ".sh", ".sql"}:
                continue
            if "SPDX-License-Identifier: MIT" not in p.read_text(encoding="utf-8")[:300]:
                fehlt.append(str(p.relative_to(ROOT)))
        self.assertEqual(fehlt, [])
