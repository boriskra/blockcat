#!/usr/bin/env python3
"""Recover the inventory CSV from the published catalog.

    python3 build/catalog_to_csv.py [data/catalog.jsonl.gz] [building_blocks_public.csv]

The catalog keeps every registry fact the build reads, so the inventory can be written back out
of it. Use this when you want to change the build (taxonomy rules, scoring, license classes) and
rebuild without running a new harvest:

    python3 build/catalog_to_csv.py
    python3 build/build_catalog.py building_blocks_public.csv --out data --public

With the build unchanged, the second command reproduces the published data byte for byte.

What the recovered inventory approximates:
- descriptions are the catalog's scrubbed first paragraph, not the registry's full text;
- license texts that the personal-data scrub dropped come back as a placeholder;
- `readme_len` was never stored. Where a block's hygiene score shows the build had one, it is
  written back as 2000 (the build's "substantial README" threshold was met) or 1000 (it was not).
  These two values are stand-ins, not measurements.
"""
import argparse, csv, gzip, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_catalog import spdx  # noqa: E402

COLS = ["ecosystem", "name", "description", "keywords", "registry_url", "repo", "docs", "license", "use_metric", "use_value",
        "use_metric_2", "use_value_2", "version", "latest_release", "days_since_release", "releases_12m", "first_release",
        "deprecated", "readme_len", "source", "fetched_on"]
# stand-ins for license fields the scrub removed; each is classified the way the original was
# (both are longer than a license name, so the build keeps them out of `license_raw` again)
LICENSE_PLACEHOLDER = {"unrecognized": "[license text left out of the catalog: it was not a short license name]",
                       "not-open-or-custom": "[custom license text left out of the catalog: it was not a short license name]"}
# the order the survey wrote its rows in: by ecosystem, most used first
ECO_ORDER = ["npm", "PyPI", "crates.io", "Go", "Docker Hub", "Packagist", "RubyGems", "MCP registry", "Public API list"]
README_LONG, README_SHORT = 2000, 1000


def _n(v):
    if v is None:
        return ""
    return int(v) if isinstance(v, float) and v.is_integer() else v


def readme_len(m):
    """Invert the build's hygiene mean: four fixed parts, plus a README part when one was known."""
    mt = m["maintenance"]
    want = m["evidence"]["subscores"]["hygiene"]
    base = [1.0 if mt.get("repository") else 0.0, 1.0 if mt.get("docs") else 0.0, 1.0 if m.get("license") else 0.0]
    for desc in (1.0 if len(m.get("summary") or "") >= 40 else 0.5, 1.0):
        parts = base + [desc]
        if abs(sum(parts) / 4 - want) < 1e-4:
            return ""
        for readme, value in ((1.0, README_LONG), (0.5, README_SHORT)):
            if abs((sum(parts) + readme) / 5 - want) < 1e-4:
                return value
    return ""


def row(m):
    mt, ev = m["maintenance"], m["evidence"]
    use = ev["use"]
    lic = m.get("license_raw") or ""
    if not lic and m.get("license_class") in LICENSE_PLACEHOLDER:
        lic = LICENSE_PLACEHOLDER[m["license_class"]]
    assert spdx(lic)[0] == m.get("license"), (m["id"], lic)
    return {
        "ecosystem": m["ecosystem"], "name": m["name"], "description": m.get("summary") or "",
        "keywords": ", ".join(m.get("keywords") or []), "registry_url": mt.get("registry") or "",
        "repo": mt.get("repository") or "", "docs": mt.get("docs") or "", "license": lic,
        "use_metric": use.get("metric") or "", "use_value": _n(use.get("value")),
        "use_metric_2": use.get("metric_2") or "", "use_value_2": _n(use.get("value_2")),
        "version": m.get("version") or "", "latest_release": mt.get("latest_release") or "",
        "days_since_release": _n(mt.get("days_since_release")), "releases_12m": _n(mt.get("releases_12m")),
        "first_release": mt.get("first_release") or "", "deprecated": "True" if "deprecated" in ev.get("gates", []) else "",
        "readme_len": readme_len(m), "source": ev.get("source") or "", "fetched_on": ev.get("fetched_on") or "",
    }


def main():
    root = os.path.dirname(HERE)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("catalog", nargs="?", default=os.path.join(root, "data", "catalog.jsonl.gz"))
    ap.add_argument("csv", nargs="?", default="building_blocks_public.csv")
    a = ap.parse_args()
    opener = gzip.open if a.catalog.endswith(".gz") else open
    with opener(a.catalog, "rt", encoding="utf-8") as f:
        rows = [row(json.loads(line)) for line in f]
    def order(r):
        eco, v = r["ecosystem"], r["use_value"]
        return (ECO_ORDER.index(eco) if eco in ECO_ORDER else len(ECO_ORDER), -(v if isinstance(v, (int, float)) else -1), r["name"])
    rows.sort(key=order)
    with open(a.csv, "w", newline="", encoding="utf-8") as g:
        w = csv.DictWriter(g, COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows -> {a.csv}")


if __name__ == "__main__":
    main()
