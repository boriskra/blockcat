import os
import sys, json, time
from common import *
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
out = []; url = 'https://crates.io/api/v1/crates?sort=downloads&per_page=100'
while url and len(out) < N:
    d = getj(url)
    if not d: break
    out += d['crates']
    np = d['meta'].get('next_page')
    url = 'https://crates.io/api/v1/crates' + np if np else None
    time.sleep(1.1)
    print(len(out), file=sys.stderr, flush=True)
write_jsonl(RAW + '/crates.jsonl', out[:N])
finish('crates.io', len(out[:N]))
