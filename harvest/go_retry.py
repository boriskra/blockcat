import os
import sys, json, concurrent.futures as cf
sys.path.insert(0, os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/scripts'))
from common import *
exec(open(os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/scripts/go_bulk.py')).read().split('def one(it):')[0].split("md = get(")[0])
src = open(os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/scripts/go_bulk.py')).read()
exec(src[src.index('def esc'):src.index('def one(it):')])
rs = [json.loads(l) for l in open(RAW + '/go.jsonl')]
todo = [r for r in rs if r.get('importing_modules') is None]
def fix(r):
    im, ip = importers(r['module'])
    if im is not None:
        r['importing_modules'] = im; r['importing_packages'] = int(ip.replace(',', '')) if ip else None
    return r
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(fix, todo))
write_jsonl(RAW + '/go.jsonl', rs)
print('still missing', sum(1 for r in rs if r.get('importing_modules') is None))
