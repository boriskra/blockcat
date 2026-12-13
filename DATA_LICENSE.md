# Data license and attribution

## What is in the data

`data/catalog.jsonl.gz` and the files derived from it hold two kinds of content:

1. **Metadata from public package registries**: names, versions, descriptions, keywords, license fields, repository and docs links, release dates and usage counts. This belongs to the package authors and the registries and stays under each source's terms, listed below.
2. **What this project adds**: the capability taxonomy and assignments, roles, links between packages, evidence scores, warnings and manifest structure. These are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

This is our reading of each source's published terms as of December 2026. It is not legal advice; check the sources yourself before relying on it.

## Sources

| source | used for | terms, as we read them | in public data |
|---|---|---|---|
| npm registry and npm downloads API | package metadata, monthly downloads | npm permits use of public registry data; it does not allow redistributing its security advisory data, and none is included | yes |
| PyPI JSON API | package metadata | public metadata, no restriction found on redistribution | yes |
| hugovk/top-pypi-packages | 30-day download counts | no license published; used for counts only, credited here | yes |
| crates.io (API and data access) | metadata, downloads | crates.io's data access policy allows use with attribution and rate limits | yes |
| RubyGems.org API | metadata, downloads | public metadata, no restriction found | yes |
| Packagist API | metadata, downloads | no published terms found | yes |
| pkg.go.dev | Go module metadata, importer counts | content licensed CC BY 4.0, credit given here | yes |
| avelino/awesome-go | list of Go modules surveyed | MIT | yes |
| Official MCP Registry | MCP server entries | registry metadata is CC0 | yes |
| Docker Hub | container image metadata, pull counts | Docker's terms limit use to internal purposes and forbid scraping and replicating content | **no** |

Docker Hub rows are left out of the published data. `harvest/docker_bulk.py` can fetch them again for your own use; `python build/build_catalog.py <csv> --out data` without `--public` keeps them in a local build.

## Personal data

Personal data is scrubbed from the published files as described in the README section "Personal data". Author and maintainer fields were never collected.

## Credits

Download and usage counts come from npm, PyPI via Hugo van Kemenade's top-pypi-packages, crates.io, RubyGems.org, Packagist and pkg.go.dev. Go module lists come from awesome-go. MCP server entries come from the Official MCP Registry.
