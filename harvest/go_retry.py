"""Ask pkg.go.dev again for the importer counts go_bulk.py could not get."""
import sys, json, concurrent.futures as cf
from common import *
from go_bulk import importers, NO_PAGE

rs = [json.loads(l) for l in open(need('go.jsonl', 'go_bulk.py'))]
todo = [r for r in rs if r.get('importing_modules') is None and not r.get('importers_page')]  # skip modules pkg.go.dev has no page for
def fix(r):
    im, ip = importers(r['module'])
    if im is not None:
        r['importing_modules'] = im; r['importing_packages'] = int(ip.replace(',', '')) if ip else None
    if r['module'] in NO_PAGE: r['importers_page'] = 'none'
    return r
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(fix, todo))
write_jsonl(RAW + '/go.jsonl', rs)
print('still missing', sum(1 for r in rs if r.get('importing_modules') is None and not r.get('importers_page')))
finish('Go importer counts', len(rs))
