#!/usr/bin/env python3
"""Check a project's direct dependencies against the blockcat catalog.

Usage:
  audit_deps.py [project_dir] [--json] [--alternatives N] [--include-dev]

Reads the dependency files it finds in the project directory (not in
subdirectories): requirements*.txt, pyproject.toml, package.json, Cargo.toml,
go.mod, composer.json, Gemfile. Looks each direct dependency up in the catalog
and sorts it into:

  strong    in the catalog, rank 0.8 or higher, no warnings
  ok        in the catalog, nothing to act on
  review    in the catalog with a low rank, a last release over two years
            old, or a deprecation, fork or license-terms warning; well-ranked
            blocks with the same capability are listed as leads
  unlisted  not in the catalog. This is NOT a finding: the catalog is
            incomplete, so check such a package at its registry

It reads files only. It installs nothing and changes nothing.
"""
import argparse
import datetime
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from _catalog import CatalogError, blocks  # noqa: E402

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

LOW_RANK = 0.5
STRONG_RANK = 0.8
STALE_DAYS = 730


def _pypi(name):
    return "pkg:pypi/" + re.sub(r"[-_.]+", "-", name).lower()


def _npm(name):
    return "pkg:npm/" + name.replace("@", "%40", 1) if name.startswith("@") else "pkg:npm/" + name


def _ver(v):
    if isinstance(v, dict):
        v = v.get("version")
    return str(v) if v else "any"


def _req_name(line):
    line = line.split("#", 1)[0].strip()
    if not line or line.startswith(("-", "git+", "http:", "https:", ".", "/")):
        return None
    m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", line)
    return m.group(1) if m else None


def _req_spec(line):
    line = line.split("#", 1)[0].split(";", 1)[0].strip()
    m = re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[^\]]*\])?\s*(.*)$", line)
    return (m.group(2).strip() if m else "") or "any"


def read_requirements(path, dev):
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            n = _req_name(line)
            if n:
                out.append((_pypi(n), n, dev, _req_spec(line)))
    return out


def read_pyproject(path):
    if not tomllib:
        return []
    with open(path, "rb") as f:
        d = tomllib.load(f)
    out = []
    proj = d.get("project") or {}
    for spec in proj.get("dependencies") or []:
        n = _req_name(spec)
        if n:
            out.append((_pypi(n), n, False, _req_spec(spec)))
    for group in (proj.get("optional-dependencies") or {}).values():
        for spec in group or []:
            n = _req_name(spec)
            if n:
                out.append((_pypi(n), n, True, _req_spec(spec)))
    for group in (d.get("dependency-groups") or {}).values():
        for spec in group or []:
            n = _req_name(spec) if isinstance(spec, str) else None
            if n:
                out.append((_pypi(n), n, True, _req_spec(spec)))
    poetry = (d.get("tool") or {}).get("poetry") or {}
    for n, v in (poetry.get("dependencies") or {}).items():
        if n.lower() != "python":
            out.append((_pypi(n), n, False, _ver(v)))
    for grp in (poetry.get("group") or {}).values():
        for n, v in (grp.get("dependencies") or {}).items():
            out.append((_pypi(n), n, True, _ver(v)))
    return out


def read_package_json(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    out = [(_npm(n), n, False, _ver(v)) for n, v in (d.get("dependencies") or {}).items()]
    out += [(_npm(n), n, True, _ver(v)) for n, v in (d.get("devDependencies") or {}).items()]
    return out


def read_cargo(path):
    if not tomllib:
        return []
    with open(path, "rb") as f:
        d = tomllib.load(f)
    out = []
    for key, dev in (("dependencies", False), ("dev-dependencies", True), ("build-dependencies", True)):
        for n, spec in (d.get(key) or {}).items():
            real = spec.get("package", n) if isinstance(spec, dict) else n
            if isinstance(spec, dict) and (spec.get("path") or spec.get("git")):
                continue
            out.append(("pkg:cargo/" + real, real, dev, _ver(spec)))
    return out


def read_gomod(path):
    out, block = [], False
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.split("//", 1)[0].rstrip() if "// indirect" not in line else ""
            s = line.strip()
            if s.startswith("require ("):
                block = True
                continue
            if block and s == ")":
                block = False
                continue
            m = re.match(r"^(?:require\s+)?([\w.\-/~]+\.[\w.\-/~]+)\s+(v\S+)", s) if (block or s.startswith("require ")) else None
            if m:
                out.append(("pkg:golang/" + m.group(1), m.group(1), False, m.group(2)))
    return out


def read_composer(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    out = []
    for key, dev in (("require", False), ("require-dev", True)):
        for n, v in (d.get(key) or {}).items():
            if "/" in n:
                out.append(("pkg:composer/" + n.lower(), n, dev, _ver(v)))
    return out


def read_gemfile(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"""^\s*gem\s+['"]([^'"]+)['"]\s*(?:,\s*['"]([^'"]+)['"])?""", line)
            if m:
                out.append(("pkg:gem/" + m.group(1), m.group(1), False, m.group(2) or "any"))
    return out


def find_deps(root):
    deps, files = [], []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        low = name.lower()
        try:
            if low.startswith("requirements") and low.endswith(".txt"):
                found = read_requirements(path, dev=("dev" in low or "test" in low))
            elif name == "pyproject.toml":
                found = read_pyproject(path)
            elif name == "package.json":
                found = read_package_json(path)
            elif name == "Cargo.toml":
                found = read_cargo(path)
            elif name == "go.mod":
                found = read_gomod(path)
            elif name == "composer.json":
                found = read_composer(path)
            elif name == "Gemfile":
                found = read_gemfile(path)
            else:
                continue
        except (ValueError, OSError) as e:
            sys.stderr.write("could not read %s: %s\n" % (name, e))
            continue
        files.append(name)
        deps += [(bid, n, dev, name, spec) for bid, n, dev, spec in found]
    seen, uniq = set(), []
    for d in deps:
        if d[0] not in seen:
            seen.add(d[0])
            uniq.append(d)
    return uniq, files


def judge(m, today):
    ev = m.get("evidence") or {}
    rank = ev.get("rank_p10")
    last = (m.get("maintenance") or {}).get("latest_release")
    reasons = []
    if rank is not None and rank < LOW_RANK:
        reasons.append("low rank %.2f" % rank)
    if last:
        try:
            age = (today - datetime.date.fromisoformat(last[:10])).days
            if age > STALE_DAYS:
                reasons.append("last release %s" % last[:10])
        except ValueError:
            pass
    notes = []
    for w in ev.get("warnings") or []:
        if w in ("description-mentions-deprecation", "possible-fork-or-copy", "license-not-open-or-custom",
                 "internal-package"):
            reasons.append(w)
        else:  # license-unknown, license-copyleft: worth a look, not a reason to replace
            notes.append(w)
    for g in ev.get("gates") or []:
        reasons.append("gate: %s" % g)
    if (m.get("compat") or {}).get("deprecated"):
        reasons.append("deprecated")
    if reasons:
        status = "review"
    elif rank is not None and rank >= STRONG_RANK:
        status = "strong"
    else:
        status = "ok"
    return status, reasons, notes, rank, last


def audit(root, n_alt, include_dev):
    deps, files = find_deps(root)
    today = datetime.date.today()
    rows = []
    for bid, name, dev, src, spec in deps:
        if dev and not include_dev:
            continue
        m = blocks("show", bid)
        if m is None:
            rows.append({"name": name, "id": bid, "file": src, "dev": dev, "declared": spec, "status": "unlisted"})
            continue
        status, reasons, notes, rank, last = judge(m, today)
        row = {"name": name, "id": bid, "file": src, "dev": dev, "declared": spec, "status": status, "rank": rank,
               "latest_version": m.get("version"),
               "last_release": last, "license": m.get("license"), "reasons": reasons, "notes": notes,
               "snapshot": (m.get("evidence") or {}).get("fetched_on")}
        if status == "review" and n_alt:
            alt = blocks("alt", bid, "--limit", str(n_alt)) or {}
            row["same_capability"] = [{"id": a.get("id"), "rank": a.get("rank"), "summary": a.get("summary")}
                                   for a in alt.get("alternatives", [])]
        rows.append(row)
    return {"project": os.path.abspath(root), "files": files, "dependencies": rows}


def to_markdown(rep):
    rows = rep["dependencies"]
    lines = ["# Dependency audit against blockcat", "",
             "Files read: %s" % (", ".join(rep["files"]) or "none found"), ""]
    if not rows:
        lines.append("No direct dependencies found.")
        return "\n".join(lines)
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("strong", "ok", "review", "unlisted")}
    lines.append("%d direct dependencies: %d strong, %d ok, %d to review, %d not in the catalog." % (
        len(rows), counts["strong"], counts["ok"], counts["review"], counts["unlisted"]))
    lines.append("")
    rev = [r for r in rows if r["status"] == "review"]
    if rev:
        lines += ["## To review", ""]
        for r in rev:
            lines.append("- **%s** (`%s`, %s, declared `%s`): %s. Latest release in the catalog: %s. Rank %s, last release %s, license %s." % (
                r["name"], r["id"], r["file"], r["declared"], "; ".join(r["reasons"]), r.get("latest_version") or "-",
                "%.2f" % r["rank"] if r["rank"] is not None else "-", r["last_release"] or "-", r["license"] or "-"))
            for a in r.get("same_capability") or []:
                lines.append("  - same capability: `%s` (rank %s) %s" % (
                    a["id"], "%.2f" % a["rank"] if a["rank"] is not None else "-", (a["summary"] or "")[:90]))
        lines.append("")
    lines += ["## All direct dependencies", "", "| dependency | declared | status | rank | last release | license | notes | file |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    order = {"review": 0, "unlisted": 1, "ok": 2, "strong": 3}
    for r in sorted(rows, key=lambda r: (order[r["status"]], r["name"].lower())):
        lines.append("| %s%s | `%s` | %s | %s | %s | %s | %s | %s |" % (
            r["name"], " (dev)" if r["dev"] else "", r["declared"], r["status"],
            "%.2f" % r["rank"] if r.get("rank") is not None else "-", r.get("last_release") or "-",
            r.get("license") or "-", ", ".join(r.get("notes") or []) or "-", r["file"]))
    snap = next((r.get("snapshot") for r in rows if r.get("snapshot")), None)
    lines += ["", "Catalog snapshot: %s. Rank, last release and warnings describe each package's latest release in that "
              "snapshot, not the version this project declares; both may have moved since. "
              "\"same capability\" lists well-ranked blocks filed under the same capability; they are leads, not drop-in replacements. "
              "\"unlisted\" means the catalog does not cover the package, not that the package is bad. "
              "\"license-unknown\" means the catalog has no license on file; read it at the registry." % (snap or "unknown")]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a project's direct dependencies against the blockcat catalog.")
    ap.add_argument("project", nargs="?", default=".")
    ap.add_argument("--alternatives", type=int, default=3, help="alternatives to list per dependency under review (default 3)")
    ap.add_argument("--include-dev", action="store_true", help="include development dependencies")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.project):
        ap.error("not a directory: " + a.project)
    try:
        rep = audit(a.project, a.alternatives, a.include_dev)
    except CatalogError as e:
        sys.stderr.write(str(e) + "\n")
        return 2
    print(json.dumps(rep, indent=1) if a.json else to_markdown(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
