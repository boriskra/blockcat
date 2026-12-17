#!/usr/bin/env python3
"""Search the blockcat catalog for every part of a problem in one go.

Usage:
  plan_blocks.py --lang python "fetch pages: http client with retries" \
                 "read prices: html parser | css selectors" "tell me: send email"
  plan_blocks.py --file parts.json [--json]

Each part is "label: query" or just "query". Separate alternative wordings
with " | "; their results are merged. A parts file is JSON:
  {"language": "python",
   "parts": [{"name": "fetch pages", "queries": ["http client with retries"],
              "language": "python", "capability": null, "kind": null}]}

Prints a draft bill of blocks in Markdown (or JSON with --json): the
candidates for each part with their evidence, any earlier use recorded in
.blockcat/usage.jsonl, and a verdict. "Likely fits" lists blocks that match
the wording and rank 0.8 or higher; you still choose. "Partial matches only"
and "no strong match" mean: read closely, try another wording, use the
standard library, or write that part yourself.
"""
import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from _catalog import CatalogError, blocks  # noqa: E402

STRONG_RANK = 0.8
LANGS = ["python", "javascript", "rust", "go", "php", "ruby", "mcp"]
LANG_ALIASES = {"py": "python", "python3": "python", "js": "javascript", "node": "javascript", "nodejs": "javascript",
                "node.js": "javascript", "ts": "javascript", "typescript": "javascript", "npm": "javascript",
                "rs": "rust", "golang": "go", "rb": "ruby"}


def norm_lang(lang):
    if not lang:
        return None
    low = lang.strip().lower()
    low = LANG_ALIASES.get(low, low)
    if low not in LANGS:
        raise SystemExit("unknown language '%s'. Use one of: %s (TypeScript and Node count as javascript). "
                         "Leave --lang out to search every language." % (lang, ", ".join(LANGS)))
    return low
STOP = set("a an the with for of to from in on and or over per by into that my me every each using use via".split())


def _words(text):
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def coverage(query, cand):
    """Share of the query's content words found in the block's name, summary or capabilities."""
    terms = [w for w in _words(query) if w not in STOP]
    if not terms:
        return 0.0, 0, 0
    hay = _words(" ".join([cand.get("name") or "", cand.get("summary") or "", " ".join(cand.get("capabilities") or [])]))
    found = 0
    for t in terms:
        stem = t[:max(3, len(t) - 3)] if len(t) > 5 else t
        if any(h.startswith(stem) for h in hay) or stem in (cand.get("name") or "").lower():
            found += 1
    return found / len(terms), found, len(terms)


def parse_part(text):
    label, sep, rest = text.partition(": ")
    if sep and rest.strip() and len(label.split()) <= 6 and "|" not in label:
        name, q = label.strip(), rest
    else:
        name, q = None, text
    queries = [x.strip() for x in q.split("|") if x.strip()]
    return {"name": name or queries[0], "queries": queries}


def load_usage(project):
    path = os.path.join(project, ".blockcat", "usage.jsonl")
    seen = {}
    if not os.path.isfile(path):
        return seen
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("block"):
                seen.setdefault(rec["block"], []).append(rec)
    return seen


def usage_note(records):
    if not records:
        return ""
    good = sum(1 for r in records if r.get("outcome") in ("integrated", "tests_passed", "merged", "in_production"))
    bad = sum(1 for r in records if r.get("outcome") in ("failed", "reverted"))
    passed = sum(1 for r in records if r.get("outcome") == "rejected")
    last = records[-1]
    note = "seen here before: %d worked, %d failed or reverted, %d passed over; last %s %s" % (
        good, bad, passed, (last.get("time") or "")[:10], last.get("outcome"))
    if last.get("failure"):
        note += " (%s)" % last["failure"]
    return note


def plan_part(part, default_lang, limit, permissive, usage):
    lang = norm_lang(part.get("language")) or default_lang
    merged, understood = {}, []
    for q in part["queries"]:
        args = ["search", q, "--limit", str(max(limit, 8))]
        if lang:
            args += ["--lang", lang]
        if part.get("capability"):
            args += ["--cap", part["capability"]]
        if part.get("kind"):
            args += ["--kind", part["kind"]]
        if permissive:
            args += ["--permissive"]
        res = blocks(*args) or {"results": [], "understood": {}}
        for c in res.get("understood", {}).get("capabilities", []):
            if c not in understood:
                understood.append(c)
        for r in res.get("results", []):
            why = r.get("why") or {}
            fit = 0.6 * min(1.0, why.get("match", 0.0)) + 0.4 * r.get("rank", 0.0)
            cov = coverage(q, r)
            cur = merged.get(r["id"])
            if cur:
                cur["_hits"] += 1
                cur["_fit"] = max(cur["_fit"], fit)
                cur["_cov"] = max(cur["_cov"], cov)
            else:
                r["_hits"], r["_fit"], r["_cov"] = 1, fit, cov
                merged[r["id"]] = r
    cands = sorted(merged.values(), key=lambda r: -(r["_fit"] + 0.1 * (r["_hits"] - 1)))[:limit]
    out = []
    for r in cands:
        share, found, total = r["_cov"]
        relevant = share == 1.0 or (total >= 3 and share >= 0.66)
        out.append({
            "id": r["id"], "name": r["name"], "rank": r.get("rank"), "use": r.get("use"),
            "last_release": r.get("last_release"), "license": r.get("license"),
            "warnings": r.get("warnings") or [], "install": r.get("install"), "docs": r.get("docs") or r.get("repo"),
            "summary": r.get("summary"), "matched_queries": r["_hits"],
            "words_matched": "%d/%d" % (found, total),
            "strong": bool(relevant and (r.get("rank") or 0) >= STRONG_RANK and not r.get("warnings")),
            "partial": bool(share >= 0.5 and (r.get("rank") or 0) >= STRONG_RANK),
            "past_use": usage_note(usage.get(r["id"])),
            "_order": (-r["_hits"], -r["_fit"]),
        })
    strong = sorted((c for c in out if c["strong"]), key=lambda c: c["_order"])
    halves = sorted((c for c in out if c["partial"]), key=lambda c: c["_order"])
    for c in out:
        del c["_order"]
    if strong:
        verdict = ("likely fits: %s. These match the wording, rank %.1f or higher and carry no warnings. The order is "
                   "closeness of match, not a recommendation: a word match can still be the wrong kind of thing, so "
                   "read what each one is and confirm in its docs. If the standard library does this job, use that instead." % (
                       ", ".join("%s (%.2f)" % (c["id"], c["rank"]) for c in strong[:3]), STRONG_RANK))
    elif halves:
        verdict = ("partial matches only: %s. They rank high but match part of the wording or carry a warning. "
                   "Read what each one is. If none does this job, try another wording, use the standard library "
                   "or write this part yourself." % ", ".join("%s (%.2f)" % (c["id"], c["rank"]) for c in halves[:3]))
    elif out:
        verdict = ("no strong match. No candidate matches the wording and ranks %.1f or higher. "
                   "Check the standard library, try another wording, or write this part yourself." % STRONG_RANK)
    else:
        verdict = "nothing found. Check the standard library, try another wording, or write this part yourself."
    return {"name": part["name"], "queries": part["queries"], "language": lang,
            "understood": understood, "candidates": out, "verdict": verdict}


def cell(v):
    return str(v if v not in (None, "", []) else "-").replace("|", "/").replace("\n", " ")


def to_markdown(plan):
    lines = ["# Draft bill of blocks", "",
             "Catalog candidates per part. Before choosing, rule out parts that are not needed, "
             "code the project already has, and the standard library.", ""]
    for i, p in enumerate(plan["parts"], 1):
        lines.append("## %d. %s" % (i, p["name"]))
        lines.append("")
        lines.append("Searched: %s (%s; understood as %s)" % (
            "; ".join('"%s"' % q for q in p["queries"]), p["language"] or "any language",
            ", ".join(p["understood"]) or "no capability"))
        lines.append("")
        if p["candidates"]:
            lines.append("| block | rank | what it is | words matched | last release | license | warnings | install | docs |")
            lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
            for c in p["candidates"]:
                summary = (c["summary"] or "")
                summary = summary if len(summary) <= 90 else summary[:87] + "..."
                lines.append("| %s | %s | %s | %s | %s | %s | %s | `%s` | %s |" % (
                    cell(c["id"]), "%.2f" % c["rank"] if c["rank"] is not None else "-", cell(summary),
                    c["words_matched"], cell(c["last_release"]), cell(c["license"]),
                    cell(", ".join(c["warnings"])), cell(c["install"]), cell(c["docs"])))
            for c in p["candidates"]:
                if c["past_use"]:
                    lines.append("")
                    lines.append("- %s: %s" % (c["id"], c["past_use"]))
            lines.append("")
        lines.append("Verdict: " + p["verdict"])
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Search the blockcat catalog for every part of a problem.")
    ap.add_argument("parts", nargs="*", help='"label: query | other wording" per part')
    ap.add_argument("--file", help="JSON file with language and parts")
    ap.add_argument("--lang", help="python, javascript (also for TypeScript and Node), rust, go, php, ruby or mcp")
    ap.add_argument("--limit", type=int, default=5, help="candidates per part (default 5)")
    ap.add_argument("--permissive", action="store_true", help="permissive licenses only")
    ap.add_argument("--project", default=".", help="project directory holding .blockcat/usage.jsonl")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    parts, lang = [], a.lang
    if a.file:
        try:
            with open(a.file, encoding="utf-8") as f:
                spec = json.load(f)
        except (OSError, ValueError) as e:
            ap.error("cannot read %s: %s" % (a.file, e))
        if not isinstance(spec, dict) or not isinstance(spec.get("parts"), list) or not all(
                isinstance(p, dict) for p in spec["parts"]):
            ap.error('%s must hold {"language": ..., "parts": [{"name": ..., "queries": [...]}, ...]}' % a.file)
        lang = lang or spec.get("language")
        for p in spec.get("parts", []):
            qs = p.get("queries") or ([p["need"]] if p.get("need") else [p.get("name", "")])
            parts.append({"name": p.get("name") or qs[0], "queries": [q for q in qs if q],
                          "language": p.get("language"), "capability": p.get("capability"), "kind": p.get("kind")})
    parts += [parse_part(t) for t in a.parts]
    parts = [p for p in parts if p["queries"]]
    if not parts:
        ap.error("give at least one part, or --file")

    lang = norm_lang(lang)
    usage = load_usage(a.project)
    try:
        plan = {"language": lang, "parts": [plan_part(p, lang, a.limit, a.permissive, usage) for p in parts]}
    except CatalogError as e:
        sys.stderr.write(str(e) + "\n")
        return 2
    print(json.dumps(plan, indent=1) if a.json else to_markdown(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
