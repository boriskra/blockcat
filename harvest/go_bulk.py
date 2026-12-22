"""Go modules listed in awesome-go, with their latest version (proxy.golang.org) and importer counts (pkg.go.dev)."""
import os
import sys, json, re, time, concurrent.futures as cf, urllib.request, urllib.error
from common import *


def listed():
    md = get('https://raw.githubusercontent.com/avelino/awesome-go/main/README.md')
    if md is None:
        sys.exit('awesome-go README: request failed; run again')
    open(RAW + '/awesome-go.md', 'w', encoding='utf-8').write(md)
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
    return items


def esc(p): return re.sub(r'[A-Z]', lambda m: '!' + m.group(0).lower(), p)
NO_PAGE = set()  # modules pkg.go.dev has no importers page for: an answer, not a failed request
def importers(mod, tries=4):
    """(importing modules, importing packages) from pkg.go.dev; (None, None) when it has no such page or the request failed."""
    url = 'https://pkg.go.dev/%s?tab=importedby' % mod
    why = ''
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                if 'tab=importedby' not in r.geturl():  # redirected to the module page: no package at the module root
                    NO_PAGE.add(mod); return None, None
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
            why = 'no importer count on the page'
            break
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):  # pkg.go.dev does not know the module
                NO_PAGE.add(mod); return None, None
            why = 'HTTP %d' % e.code
            if e.code == 429: time.sleep(15 * (i + 1))
        except Exception as e:
            why = type(e).__name__
        time.sleep(1 + i)
    failed(url, why)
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
    if mod in NO_PAGE: it['importers_page'] = 'none'
    return it


if __name__ == '__main__':
    items = listed()
    out = []
    with cf.ThreadPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(one, list(items.values()))):
            out.append(r)
            if i % 200 == 0: print(i, len(items), file=sys.stderr, flush=True)
    write_jsonl(RAW + '/go.jsonl', out)
    finish('Go modules', len(out))
