import os
import sys, json, urllib.request, urllib.parse, concurrent.futures as cf
from common import *
d = json.load(open(need('npm_search.json', 'npm_bulk.py')))
A, B, TAG = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
cand = [x['name'] for x in d if (x['downloads_monthly'] or 0) >= 100000 or int(x['dependents'] or 0) >= 100]
cand = cand[A:B]
def one(n):
    try:
        req = urllib.request.Request('https://registry.npmjs.org/' + n.replace('/', '%2f'), headers={'User-Agent': UA, 'Accept': 'application/vnd.npm.install-v1+json'})
        with urllib.request.urlopen(req, timeout=60) as r:
            p = json.loads(r.read())
    except Exception as e:
        return n, None
    lat = (p.get('dist-tags') or {}).get('latest')
    v = (p.get('versions') or {}).get(lat) or {}
    return n, dict(deprecated=bool(v.get('deprecated')), modified=p.get('modified'), n_versions=len(p.get('versions') or {}),
                   has_types=bool(v.get('types') or v.get('typings')))
out = {}
with cf.ThreadPoolExecutor(12) as ex:
    for i, (n, r) in enumerate(ex.map(one, cand)):
        out[n] = r
        if i % 500 == 0:
            print(i, len(cand), file=sys.stderr, flush=True); json.dump(out, open(RAW + '/npm_dep_%s.json' % TAG, 'w'))
json.dump(out, open(RAW + '/npm_dep_%s.json' % TAG, 'w'))
print('npm dep', len(out), sum(1 for v in out.values() if v and v['deprecated']))
