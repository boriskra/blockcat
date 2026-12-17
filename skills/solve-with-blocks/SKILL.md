---
name: solve-with-blocks
description: Use when someone brings a problem to solve rather than a library to pick, for example "build me a tool that...", "automate...", "I need a script, service, bot or dashboard that...", a new project or feature with several moving parts, a prototype that should run today, or "what could this be built from?". Splits the problem into parts, fills each part from existing code, the standard library or a proven building block in the blockcat catalog, gets a thin end-to-end version running first, and proves it works before reporting.
license: MIT
compatibility: Needs Python 3.10+ and a blockcat checkout (the `blocks` command, $BLOCKCAT_HOME, or the blockcat MCP server). Building the solution needs the package manager of the language you build in.
metadata:
  catalog-snapshot: "2026-12-09"
---

# Solve a problem with building blocks

Most real problems are made of parts that thousands of projects have already solved: fetch something, parse it, store it, send it, run it on a schedule. Your job is the part nobody has solved, which is this problem's own logic, plus the glue. Everything general comes from code that already exists and has evidence behind it.

Work through the nine steps in order. Each ends with a check; move on only when it holds.

**Running the scripts.** Commands below name scripts as `scripts/<name>.py`, relative to this skill's folder. Run them from the project you are working on, with the script's full path (in Claude Code: `python3 ${CLAUDE_SKILL_DIR}/scripts/<name>.py`), because they read and write `.blockcat/` in the current directory. `scripts/blocks.py` is the catalog command line (`search`, `show`, `alt`, `caps`) for when `blocks` is not on PATH.

## 1. Frame the problem

Look before you ask. Read what is already there: the language, dependency files, existing code, how it is run and tested.

Then write one short paragraph: who uses this, what goes in, what comes out, where it runs, and the **acceptance check**, which is one command or action and the result you expect to see ("run `python watch.py prices.html` and get a line per product whose price dropped").

Ask the user only what you cannot find out and what would change the build: where it runs, what data it touches, what is off limits (paid services, licenses, sending data outside). Ask a few questions at most, each with the answer you would pick.

**Check:** you can state the acceptance check in one sentence.

## 2. Split it into parts

Break the problem into three to eight parts. Each part is one job in plain words with its input and output. [references/decompose.md](references/decompose.md) lists the usual kinds of part and has three worked examples.

Mark each part **general** (many projects need exactly this) or **specific** (this problem's own rules). Only general parts are candidates for a block. Specific parts you write.

**Check:** every part has one job, and the parts chain from the real input to the real output.

## 3. Fill each part, cheapest first

For each general part, stop at the first line that holds:

1. **Not needed.** Nothing the user asked for depends on it. Drop it. (A part the user asked for stays even when your test input does not exercise it.)
2. **Already here.** The project has code or a dependency that does this job. Use it.
3. **Standard library or platform.** It does the job well enough: `smtplib`, `sqlite3`, `argparse`, `fetch`, cron, a CI schedule. Use it.
4. **A block from the catalog.** Search blockcat (the `blockcat` skill explains queries, ranks and warnings).
5. **Nothing fits.** Write the smallest clear code that does the job.

The planner searches the catalog for the parts that got as far as line 4. It knows nothing about the standard library, so do not ask it about parts that lines 1 to 3 already settled. Give it one plain phrase per part, and a second wording where the first might miss:

```
python3 scripts/plan_blocks.py --lang python \
  "fetch pages: http client with retries" \
  "read prices: html parser | css selectors" \
  "write report: excel writer | xlsx"
```

`--lang` takes `python`, `javascript` (also for TypeScript and Node), `rust`, `go`, `php`, `ruby` or `mcp`. With the MCP server, call `search_blocks` once per part instead.

It prints the candidates for each part with what each one is, its rank, last release, license and warnings, then a verdict: `likely fits`, `partial matches only` or `no strong match`. The verdict only compares words and ranks. It cannot tell whether a block does the job, so you choose. Reading the output:

- Read what every candidate is, not only the first row. The best choice is often the highest-ranked one that really does the job, not the closest wording.
- `partial matches only` usually means the popular blocks nearby do a different job (an email validator when you wanted to send email). Try a second wording, then go back up the list above.
- Prefer rank 0.8 or higher, a release within the last year, a permissive license and no warnings.
- Queries work best short: the job in two to four words. A long sentence matches noise.
- One block per job, and fewer blocks overall. A block that covers two parts beats two blocks. Take a framework only when the problem has a framework's shape (a web app, a job system); otherwise take a library.
- "No strong match" is an answer. Go back up the list: the standard library may do it, or it is twenty lines you write.

**Check:** each part has a choice and you can say which line of the list it came from.

## 4. Check what know-how is missing

Blocks give you components. They do not give you craft: how to lay out a page so it looks designed, how to produce a valid .docx or .pptx, how to review code for security holes, how to deploy to a platform you have not used.

For each part, ask whether you know how to do it well, not only whether a component exists. If a part needs know-how you have no skill for, use the `skill-scout` skill to find, check and install one before you build that part. Do not install skills for things you already do well.

**Check:** no part depends on know-how you are guessing at.

## 5. Write the bill of blocks

Write the plan to `BLOCKS.md` in the project, following [references/bill-of-blocks.md](references/bill-of-blocks.md): one row per part with the choice, where it came from, the evidence, and the runner-up.

Tell the user the plan in a few lines. Stop and ask first only when a choice:

- has a copyleft, unknown or non-open license;
- needs an account, an API key or a paid service;
- sends the user's data to a third party;
- is a heavy framework or brings many new dependencies. The catalog does not list what a block pulls in, so count with a dry run (`pip install --dry-run <name>`, `npm install --dry-run <name>`); more than about twenty new packages, or anything that compiles native code, is worth a line to the user. Packages pulled in that the catalog does not list are normal and not a warning sign;
- or the user asked for a plan only. Then stop here.

Otherwise say what you chose and carry on.

**Check:** `BLOCKS.md` exists and every new dependency in it has a rank, a license and a last release date.

## 6. Get a thin slice running end to end

Before any part is complete, make the thinnest version that goes from real input to real output through every part. Hard-code what you can. [references/wiring.md](references/wiring.md) has the details; the short version:

1. Open the block's docs and confirm the current version and the call you need. The catalog says what is trusted; the docs say how to use it. If the docs site cannot be reached, use the registry page or the README and docstrings inside the installed package.
2. Install through the project's package manager, into the project's own environment, by the exact name the planner's `install` column shows, pinned to the version you confirmed.
3. Try each new block alone first: import it and make one call.
4. Put each block behind one small function or module of your own, so a swap touches one file.
5. Run the slice against the acceptance check's input.

**Check:** one command runs the whole path and prints or writes something real.

## 7. Fill it out

Now complete each part, in the order that makes the acceptance check pass soonest.

Keep: validation where outside data comes in, timeouts and retries on network calls (from the block's own options, not hand-written loops), secrets from the environment and never in files, a short README with how to run it.

Leave out: options nobody asked for, layers with one user, parts step 3 marked as not needed.

**Check:** the code you wrote is the specific parts and the glue. If you wrote something general, go back to step 3 for it.

## 8. Prove it works

Run the acceptance check now, from a clean start, and read all of the output. Run the tests if there are any.

Say what you ran and what happened. Say what you could not check, such as a real email send without credentials, and how the user can check it.

If a block is the reason the check fails, read its docs again, then try once more. If it still fails, swap in the runner-up from `BLOCKS.md` and note why. `python3 scripts/blocks.py alt <id>` lists other blocks filed under the same capability; that grouping is loose, so read what each one is before treating it as a replacement.

**Check:** you have fresh output in front of you that shows the acceptance check passing, or you are reporting exactly what fails.

## 9. Report and record

Tell the user, in this order: what it does and how to run it; the bill of blocks in one line per part (part, choice, why); what is unverified; what you would do next.

Then record how each block went, so the next plan in this project starts from experience:

```
python3 scripts/record_use.py pkg:pypi/httpx --outcome tests_passed --task "fetch pages" --version 0.28.1
python3 scripts/record_use.py pkg:pypi/somepkg --outcome failed --failure contract-mismatch --note "docs describe v2, catalog lists v1"
python3 scripts/record_use.py stdlib:sqlite3 --outcome tests_passed --task "remember prices"
```

Record every block you installed: the furthest stage it reached, or `failed` (tried, did not work) or `reverted` (adopted, then removed). Candidates you only read about need no record; use `rejected` when you want the next plan to know why a likely-looking block was passed over.

Records go to `.blockcat/usage.jsonl` in the project. They stay on this machine; nothing is sent anywhere. The planner shows them next to a block the next time it comes up.

**Check:** the user can run it without you, and every block you installed has a record.

## When it goes sideways

| What you notice | What to do |
| --- | --- |
| You are writing a retry loop, a date parser, an argument parser or a validator for a common format | Stop. That is a general part. Step 3. (A few lines around a standard-library call, or parsing that only this problem has, such as one site's price text, is yours to write.) |
| The plan has more than ten new dependencies | Too many parts or too many blocks per part. Merge parts, drop what the check does not need. |
| The top result is a plugin for a framework you do not use | Search again with fewer words or `--cap`; read further down the list. |
| A block's docs and the catalog disagree | The docs win. The catalog is a snapshot. |
| The slice does not run after an hour | Cut it thinner. One input, one output, no options. |
| You want to say "should work" | Run it. Step 8. |

## Related skills

- `blockcat`: how to query the catalog and read a manifest, when you only need to pick one block.
- `skill-scout`: find, check and install a skill when a part needs know-how you lack.
- `block-audit`: review the dependencies of a project that already exists.
