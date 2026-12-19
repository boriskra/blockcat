"""Shared by the harvest scripts: where files go, the survey date, and a polite HTTP helper.

Files go under harvest/bulk/ (raw registry responses in raw/, CSVs in out/), or under $HARVEST_ROOT/bulk/ when that is set.
Every script takes --survey-date YYYY-MM-DD, the day "released in the last 12 months" is counted from. The default is today (UTC).
Use the same date for every script of one survey, and for build/build_catalog.py.
Every fetching script ends with finish(): it exits 1 when more requests failed than --max-failures N allows (default 0).
"""
import json, time, urllib.request, urllib.error, datetime, re, sys, os
UA = 'inventory-survey (research)'


def _option(argv, name):
    """Take `name VALUE` or `name=VALUE` out of argv, so the scripts' positional arguments keep their places."""
    for i, a in enumerate(argv):
        if a == name:
            if i + 1 >= len(argv):
                sys.exit('%s needs a value' % name)
            v = argv[i + 1]; del argv[i:i + 2]; return v
        if a.startswith(name + '='):
            del argv[i]; return a.split('=', 1)[1]
    return None


def flag(name, argv=sys.argv):
    """True if the flag was given; it is taken out of argv."""
    if name in argv:
        argv.remove(name); return True
    return False


def _survey_date(argv):
    day = _option(argv, '--survey-date')
    try:
        d = datetime.date.fromisoformat(day) if day is not None else datetime.datetime.now(datetime.timezone.utc).date()
    except ValueError:
        sys.exit('--survey-date must be YYYY-MM-DD, got %r' % day)
    return datetime.datetime(d.year, d.month, d.day, tzinfo=datetime.timezone.utc)


def _max_failures(argv):
    v = _option(argv, '--max-failures')
    try:
        return int(v) if v is not None else 0
    except ValueError:
        sys.exit('--max-failures must be a number, got %r' % v)


NOW = _survey_date(sys.argv)  # the day ages and "last 12 months" are counted from
FETCHED = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')  # the day the data was actually fetched
MAX_FAILURES = _max_failures(sys.argv)
BULK = os.path.join(os.environ.get('HARVEST_ROOT') or os.path.dirname(os.path.abspath(__file__)), 'bulk')
RAW = os.path.join(BULK, 'raw')
OUT = os.path.join(BULK, 'out')
os.makedirs(RAW, exist_ok=True)
FAILED = []  # requests that got no usable answer (not counting "no such package")


def need(name, made_by):
    """Path of a raw file another script writes; stop with a clear message if it is not there yet."""
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        sys.exit('%s is missing: run harvest/%s first (see harvest/README.md)' % (p, made_by))
    return p


def failed(url, why):
    FAILED.append((url, str(why)))


def finish(what, rows):
    """Call last, after the output is written: report, and exit 1 if too many requests failed or nothing came back."""
    print('%s: %d rows, %d failed requests' % (what, rows, len(FAILED)))
    for url, why in FAILED[:5]:
        print('  failed: %s (%s)' % (url, why), file=sys.stderr)
    if rows == 0:
        sys.exit('%s: nothing was fetched' % what)
    if len(FAILED) > MAX_FAILURES:
        sys.exit('%s: %d requests failed, more than --max-failures %d. The output file was written but is incomplete; run again, '
                 'or pass a higher --max-failures to accept it.' % (what, len(FAILED), MAX_FAILURES))


def get(url, tries=4, binary=False, timeout=60, limit=None, headers=None):
    """Body of a GET, or None. "No such thing" (404, 410) is an answer; anything else that ends in None is recorded as a failure."""
    why = 'no answer'
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=dict({'User-Agent': UA, 'Accept': 'application/json'}, **(headers or {})))
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(limit) if limit else r.read()
                return data if binary else data.decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            why = 'HTTP %d' % e.code
            if e.code in (404, 410):
                return None
            if e.code == 403:
                break
            wait = e.headers.get('Retry-After') if e.code == 429 else None
            time.sleep(min(int(wait), 120) if wait and wait.isdigit() else (15 if e.code == 429 else 2) * (i + 1))
        except Exception as e:
            why = type(e).__name__
            time.sleep(2 * (i + 1))
    failed(url, why)
    return None

def getj(url, **kw):
    t = get(url, **kw)
    if t is None:
        return None
    try:
        return json.loads(t)
    except Exception:
        failed(url, 'not JSON')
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
