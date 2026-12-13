import os
import sys, json, re, concurrent.futures as cf, urllib.request
sys.path.insert(0, os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/scripts'))
from common import *
md = get('https://raw.githubusercontent.com/avelino/awesome-go/main/README.md')
open(RAW + '/awesome-go.md', 'w').write(md)
cat = ''; items = {}
for line in md.splitlines():
    h = re.match(r'^#{2,4} (.+)', line)
    if h: cat = h.group(1).strip(); continue
    m = re.match(r'\s*[-*] \[([^\]]+)\]\((https://github\.com/[^/)\s]+/[^/)\s#]+)[^)]*\)\s*[-–]?\s*(.*)', line)
    if m:
        url = m.group(2).rstrip('/')
        mod = url.replace('https://', '')
        if mod.lower() not in items:
            items[mod.lower()] = dict(module=mod, name=m.group(1), awesome_category=cat, description=m.group(3).strip())
def esc(p): return re.sub(r'[A-Z]', lambda m: '!' + m.group(0).lower(), p)
def importers(mod):
    try:
        req = urllib.request.Request('https://pkg.go.dev/%s?tab=importedby' % mod, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            buf = b''
            while len(buf) < 400000:
                ch = r.read(16384)
                if not ch: break
                buf += ch
                t = buf.decode('utf-8', 'replace')
                m = re.search(r'Known importing modules:</strong>\s*([\d,]+)', t)
                if m: return int(m.group(1).replace(',', '')), (re.search(r'Known importing packages:</strong>\s*([\d,]+)', t) or [None, None])[1]
                if 'ImportedBy-list' in t or 'No known importers' in t:
                    return 0, None
    except Exception as e:
        return None, None
    return None, None
def one(it):
    mod = it['module']
    lat = getj('https://proxy.golang.org/%s/@latest' % esc(mod))
    if lat is None:
        # try with major version suffix discovered from list
        lst = get('https://proxy.golang.org/%s/@v/list' % esc(mod))
        it['proxy'] = 'not found'
    else:
        it['version'] = lat.get('Version'); it['latest_release'] = lat.get('Time')
        lst = get('https://proxy.golang.org/%s/@v/list' % esc(mod)) or ''
        it['tagged_versions'] = len([v for v in lst.split() if v])
        it['pseudo_version'] = bool(re.search(r'-\d{14}-[0-9a-f]{12}$', lat.get('Version') or ''))
    im, ip = importers(mod)
    it['importing_modules'] = im
    it['importing_packages'] = int(ip.replace(',', '')) if ip else None
    return it
out = []
with cf.ThreadPoolExecutor(8) as ex:
    for i, r in enumerate(ex.map(one, list(items.values()))):
        out.append(r)
        if i % 200 == 0: print(i, len(items), file=sys.stderr, flush=True)
write_jsonl(RAW + '/go.jsonl', out)
print('go', len(out))
