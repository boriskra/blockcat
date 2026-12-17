# Wiring a block into a solution

The catalog tells you a block is used and maintained. It does not tell you how to call it, what it does to the system, or whether the current version matches the snapshot. This is how to adopt one without surprises.

## Before you install

1. **Read the docs.** Open the `docs` link (or `repo`) from the search result. Find the current version and the smallest example that does your job. If the docs describe a different job than you need, go back to the candidates.
2. **Check the fit.** Runtime (browser or server, sync or async), language version, license against the project's rules, and what it needs at run time (a server, an API key, a system library).
3. **Check the name.** Install by the exact name the catalog gives: the `install` column of the planner's table, the `install` field of a search result, or the name at the end of the block id. Do not retype a name from memory: look-alike package names are a common attack.

## Install into the project, pinned

Use the project's own package manager and its own environment. Never install globally or with `sudo`.

| Ecosystem | Install | Where the pin lives |
| --- | --- | --- |
| Python | `python -m venv .venv` once, then `.venv/bin/pip install <name>==<version>`; or the project's tool (`uv add`, `poetry add`) | `requirements.txt` with `==` versions, or the tool's lock file |
| Node | `npm install --save-exact <name>@<version>` (or `pnpm add --save-exact`, `yarn add --exact`, whichever the project uses) | `package.json` and the lock file |
| Rust | `cargo add <name>` | `Cargo.toml` and `Cargo.lock` |
| Go | `go get <module>` | `go.mod` and `go.sum` |
| PHP | `composer require <vendor/name>` | `composer.json` and `composer.lock` |
| Ruby | `bundle add <name>` | `Gemfile` and `Gemfile.lock` |

Commit the manifest and the lock file together. If the user has rules about new dependencies, or the install would run on their machine rather than in a sandbox you own, ask before installing.

### MCP server blocks

A block with an id like `mcp:<name>` is a capability an agent calls, not code you link. Adding one changes what the agent can do, so it is the user's decision.

- Show the user the server's name, what it does, where it comes from and what it can reach.
- Let them add it in their harness's MCP settings. Do not edit agent settings yourself unless they ask.
- Most MCP blocks in the catalog have an unknown license and thin evidence. Say so.

## Try it alone

Before combining anything, prove the block works by itself: import it and make the one call you need, with real input.

```
.venv/bin/python -c "import httpx; print(httpx.get('https://example.com', timeout=10).status_code)"
```

If this fails, you have learned it in one minute instead of after an hour of glue.

## Put it behind a seam

Give each block one small function or module of your own, named for the job:

```
fetch.py      get_page(url) -> str          # the only file that imports the HTTP client
prices.py     read_price(html) -> Decimal   # the only file that imports the HTML parser
```

The rest of the code calls your functions. A swap then touches one file, and tests can replace a seam with a fixture.

Keep the seam thin: pass the block's errors through or map them to one error of your own. Do not rebuild the block's features around it.

## Use what the block already has

Timeouts, retries, connection pools, validation messages, pagination: use the block's options. If you are writing a loop around a block to add something general, read its docs again. It is probably there.

## When a block does not work out

1. Read the docs for the version you installed. Most failures are a changed API.
2. Try once more with the documented call.
3. Swap to the runner-up: `blocks alt <id>` lists blocks for the same job. Change the seam file only.
4. Record it, so the next plan knows: `python3 scripts/record_use.py <id> --outcome failed --failure <mode> --note "<what happened>"`.

Failure modes for the record: `install`, `build-or-type`, `contract-mismatch` (it does not do what its description says), `runtime-error`, `performance`, `security-finding`, `undeclared-effect` (it touched files, network or processes you did not expect), `license`.

## What never gets cut

Whatever the hurry: validate data that comes from outside, set timeouts on network calls, keep secrets in the environment and out of files and logs, and handle the errors of anything that does I/O.
