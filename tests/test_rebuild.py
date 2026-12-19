"""The published catalog can be rebuilt from itself: catalog -> inventory CSV -> build."""
import gzip, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = os.path.join(ROOT, "data", "catalog.jsonl.gz")
# The published catalog was classified with the registries' full descriptions, which it does not keep.
# A rebuild sees only the first-paragraph summaries, so a few blocks get other capabilities or warnings.
MAX_DIFFERING = 0.01
EXACT = ("id", "ecosystem", "name", "kind", "version", "license", "license_raw", "license_class", "summary", "keywords", "maintenance")


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


class Rebuild(unittest.TestCase):
    def test_rebuild_from_recovered_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "inventory.csv")
            out = os.path.join(tmp, "data")
            for cmd in ([os.path.join(ROOT, "build", "catalog_to_csv.py"), CATALOG, csv_path],
                        [os.path.join(ROOT, "build", "build_catalog.py"), csv_path, "--out", out, "--public"]):
                subprocess.run([sys.executable] + cmd, check=True, capture_output=True)
            old = {m["id"]: m for m in load(CATALOG)}
            new = {m["id"]: m for m in load(os.path.join(out, "catalog.jsonl.gz"))}
        self.assertEqual(set(old), set(new))
        for i, m in old.items():
            for k in EXACT:
                self.assertEqual(m.get(k), new[i].get(k), (i, k))
            self.assertEqual(m["evidence"]["use"], new[i]["evidence"]["use"], i)
        differing = sum(1 for i in old if old[i] != new[i])
        self.assertLessEqual(differing, MAX_DIFFERING * len(old))


if __name__ == "__main__":
    unittest.main()
