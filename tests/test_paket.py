# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 lamin-16
import re
from pathlib import Path

from test_schlussstrich import Basis

ROOT = Path(__file__).resolve().parent.parent


class Paket(Basis):
    def pyproject(self):
        return (ROOT / "pyproject.toml").read_text(encoding="utf-8")

    def test_version_stimmt_mit_pyproject(self):
        v = re.search(r'^version = "([^"]+)"', self.pyproject(), re.M).group(1)
        self.assertEqual(v, self.m.__version__)

    def test_changelog_nennt_aktuelle_version(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## " + self.m.__version__, text)

    def test_pyproject_nennt_apache(self):
        self.assertIn('license = {text = "Apache-2.0"}', self.pyproject())
