import os
import sys, json, csv, re, collections
from common import *
R = RAW
# ---- Explicit thresholds (also written to rules.csv for the sheet) ----
T = dict(npm_dl=100_000, npm_dep=100, pypi_dl=100_000, crates_90d=300_000, go_importers=100, docker_pulls=10_000_000,
         packagist_dl=100_000, rubygems_total=10_000_000, mcp_dl=10_000, max_days=365, min_desc=20, min_readme=500)
RULES = [
 ('Documented', 'all', 'Description of at least %d characters' % T['min_desc']),
 ('Documented', 'all', 'And at least one of: docs site, homepage, source repository link, or README of %d+ characters' % T['min_readme']),
 ('Documented', 'Go', 'Listed with a description in awesome-go (pkg.go.dev generates API docs for every module)'),
 ('Documented', 'Docker Hub', 'Official image, or Docker Hub overview of %d+ characters, or a short description plus 1M+ pulls' % T['min_readme']),
 ('Evidence of use', 'npm', 'Monthly downloads of %s+, or %s+ dependent packages' % (format(T['npm_dl'], ','), T['npm_dep'])),
 ('Evidence of use', 'PyPI', '30-day downloads of %s+' % format(T['pypi_dl'], ',')),
 ('Evidence of use', 'crates.io', '90-day downloads of %s+' % format(T['crates_90d'], ',')),
 ('Evidence of use', 'Go', '%d+ known importing modules on pkg.go.dev' % T['go_importers']),
 ('Evidence of use', 'Docker Hub', 'All-time pulls of %s+' % format(T['docker_pulls'], ',')),
 ('Evidence of use', 'Packagist', 'Monthly installs of %s+' % format(T['packagist_dl'], ',')),
 ('Evidence of use', 'RubyGems', 'All-time downloads of %s+ (no monthly figure is published)' % format(T['rubygems_total'], ',')),
 ('Evidence of use', 'MCP registry', 'Linked npm or PyPI package with %s+ monthly downloads (lower bar, MCP is new)' % format(T['mcp_dl'], ',')),
 ('Evidence of use', 'Public API list', 'No usage data is available, so these never pass (kept in the raw CSV only)'),
 ('Evidence of maintenance', 'all', 'Latest stable release (Docker: last push) within %d days of the survey date' % T['max_days']),
 ('Evidence of maintenance', 'all', 'Not marked deprecated, archived, abandoned or inactive by its registry'),
 ('Evidence of maintenance', 'Go', 'Has at least one tagged release (not only untagged commits)'),
 ('Excluded', 'npm, PyPI', 'Type-definition stubs (@types/*, @girs/*, types-*, "type definitions for") are dropped: they describe another block rather than being one'),
 ('Excluded', 'npm', 'Font packages (@fontsource*) are dropped: they are assets, not components'),
 ('Excluded', 'MCP registry', 'Duplicate registry entries for the same server name are counted once'),
]
rows = []
def days(dt):
    d = pd(dt) if isinstance(dt, str) else dt
    return (NOW - d).days if d else None
PARTIAL = flag('--partial')  # accept a survey that leaves registries out
def have(name, made_by, optional=False):
    """Path of a raw file, or None when its registry is left out: only with --partial, or for Docker Hub (local use only)."""
    p = os.path.join(R, name)
    if os.path.exists(p): return p
    if not (PARTIAL or optional):
        sys.exit('%s is missing: run harvest/%s first, or pass --partial to leave that registry out' % (p, made_by))
    print('note: no %s (harvest/%s was not run), leaving it out' % (name, made_by), file=sys.stderr)
    return None
def lines(name, made_by, optional=False):
    p = have(name, made_by, optional)
    return [json.loads(l) for l in open(p)] if p else []
def loadj(name, made_by, default):
    p = have(name, made_by)
    return json.load(open(p)) if p else default
def add(**k):
    k.setdefault('fetched_on', FETCHED); rows.append(k)
# npm
import glob
npm_rows = loadj('npm_search.json', 'npm_bulk.py', [])
dep = {}
for fn in sorted(glob.glob(R + '/npm_dep*.json')): dep.update(json.load(open(fn)))  # npm_deprecated.json and npm_dep_<tag>.json slices
for x in npm_rows:
    dl = x['downloads_monthly']; dp = int(x['dependents'] or 0)
    dd = dep.get(x['name'])
    add(ecosystem='npm', name=x['name'], description=x['description'], keywords=', '.join(x['keywords'][:6]),
        registry_url='https://www.npmjs.com/package/' + x['name'], repo=x['repo'], docs=x['homepage'], license=x['license'],
        use_metric='Monthly downloads (npm)', use_value=dl, use_metric_2='Dependent packages (npm)', use_value_2=dp,
        version=x['version'], latest_release=(x['latest_release'] or '')[:10], releases_12m='', deprecated=(dd or {}).get('deprecated'),
        readme_len='', used=(dl or 0) >= T['npm_dl'] or dp >= T['npm_dep'], stub=x['name'].startswith(('@types/', '@fontsource', '@girs/')) or 'type definitions for' in (x['description'] or '').lower(),
        unverifiable='Stars, Scorecard, release count' + ('' if dd else ', deprecation'), source='registry.npmjs.org search API (keyword queries)')
# PyPI
pypi_meta = loadj('pypi_top_meta.json', 'pypi_bulk.py', {})
for x in lines('pypi.jsonl', 'pypi_bulk.py') + (lines('pypi_2.jsonl', 'pypi_bulk.py') if os.path.exists(R + '/pypi_2.jsonl') else []):  # the second file is a later slice, if one was fetched
    st = x.get('dev_status', '')
    add(ecosystem='PyPI', name=x['name'], description=x.get('description', ''), keywords='', registry_url='https://pypi.org/project/%s/' % x['name'],
        repo=x.get('repo', ''), docs=x.get('docs') or x.get('homepage') or '', license=x.get('license', ''),
        use_metric='30-day downloads (PyPI)', use_value=x['downloads_30d'], use_metric_2='', use_value_2='',
        version=x.get('version', ''), latest_release=(x.get('latest_release') or '')[:10], first_release=(x.get('first_release') or '')[:10],
        releases_12m=x.get('releases_12m', ''), deprecated=('Inactive' in st) or None, readme_len=x.get('readme_len', ''),
        used=x['downloads_30d'] >= T['pypi_dl'], stub=x['name'].startswith('types-'),
        unverifiable='Stars, Scorecard, dependents' + (', all metadata' if x.get('error') else ''), source='hugovk/top-pypi-packages (%s) + pypi.org JSON API' % (pypi_meta.get('last_update') or '')[:10])
# crates
for x in lines('crates.jsonl', 'crates_bulk.py'):
    add(ecosystem='crates.io', name=x['name'], description=x.get('description') or '', keywords='', registry_url='https://crates.io/crates/' + x['name'],
        repo=norm_repo(x.get('repository')), docs=x.get('documentation') or 'https://docs.rs/' + x['name'], license='',
        use_metric='90-day downloads (crates.io)', use_value=x['recent_downloads'], use_metric_2='All-time downloads (crates.io)', use_value_2=x['downloads'],
        version=x.get('max_stable_version') or x.get('default_version'), latest_release=(x.get('updated_at') or '')[:10], first_release=(x.get('created_at') or '')[:10],
        releases_12m='', deprecated=bool(x.get('yanked')) or None, readme_len='', used=(x['recent_downloads'] or 0) >= T['crates_90d'], stub=False,
        unverifiable='License, release count, dependents, Scorecard; release date is the crate record update time', source='crates.io API (sorted by downloads)')
# Go
for x in lines('go.jsonl', 'go_bulk.py'):
    im = x.get('importing_modules')
    add(ecosystem='Go', name=x['module'], description=x.get('description', ''), keywords=x.get('awesome_category', ''), registry_url='https://pkg.go.dev/' + x['module'],
        repo='https://' + x['module'], docs='https://pkg.go.dev/' + x['module'], license='', use_metric='Importing modules (pkg.go.dev)', use_value=im,
        use_metric_2='Importing packages (pkg.go.dev)', use_value_2=x.get('importing_packages'), version=x.get('version', ''),
        latest_release=(x.get('latest_release') or '')[:10], releases_12m='', deprecated=None, readme_len='', tagged=(x.get('tagged_versions') or 0) > 0,
        used=(im or 0) >= T['go_importers'], stub=False, documented_override=bool(x.get('description')),
        unverifiable='License, Scorecard, release count' + (', importers' if im is None else '') + (', version (module not on proxy)' if x.get('proxy') else ''),
        source='avelino/awesome-go + proxy.golang.org + pkg.go.dev importers')
# Docker
for x in lines('docker.jsonl', 'docker_bulk.py', optional=True):
    n = x['name']; pulls = x.get('pull_count')
    if pulls is None:
        b = x.get('pull_bucket') or ''; m = re.match(r'([\d.]+)([KMB])?', b)
        pulls = int(float(m.group(1)) * {'K': 1e3, 'M': 1e6, 'B': 1e9, None: 1}[m.group(2)]) if m else None
    off = bool(x.get('is_official'))
    fdl = x.get('full_desc_len')
    doc_ok = off or (fdl or 0) >= T['min_readme'] or (len(x.get('description') or '') >= T['min_desc'] and (pulls or 0) >= 1e6)
    add(ecosystem='Docker Hub', name=n, description=x.get('description', ''), keywords=x.get('query', ''),
        registry_url='https://hub.docker.com/' + ('_/' + n if '/' not in n else 'r/' + n), repo='', docs='', license='',
        use_metric='All-time pulls (Docker Hub)', use_value=pulls, use_metric_2='Stars (Docker Hub)', use_value_2=x.get('star_count'),
        version='', latest_release=(x.get('last_updated') or x.get('last_pushed') or '')[:10], releases_12m='',
        deprecated=bool(x.get('archived')) or (x.get('status') not in (None, 'active')) or None, readme_len=fdl if fdl is not None else '',
        used=(pulls or 0) >= T['docker_pulls'], stub=False, documented_override=doc_ok, official=off,
        unverifiable='Source repo, license, monthly pulls' + ('' if x.get('pull_count') else ', exact pull count (bucket only)'),
        source='hub.docker.com catalog search (sorted by pulls) + v2 repositories API')
# Packagist
for x in lines('packagist.jsonl', 'php_ruby_bulk.py'):
    if x.get('error'): continue
    add(ecosystem='Packagist', name=x['name'], description=x.get('description', ''), keywords=x.get('type', ''), registry_url='https://packagist.org/packages/' + x['name'],
        repo=x.get('repo', ''), docs=x.get('homepage', ''), license=x.get('license', ''), use_metric='Monthly installs (Packagist)', use_value=x.get('downloads_monthly'),
        use_metric_2='Dependent packages (Packagist)', use_value_2=x.get('dependents'), version=x.get('version', ''), latest_release=(x.get('latest_release') or '')[:10],
        releases_12m=x.get('releases_12m', ''), deprecated=bool(x.get('abandoned')) or None, readme_len='', used=(x.get('downloads_monthly') or 0) >= T['packagist_dl'],
        stub=False, stars=x.get('github_stars'), unverifiable='Scorecard', source='packagist.org popular list + package API')
# RubyGems
for x in lines('rubygems.jsonl', 'php_ruby_bulk.py'):
    if x.get('error'): continue
    add(ecosystem='RubyGems', name=x['name'], description=x.get('description', ''), keywords='', registry_url='https://rubygems.org/gems/' + x['name'],
        repo=x.get('repo', ''), docs=x.get('docs') or x.get('homepage', ''), license=x.get('license', ''), use_metric='All-time downloads (RubyGems)',
        use_value=x.get('downloads_total'), use_metric_2='Downloads of latest version', use_value_2=x.get('version_downloads'), version=x.get('version', ''),
        latest_release=(x.get('latest_release') or '')[:10], first_release=(x.get('first_release') or '')[:10], releases_12m=x.get('releases_12m', ''),
        deprecated=None, readme_len='', used=(x.get('downloads_total') or 0) >= T['rubygems_total'], stub=False,
        unverifiable='Monthly downloads, Scorecard, stars', source='rubygems.org search (sorted by downloads) + gems API')
# MCP registry
npm_by = {x['name']: x for x in npm_rows}
if os.path.exists(R + '/mcp_npm.json'):
    for k, v in json.load(open(R + '/mcp_npm.json')).items():
        if v: npm_by.setdefault(k, v)
pypi_top = {r['project'].lower(): r['download_count'] for r in loadj('top-pypi-packages.json', 'pypi_bulk.py', {'rows': []})['rows']}
mcp_seen = set()
for x in loadj('mcp_all.json', 'fetch_lists.py', []):
    m = x['_meta'].get('io.modelcontextprotocol.registry/official', {})
    if not m.get('isLatest') or x['server']['name'] in mcp_seen: continue
    mcp_seen.add(x['server']['name'])
    s = x['server']; pk = s.get('packages') or []
    dl = None; how = ''; rel = ''
    for p in pk:
        if p.get('registryType') == 'npm' and p.get('identifier') in npm_by:
            v = npm_by[p['identifier']]; dl = v.get('downloads_monthly'); how = 'npm ' + p['identifier']; rel = (v.get('latest_release') or '')[:10]
        elif p.get('registryType') == 'pypi' and (p.get('identifier') or '').lower() in pypi_top:
            dl = pypi_top[p['identifier'].lower()]; how = 'PyPI ' + p['identifier']
    kinds = sorted({p.get('registryType') for p in pk} | ({'remote'} if s.get('remotes') else set()))
    add(ecosystem='MCP registry', name=s['name'], description=s.get('description') or '', keywords=', '.join(k for k in kinds if k),
        registry_url='https://registry.modelcontextprotocol.io/v0/servers?search=' + s['name'], repo=norm_repo((s.get('repository') or {}).get('url')),
        docs=s.get('websiteUrl') or '', license='', use_metric='Monthly downloads of linked package', use_value=dl, use_metric_2='Linked package', use_value_2=how,
        version=s.get('version', ''), latest_release=rel or (m.get('updatedAt') or '')[:10], releases_12m='', deprecated=(m.get('status') not in (None, 'active')) or None,
        readme_len='', used=(dl or 0) >= T['mcp_dl'], stub=False,
        unverifiable='Usage for remote-only servers, license, stars' + ('' if dl is not None else ', downloads (package not found or below PyPI top-15,000)'),
        source='registry.modelcontextprotocol.io v0 API')
# Public APIs (no use evidence)
cat = ''
for line in open(have('public-apis.md', 'fetch_lists.py') or os.devnull):
    h = re.match(r'^### (.+)', line)
    if h: cat = h.group(1).strip(); continue
    m = re.match(r'^\| \[([^\]]+)\]\(([^)]+)\) \| ([^|]*) \|', line)
    if m and cat and 'utm_source' not in m.group(2):
        add(ecosystem='Public API list', name=m.group(1), description=m.group(3).strip(), keywords=cat, registry_url='', repo='', docs=m.group(2), license='',
            use_metric='', use_value=None, use_metric_2='', use_value_2='', version='', latest_release='', releases_12m='', deprecated=None, readme_len='',
            used=False, stub=False, unverifiable='Usage, maintenance (no data source)', source='public-apis/public-apis README')
# ---- evaluate ----
for r in rows:
    d = len((r.get('description') or '').strip()) >= T['min_desc']
    link = bool(r.get('docs') or r.get('repo')) or (isinstance(r.get('readme_len'), int) and r['readme_len'] >= T['min_readme'])
    r['documented'] = r['documented_override'] if 'documented_override' in r else (d and link)
    dy = days(r.get('latest_release')); r['days_since_release'] = dy if dy is not None else ''
    r['maintained'] = dy is not None and dy <= T['max_days'] and not r.get('deprecated') and r.get('tagged', True)
    fails = [n for n, ok in (('documented', r['documented']), ('evidence of use', r['used']), ('evidence of maintenance', r['maintained'])) if not ok]
    if r.get('stub'): fails.append('type stub (excluded)')
    r['passes'] = not fails; r['failed_checks'] = ', '.join(fails)
COLS = ['id', 'ecosystem', 'name', 'description', 'keywords', 'registry_url', 'repo', 'docs', 'license', 'use_metric', 'use_value', 'use_metric_2', 'use_value_2',
        'version', 'latest_release', 'days_since_release', 'releases_12m', 'first_release', 'deprecated', 'readme_len', 'documented', 'used', 'maintained',
        'passes', 'failed_checks', 'unverifiable', 'source', 'fetched_on']
eco_order = ['npm', 'PyPI', 'crates.io', 'Go', 'Docker Hub', 'Packagist', 'RubyGems', 'MCP registry', 'Public API list']
rows.sort(key=lambda r: (eco_order.index(r['ecosystem']), -(r['use_value'] if isinstance(r['use_value'], (int, float)) else -1)))
pref = {'npm': 'NPM', 'PyPI': 'PYP', 'crates.io': 'CRT', 'Go': 'GO', 'Docker Hub': 'DKR', 'Packagist': 'PHP', 'RubyGems': 'GEM', 'MCP registry': 'MCP', 'Public API list': 'API'}
cnt = collections.Counter()
for r in rows:
    cnt[r['ecosystem']] += 1; r['id'] = '%s-%05d' % (pref[r['ecosystem']], cnt[r['ecosystem']])
os.makedirs(OUT, exist_ok=True)
with open(OUT + '/all_candidates.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, COLS, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
with open(OUT + '/building_blocks.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, COLS, extrasaction='ignore'); w.writeheader(); w.writerows(r for r in rows if r['passes'])
json.dump(RULES, open(OUT + '/rules.json', 'w'))
stat = collections.defaultdict(collections.Counter)
for r in rows:
    s = stat[r['ecosystem']]; s['fetched'] += 1
    for k in ('documented', 'used', 'maintained', 'passes'): s[k] += bool(r[k])
json.dump(stat, open(OUT + '/stats.json', 'w'), indent=1)
for e in eco_order: print(e, dict(stat[e]))
print('wrote', OUT + '/building_blocks.csv')
print('TOTAL pass', sum(s['passes'] for s in stat.values()), 'fetched', len(rows))
if not any(r['passes'] for r in rows): sys.exit('no row passed the tests: nothing to build from')
