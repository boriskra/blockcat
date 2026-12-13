import os
import sys, json, urllib.parse, concurrent.futures as cf
sys.path.insert(0, os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/scripts'))
from common import *
d = json.load(open(os.path.join(os.environ.get('HARVEST_ROOT', '.'), './data/mcp_all.json')))
names = set()
for x in d:
    if not x['_meta'].get('io.modelcontextprotocol.registry/official', {}).get('isLatest'): continue
    for p in x['server'].get('packages') or []:
        if p.get('registryType') == 'npm' and p.get('identifier'): names.add(p['identifier'])
known = {x['name'] for x in json.load(open(RAW + '/npm_search.json'))}
todo = sorted(names - known)
print('mcp npm', len(names), 'todo', len(todo), file=sys.stderr, flush=True)
def one(n):
    r = getj('https://registry.npmjs.org/-/v1/search?' + urllib.parse.urlencode({'text': n, 'size': 5}))
    for o in (r or {}).get('objects') or []:
        if o['package']['name'] == n:
            p = o['package']; l = p.get('links') or {}
            return n, dict(name=n, description=p.get('description') or '', version=p.get('version'), latest_release=p.get('date'),
                license=p.get('license') or '', repo=norm_repo(l.get('repository')), homepage=l.get('homepage') or '',
                downloads_monthly=(o.get('downloads') or {}).get('monthly'), dependents=o.get('dependents'))
    return n, None
out = {}
with cf.ThreadPoolExecutor(16) as ex:
    for i, (n, r) in enumerate(ex.map(one, todo)):
        out[n] = r
        if i % 1000 == 0: print(i, file=sys.stderr, flush=True)
json.dump(out, open(RAW + '/mcp_npm.json', 'w'))
print('done', len(out), sum(1 for v in out.values() if v))
