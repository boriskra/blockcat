"""License classification in the catalog build: python -m unittest discover tests"""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build"))
from build_catalog import spdx  # noqa: E402


class Licenses(unittest.TestCase):
    def check(self, raw, expr, cls):
        self.assertEqual(spdx(raw), (expr, cls), raw)

    def test_known_permissive(self):
        for raw in ("MIT", "Apache-2.0", "BSD-3-Clause", "ISC", "0BSD", "Unlicense", "BSL-1.0", "mit"):
            self.assertEqual(spdx(raw)[1], "permissive", raw)
        self.check("MIT License", "MIT", "permissive")
        self.check("Apache Software License", "Apache-2.0", "permissive")

    def test_permissive_is_an_allowlist(self):
        for raw in ("LICENSE.txt", "LICENSE", "Various", "any-OSI", "MIT-like", "ASL", "Vim", "SomeNewLicense-1.0"):
            self.check(raw, raw, "unrecognized")

    def test_source_available_and_restricted_are_not_open(self):
        for raw in ("Elastic-2.0", "ELv2", "BUSL-1.1", "SSPL-1.0", "FSL-1.1-MIT", "SUL-1.0", "CC-BY-NC-ND-4.0",
                    "CC-BY-NC-4.0", "LicenseRef-All-Rights-Reserved", "LicenseRef-FICO-Shrinkwrap-License"):
            self.assertEqual(spdx(raw)[1], "not-open-or-custom", raw)
        for raw in ("SEE LICENSE IN LICENSE.md", "UNLICENSED", "Proprietary", "Commercial"):
            self.check(raw, None, "not-open-or-custom")

    def test_copyleft(self):
        for raw in ("GPL-3.0-only", "GPL-2.0-or-later", "LGPL-2.1", "AGPL-3.0", "LGPLv3", "GPLv2+", "GPL", "MPL-2.0",
                    "EPL-2.0", "EUPL-1.2", "OSL-3.0", "ODbL-1.0"):
            self.assertEqual(spdx(raw)[1], "copyleft", raw)

    def test_expressions(self):
        self.check("MIT OR Apache-2.0", "MIT OR Apache-2.0", "permissive")
        self.check("MIT OR GPL-3.0", "MIT OR GPL-3.0", "permissive")      # the user may pick MIT
        self.check("GPL-2.0-only OR GPL-3.0-only", "GPL-2.0-only OR GPL-3.0-only", "copyleft")
        self.check("MIT AND GPL-3.0", "MIT AND GPL-3.0", "copyleft")       # both apply
        self.check("MIT AND CC-BY-4.0", "MIT AND CC-BY-4.0", "permissive")
        self.check("MIT AND LICENSE.txt", "MIT AND LICENSE.txt", "unrecognized")
        self.check("MIT AND Elastic-2.0", "MIT AND Elastic-2.0", "not-open-or-custom")
        self.check("Elastic-2.0 OR MIT", "Elastic-2.0 OR MIT", "permissive")
        self.check("Apache-2.0 WITH LLVM-exception", "Apache-2.0 WITH LLVM-exception", "permissive")
        self.check("GPL-2.0-only WITH Classpath-exception-2.0", "GPL-2.0-only WITH Classpath-exception-2.0", "copyleft")

    def test_missing_and_unparseable(self):
        self.check("", None, "unknown")
        self.check(None, None, "unknown")
        self.check("(MIT OR Apache-2.0)", None, "unrecognized")
        self.check("BSD, Public Domain", None, "unrecognized")


if __name__ == "__main__":
    unittest.main()
