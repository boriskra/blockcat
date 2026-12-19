import os
import sys, json, urllib.parse, concurrent.futures as cf
from common import *
d = json.load(open(need('mcp_all.json', 'fetch_lists.py')))
names = set()
for x in d:
    if not x['_meta'].get('io.modelcontextprotocol.registry/official', {}).get('isLatest'): continue
    for p in x['server'].get('packages') or []:
        if p.get('registryType') == 'npm' and p.get('identifier'): names.add(p['identifier'])
known = {x['name'] for x in json.load(open(need('npm_search.json', 'npm_bulk.py')))}
todo = sorted(names - known)
print('mcp npm', len(names), 'todo', len(todo), file=sys.stderr, flush=True)
def one(n):
    r = getj('https://registry.npmjs.org/-/v1/search?' + urllib.parse.urlencode({'text': n, 'size': 5}))
    time.sleep(2)
    for o in (r or {}).get('objects') or []:
        if o['package']['name'] == n:
            p = o['package']; l = p.get('links') or {}
            return n, dict(name=n, description=p.get('description') or '', version=p.get('version'), latest_release=p.get('date'),
                license=p.get('license') or '', repo=norm_repo(l.get('repository')), homepage=l.get('homepage') or '',
                downloads_monthly=(o.get('downloads') or {}).get('monthly'), dependents=o.get('dependents'))
    return n, None
out = {}
with cf.ThreadPoolExecutor(1) as ex:  # one request at a time: the search API refuses bursts (HTTP 429)
    for i, (n, r) in enumerate(ex.map(one, todo)):
        out[n] = r
        if i % 1000 == 0: print(i, file=sys.stderr, flush=True)
json.dump(out, open(RAW + '/mcp_npm.json', 'w'))
print('looked up', len(out))
if todo: finish('npm packages of MCP servers', sum(1 for v in out.values() if v))
