# blockcat

A searchable catalog of about 25,500 software building blocks (libraries and MCP servers), ranked by public evidence that they are used and maintained. It is built for AI coding agents: an agent describes what it needs in plain words and gets back a short list of well-used, maintained blocks with install commands and a manifest for each.

```
$ blocks search "http client with retries" --lang python --limit 3
# http client with retries  [language=python; capabilities=net.http-client, net.retry-resilience]
1. httpx-retries (python, 0.6.0)  rank 0.70  id pkg:pypi/httpx-retries
   A retry layer for HTTPX.
   install: pip install httpx-retries  |  30-day downloads (PyPI): 3,193,727  |  last release 2026-07-06  |  MIT
2. httpx (python, 0.29.0)  rank 0.95  id pkg:pypi/httpx
...
```

Why this exists, and where it is meant to go: [MANIFESTO.md](MANIFESTO.md).

## What a building block is

A building block is a component (a library, code snippet, containerized service, API and so on) that is cleanly defined and documented and also has evidence of being used successfully and being maintained. The point is to let agents build systems from blocks larger than a line of code.

Every block in this catalog passed three tests when the data was collected (2026-12-21): it is documented, it is used (above a per-registry usage threshold), and it is maintained (released recently enough). Each block has:

- an id (a [package URL](https://github.com/package-url/purl-spec), for example `pkg:pypi/httpx`, or `mcp:<name>` for MCP registry entries)
- one to three capabilities from an 80-entry taxonomy (`net.http-client`, `data.validation-schema`, `ai.mcp`, ...)
- a manifest in the shape of the building block spec's `block.yaml`, with fields we could not check marked `unverified`
- an evidence score: a Beta posterior over "this block works when an agent uses it", seeded from public signals (adoption, maintenance, hygiene) and ranked by its 10th percentile, so thin evidence ranks lower
- warnings and gates (deprecated, unclear license, possible fork, internal package)

## Coverage

| registry | blocks |
|---|---|
| npm | 11,774 |
| PyPI | 5,923 |
| crates.io | 1,893 |
| Packagist (PHP) | 1,434 |
| RubyGems | 905 |
| MCP registry | 236 |
| Go | 122 |

300 more rows are kept but hidden from search (platform-specific binaries, internal packages, deprecated). Java, .NET and Docker Hub are not in the public data (see [DATA_LICENSE.md](DATA_LICENSE.md)). Go coverage is thin.

## Install

Needs Python 3.10+ with SQLite FTS5 (standard in CPython builds). No other dependencies.

```
git clone https://github.com/boriskra/blockcat && cd blockcat
pip install -e .          # gives you the `blocks` command
# or skip installing and run: python -m blockcat ...
```

The first command builds a local SQLite index (`data/blocks.db`, about 90 MB) from `data/catalog.jsonl.gz`. That takes a few seconds and happens once.

## Use it from an agent

### Agent skills

Four [Agent Skills](https://agentskills.io) live in [skills/](skills/). They work with the MCP server below or, without it, through the command line.

| Skill | Use it when | What it does |
| --- | --- | --- |
| [blockcat](skills/blockcat/SKILL.md) | you need one library or MCP server for a job | tells an agent when to look for a block instead of writing code, how to query the catalog, read manifests and ranks, and pick |
| [solve-with-blocks](skills/solve-with-blocks/SKILL.md) | someone brings a problem, not a library question | frames the problem, splits it into parts, fills each part with the cheapest thing that works (nothing, the standard library, a block, new code), writes a bill of blocks, builds a thin slice first and proves the result |
| [block-audit](skills/block-audit/SKILL.md) | a project already has dependencies | checks each direct dependency against the catalog, flags weak ones with alternatives, and changes nothing without approval |
| [skill-scout](skills/skill-scout/SKILL.md) | the task needs know-how none of these have | finds candidate skills, downloads them into quarantine, scans and reads them, asks the user, installs at a pinned commit and records the source |

Try them: ask an agent that has the skills "build me a script that watches a product page and emails me when the price drops", "audit this project's dependencies", or "find a skill for filling in PDF forms". The helper scripts also run by hand:

```
python3 skills/solve-with-blocks/scripts/plan_blocks.py --lang python "fetch pages: http client with retries" "read prices: html parser | css selectors"
python3 skills/block-audit/scripts/audit_deps.py path/to/project
python3 skills/skill-scout/scripts/skillscout.py sources pdf documents
```

skill-scout never installs on its own say-so: fetching, scanning and installing are separate steps, and the skill tells the agent to get the user's yes before the last one. Its scan is a pattern check, not a guarantee.

**Claude Code, as a plugin** (all four skills and the MCP server together; needs `python3` on PATH):

```
/plugin marketplace add boriskra/blockcat
/plugin install blockcat@blockcat
```

**Claude Code, skills only** (after the install steps above):

```
mkdir -p ~/.claude/skills
for s in blockcat solve-with-blocks block-audit skill-scout; do ln -s "$PWD/skills/$s" ~/.claude/skills/$s; done     # or cp -r
```

Use `.claude/skills/` inside a project instead of `~/.claude/skills/` to enable it for one project only.

**Other harnesses:** copy or link the folders under `skills/` into the folder your harness loads Agent Skills from (often `.agents/skills/`). Each skill runs the catalog through its own `scripts/blocks.py`, which uses the `blocks` command if it is installed, then `$BLOCKCAT_HOME` (a path to this checkout), then the checkout the skill sits in. If your harness has no skill support, paste the body of `SKILL.md` into its instructions and connect the MCP server.


### MCP server

`blocks mcp` runs a stdio MCP server with four read-only tools:

| tool | what it does |
|---|---|
| `search_blocks` | rank blocks for a need described in plain words; optional `language`, `capability`, `kind`, `limit`, `permissive_only` |
| `get_block` | full manifest for one block, as JSON or YAML |
| `find_alternatives` | other blocks with the same main capability |
| `list_capabilities` | the taxonomy with block counts |

Claude Code:

```
claude mcp add blockcat -- blocks mcp
```

Any MCP client (JSON config):

```json
{"mcpServers": {"blockcat": {"command": "blocks", "args": ["mcp"]}}}
```

If you did not `pip install`, use `"command": "python3", "args": ["-m", "blockcat", "mcp"]` with the repo as the working directory.

### Command line

```
blocks search "validate request bodies against a schema" --lang typescript
blocks search "postgres driver" --lang go --json        # machine-readable
blocks show pkg:npm/zod                                  # manifest as YAML (--json for JSON)
blocks alt pkg:pypi/requests                             # alternatives
blocks caps                                              # taxonomy
```

Languages: python, javascript (includes TypeScript), rust, go, php, ruby, mcp. The language and capabilities are inferred from the query when you don't pass them; the `understood` field in JSON output shows what was inferred.

### Raw files, no tools

- `llms.txt`: a short map of this repo for an agent that reads files.
- `data/capabilities/<capability>.md`: the top 25 blocks per language for each capability, readable as plain Markdown.
- `data/taxonomy.json`: capability ids, labels, descriptions and counts.
- `data/catalog.jsonl.gz`: one manifest per line, sorted by evidence rank.

## How ranking works

Search combines full-text relevance (SQLite FTS5, BM25 over name, keywords and summary), capability match, how many query terms a block covers, and the block's evidence rank. It then prefers a project's main package over its sub-packages, shows one block per project, and pushes down types-only packages, plugins for a host the query didn't name, possible forks and deprecated blocks.

The evidence rank is the 10th percentile of a Beta(α, β) with α0 = 10·P and β0 = 10·(1 − P), where P = 0.55·adoption + 0.30·maintenance + 0.15·hygiene:

- adoption: the block's download or dependent-count percentile within its registry
- maintenance: 1.0 for a release within 60 days, falling to 0.3 at a year, with a bonus for 3+ releases a year
- hygiene: share of repository link, docs link, license, a real description and a substantial README

Agents' own usage records (success or failure of a block in a real task) would update α and β. The fields are in each manifest (`evidence.usage_records`), all zero for now.

## How well it works

`eval/tasks.json` has 30 realistic agent requests, each with the blocks a reviewer would accept written down before looking at results. 20 were used while tuning the ranker and 10 were held out until tuning was finished. On the public data, the first acceptable block is in the top 3 for 26 of 30 tasks (9 of 10 held-out). Two of the misses ask for container images, which the public data leaves out; with Docker Hub data included it is 28 of 30 (10 of 10 held-out). Full results: [eval/results.md](eval/results.md). Run `python eval/run_eval.py` to reproduce.

## Known gaps

- The inventory misses some popular packages (for example date-fns, zap, gorm, Playwright's MCP server, many OpenTelemetry instrumentation packages) because of how the survey sampled each registry.
- Capabilities come from keyword rules, not a model. A spot check found the main capability plausible for about 90% of blocks; about 10% are filed as `other`.
- Adoption is measured within the filtered set, which favors packages that are pulled in as dependencies over ones people choose directly.
- No GitHub stars, commit activity, issue response or OpenSSF Scorecard data (those sources were unreachable when the data was collected).
- Manifest fields like `interface`, `effects`, `errors` and `digest` are empty and marked `unverified`. These manifests are curated by this project, not signed by the publishers.
- The data is a snapshot from 2026-12-21.

## Design and research

- [docs/building-blocks-spec.md](docs/building-blocks-spec.md): the design this catalog works toward, covering the block manifest, public evidence, signed agent usage records and scoring. Usage records are not collected yet.
- [research/skill-projects/](research/skill-projects/): a ranking of 57 agent skill projects by user activity (December 2026), with the data and scripts behind it.

## Rebuild the data

The catalog is built from an inventory CSV with one row per block. The catalog keeps every registry fact the build reads, so the inventory can be written back out of it:

```
python build/catalog_to_csv.py                # data/catalog.jsonl.gz -> building_blocks_public.csv
python build/build_catalog.py building_blocks_public.csv --out data --public
```

Use this to change the build (taxonomy rules, scoring, license classes) and rebuild without fetching anything. With the build unchanged, the rebuild reproduces the published data byte for byte, and `tests/test_rebuild.py` fails if it does not. So a change to the build that alters its output has to come with regenerated `data/`: run the two commands above and commit the result with the change.

The published catalog is its own source. It keeps the first paragraph of each registry description (at most 300 characters), not the full text the survey fetched, so a rebuild from the catalog sees only those summaries. The survey of 2026-12-21 fetched 298,116 rows, of which 25,950 passed the three tests; the 419 passing Docker Hub rows were left out of the public data, and `data/stats.json` counts the 25,531 public rows. It replaced the first survey (2026-12-09, 22,592 public rows). `build/catalog_to_csv.py` lists what the recovered inventory approximates (README lengths, and license texts the personal-data scrub removed).

For fresh data, run the scripts in [harvest/](harvest/) (the command sequence is in [harvest/README.md](harvest/README.md)), then:

```
python build/export_public_csv.py harvest/bulk/out/building_blocks.csv building_blocks_public.csv
python build/build_catalog.py building_blocks_public.csv --out data --public --survey-date 2027-01-15
```

`export_public_csv.py` applies the personal-data scrubbing described below and leaves out Docker Hub rows. Give the build the same `--survey-date` as the harvest.

## Personal data

The catalog is built from what package authors published on public registries. Before publishing, the build removes personal data from it (`build/privacy.py`):

- Registry author, maintainer and owner fields were never collected.
- E-mail addresses in descriptions, keywords and license fields are replaced with `[email removed]`. Protocol identifiers such as `git@github.com` stay.
- User names embedded in URLs (`https://someone@github.com/...`) are removed.
- Descriptions are cut to their first paragraph (at most 300 characters). Some registries return whole READMEs, with quotes, credits and contact lines.
- The raw license field is kept only when it is a short license name. Pasted license texts, which carry copyright lines with people's names, are dropped; the normalized SPDX id stays.
- Keywords that are just the repository owner's account name are dropped.
- A manual review of the remaining text replaced credits that name a person (for example "blur by [person]") with `[person]`. The review list itself names people, so it is not in this repository.

What stays: package names, npm scopes, Go module paths, MCP server ids and repository URLs. These are the public identifiers of the packages, and some of them contain a GitHub account name (`github.com/<account>/<repo>`, `io.github.<account>/...`). Removing them would make the blocks impossible to find or install. If you find personal data that should not be here, open an issue and it will be removed.

## License

Code: MIT ([LICENSE](LICENSE)). Data: see [DATA_LICENSE.md](DATA_LICENSE.md). Package names, descriptions and keywords belong to their authors and are included as factual metadata from public registry APIs.
