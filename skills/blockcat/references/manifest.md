# blockcat manifest fields

`blocks show <id> --json` (MCP `get_block`) returns one manifest. Its shape follows the building block spec's `block.yaml`, with the evidence the catalog collected added. Schema id: `blockcat/manifest-v0.1`.

## Identity

| field | meaning |
|---|---|
| `id` | Package URL (`pkg:npm/zod`, `pkg:pypi/httpx`, `pkg:cargo/serde`, `pkg:composer/vendor/name`, `pkg:gem/rails`, `pkg:golang/...`) or `mcp:<name>` for MCP registry entries. Use it for `show` and `alt`. |
| `name`, `ecosystem`, `language` | Package name, registry, and language group (`javascript` covers TypeScript). |
| `version` | Latest version when the data was collected. Check the registry for newer ones. |
| `digest` | Content hash of the artifact. Not collected yet (`null`). |
| `kind` | `library` or `mcp-server` in the public data (`service` is reserved for container images). |
| `roles` | Extra roles: `plugin` (extends another tool), `cli`, `types` (type definitions only), `platform-binary`, `possible-fork`, `internal`. |
| `summary`, `keywords` | Short description and registry keywords, as the author published them (trimmed). |

## What it does

| field | meaning |
|---|---|
| `capabilities` | One to three capability ids from `data/taxonomy.json`, strongest first. `other` means no rule matched. |
| `capability_scores` | How strongly each capability matched (higher is stronger). |
| `interface`, `errors`, `effects` | Public API, failure modes, side effects (network, files, processes). Not checked yet; read the docs. |
| `dependencies`, `runtime`, `config` | What it pulls in, what it needs to run, how it is configured. Not checked yet. |
| `examples`, `tests` | Usage examples and test commands. Not collected yet. |

## Compatibility and maintenance

| field | meaning |
|---|---|
| `compat.deprecated` | `true` hides the block from normal search. |
| `maintenance.repository`, `docs`, `registry` | Links. Open `docs` before adopting. |
| `maintenance.latest_release`, `first_release` | Dates (YYYY-MM-DD). |
| `maintenance.days_since_release` | Days from the latest release to the collection date. |
| `maintenance.releases_12m` | Releases in the 12 months before collection. |

## License and provenance

| field | meaning |
|---|---|
| `license` | Normalized SPDX expression where one could be recognized. |
| `license_raw` | The registry's own license string, when it was a short license name. |
| `license_class` | `permissive` (every license in the expression is on a fixed list of permissive licenses, or an `OR` branch is), `copyleft` (GPL family, MPL, EPL and similar, including file-level copyleft), `not-open-or-custom` (source-available or restricted terms such as BUSL, Elastic, non-commercial CC, `LicenseRef-*`), `unrecognized` (a license field we could not classify) or `unknown` (no license field). |
| `provenance` | Build provenance or signatures. Not collected yet. |
| `curation` | Who produced the manifest. `publisher_signed: false` means the catalog wrote it from public metadata, not the package author. |

## Project links

| field | meaning |
|---|---|
| `links.project` | Normalized repository (for example `github.com/encode/httpx`). Packages from one repository share it. |
| `links.project_size` | How many catalog blocks share that project. |
| `links.primary_in_project` | Whether this is the project's main package (search prefers it). |

## Evidence

| field | meaning |
|---|---|
| `evidence.use.metric`, `value` | The usage figure (30-day downloads, dependents, pulls) and its value. |
| `evidence.use.percentile_in_ecosystem` | Where that figure sits within the same registry (0 to 1). |
| `evidence.subscores` | `adoption` (usage percentile), `maintenance` (release recency and cadence), `hygiene` (repo, docs, license, description, README). Each 0 to 1. |
| `evidence.readme` | `substantial` (the registry README is 2,000 characters or longer), `brief` (shorter), or null when the registry gave no README. Counts toward hygiene. |
| `evidence.prior_P` | 0.55 × adoption + 0.30 × maintenance + 0.15 × hygiene. |
| `evidence.k`, `alpha0`, `beta0` | Prior strength and the Beta prior: alpha0 = k × P, beta0 = k × (1 − P). |
| `evidence.usage_records` | Agents' own reports of using the block: `successes`, `failures`, `distinct_sources`. They update alpha and beta. All zero for now. |
| `evidence.score` | Posterior mean, the expected chance the block works. |
| `evidence.rank_p10` | 10th percentile of the posterior. This is the `rank` used for ordering: cautious when evidence is thin. |
| `evidence.gates` | Hard stops (such as `deprecated`). A gated block is hidden from search; a gate is never averaged into the score. |
| `evidence.warnings` | Reasons for care: `license-unknown`, `license-copyleft`, `license-not-open-or-custom`, `possible-fork-or-copy`, `description-mentions-deprecation`, `internal-package`. |
| `evidence.source`, `fetched_on` | Where the figures came from and when. |

## Other

| field | meaning |
|---|---|
| `unverified` | Fields that are empty because nobody checked them. Do not read an empty `effects` as "no side effects". |
| `listed` | `false` means hidden from normal search (platform binaries, internal or deprecated packages). `--all` shows them. |
