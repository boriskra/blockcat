# Harvest scripts

These fetched the inventory from each registry in December 2026. They are kept for reproducibility, not polished tools.
Set `HARVEST_ROOT` to a working folder; raw responses go under `$HARVEST_ROOT/bulk/raw` and the CSVs under `$HARVEST_ROOT/bulk/out`.

| script | source |
|---|---|
| npm_bulk.py, npm_dep_slice.py, npm_deprecated.py | npm registry search and downloads API |
| pypi_bulk.py | top-pypi-packages + PyPI JSON API |
| crates_bulk.py | crates.io API |
| php_ruby_bulk.py | Packagist and RubyGems.org APIs |
| go_bulk.py, go_retry.py | awesome-go list + pkg.go.dev |
| mcp_npm.py | Official MCP Registry (expects `$HARVEST_ROOT/data/mcp_all.json`, the registry's server list) |
| docker_bulk.py | Docker Hub (for local use only, see DATA_LICENSE.md) |
| normalize.py | merges everything, applies the documented/used/maintained tests, writes all_candidates.csv and building_blocks.csv |
| common.py | shared HTTP helper (polite retries, a generic User-Agent) |

Respect each registry's rate limits and terms when you run these.
