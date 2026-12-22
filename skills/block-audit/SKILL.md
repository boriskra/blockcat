---
name: block-audit
description: Use when reviewing the dependencies a project already has - inheriting or reviving a codebase, a pre-release or security check, an abandoned or deprecated package that needs a replacement, or hand-written generic code (retry loops, date parsing, slugs, CSV handling) that a maintained package could replace. Checks each direct dependency against the blockcat catalog and proposes swaps for the user to approve.
license: MIT
compatibility: Needs Python 3.9+ (3.11+ to read pyproject.toml and Cargo.toml) and a blockcat checkout or install; see the blockcat skill. The script reads local files only; confirming its flags means opening registry pages.
metadata:
  catalog-snapshot: "2026-12-21"
---

# Audit a project's building blocks

Use this on a project that already exists. For a new problem, use
`solve-with-blocks`. For one lookup, use `blockcat`.

The audit answers two questions: which of the things this project leans on are
weak, and which of the things it wrote by hand did not need writing.

## 1. Read what the project depends on

```
python3 scripts/audit_deps.py <project dir>
```

(The path is relative to this skill's folder; in Claude Code use `${CLAUDE_SKILL_DIR}/scripts/audit_deps.py`.)

It reads `requirements*.txt`, `pyproject.toml`, `package.json`, `Cargo.toml`,
`go.mod`, `composer.json` and `Gemfile` in that directory, looks each direct
dependency up in the catalog and prints a table. Add `--include-dev` for
development dependencies and `--json` for machine-readable output. In a
monorepo, run it once per package directory. It only reads files.

The catalog knows each package's latest release, not the version this project
declares. The `declared` column shows what the project asks for; when that is
far behind the latest release, the rank and dates describe a newer package
than the one in use, and the gap itself is a finding.

Each dependency gets one status:

| status | meaning | what to do |
| --- | --- | --- |
| strong | rank 0.8 or higher, nothing flagged | nothing |
| ok | in the catalog, nothing flagged | nothing unless the user asked for a deep review |
| review | low rank (little recorded use; common for niche packages), last release over two years old, or a deprecation, fork or license-terms warning | step 2 |
| unlisted | the catalog does not cover it | step 3 |

**Check:** the count of dependencies in the report matches what the dependency
files list. If a file was skipped (the script says so on stderr), read it
yourself.

## 2. Look into each "review" item

The catalog is a snapshot, and its warnings are heuristics. A package whose
description contains the word "deprecated" is flagged even when deprecation is
what the package is about. So confirm each flag before you repeat it:

1. Run `python3 scripts/blocks.py show <id>` and read the evidence and
   maintenance fields.
2. Open the registry page or repository named in the manifest and check the
   latest release date and any deprecation notice there.
3. Find where the project uses it (search the imports). A dependency used in
   one file is cheap to swap; one that shapes the whole codebase is not.

Then sort it:

- **False alarm**: the flag does not hold up. Say so in the report and move on.
- **Keep and watch**: weak evidence, but it works and a swap would cost more
  than it saves. Say why.
- **Replace**: abandoned, deprecated by its authors, or licensed in a way the
  project cannot accept. Look first for the successor the authors name in
  their deprecation notice; that is usually the right replacement. Failing
  that, the script lists well-ranked blocks filed under the same capability
  and `python3 scripts/blocks.py alt <id>` gives more. That grouping is
  loose, so treat them as leads: read what each one is, pick the way the
  `blockcat` skill says, and estimate the work (how many call sites, and
  whether the new interface matches).

## 3. Handle "unlisted" items

Not being in the catalog says nothing about quality. The catalog covers a
filtered set of seven registries and leaves out private packages, very new
ones and most of Java and .NET. For an unlisted dependency, check the registry
page for the last release date and a deprecation notice, and report only what
you find there. Never call a package bad because the catalog lacks it.

## 4. Look for hand-written blocks

Skim the code for generic work the project does by hand: retry and backoff
loops, argument parsing, date and time arithmetic, slug and ID generation,
CSV or config parsing, HTTP plumbing, input validation, caching. For each
one that is more than a few lines:

1. Check the language's standard library first. If it covers the job, that is
   the replacement and nothing new gets installed.
2. Otherwise search the catalog: `python3 scripts/blocks.py search "<what it
   does>" --lang <language>`.
3. Propose a replacement only when the hand-written code has a real cost: it
   has bugs, it lacks tests, or it keeps growing. Working, tested, small code
   stays.

## 5. Report, then change only what is approved

Write the findings as a short list, worst first. For each: the dependency or
code, what you verified and where, the proposed action, and the cost of doing
it. Separate what you checked at the source from what only the catalog says.

Do not add, remove or upgrade a dependency until the user approves that item.
An audit that changes the project is no longer an audit.

When a swap is approved:

1. Make sure the tests pass before you touch anything. If there are none
   around the code in question, write a few that pin its current behavior.
2. Swap one dependency at a time, behind the same function signatures where
   you can.
3. Run the tests after each swap. If they fail and the fix is not obvious,
   revert that swap and report it.
4. If the `solve-with-blocks` skill is installed beside this one, record the
   result so later searches in this project know about it:
   `python3 ../solve-with-blocks/scripts/record_use.py <new id> --outcome tests_passed --task "replaced <old id>"`
   and `... <old id> --outcome rejected --replaced-by <new id>`.

## When it goes sideways

| What you notice | What to do |
| --- | --- |
| Most dependencies are "unlisted" | The project is in an ecosystem the catalog covers thinly. Say so and audit from registry pages instead. |
| A "review" flag contradicts the registry | Trust the registry; the catalog snapshot is older. Report it as a false alarm. |
| Every alternative is weaker than the current package | Keep the current one. A swap has to be an improvement. |
| The user wants everything upgraded at once | Do it one at a time anyway, with tests between. Batch upgrades hide which change broke things. |
| A swap needs a skill or know-how you lack (a framework migration, say) | Use `skill-scout` to look for one. |
