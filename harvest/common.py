"""Shared by the harvest scripts: where files go, the survey date, and a polite HTTP helper.

Files go under harvest/bulk/ (raw registry responses in raw/, CSVs in out/), or under $HARVEST_ROOT/bulk/ when that is set.
Every script takes --survey-date YYYY-MM-DD, the day "released in the last 12 months" is counted from. The default is today (UTC).
Use the same date for every script of one survey, and for build/build_catalog.py.
"""
import json, time, urllib.request, urllib.error, datetime, re, sys, os
UA = 'inventory-survey (research)'


def _survey_date(argv):
    """Take --survey-date out of argv, so the scripts' positional arguments keep their places."""
    day = None
    for i, a in enumerate(argv):
        if a == '--survey-date' and i + 1 < len(argv):
            day = argv[i + 1]; del argv[i:i + 2]; break
        if a.startswith('--survey-date='):
            day = a.split('=', 1)[1]; del argv[i]; break
    try:
        d = datetime.date.fromisoformat(day) if day else datetime.datetime.now(datetime.timezone.utc).date()
    except ValueError:
        sys.exit('--survey-date must be YYYY-MM-DD, got %r' % day)
    return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc)


NOW = _survey_date(sys.argv)
FETCHED = NOW.strftime('%Y-%m-%d')
BULK = os.path.join(os.environ.get('HARVEST_ROOT') or os.path.dirname(os.path.abspath(__file__)), 'bulk')
RAW = os.path.join(BULK, 'raw')
OUT = os.path.join(BULK, 'out')
os.makedirs(RAW, exist_ok=True)


def need(name, made_by):
    """Path of a raw file another script writes; stop with a clear message if it is not there yet."""
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        sys.exit('%s is missing: run harvest/%s first (see harvest/README.md)' % (p, made_by))
    return p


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
