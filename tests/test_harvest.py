"""Harvest side, without the network: option parsing in common.py and normalize.py on small raw files."""
import csv, datetime, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARVEST = os.path.join(ROOT, "harvest")


def run(root, script_or_code, *args, code=False):
    env = dict(os.environ, HARVEST_ROOT=root, PYTHONPATH=HARVEST)
    cmd = [sys.executable, "-c", script_or_code] if code else [sys.executable, os.path.join(HARVEST, script_or_code)]
    return subprocess.run(cmd + list(args), env=env, capture_output=True, text=True)


def write_raw(root, with_crates=True):
    raw = os.path.join(root, "bulk", "raw")
    os.makedirs(raw, exist_ok=True)

    def dump(name, obj):
        with open(os.path.join(raw, name), "w") as f:
            json.dump(obj, f)

    def jsonl(name, rows):
        with open(os.path.join(raw, name), "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    dump("npm_search.json", [
        dict(name="fresh-pkg", description="A well described package that is used and maintained", version="2.0.0",
             latest_release="2026-11-01T00:00:00Z", license="MIT", repo="https://github.com/example/fresh-pkg", homepage="",
             downloads_monthly=500000, dependents="12", keywords=["http"]),
        dict(name="stale-pkg", description="A well described package nobody has released for years", version="1.0.0",
             latest_release="2020-01-01T00:00:00Z", license="MIT", repo="https://github.com/example/stale-pkg", homepage="",
             downloads_monthly=900000, dependents="3", keywords=[]),
    ])
    dump("npm_deprecated.json", {"fresh-pkg": {"deprecated": False}, "stale-pkg": {"deprecated": False}})
    dump("top-pypi-packages.json", {"last_update": "2026-12-01 00:00:00", "rows": [{"project": "pylib", "download_count": 250000}]})
    dump("pypi_top_meta.json", {"last_update": "2026-12-01 00:00:00"})
    jsonl("pypi.jsonl", [dict(name="pylib", downloads_30d=250000, description="A Python library with a real description",
                              version="1.2.3", latest_release="2026-10-10T00:00:00+00:00", first_release="2020-01-01T00:00:00+00:00",
                              releases_12m=4, license="BSD-3-Clause", repo="https://github.com/example/pylib", docs="", homepage="",
                              readme_len=3000, dev_status="5 - Production/Stable")])
    if with_crates:
        jsonl("crates.jsonl", [dict(name="rustlib", description="A Rust crate with a real description", repository="https://github.com/example/rustlib",
                                    recent_downloads=400000, downloads=9000000, max_stable_version="0.4.1",
                                    updated_at="2026-09-01T00:00:00Z", created_at="2019-01-01T00:00:00Z")])
    for name in ("go.jsonl", "packagist.jsonl", "rubygems.jsonl"):
        jsonl(name, [])
    dump("mcp_all.json", [])
    with open(os.path.join(raw, "public-apis.md"), "w") as f:
        f.write("### Animals\n| [Cats](https://example.com/cats) | Pictures of cats | No | Yes | Yes |\n")


def read_csv(root, name):
    with open(os.path.join(root, "bulk", "out", name), newline="", encoding="utf-8") as f:
        return {r["name"]: r for r in csv.DictReader(f)}


class Options(unittest.TestCase):
    SHOW = "import sys, common; print(common.NOW.date(), common.FETCHED, common.MAX_FAILURES, sys.argv[1:])"

    def show(self, *args):
        with tempfile.TemporaryDirectory() as tmp:
            return run(tmp, self.SHOW, *args, code=True)

    def test_survey_date_is_taken_out_of_the_arguments(self):
        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        for args in (["5000", "--survey-date", "2027-01-15", "_2"], ["5000", "--survey-date=2027-01-15", "_2"]):
            p = self.show(*args)
            self.assertEqual(p.stdout.split()[:3], ["2027-01-15", today, "0"], p.stderr)
            self.assertIn("['5000', '_2']", p.stdout)

    def test_survey_date_defaults_to_today(self):
        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        self.assertEqual(self.show().stdout.split()[0], today)

    def test_bad_or_missing_values_are_rejected(self):
        for args in (["--survey-date", "soon"], ["--survey-date"], ["--max-failures", "few"], ["--max-failures"]):
            p = self.show(*args)
            self.assertNotEqual(p.returncode, 0, args)
            self.assertIn(args[0], p.stderr)

    def test_finish_fails_on_failed_requests_unless_allowed(self):
        code = "import common; common.failed('https://example.com/x', 'HTTP 429'); common.finish('demo', 10)"
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(run(tmp, code, code=True).returncode, 1)
            self.assertEqual(run(tmp, code, "--max-failures", "1", code=True).returncode, 0)
            empty = run(tmp, "import common; common.finish('demo', 0)", code=True)
            self.assertEqual(empty.returncode, 1)


class Normalize(unittest.TestCase):
    def test_applies_the_tests_and_the_survey_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_raw(tmp)
            p = run(tmp, "normalize.py", "--survey-date", "2026-12-09")
            self.assertEqual(p.returncode, 0, p.stderr)
            every, passed = read_csv(tmp, "all_candidates.csv"), read_csv(tmp, "building_blocks.csv")
        self.assertEqual(set(passed), {"fresh-pkg", "pylib", "rustlib"})
        self.assertEqual(every["fresh-pkg"]["days_since_release"], "38")  # 2026-11-01 to 2026-12-09
        self.assertEqual(every["stale-pkg"]["failed_checks"], "evidence of maintenance")
        self.assertEqual(every["Cats"]["ecosystem"], "Public API list")
        self.assertEqual(every["Cats"]["passes"], "False")
        self.assertEqual(passed["pylib"]["readme_len"], "3000")

    def test_a_later_survey_date_ages_the_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_raw(tmp)
            p = run(tmp, "normalize.py", "--survey-date", "2028-06-01")
            self.assertEqual(p.returncode, 1, p.stderr)  # nothing passes, and it says so
            self.assertEqual(set(read_csv(tmp, "building_blocks.csv")), set())
        self.assertIn("no row passed", p.stderr)

    def test_a_missing_registry_stops_it_unless_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_raw(tmp, with_crates=False)
            strict = run(tmp, "normalize.py", "--survey-date", "2026-12-09")
            self.assertNotEqual(strict.returncode, 0)
            self.assertIn("crates.jsonl", strict.stderr)
            self.assertIn("--partial", strict.stderr)
            partial = run(tmp, "normalize.py", "--survey-date", "2026-12-09", "--partial")
            self.assertEqual(partial.returncode, 0, partial.stderr)
            self.assertEqual(set(read_csv(tmp, "building_blocks.csv")), {"fresh-pkg", "pylib"})


if __name__ == "__main__":
    unittest.main()
