#!/usr/bin/env python3
"""Record how a building block went in this project.

Usage:
  record_use.py pkg:pypi/httpx --outcome tests_passed --task "fetch pages"
  record_use.py pkg:npm/foo --outcome failed --failure contract-mismatch --note "docs describe v2"
  record_use.py --list

Appends one JSON line to .blockcat/usage.jsonl in the project. The file stays
on this machine: this script sends nothing anywhere. plan_blocks.py reads it
and shows earlier use next to a candidate.

The record follows the shape of the usage record in the blockcat spec
(docs/building-blocks-spec.md), unsigned and local. Keep notes factual and
free of secrets and personal data.
"""
import argparse
import datetime
import json
import os
import sys

OUTCOMES = ["integrated", "tests_passed", "merged", "in_production", "failed", "reverted", "rejected"]
FAILURES = ["install", "build-or-type", "contract-mismatch", "runtime-error", "performance",
            "security-finding", "undeclared-effect", "license", "other"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Record how a building block went in this project.")
    ap.add_argument("block", nargs="?", help="block id, e.g. pkg:pypi/httpx or mcp:<name>")
    ap.add_argument("--outcome", choices=OUTCOMES,
                    help="furthest stage reached, or failed (tried, did not work) / reverted (adopted, then removed) / rejected (considered, passed over)")
    ap.add_argument("--failure", choices=FAILURES, help="what went wrong, for failed, reverted or rejected")
    ap.add_argument("--task", help="the job the block was used for, in a few words")
    ap.add_argument("--version", help="version used")
    ap.add_argument("--replaced-by", help="block id that took its place")
    ap.add_argument("--note", help="one factual line, at most 300 characters")
    ap.add_argument("--harness", help="agent harness name, if you know it")
    ap.add_argument("--project", default=".", help="project directory (default: current)")
    ap.add_argument("--list", action="store_true", help="print the records instead of adding one")
    a = ap.parse_args(argv)

    here = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    proj = os.path.realpath(a.project)
    if proj == here or proj.startswith(here + os.sep):
        ap.error("this would write into the skill's own folder. Run it from your project directory, or pass --project <dir>.")
    path = os.path.join(a.project, ".blockcat", "usage.jsonl")
    if a.list:
        if not os.path.isfile(path):
            print("no usage records in " + path)
            return 0
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                print("%s  %-14s %s%s%s" % ((r.get("time") or "")[:10], r.get("outcome"), r.get("block"),
                                              "  [" + r["failure"] + "]" if r.get("failure") else "",
                                              "  " + r["task"] if r.get("task") else ""))
        return 0

    if not a.block or not a.outcome:
        ap.error("give a block id and --outcome (or --list)")
    if a.block.startswith("pkg:npm/@"):
        a.block = "pkg:npm/%40" + a.block[len("pkg:npm/@"):]
    if not a.block.startswith(("pkg:", "mcp:", "stdlib:")):
        ap.error("block ids look like pkg:pypi/httpx, pkg:npm/%40scope/name, mcp:<name>, or stdlib:<module> for a standard-library choice")
    if a.outcome in ("failed", "reverted") and not a.failure:
        ap.error("--failure is required with --outcome " + a.outcome)

    rec = {"schema": "block-usage/v0.1-local",
           "time": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "block": a.block, "outcome": a.outcome}
    for key, val in (("version", a.version), ("task", a.task), ("failure", a.failure),
                     ("replaced_by", a.replaced_by), ("note", (a.note or "")[:300] or None), ("harness", a.harness)):
        if val:
            rec[key] = val
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("recorded %s for %s in %s" % (a.outcome, a.block, path))
    if not a.block.startswith("stdlib:"):
        try:
            sys.dont_write_bytecode = True
            sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
            from _catalog import blocks
            if blocks("show", a.block) is None:
                print("note: %s is not in the catalog. That is fine for a package the catalog does not cover; "
                      "check the spelling if you expected it to be there." % a.block)
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
