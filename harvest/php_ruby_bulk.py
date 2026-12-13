import os
import sys, json, concurrent.futures as cf
sys.path.insert(0, os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/scripts'))
from common import *
which = sys.argv[1]; N = int(sys.argv[2])
if which == 'packagist':
    names = []
    for p in range(1, N // 100 + 1):
        d = getj('https://packagist.org/explore/popular.json?per_page=100&page=%d' % p)
        if not d: break
        names += [x['name'] for x in d['packages']]
    def one(n):
        d = getj('https://packagist.org/packages/%s.json' % n)
        if not d: return dict(name=n, error='not found')
        p = d['package']; vs = p.get('versions') or {}
        stable = [(pd(v.get('time')), k) for k, v in vs.items() if not k.startswith('dev-') and not any(x in k.lower() for x in ('alpha', 'beta', 'rc', 'dev')) and v.get('time')]
        stable = sorted([s for s in stable if s[0]])
        lv = vs.get(stable[-1][1]) if stable else {}
        return dict(name=n, description=p.get('description') or '', repo=norm_repo(p.get('repository')), downloads_monthly=(p.get('downloads') or {}).get('monthly'),
            downloads_total=(p.get('downloads') or {}).get('total'), dependents=p.get('dependents'), github_stars=p.get('github_stars'),
            abandoned=p.get('abandoned'), version=stable[-1][1] if stable else '', latest_release=stable[-1][0].isoformat() if stable else '',
            releases_12m=sum(1 for t, _ in stable if (NOW - t).days <= 365), license=','.join((lv or {}).get('license') or []),
            homepage=(lv or {}).get('homepage') or '', type=p.get('type'))
else:
    names = []
    for p in range(1, N // 30 + 1):
        d = getj('https://rubygems.org/api/v1/search.json?query=*&page=%d' % p)
        if not d: break
        names += [x['name'] for x in d]
    def one(n):
        d = getj('https://rubygems.org/api/v1/gems/%s.json' % n)
        if not d: return dict(name=n, error='not found')
        vs = getj('https://rubygems.org/api/v1/versions/%s.json' % n) or []
        st = sorted([pd(v.get('created_at')) for v in vs if not v.get('prerelease') and v.get('created_at')])
        return dict(name=n, description=d.get('info') or '', version=d.get('version'), latest_release=d.get('version_created_at'),
            downloads_total=d.get('downloads'), version_downloads=d.get('version_downloads'), license=','.join(d.get('licenses') or []),
            repo=norm_repo(d.get('source_code_uri') or d.get('homepage_uri')), docs=d.get('documentation_uri') or '', homepage=d.get('homepage_uri') or '',
            releases_12m=sum(1 for t in st if t and (NOW - t).days <= 365), first_release=st[0].isoformat() if st else '')
out = []
with cf.ThreadPoolExecutor(6) as ex:
    out = list(ex.map(one, list(dict.fromkeys(names))))
write_jsonl(RAW + '/%s.jsonl' % which, out)
print(which, len(out))
