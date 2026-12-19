import os
import sys, json, concurrent.futures as cf
from common import *
import re, urllib.request
# reuse esc() and importers() from go_bulk.py without running its harvest
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'go_bulk.py')).read()
exec(src[src.index('def esc'):src.index('def one(it):')])
rs = [json.loads(l) for l in open(need('go.jsonl', 'go_bulk.py'))]
todo = [r for r in rs if r.get('importing_modules') is None]
def fix(r):
    im, ip = importers(r['module'])
    if im is not None:
        r['importing_modules'] = im; r['importing_packages'] = int(ip.replace(',', '')) if ip else None
    return r
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(fix, todo))
write_jsonl(RAW + '/go.jsonl', rs)
print('still missing', sum(1 for r in rs if r.get('importing_modules') is None))
