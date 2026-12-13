#!/usr/bin/env python3
"""Write the public version of the inventory CSV (the release asset that build_catalog.py rebuilds from).

  python build/export_public_csv.py building_blocks.csv building_blocks_public.csv [--redact FILE]

Leaves out Docker Hub rows and applies the same personal-data scrubbing as the catalog build:
first-paragraph descriptions without e-mail addresses, URLs without embedded user names,
raw license field only when it is a short license name, keywords without owner handles.
"""
import argparse, csv, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import privacy  # noqa: E402
from build_catalog import purl  # noqa: E402

DROP = {"failed_checks", "unverifiable"}  # internal survey notes, not needed to rebuild


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--redact")
    a = ap.parse_args()
    red = privacy.load_redactions(a.redact)
    csv.field_size_limit(10**8)
    with open(a.src, newline="", encoding="utf-8") as f, open(a.dst, "w", newline="", encoding="utf-8") as g:
        rd = csv.DictReader(f)
        cols = [c for c in rd.fieldnames if c not in DROP]
        w = csv.DictWriter(g, cols, extrasaction="ignore")
        w.writeheader()
        n = 0
        for r in rd:
            if r["ecosystem"] == "Docker Hub":
                continue
            phrases = red.get(purl(r["ecosystem"], r["name"].strip()))
            r["description"] = privacy.redact(privacy.short_summary(r.get("description")), phrases)
            for c in ("repo", "docs", "registry_url"):
                r[c] = privacy.scrub_url(r.get(c)) or ""
            r["license"] = privacy.license_raw(r.get("license")) or ""
            proj = None
            if r.get("repo"):
                u = r["repo"].lower().split("://", 1)[-1].replace("www.", "")
                proj = "/".join(u.split("/")[:3])
            r["keywords"] = ", ".join(privacy.scrub_keywords(r.get("keywords"), r["name"], proj, phrases))
            w.writerow(r)
            n += 1
    print(f"wrote {n} rows -> {a.dst}")


if __name__ == "__main__":
    main()
