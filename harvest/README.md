# Harvest scripts

These fetch the inventory from each registry. They are the scripts behind the December 2026 survey, kept so the data can be collected again; they are not polished tools.

They use only the standard library, except `pypi_bulk.py`, which needs `packaging` (`pip install packaging`).

Raw registry responses go to `harvest/bulk/raw` and the CSVs to `harvest/bulk/out` (both ignored by git). Set `HARVEST_ROOT` to put the `bulk` folder somewhere else.

## Run a survey

Run from the repository root. Pick one survey date and pass it to every script: "releases in the last 12 months" and "days since release" are counted from it. Without `--survey-date` a script uses today's date (UTC).

```
D=2027-01-15
python3 harvest/fetch_lists.py --survey-date $D            # MCP Registry server list, public-apis README
python3 harvest/npm_bulk.py --survey-date $D               # npm search by keyword
python3 harvest/npm_deprecated.py --survey-date $D         # deprecation flags for the npm packages that pass the usage test
python3 harvest/mcp_npm.py --survey-date $D                # npm packages of MCP servers that the keyword search missed
python3 harvest/pypi_bulk.py 5000 --survey-date $D         # top 5,000 PyPI packages by downloads
python3 harvest/pypi_bulk.py 15000 5000 _2 --survey-date $D   # packages 5,000 to 15,000, written to pypi_2.jsonl
python3 harvest/crates_bulk.py 3000 --survey-date $D
python3 harvest/php_ruby_bulk.py packagist 3000 --survey-date $D
python3 harvest/php_ruby_bulk.py rubygems 3000 --survey-date $D
python3 harvest/go_bulk.py --survey-date $D
python3 harvest/go_retry.py --survey-date $D               # asks pkg.go.dev again for importer counts that failed
python3 harvest/normalize.py --survey-date $D              # merges, applies the tests, writes the CSVs
```

The counts are the scripts' arguments, not a record of the December 2026 run; that run's exact counts were not kept.

`normalize.py` makes no network requests. It writes `all_candidates.csv` (every row fetched, with the checks it failed) and `building_blocks.csv` (the rows that are documented, used and maintained) to `harvest/bulk/out`. From there, the README's "Rebuild the data" section gives the two commands that make the public CSV and the catalog. Each row's `fetched_on` is the day `normalize.py` ran, not the survey date.

## When something fails

- Every fetching script ends with a line such as `PyPI: 4987 rows, 2 failed requests` and exits 1 if any request failed (rate limits, timeouts, server errors; "no such package" does not count). The output file is still written. Run the script again, or pass `--max-failures N` to accept up to N failures.
- `normalize.py` stops if a registry's raw file is missing. Pass `--partial` to leave missing registries out on purpose. Docker Hub is the exception: it is always optional.
- The registries rate-limit. npm's search API answers HTTP 429 to bursts, so `npm_bulk.py` and `mcp_npm.py` make one search request every two seconds: about an hour for `npm_bulk.py`, and several hours for `mcp_npm.py` when thousands of MCP servers ship npm packages the keyword search missed.

Optional:

- `npm_dep_slice.py A B TAG` does the work of `npm_deprecated.py` for candidates A to B only and writes `npm_dep_TAG.json`, for running in pieces. `normalize.py` reads both kinds of file.
- `docker_bulk.py` fetches Docker Hub. Its rows are for local use only and are left out of the published data (see [DATA_LICENSE.md](../DATA_LICENSE.md)).

## What each script reads

| script | source |
|---|---|
| fetch_lists.py | Official MCP Registry v0 API (latest version of every server), public-apis/public-apis README |
| npm_bulk.py, npm_deprecated.py, npm_dep_slice.py, mcp_npm.py | npm registry search API and package documents |
| pypi_bulk.py | hugovk/top-pypi-packages + PyPI JSON API |
| crates_bulk.py | crates.io API |
| php_ruby_bulk.py | Packagist and RubyGems.org APIs |
| go_bulk.py, go_retry.py | avelino/awesome-go list + proxy.golang.org + pkg.go.dev |
| docker_bulk.py | Docker Hub |
| normalize.py | the raw files above |
| common.py | shared: file locations, the survey date, an HTTP helper with retries and a generic User-Agent |

A full survey makes tens of thousands of requests and takes hours. Respect each registry's rate limits and terms when you run these.
