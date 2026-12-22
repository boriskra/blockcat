---
name: blockcat
description: Find a well-used, maintained library or MCP server for a job instead of writing it from scratch. Searches the blockcat catalog of about 25,500 building blocks (npm, PyPI, crates.io, Packagist, RubyGems, Go, MCP registry), each with a manifest and an evidence rank. Use before writing a utility that a common package already does (HTTP, retries, validation, parsing, dates, auth, queues, CLI args, logging), before adding or replacing a dependency, when choosing between packages, or when the user asks which library or MCP server to use.
license: MIT
compatibility: Needs Python 3.10+ and a blockcat checkout (the `blocks` command or the blockcat MCP server). No network access needed at query time.
metadata:
  catalog-snapshot: "2026-12-21"
---

# blockcat: pick building blocks with evidence

A building block is a component that is cleanly defined and documented and also has evidence of being used successfully and of being maintained. blockcat lists about 25,500 of them and ranks them by that evidence. Use it so the code you write is glue and new logic, not a fresh copy of something thousands of projects already depend on.

## When to use it

Search the catalog before you:

- write more than a few lines for a general job: HTTP calls, retries or rate limits, schema validation, parsing (CSV, YAML, Markdown, HTML), date and time handling, IDs, hashing or crypto, auth, caching, queues and background jobs, CLI arguments, terminal output, logging and tracing, test helpers;
- add a new dependency, or swap one that looks abandoned;
- answer "which library should I use for X?" or "is there an MCP server for Y?".

Skip it for the standard library, for code that is specific to this project, and for a dependency the project already uses for that job (stay consistent with the codebase unless the user asks to change).

## How to query

Use whichever interface you have, in this order.

1. **MCP tools** (if a `blockcat` server is connected): `search_blocks`, `get_block`, `find_alternatives`, `list_capabilities`.
2. **CLI**: `blocks ...` if it is on PATH. Otherwise run the launcher in this skill, `python3 scripts/blocks.py ...` (in Claude Code: `python3 ${CLAUDE_SKILL_DIR}/scripts/blocks.py ...`). It finds the catalog through `$BLOCKCAT_HOME` or the checkout the skill sits in.
3. **No tools at all**: read `data/capabilities/<capability>.md` in the blockcat checkout (top 25 per language for each capability).

Always ask for JSON from the CLI so you can read fields exactly:

```
blocks search "validate request bodies against a schema" --lang javascript --json --limit 5
blocks show pkg:npm/zod --json
blocks alt pkg:pypi/httpx --limit 5 --json
blocks caps --json
```

MCP equivalents:

```
search_blocks {"query": "validate request bodies against a schema", "language": "javascript", "limit": 5}
get_block {"id": "pkg:npm/zod"}
find_alternatives {"id": "pkg:pypi/httpx", "limit": 5}
```

Query tips:

- Describe the job in plain words, the way a person would ("http client with retries", "parse cron expressions", "send email over SMTP"), not a package name you already have in mind.
- Always pass the language: `python`, `javascript` (also TypeScript), `rust`, `go`, `php`, `ruby`, or `mcp` for MCP servers. The first search builds a local index, which takes a few seconds once.
- Check the `understood` field in the result: it shows the language and capabilities the search inferred. If a capability is wrong, search again with `--cap <capability-id>` (MCP: `capability`).
- If results look off, try the other common name for the thing ("postgresql" as well as "postgres", "yaml parser" as well as "yaml"), or fewer words. Search matches words in names, keywords and short descriptions.
- `--permissive` (MCP `permissive_only`) keeps only permissive licenses. Use it when the project's license or the user requires that.
- `--kind mcp-server` (MCP `kind`) narrows to MCP servers; `--kind library` to libraries.

## How to read a result

Each search result has: `id` (a package URL such as `pkg:pypi/httpx`, or `mcp:<name>`), `name`, `language`, `version`, `summary`, `capabilities`, `rank`, `install`, `use` (the usage figure), `last_release`, `license`, `repo`, `docs`, `warnings`, and `why` (how it matched).

The fields that decide a pick:

- **`rank`** (0 to 1): the 10th percentile of a Beta posterior that the block works, built from public evidence. It is deliberately cautious, so a block with thin evidence ranks low. About 0.85 and up is the top tenth of the catalog (heavy use, active maintenance), the median is about 0.6, and below 0.5 is the bottom quarter, where the alternatives deserve a closer look. Compare ranks within one search rather than across languages.
- **`use`** and **`last_release`**: the raw evidence behind the rank. A release within the last year is normal; much older needs a reason.
- **`license`** and the manifest's `license_class`: `permissive`, `copyleft`, `not-open-or-custom`, `unrecognized` or `unknown`. Check copyleft and unknown licenses against the project before adopting.
- **`warnings`**: `possible-fork-or-copy` (prefer the original), `description-mentions-deprecation` (check the docs for a successor), `internal-package` (meant to be pulled in by another package, not used directly), and the license warnings above.

`blocks show <id>` (or `get_block`) returns the full manifest. [references/manifest.md](references/manifest.md) explains every field. Two things to keep in mind:

- Fields listed under `unverified` (interface, errors, effects, examples, and so on) are empty because nobody has checked them. Read the block's docs for those; don't assume there are no side effects.
- `evidence.usage_records` counts agents' own reports of using the block. They are all zero for now, so the rank rests on public signals only.

The data is a snapshot (see `fetched_on`). Versions, release dates and download counts may have moved since.

## How to pick a block

1. Search with the language and a plain description. Look at the top 3 to 5.
2. Drop any that don't fit the runtime or the job (for example a browser-only package for a server task, or a framework plugin for a framework the project doesn't use).
3. Among the rest, prefer, in order: a block the project already depends on; the highest `rank`; a permissive license; no warnings; the project's main package rather than a sub-package.
4. When two are close, run `blocks alt <id>` to see the field (same language by default; add `--any-language` to look wider), and favor the more widely used one unless the other clearly fits the job better.
5. Before you depend on it, open its `docs` (or `repo`) and confirm the current version, its API for your use, and its install command. The catalog tells you what is trusted; the docs tell you how to use it.
6. Tell the user what you picked and why in a sentence, naming the evidence ("httpx: rank 0.95, released last month, BSD-3-Clause"). If the choice is close, or it adds a heavy or copyleft dependency, ask before adding it.

If nothing fits, say so and write the code yourself. A weak match is worse than a small amount of clear code.

## Caveats

- Coverage is wide but not complete: Java, .NET and container images are not in the public data, Go coverage is thin, and some popular packages are missing. A missing package is not evidence against it.
- Capabilities come from keyword rules; about one block in ten is filed as `other`. If a capability filter returns nothing, search without it.
- The rank measures use and maintenance, not quality or security. It does not replace reading the docs, checking advisories, or the project's own rules for dependencies.

## Related skills

This skill answers "which block for this job?". Three more ship beside it:

- `solve-with-blocks`: take a whole problem from a description to a working, tested solution built from blocks.
- `block-audit`: check the dependencies a project already has and propose swaps.
- `skill-scout`: find, vet and install another agent skill when the task needs know-how none of these have.
