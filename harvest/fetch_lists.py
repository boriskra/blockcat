"""Fetch two lists the other scripts read: the MCP Registry's servers and the public-apis README.

    python3 harvest/fetch_lists.py

Writes mcp_all.json (the latest version of every server, as the v0 API returns them) and public-apis.md to the raw folder.
"""
import sys, json, urllib.parse
from common import *

servers = []; cursor = None
while True:
    q = {'limit': 100, 'version': 'latest'}  # the other scripts use only each server's latest version
    if cursor: q['cursor'] = cursor
    d = getj('https://registry.modelcontextprotocol.io/v0/servers?' + urllib.parse.urlencode(q))
    if not d or 'servers' not in d:
        sys.exit('MCP Registry: request failed after %d servers; run again' % len(servers))
    servers += d.get('servers') or []
    cursor = (d.get('metadata') or {}).get('nextCursor')
    print('mcp', len(servers), file=sys.stderr, flush=True)
    if not cursor or not d.get('servers'): break
    time.sleep(0.2)
json.dump(servers, open(RAW + '/mcp_all.json', 'w'))

md = get('https://raw.githubusercontent.com/public-apis/public-apis/master/README.md')
if md is None:
    sys.exit('public-apis README: request failed; run again')
open(RAW + '/public-apis.md', 'w', encoding='utf-8').write(md)
print('public-apis.md', len(md), 'characters')
finish('MCP Registry servers', len(servers))
