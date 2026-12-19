#!/usr/bin/env python3
"""Build the agent-facing catalog from the flat inventory CSV.

    python3 build/build_catalog.py path/to/building_blocks.csv [--out data] [--public]

Steps: clean -> roles and links (platform binaries, plugins, type stubs, forks,
same project across ecosystems) -> capability taxonomy -> evidence prior and
Beta-posterior rank -> one manifest per block (block.yaml fields from the spec)
-> data/catalog.jsonl (+ .gz), data/taxonomy.json, data/capabilities/*.md, data/stats.json.

--public drops fields whose upstream terms likely forbid republishing (see
DATA_LICENSE.md): Docker Hub rows are left out entirely.
"""
import argparse, collections, csv, json, math, os, re, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from blockcat.taxonomy import CAPABILITIES, ECOSYSTEM_LANG, classify, taxonomy_table  # noqa: E402
from blockcat.stats import posterior, K_PRIOR, RANK_QUANTILE  # noqa: E402
import privacy  # noqa: E402  (build/privacy.py)

SCHEMA_VERSION = "blockcat/manifest-v0.1"
csv.field_size_limit(10**9)

SPDX = {
    "mit": "MIT", "mit license": "MIT", "the mit license": "MIT", "apache-2.0": "Apache-2.0", "apache 2.0": "Apache-2.0",
    "apache software license": "Apache-2.0", "apache license 2.0": "Apache-2.0", "apache license, version 2.0": "Apache-2.0",
    "apache-2": "Apache-2.0", "apache 2": "Apache-2.0", "bsd-3-clause": "BSD-3-Clause", "bsd-2-clause": "BSD-2-Clause",
    "bsd license": "BSD", "bsd": "BSD", "isc": "ISC", "isc license (iscl)": "ISC", "mpl-2.0": "MPL-2.0",
    "mozilla public license 2.0 (mpl 2.0)": "MPL-2.0", "lgpl-3.0": "LGPL-3.0", "gpl-3.0": "GPL-3.0", "gpl-2.0": "GPL-2.0",
    "unlicense": "Unlicense", "0bsd": "0BSD", "cc0-1.0": "CC0-1.0", "psf-2.0": "PSF-2.0",
    "python software foundation license": "PSF-2.0", "blueoak-1.0.0": "BlueOak-1.0.0", "zlib": "Zlib",
    "mit or apache-2.0": "MIT OR Apache-2.0", "apache-2.0 or mit": "Apache-2.0 OR MIT", "ruby": "Ruby",
    "artistic-2.0": "Artistic-2.0", "epl-2.0": "EPL-2.0", "agpl-3.0": "AGPL-3.0", "wtfpl": "WTFPL",
}
NOT_OPEN = re.compile(r"see license|unlicensed$|proprietary|commercial|all rights reserved|custom|other/proprietary|^none$", re.I)

# License classes. "permissive" is an allowlist: an identifier that is on none of these lists is
# "unrecognized", never permissive. Identifiers are compared in lower case.
PERMISSIVE = {x.lower() for x in """
    MIT MIT-0 MIT-CMU X11 curl HPND ISC 0BSD Unlicense CC0-1.0 WTFPL Zlib NCSA BSL-1.0 BlueOak-1.0.0 UPL-1.0
    Apache-2.0 Apache-1.1 AFL-2.1 AFL-3.0 PostgreSQL Ruby Artistic-2.0 ZPL-2.1 TCL OLDAP-2.8 bzip2-1.0.6
    BSD BSD-2-Clause BSD-3-Clause BSD-4-Clause BSD-3-Clause-Clear BSD-3-Clause-LBNL BSD-3-Clause-Modification
    BSD-2-Clause-Views BSD-2-Clause-Patent
    PSF-2.0 Python-2.0 Python-2.0.1 CNRI-Python Unicode-DFS-2016 Unicode-3.0 W3C W3C-20150513
    OFL-1.1 CC-BY-3.0 CC-BY-3.0-US CC-BY-4.0
    Apache Apache2 Apache2.0 BSD3 BSD-3 Expat ISCL PSF CC0 MIT-License
""".split()}  # the last line: common non-SPDX spellings of licenses above
COPYLEFT = re.compile(r"^(a?gpl|lgpl|apgl|mpl|epl|eupl|osl|cddl|cecill|odbl|cc-by-sa)", re.I)
SOURCE_AVAILABLE = re.compile(r"^(licenseref-|busl|sspl|fsl-|sul-|elastic|elv2$|polyform|commons-clause|cc-by-(nc|nd))", re.I)
_SEVERITY = ["permissive", "copyleft", "unrecognized", "not-open-or-custom"]  # best to worst


README_SUBSTANTIAL = 2000  # characters; a registry README at least this long counts fully toward hygiene


def _license_id_class(tok):
    t = tok.strip().lower()
    if t in PERMISSIVE:
        return "permissive"
    if SOURCE_AVAILABLE.search(t):
        return "not-open-or-custom"
    if COPYLEFT.search(t):
        return "copyleft"
    return "unrecognized"


def license_class(expr):
    """Class of a flat license expression (ids joined by OR / AND / WITH, no parentheses).

    AND takes the worst class of its parts, OR the best (the user may pick that branch),
    and `X WITH exception` is classed as X.
    """
    best = len(_SEVERITY) - 1
    for alt in re.split(r" OR ", expr):
        worst = max(_SEVERITY.index(_license_id_class(re.split(r" WITH ", term)[0])) for term in re.split(r" AND ", alt))
        best = min(best, worst)
    return _SEVERITY[best]

PLATFORM = re.compile(r"(^|[-_/.])(linux|darwin|macos|win32|windows|freebsd|android|openharmony|sunos|aix|netbsd|openbsd)"
                      r"([-_](x64|x86_64|arm64|aarch64|ia32|x86|arm|armv7|riscv64|s390x|ppc64|ppc64le|loong64|mips64el|universal|amd64|gnu|musl|msvc|eabi))+", re.I)
PLATFORM_SUFFIX = re.compile(r"-(x64|arm64)-(gnu|musl|msvc)$|-(darwin|linux|win32)-(x64|arm64)$", re.I)
INTERNAL = re.compile(r"\b(internal (package|use|module|utilit\w+|helpers?)|for internal use|do not (use|install) (this )?directly|"
                      r"not (meant|intended) (to be used|for (direct|public) use)|private (api|package)|placeholder package)\b", re.I)
DEPRECATION = re.compile(r"\b(deprecated|no longer (maintained|supported|developed)|unmaintained|abandoned|archived|"
                         r"this package has (moved|been renamed)|use [\w@/.-]+ instead)\b", re.I)
CLI_ROLE = re.compile(r"(^|[-/])cli$|^cli[-/]|command[- ]line (tool|interface|utility|client)|\bcli (tool|for)\b", re.I)
PLUGIN_HOSTS = [
    (r"^(@[^/]+/)?eslint-(plugin|config)|^@[^/]+/eslint-(plugin|config)|/eslint-plugin", "eslint"),
    (r"^(@[^/]+/)?babel-(plugin|preset)-|^@babel/(plugin|preset)-", "babel"),
    (r"^postcss-|^@csstools/postcss-", "postcss"), (r"vite-plugin|^@vitejs/plugin-", "vite"),
    (r"rollup-plugin|^@rollup/plugin-", "rollup"), (r"webpack-plugin|-loader$", "webpack"),
    (r"prettier-plugin", "prettier"), (r"^pytest-|^pytest_", "pytest"), (r"^flake8-", "flake8"),
    (r"^rubocop-", "rubocop"), (r"^(jest-|@jest/)|-jest$", "jest"), (r"^remark-", "remark"), (r"^rehype-", "rehype"),
    (r"^unplugin-", "unplugin"), (r"^mkdocs-", "mkdocs"), (r"^sphinx(contrib)?[-_.]", "sphinx"),
    (r"^django-|^djangorestframework", "django"), (r"^flask[-_]", "flask"), (r"^@nestjs/", "nestjs"),
    (r"^gatsby-(plugin|source|transformer)", "gatsby"), (r"^tailwindcss-|^@tailwindcss/", "tailwindcss"),
    (r"^@opentelemetry/instrumentation-|^opentelemetry-instrumentation-", "opentelemetry"), (r"^stylelint-", "stylelint"),
    (r"^@?fastify[-/]", "fastify"), (r"^@tiptap/", "tiptap"), (r"^@storybook/", "storybook"), (r"^@docusaurus/", "docusaurus"),
    (r"^serde[-_]", "serde"), (r"^sqlalchemy-", "sqlalchemy"), (r"^rspec-", "rspec"), (r"^rack-", "rack"),
    (r"^@angular/", "angular"), (r"^@vue/|^vue-", "vue"), (r"^react-native-|^@react-native", "react-native"),
    (r"^expo-|^@expo/", "expo"), (r"^langchain-|^@langchain/", "langchain"), (r"^llama-index-", "llama-index"),
    (r"^laravel/|^illuminate/", "laravel"), (r"^symfony/", "symfony"),
]
PLUGIN_HOSTS = [(re.compile(p, re.I), h) for p, h in PLUGIN_HOSTS]
TYPES_ROLE = re.compile(r"^(types-|mypy-boto3-|types-aiobotocore|@types/)|-stubs$|^boto3-stubs|^botocore-stubs", re.I)


def num(x):
    try:
        if x in (None, "", "nan"):
            return None
        v = float(x)
        return None if math.isnan(v) else v
    except ValueError:
        return None


def norm_repo(r):
    if not r:
        return None
    r = r.strip().lower().rstrip("/")
    r = re.sub(r"^(git\+)?(https?|ssh|git)://([^/@]+@)?", "", r)
    r = re.sub(r"^git@([^:]+):", r"\1/", r)
    r = re.sub(r"\.git$", "", r).replace("www.", "")
    r = re.sub(r"#.*|\?.*", "", r)
    parts = r.split("/")
    if parts[0] in ("github.com", "gitlab.com", "bitbucket.org", "codeberg.org") and len(parts) >= 3:
        return "/".join(parts[:3])
    return r or None


def purl(eco, name):
    if eco == "npm":
        return "pkg:npm/" + name.replace("@", "%40", 1) if name.startswith("@") else "pkg:npm/" + name
    if eco == "PyPI":
        return "pkg:pypi/" + re.sub(r"[-_.]+", "-", name.lower())
    if eco == "crates.io":
        return "pkg:cargo/" + name
    if eco == "Packagist":
        return "pkg:composer/" + name.lower()
    if eco == "RubyGems":
        return "pkg:gem/" + name
    if eco == "Go":
        return "pkg:golang/" + name
    if eco == "Docker Hub":
        return "pkg:docker/" + (name if "/" in name else "library/" + name)
    if eco == "MCP registry":
        return "mcp:" + name  # no purl type exists for MCP registry entries
    return "pkg:generic/" + name


def spdx(lic):
    """Return (license expression or None, class) for a registry license field."""
    if not lic:
        return None, "unknown"
    l = lic.strip()
    s = SPDX.get(l.lower())
    if s:
        return s, license_class(s)
    if NOT_OPEN.search(l):
        return None, "not-open-or-custom"
    if re.fullmatch(r"[A-Za-z0-9.+-]+( (OR|AND|WITH) [A-Za-z0-9.+-]+)*", l) and len(l) < 60:
        return l, license_class(l)
    return None, "unrecognized"


def pct_ranks(values):
    """values: list of (key, value or None) -> {key: percentile 0..1} using log scale, ties averaged."""
    vals = sorted((math.log1p(v), k) for k, v in values if v is not None and v >= 0)
    n = len(vals)
    out = {}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[j + 1][0] == vals[i][0]:
            j += 1
        p = ((i + j) / 2) / (n - 1) if n > 1 else 1.0
        for t in range(i, j + 1):
            out[vals[t][1]] = p
        i = j + 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "data"))
    ap.add_argument("--public", action="store_true", help="leave out data the upstream terms likely forbid republishing")
    ap.add_argument("--survey-date", default="2026-12-09")
    ap.add_argument("--redact", help="JSON {block id: [phrases]} from a manual personal-data review (kept out of the repo)")
    a = ap.parse_args()
    redactions = privacy.load_redactions(a.redact)

    rows = list(csv.DictReader(open(a.csv, newline="", encoding="utf-8")))
    stats = collections.Counter(input_rows=len(rows))
    if a.public:
        before = len(rows)
        rows = [r for r in rows if r["ecosystem"] != "Docker Hub"]
        stats["public_dropped_docker"] = before - len(rows)

    # ---- pass 1: identity, roles, projects
    blocks = []
    seen = set()
    for r in rows:
        eco, name = r["ecosystem"], r["name"].strip()
        pid = purl(eco, name)
        if pid in seen:
            stats["dropped_duplicate_id"] += 1
            continue
        seen.add(pid)
        desc = (r.get("description") or "").strip()
        roles = []
        host = None
        if PLATFORM.search(name) or PLATFORM_SUFFIX.search(name):
            roles.append("platform-binary")
        if INTERNAL.search(desc):
            roles.append("internal")
        if TYPES_ROLE.search(name) or re.search(r"\btype (stubs|annotations|definitions) for\b", desc, re.I):
            roles.append("types")
        for pat, h in PLUGIN_HOSTS:
            if pat.search(name):
                host = h
                roles.append("plugin")
                break
        if CLI_ROLE.search(name) or CLI_ROLE.search(desc[:80]):
            roles.append("cli")
        kind = {"Docker Hub": "service", "MCP registry": "mcp-server"}.get(eco, "library")
        blocks.append(dict(_row=r, id=pid, eco=eco, name=name, desc=desc, roles=roles, host=host, kind=kind,
                           project=norm_repo(r.get("repo")) or None))

    by_id = {b["id"]: b for b in blocks}
    by_eco_name = {(b["eco"], b["name"].lower()): b for b in blocks}

    # MCP registry entries link to the package that ships them
    for b in blocks:
        if b["eco"] == "MCP registry":
            m = re.match(r"(npm|PyPI)\s+(\S+)", b["_row"].get("use_value_2") or "")
            if m:
                pkg = by_eco_name.get((m.group(1), m.group(2).lower()))
                b["package"] = pkg["id"] if pkg else purl(m.group(1), m.group(2))
                if pkg:
                    pkg.setdefault("mcp_entries", []).append(b["id"])
                    if not b["project"]:
                        b["project"] = pkg["project"]

    # projects: same normalized repo; cross-ecosystem links
    proj = collections.defaultdict(list)
    for b in blocks:
        if b["project"]:
            proj[b["project"]].append(b)
    for p, members in proj.items():
        ecos = {m["eco"] for m in members}
        for m in members:
            m["project_size"] = len(members)
            if len(ecos) > 1:
                others = [o for o in members if o["eco"] != m["eco"] and "platform-binary" not in o["roles"]]
                others.sort(key=lambda o: -(num(o["_row"].get("use_value")) or 0))
                m["also_in"] = [o["id"] for o in others[:6]]
        if len(ecos) > 1:
            stats["cross_ecosystem_projects"] += 1
    # the project's main package: its name matches the repo name
    for p_, members in proj.items():
        repo_last = re.sub(r"[-_.]", "", p_.split("/")[-1])
        for m in members:
            short = re.sub(r"[-_.]", "", re.split(r"[/:]", m["name"].lower())[-1])
            m["primary_in_project"] = (short == repo_last) or len(members) == 1
    # platform binaries point to their parent in the same project
    for b in blocks:
        if "platform-binary" in b["roles"] and b["project"]:
            cands = [o for o in proj[b["project"]] if o["eco"] == b["eco"] and "platform-binary" not in o["roles"]]
            if cands:
                parent = max(cands, key=lambda o: num(o["_row"].get("use_value")) or 0)
                b["parent"] = parent["id"]
                parent["platform_binaries"] = parent.get("platform_binaries", 0) + 1

    # possible forks / republished copies: same description in the same ecosystem, different project,
    # and one name contains the other's last segment
    groups = collections.defaultdict(list)
    for b in blocks:
        d = re.sub(r"\W+", " ", b["desc"].lower()).strip()
        if len(d) >= 30:
            groups[(b["eco"], d)].append(b)
    for g in groups.values():
        if len(g) < 2:
            continue
        g.sort(key=lambda o: -(num(o["_row"].get("use_value")) or 0))
        top = g[0]
        base = re.split(r"[/:]", top["name"].lower())[-1]
        for o in g[1:]:
            if o["project"] == top["project"] and o["project"]:
                continue
            oname = o["name"].lower()
            if base in oname or re.split(r"[/:]", oname)[-1] in top["name"].lower():
                o["possible_fork_of"] = top["id"]
                o["roles"].append("possible-fork")
                stats["possible_forks"] += 1

    # ---- pass 2: evidence percentiles per ecosystem
    pa = {}
    pb = {}
    for eco in {b["eco"] for b in blocks}:
        mem = [b for b in blocks if b["eco"] == eco]
        pa.update(pct_ranks([(b["id"], num(b["_row"].get("use_value"))) for b in mem]))
        pb.update(pct_ranks([(b["id"], num(b["_row"].get("use_value_2"))) for b in mem]))

    survey = date.fromisoformat(a.survey_date)
    out_rows = []
    cap_counts = collections.Counter()
    for b in blocks:
        r = b["_row"]
        cname = re.sub(r"^(github\.com|gitlab\.com|golang\.org/x|go\.uber\.org|gopkg\.in|io\.github\.)[/.]?", "", b["name"]) 
        cname = re.sub(r"^[^/]+/", "", cname) if b["eco"] in ("Go", "MCP registry") else cname
        caps = classify(cname, r.get("keywords") or "", b["desc"])
        if b["eco"] == "Docker Hub":
            caps = [("svc.database-server" if c == "data.database-driver" else c, s) for c, s in caps]
            if re.fullmatch(r"(python|node|golang|openjdk|eclipse-temurin|amazoncorretto|ruby|php|rust|alpine|ubuntu|debian|busybox|centos|fedora|amazonlinux|bash|gcc|dotnet/.*|mcr.*|.*/base|.*-base)", b["name"]):
                caps = [("svc.base-runtime", 3.0)] + [x for x in caps if x[0] != "svc.base-runtime"][:2]
        if not caps:
            caps = [("other", 0.0)]
        # MCP registry entries: always tag ai.mcp
        if b["kind"] == "mcp-server" and not any(c == "ai.mcp" for c, _ in caps):
            caps = [("ai.mcp", 3.0)] + caps[:2]
        lic_spdx, lic_class = spdx(r.get("license"))
        # adoption
        a1 = pa.get(b["id"])
        a2 = pb.get(b["id"])
        adoption_pct = a1 if a2 is None else (0.7 * (a1 or 0) + 0.3 * a2)
        adoption = 0.35 + 0.65 * (adoption_pct or 0)
        # maintenance
        d = num(r.get("days_since_release"))
        if d is None:
            maint = 0.5
        else:
            maint = 1.0 if d <= 60 else max(0.3, 1.0 - 0.7 * (d - 60) / 305)
        rel12 = num(r.get("releases_12m"))
        if rel12 is not None and rel12 >= 3:
            maint = min(1.0, maint + 0.1)
        # hygiene (documentation and metadata completeness; Scorecard unavailable)
        hy = [1.0 if r.get("repo") else 0.0, 1.0 if r.get("docs") else 0.0, 1.0 if lic_spdx else 0.0,
              1.0 if len(b["desc"]) >= 40 else 0.5]
        rl = num(r.get("readme_len"))
        readme = None  # kept in the manifest, so the inventory can be written back out of the catalog
        if rl is not None:
            readme = "substantial" if rl >= README_SUBSTANTIAL else "brief"
            hy.append(1.0 if readme == "substantial" else 0.5)
        hygiene = sum(hy) / len(hy)
        P = 0.55 * adoption + 0.30 * maint + 0.15 * hygiene
        a0, b0, score, rank = posterior(P)

        gates, warnings = [], []
        if str(r.get("deprecated")).lower() == "true":
            gates.append("deprecated")
        if DEPRECATION.search(b["desc"]):
            warnings.append("description-mentions-deprecation")
        if lic_class in ("unknown", "unrecognized"):
            warnings.append("license-unknown")
        elif lic_class == "not-open-or-custom":
            warnings.append("license-not-open-or-custom")
        elif lic_class == "copyleft":
            warnings.append("license-copyleft")
        if "possible-fork" in b["roles"]:
            warnings.append("possible-fork-or-copy")
        if "internal" in b["roles"]:
            warnings.append("internal-package")
        hidden = bool({"platform-binary", "internal"} & set(b["roles"])) or bool(gates)

        unverified = ["digest", "interface", "errors", "effects", "dependencies", "runtime", "config", "examples",
                      "tests", "provenance", "scorecard"]
        if not lic_spdx or lic_class == "unrecognized":
            unverified.append("license")
        lang = ECOSYSTEM_LANG.get(b["eco"])
        if b["kind"] == "mcp-server" and b.get("package"):
            lang = "mcp"
        manifest = {
            "schema": SCHEMA_VERSION,
            "id": b["id"],
            "name": b["name"],
            "ecosystem": b["eco"],
            "language": lang,
            "version": r.get("version") or None,
            "digest": None,
            "kind": b["kind"],
            "roles": sorted(set(b["roles"])),
            "summary": privacy.redact(privacy.short_summary(b["desc"]), redactions.get(b["id"])),
            "keywords": privacy.scrub_keywords(r.get("keywords"), b["name"], b["project"], redactions.get(b["id"])),
            "capabilities": [c for c, _ in caps],
            "capability_scores": {c: s for c, s in caps},
            "interface": None, "errors": None, "effects": None, "dependencies": None, "runtime": None,
            "config": None, "examples": [], "tests": None,
            "compat": {"deprecated": bool(gates), "semver": None, "breaking": None},
            "maintenance": {
                "repository": privacy.scrub_url(r.get("repo")), "docs": privacy.scrub_url(r.get("docs")),
                "registry": privacy.scrub_url(r.get("registry_url")),
                "latest_release": r.get("latest_release") or None, "first_release": r.get("first_release") or None,
                "days_since_release": int(d) if d is not None else None, "releases_12m": int(rel12) if rel12 is not None else None,
            },
            "license": lic_spdx, "license_raw": privacy.license_raw(r.get("license")), "license_class": lic_class,
            "provenance": None,
            "links": {k: v for k, v in {
                "project": b["project"], "project_size": b.get("project_size"), "primary_in_project": b.get("primary_in_project"), "also_in": b.get("also_in"),
                "package": b.get("package"), "mcp_entries": b.get("mcp_entries"), "plugin_host": b["host"],
                "parent": b.get("parent"), "platform_binaries": b.get("platform_binaries"),
                "possible_fork_of": b.get("possible_fork_of")}.items() if v},
            "evidence": {
                "use": {"metric": r.get("use_metric"), "value": num(r.get("use_value")),
                        "metric_2": r.get("use_metric_2") or None,
                        "value_2": num(r.get("use_value_2")) if num(r.get("use_value_2")) is not None else (r.get("use_value_2") or None),
                        "percentile_in_ecosystem": round(adoption_pct or 0, 4)},
                "subscores": {"adoption": round(adoption, 4), "maintenance": round(maint, 4), "hygiene": round(hygiene, 4)},
                "readme": readme,
                "prior_P": round(P, 4), "k": K_PRIOR, "alpha0": round(a0, 3), "beta0": round(b0, 3),
                "usage_records": {"successes": 0, "failures": 0, "distinct_sources": 0},
                "score": round(score, 4), "rank_p10": round(rank, 4), "rank_quantile": RANK_QUANTILE,
                "gates": gates, "warnings": warnings,
                "source": r.get("source"), "fetched_on": r.get("fetched_on"),
            },
            "unverified": unverified,
            "curation": {"curator": "blockcat build (generated from public registry metadata)", "publisher_signed": False},
            "listed": not hidden,
        }
        if a.public and b["eco"] == "Docker Hub":
            pass
        out_rows.append(manifest)
        if not hidden:
            for c in manifest["capabilities"]:
                cap_counts[c] += 1
            if manifest["capabilities"] == ["other"]:
                stats["listed_without_capability"] += 1
        stats["listed" if not hidden else "hidden"] += 1
        for role in manifest["roles"]:
            stats["role_" + role] += 1

    out_rows.sort(key=lambda m: (-m["evidence"]["rank_p10"], m["id"]))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "catalog.jsonl"), "w", encoding="utf-8") as f:
        for m in out_rows:
            f.write(json.dumps(m, ensure_ascii=False, separators=(",", ":")) + "\n")
    # compressed copy for the git repo (fixed mtime so rebuilds of the same data give the same bytes)
    import gzip, shutil
    with open(os.path.join(a.out, "catalog.jsonl"), "rb") as src, \
            gzip.GzipFile(os.path.join(a.out, "catalog.jsonl.gz"), "wb", compresslevel=9, mtime=0) as dst:
        shutil.copyfileobj(src, dst)
    tax = taxonomy_table() + [{"id": "other", "label": "Other", "description": "Blocks the rule-based classifier could not place"}]
    for t in tax:
        t["listed_blocks"] = cap_counts.get(t["id"], 0)
    json.dump({"version": "0.1", "capabilities": tax}, open(os.path.join(a.out, "taxonomy.json"), "w"), indent=1)

    # per-capability markdown index (browsable without tools)
    cdir = os.path.join(a.out, "capabilities")
    os.makedirs(cdir, exist_ok=True)
    by_cap = collections.defaultdict(list)
    for m in out_rows:
        if m["listed"]:
            for c in m["capabilities"]:
                by_cap[c].append(m)
    for t in tax:
        ms = by_cap.get(t["id"], [])
        lines = [f"# {t['label']} (`{t['id']}`)", "", t["description"] + ".", "",
                 f"{len(ms)} listed blocks. Top 25 per language by evidence rank (Beta lower bound, public evidence only).", ""]
        by_lang = collections.defaultdict(list)
        for m in ms:
            by_lang[m["language"]].append(m)
        for lang in sorted(by_lang, key=lambda l: -len(by_lang[l])):
            lines += [f"## {lang} ({len(by_lang[lang])})", "", "| block | rank | summary |", "|---|---|---|"]
            for m in by_lang[lang][:25]:
                s = (m["summary"] or "").replace("|", "/").replace("\n", " ")[:110]
                lines.append(f"| `{m['id']}` | {m['evidence']['rank_p10']:.2f} | {s} |")
            lines.append("")
        open(os.path.join(cdir, t["id"] + ".md"), "w", encoding="utf-8").write("\n".join(lines))

    stats["output_rows"] = len(out_rows)
    stats["capabilities"] = len(tax)
    json.dump(dict(stats), open(os.path.join(a.out, "stats.json"), "w"), indent=1)
    print(json.dumps(dict(stats), indent=1))


if __name__ == "__main__":
    main()
