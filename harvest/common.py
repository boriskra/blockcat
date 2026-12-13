import os
import json, time, urllib.request, urllib.error, datetime, re, sys, os
UA = 'inventory-survey (research)'
NOW = datetime.datetime(2026, 12, 9, tzinfo=datetime.timezone.utc)
FETCHED = NOW.strftime('%Y-%m-%d')
RAW = os.path.join(os.environ.get('HARVEST_ROOT', '.'), './bulk/raw')

def get(url, tries=4, binary=False, timeout=60, limit=None):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(limit) if limit else r.read()
                return data if binary else data.decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 403):
                return None
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    return None

def getj(url, **kw):
    t = get(url, **kw)
    if t is None:
        return None
    try:
        return json.loads(t)
    except Exception:
        return None

def pd(s):
    if not s:
        return None
    try:
        s = s.replace('Z', '+00:00')
        d = datetime.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=datetime.timezone.utc)
        return d
    except Exception:
        try:
            return datetime.datetime.strptime(s[:10], '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc)
        except Exception:
            return None

def norm_repo(u):
    if not u or not isinstance(u, str):
        return ''
    u = u.strip()
    u = re.sub(r'^git\+', '', u)
    u = re.sub(r'^git://', 'https://', u)
    u = re.sub(r'^ssh://git@', 'https://', u)
    u = re.sub(r'^git@github\.com:', 'https://github.com/', u)
    u = re.sub(r'\.git$', '', u)
    m = re.match(r'https?://(www\.)?(github\.com|gitlab\.com|bitbucket\.org|codeberg\.org)/([^/#?]+)/([^/#?]+)', u)
    if m:
        return 'https://%s/%s/%s' % (m.group(2), m.group(3), re.sub(r'\.git$', '', m.group(4)))
    return u if u.startswith('http') else ''

def write_jsonl(path, rows):
    with open(path, 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
