# Bill of blocks

`BLOCKS.md` is the plan for a solution: every part, what fills it, and the evidence for that choice. It lives in the project so the next person or agent can see why each dependency is there and what to try if one fails.

Write it after step 3 and keep it current when a block is swapped.

## Template

```markdown
# Bill of blocks: <project or feature>

Problem: <one paragraph: who uses it, what goes in, what comes out, where it runs>
Acceptance check: `<command>` gives <expected result>
Catalog snapshot: <evidence.fetched_on from any manifest (`blocks.py show <id>`), e.g. 2026-12-22>

| Part | Filled by | Source | Evidence | Runner-up | Notes |
| --- | --- | --- | --- | --- | --- |
| Fetch pages | httpx | catalog block `pkg:pypi/httpx` | rank 0.95, released 2026-11-26, BSD-3-Clause | aiohttp (0.97) | sync API is enough here |
| Read prices | selectolax | catalog block `pkg:pypi/selectolax` | rank 0.84, released 2026-10-22, MIT | parsel (0.78) | |
| Remember prices | sqlite3 | standard library | ships with Python | sqlite-utils (0.69) | one table |
| Decide what dropped | own code | written here | covered by tests | | the specific part |
| Tell me | smtplib | standard library | ships with Python | | needs SMTP settings from the environment |
| Run every morning | cron | platform | | apscheduler (0.78) | not needed for the check |

## Open risks

- <anything unverified: a license to confirm, an API key the user must supply, a block whose docs you could not read>

## Skills used

- <skills installed for this work, with source and commit, or "none">
```

## Rules for the table

- **Source** is one of: already in the project, standard library, platform, catalog block (with its id), written here.
- **Evidence** for a catalog block is its rank, last release date and license, copied from the search result. For anything else, say in a few words why it is safe to lean on.
- **Runner-up** is the block you would swap in if the choice fails. Leave it empty only when there is none.
- One row per part. If one block fills two parts, give it two rows and say so in Notes.
- Do not list transitive dependencies. This is the list of choices you made.
