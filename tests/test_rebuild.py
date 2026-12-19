"""The published data can be rebuilt from itself: catalog -> inventory CSV -> build, byte for byte.

If you changed the build (taxonomy, scoring, license rules) and this fails, regenerate data/ and commit it with the change:

    python build/catalog_to_csv.py
    python build/build_catalog.py building_blocks_public.csv --out data --public
"""
import gzip, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")


def read(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as f:
        return f.read()


class Rebuild(unittest.TestCase):
    def test_rebuild_reproduces_published_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "inventory.csv")
            out = os.path.join(tmp, "data")
            for cmd in ([os.path.join(ROOT, "build", "catalog_to_csv.py"), os.path.join(DATA, "catalog.jsonl.gz"), csv_path],
                        [os.path.join(ROOT, "build", "build_catalog.py"), csv_path, "--out", out, "--public"]):
                subprocess.run([sys.executable] + cmd, check=True, capture_output=True)
            names = ["catalog.jsonl.gz", "stats.json", "taxonomy.json"]
            names += [os.path.join("capabilities", n) for n in sorted(os.listdir(os.path.join(DATA, "capabilities")))]
            self.assertEqual(sorted(os.listdir(os.path.join(out, "capabilities"))), sorted(os.listdir(os.path.join(DATA, "capabilities"))))
            for name in names:
                self.assertEqual(read(os.path.join(DATA, name)), read(os.path.join(out, name)), name + " differs from a rebuild; see this file's docstring")


if __name__ == "__main__":
    unittest.main()
