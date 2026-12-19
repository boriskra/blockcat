import os
import sys, json, concurrent.futures as cf, re
try:
    from packaging.version import Version
except ImportError:
    sys.exit('pypi_bulk.py needs the packaging library: pip install packaging')
from common import *
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
S = int(sys.argv[2]) if len(sys.argv) > 2 else 0
SUF = sys.argv[3] if len(sys.argv) > 3 else ''
top = getj('https://raw.githubusercontent.com/hugovk/top-pypi-packages/main/top-pypi-packages.min.json')
if not top or not top.get('rows'):
    sys.exit('top-pypi-packages: the download list could not be fetched; run again')
json.dump(top, open(RAW + '/top-pypi-packages.json', 'w'))  # normalize.py reads it too
json.dump({'last_update': top['last_update']}, open(RAW + '/pypi_top_meta.json', 'w'))
rows = top['rows'][S:N]
PRE = re.compile(r'(a|b|rc|dev|alpha|beta|pre|c)\d*', re.I)
def one(r):
    name = r['project']
    d = getj('https://pypi.org/pypi/%s/json' % name, timeout=90)
    rec = dict(name=name, downloads_30d=r['download_count'])
    if not d:
        rec['error'] = 'pypi json not found'; return rec
    info = d['info']; rels = d.get('releases') or {}
    dates = []
    for v, files in rels.items():
        if not files: continue
        try:
            if Version(v).is_prerelease: continue
        except Exception:
            continue
        if all(f.get('yanked') for f in files):
            continue
        t = min((pd(f.get('upload_time_iso_8601')) for f in files if f.get('upload_time_iso_8601')), default=None)
        if t: dates.append((t, v))
    dates.sort()
    pu = info.get('project_urls') or {}
    def pick(*keys):
        for k, v in pu.items():
            if any(x in k.lower() for x in keys): return v
        return ''
    repo = ''
    for v in list(pu.values()) + [info.get('home_page') or '']:
        rr = norm_repo(v)
        if re.match(r'https://(github|gitlab|codeberg)', rr): repo = rr; break
    cls = info.get('classifiers') or []
    status = next((c.split('::')[-1].strip() for c in cls if c.startswith('Development Status')), '')
    rec.update(description=info.get('summary') or '', version=info.get('version'),
        latest_release=dates[-1][0].isoformat() if dates else '', first_release=dates[0][0].isoformat() if dates else '',
        releases_12m=sum(1 for t, v in dates if (NOW - t).days <= 365),
        license=(info.get('license_expression') or (info.get('license') or '')[:60] or next((c.split('::')[-1].strip() for c in cls if c.startswith('License')), '')),
        repo=repo, docs=pick('doc'), homepage=info.get('home_page') or pick('home'),
        readme_len=len(info.get('description') or ''), dev_status=status,
        requires_python=info.get('requires_python') or '')
    return rec
out = []
with cf.ThreadPoolExecutor(16) as ex:
    for i, rec in enumerate(ex.map(one, rows)):
        out.append(rec)
        if i % 250 == 0: print(i, file=sys.stderr, flush=True)
write_jsonl(RAW + '/pypi%s.jsonl' % SUF, out)
finish('PyPI', sum(1 for x in out if not x.get('error')))
