# Building blocks spec

Design draft, December 9, 2026.

> Status: this is the design blockcat works toward. The catalog in this repository implements the manifest shape and the public-evidence prior. Usage records are not collected yet, so every rank here comes from the prior alone, and the fields that need verification (`interface`, `effects`, `errors`, `digest`) are empty.

## Definition

A building block is one immutable version of a component that an agent can adopt whole: a contract it can read, docs with runnable examples, and evidence that it works and is maintained. The goal is to let agents build systems from parts larger than a line of code, and to know which parts to trust for which job.

- **Kinds:** library, code snippet, container service, remote API, MCP server.
- **Unit of trust:** a version identified by content digest, never a name. Evidence attaches to the digest, so a republished or tampered version starts fresh.
- **Three layers:** a manifest the agent reads before choosing, public evidence gathered from existing sources, and usage records agents leave after each use.
- **One output:** a score per block version and task category, with its confidence and the failure modes behind it.

The spec reuses existing standards wherever one fits: package URLs and SPDX licenses for identity, JSON Schema, OpenAPI and MCP tool schemas for interfaces, in-toto attestations and Sigstore for signed evidence. The genuinely new pieces are the agent-readable manifest, the usage record format and the scoring.

```mermaid
flowchart LR
    M[Block manifest] --> S[Score per version and task category]
    P[Public evidence] --> S
    U[Agent usage records] --> S
    S --> C[Agent chooses a block]
    C --> A[Agent uses it in a task]
    A --> U
```

The manifest and public evidence set a block's starting point; every agent use then adds a signed record that moves the score.

## Block manifest

Every block version ships a `block.yaml` that an agent reads before choosing it. Where a field already has a standard, the manifest points to it instead of restating it.

| Field | What it holds | Borrowed from |
| --- | --- | --- |
| `id`, `version`, `digest` | Package URL plus semver, and the content digest(s) evidence attaches to | in-toto subject digests, purl |
| `kind` | library, snippet, service, api, mcp-server |  |
| `summary`, `capabilities` | One paragraph for agents, plus tags from a shared task taxonomy |  |
| `interface` | Typed entry points. Library: exports with signatures. Service or API: an OpenAPI 3.1 document. MCP server: its tools with `inputSchema` and `outputSchema`. Snippet: signature and insertion points | OpenAPI, MCP tools, JSON Schema |
| `errors` | Error types or codes, and which are safe to retry | MCP `isError` split |
| `effects` | Filesystem paths read or written, network hosts, processes, env vars, persistent state, paid calls; plus read-only, destructive, idempotent and open-world flags | MCP tool annotations |
| `dependencies` | Runtime packages, required host or peer packages, external services called | npm `peerDependencies`, CycloneDX services |
| `runtime` | Language and engine versions, OS, CPU, memory, GPU, ports, container image digest, names of required secrets | npm `engines`, `os`, `cpu` |
| `config` | JSON Schema for configuration |  |
| `examples` | Runnable examples, each with a command and an expected result. They double as smoke tests |  |
| `tests` | How to run the block's own conformance tests |  |
| `compat` | Semver promise, breaking changes in this version, deprecation status and replacement |  |
| `maintenance` | Repository, issue tracker, security policy, publisher identity | npm `repository`, `bugs`; Scorecard Security-Policy |
| `license` | SPDX expression | SPDX |
| `provenance` | Link to the build's SLSA provenance | SLSA v1 |

Three rules keep manifests honest.

1. **Checked, not trusted.** At ingest the registry verifies what it can: interface against the real exports or schema, examples actually run, effects compared against a sandbox trace. The MCP spec says clients must treat tool annotations as untrusted unless the server is trusted, and the same holds here.
2. **Signed.** The manifest is signed with the same identity that signs the release, so it cannot drift from the artifact.
3. **Third-party manifests allowed, but marked.** A curator can wrap an existing package. The record names publisher and curator separately, and curated manifests start with less weight.

```yaml
id: pkg:npm/example-validator  # illustrative
version: 1.4.2
digest: { sha256: "…" }
kind: library
summary: Runtime schema validation with static type inference.
capabilities: [validation.schema, parsing.json]
interface: { types: dist/index.d.ts, entry: [parse, safeParse] }
effects: { network: [], fs: [], readOnly: true, idempotent: true }
runtime: { engines: { node: ">=18" } }
examples:
  - name: parse-user
    run: node examples/parse-user.mjs
    expect: { exitCode: 0 }
compat: { semver: true, breaking: [] }
license: MIT
```

## Public evidence

Most public evidence already exists, so the registry collects it rather than inventing it. deps.dev serves most of it per package version, including OpenSSF Scorecard results for the source repository. Each snapshot is stored with its fetch time.

| Signal | Source and field | Feeds |
| --- | --- | --- |
| Dependents, direct and indirect | deps.dev v3alpha `GetDependents`: `dependentCount`, `directDependentCount`, `indirectDependentCount` (npm, Cargo, Maven, PyPI) | Adoption |
| Release dates, deprecation | deps.dev `GetPackage`: `versions[].publishedAt`, `isDeprecated`, `deprecatedReason` | Maintenance, gate |
| Known vulnerabilities | deps.dev `GetVersion`: `advisoryKeys[]`, then `GetAdvisory` for `cvss3Score` | Gate |
| Recent activity | Scorecard Maintained: top score for at least one commit a week over 90 days; archived repos score lowest; repos under 90 days old cannot be assessed | Maintenance |
| Engineering practice | Scorecard Code-Review, CI-Tests, Branch-Protection, Signed-Releases, Dangerous-Workflow, Security-Policy, SBOM, Fuzzing, Vulnerabilities; via deps.dev `GetProject`: `scorecard.overallScore`, `scorecard.checks[]` | Hygiene |
| Build provenance | deps.dev `GetVersion`: `attestations[]` (with `verified`) and `slsaProvenances[]` (npm only) | Hygiene, identity check |
| Fuzz coverage | deps.dev `GetProject`: `ossFuzz.lineCount`, `lineCoverCount` | Hygiene |
| License | deps.dev `GetVersion`: `licenses[]` as SPDX | Gate |
| Popularity | deps.dev `GetProject`: `starsCount`, `forksCount`, `openIssuesCount` (GitHub and GitLab only) | Adoption, low weight |

These roll up into three sub-scores between 0 and 1: **adoption**, **maintenance** and **hygiene**. Vulnerabilities, deprecation and license feed hard gates instead of averages.

Two cautions apply. deps.dev says its repository `links[]` are not verified for correctness, so the registry trusts the source repo only when a verified attestation or the publisher's signature ties it to the release. And stars and forks are cheap to inflate, so they carry the least weight.

Remote APIs and SaaS have no package to look up. For them the registry relies on the manifest's declared changelog and deprecation policy, plus contract tests it runs itself against the published OpenAPI document. Agent records matter more for this kind of block.

## Agent usage records

Each time an agent adopts a block, its harness emits a usage record: an in-toto Statement v1 whose `subject` is the block version's digest and whose predicate type is a new one, `block-usage/v0.1` (domain to be chosen). Using in-toto means existing signing, storage and verification tools work unchanged.

| Predicate field | Contents |
| --- | --- |
| `harness` | Harness id and version, model id, run id |
| `task` | Category from the shared taxonomy, language and stack, a salted hash of the target repo. Free-text description is optional and stays local by default |
| `integration` | Which interface entry points were used, number of call sites, lines of adapter code, config used, and whether the agent departed from the manifest's examples |
| `checks` | Type check, build, tests: `result` plus passed and failed counts, shaped like the in-toto Test Result predicate. Effects observed in the sandbox, compared with the declared `effects` |
| `outcome` | Furthest stage reached: `integrated`, `tests_passed`, `merged`, `in_production`. Also cost to integrate in tokens and wall time, and how much a human edited the agent's wiring |
| `failure` | When it broke: mode (install, build or type, contract mismatch, runtime error, performance, security finding, undeclared effect, license) and a short log excerpt |
| `relatesTo` | For follow-ups: the digest of an earlier record this one amends |

**Reverts are follow-up records.** When a harness later sees the block removed, pinned back or replaced, it emits a new record with `relatesTo` pointing at the original, outcome `reverted` and the reason. Harnesses check for this at 7, 30 and 90 days after adoption. A revert counts as a strong failure, because it is the clearest sign that early success was misleading.

**Signing and storage.** The Statement goes in a DSSE envelope, the format in-toto recommends. Harnesses sign with Sigstore keyless signing: Fulcio issues a short-lived certificate binding an ephemeral key to the harness's OIDC workload identity, and the signing event is logged in Rekor, a public transparency log. Private deployments can use their own keys and log. The harness keeps the full test logs and returns them on audit.

**Resistance to gaming.** Seven rules, cheapest first.

1. **Reputation per source.** Every signing identity has a reliability weight. New identities start low and rise as audits confirm their records.
2. **Count distinct sources, not records.** One identity contributes at most a few records per block version and task category, and records from the same repo hash collapse into one.
3. **Verifiable beats self-reported.** A test result also attested by an independent CI system, or a merge visible in a public repo, weighs more than the harness's own claim.
4. **Spot audits.** The registry re-runs a sample of claimed integrations in a sandbox. A mismatch cuts that source's weight sharply and is itself recorded.
5. **No self-dealing.** Records signed by the block's own publisher identity count toward example validity only, never toward adoption.
6. **Anomaly checks.** Bursts of records, clusters of new identities and identical repo hashes are flagged and held from scoring.
7. **Failures weigh at least as much as successes.** A faker gains little from padding successes if a few honest failures and reverts can pull the score down.

## Scoring

A block version gets one score per task category: the chance an agent's integration succeeds, with public evidence as the prior and agent records as the data. Agents rank by a cautious lower bound, so a block with thin evidence ranks below one that is proven.

1. **Gates first.** A version is excluded, or shown with a warning, if it has an unpatched critical advisory, is deprecated, has a license the project's policy rejects, comes from an archived repo, or failed manifest checks (examples don't run, undeclared effects in the sandbox). Gates never average away.
2. **Prior from public evidence.** Combine adoption, maintenance and hygiene into P between 0 and 1, then turn it into k pseudo-records: α₀ = k · P successes and β₀ = k · (1 − P) failures. Start with k = 10.
3. **Weight each agent record.** w = source reliability × verification level × recency decay. Successes add w to s, failures add w to f. A revert adds 2w to f.
4. **Posterior.** Mean and ranking score below. Rank by the 10th percentile of the Beta distribution, not the mean.

```math
\text{score} = \frac{\alpha_0 + s}{\alpha_0 + \beta_0 + s + f}, \qquad \text{rank} = \mathrm{Beta}^{-1}(0.10;\ \alpha_0 + s,\ \beta_0 + f)
```

Example: P = 0.7 gives α₀ = 7 and β₀ = 3. With 40 weighted successes and 5 failures, the score is 47 / 55 = 0.85, and the lower bound sits close to it because the evidence is deep.

**Cold start** has three cases.

- **New block:** only the public prior counts, so its lower bound stays wide and modest until records arrive. Curated manifests start with smaller k.
- **New version:** it inherits its parent version's s and f, discounted by how big the change is. As a starting point: patch × 0.8, minor × 0.5, major × 0.2. The digest is still new, so the inherited evidence is labelled as inherited.
- **New task category for a known block:** borrow the block's records from other categories at × 0.3.

**What the agent sees** is never a bare number: the score and its lower bound, the count of distinct sources, the last verified date, any gate warnings, and the top two failure modes with the workaround other agents used.

## Prior art

Each piece of the spec leans on a standard that already works; the table shows what is taken from each.

| Source | What it provides | How the spec uses it |
| --- | --- | --- |
| [deps.dev API v3](https://docs.deps.dev/api/v3/) and [v3alpha](https://docs.deps.dev/api/v3alpha/) | Per-version releases, deprecation, advisories, licenses, attestations, Scorecard, dependent counts | Main public evidence feed |
| [OpenSSF Scorecard checks](https://github.com/ossf/scorecard/blob/main/docs/checks.md) | 20 repo checks with risk levels, including Maintained | Maintenance and hygiene sub-scores |
| [in-toto Attestation Framework](https://github.com/in-toto/attestation/blob/main/spec/README.md): [Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md), [Envelope](https://github.com/in-toto/attestation/blob/main/spec/v1/envelope.md) | Subject by digest, typed predicate, DSSE envelope | Container for usage records |
| [in-toto Test Result predicate](https://pkg.go.dev/github.com/adityasaky/in-toto-attestation/go/predicates/test_result/v0) | `result`, passed and failed test lists | Shape of the `checks` field |
| [SLSA provenance v1](https://docs.gitlab.com/ci/pipeline_security/slsa/provenance_v1/) and [Verification Summary](https://slsa.dev/spec/v1.1/verification_summary) | Build provenance; a verifier's signed PASSED or FAILED against a policy | Manifest `provenance`; model for the registry's own verdicts |
| [Sigstore signing](https://docs.sigstore.dev/signing/overview/) | Keyless signing with short-lived Fulcio certificates and a Rekor transparency log | Signing usage records and manifests |
| [MCP tools spec](https://modelcontextprotocol.io/specification/2025-11-25/server/tools.md) and [tool annotations](https://blog.modelcontextprotocol.io/posts/2026-03-16-tool-annotations/) | `inputSchema`, `outputSchema`, `isError`; read-only, destructive, idempotent and open-world hints, treated as untrusted | Interface for MCP blocks; `effects` flags |
| [OpenAPI](https://learn.openapis.org/specification/) | Paths, operations, schemas, security schemes | Interface for service and API blocks |
| [CycloneDX](https://cyclonedx.org/specification/overview/) | Components, services with endpoints and trust boundaries, dependency graph | `dependencies` and external services |
| [npm package.json](https://unpkg.com/npm@11.9.0/docs/output/configuring-npm/package-json.html) | `engines`, `os`, `cpu`, `peerDependencies`, `repository`, `bugs` | `runtime`, `dependencies`, `maintenance` |

None of these record whether a component worked when an agent wired it into a real task. That record, and the scoring built on it, is the new contribution.

## Open questions

- [ ] **Where records live:** one central registry, a git repo of signed records anyone can mirror, or federated logs that each harness publishes? This decides who can audit and who can censor.
- [ ] **Task taxonomy:** who defines the categories scores are kept per? I suggest starting coarse (about 20, such as auth, HTTP client, parsing, storage, queues) and splitting as data grows.
- [ ] **Privacy default:** should anything beyond the category and a hashed repo id leave the user's machine without opt-in?
- [ ] **Curated manifests:** accept third-party manifests for popular packages from day one, or only publisher-signed ones? Curated ones solve cold start faster.
- [ ] **Snippets:** what makes a snippet a block, a minimum size and a hash of normalised code, or must it live in a repo with releases?
- [ ] **First harnesses:** which harnesses emit records first, and do we run the sandbox audits ourselves at the start?
- [ ] **Tuning:** the prior strength k = 10, the version discounts and the revert weight are starting guesses to be fit once real records exist.
