import os
import sys, json, urllib.parse, concurrent.futures as cf
from common import *
KW = """http server framework web api rest graphql express koa fastify router middleware cli command-line terminal
parser json yaml xml csv markdown html css sass postcss babel typescript compiler bundler webpack rollup vite esbuild
test testing assert mock jest mocha unit e2e lint eslint linter prettier formatter logging logger log debug
database sql postgres postgresql mysql sqlite mongodb redis orm query-builder cache queue job worker cron scheduler
validation schema validator types type-checking auth authentication oauth jwt session security crypto hash encryption password
date time i18n locale string utility util utilities lodash functional promise async stream events emitter observable rxjs
react react-component hooks vue angular svelte ui component components design-system css-in-js styled-components animation chart charts
canvas svg image pdf excel spreadsheet email mail smtp sms websocket socket realtime grpc protobuf rpc fetch request
ajax client sdk aws azure gcp cloud s3 serverless lambda docker kubernetes devops deploy config configuration env dotenv
file fs filesystem path glob watch zip compression archive upload download template templating view render ssr ssg
state state-management redux store form forms editor rich-text code-editor syntax-highlighting search fulltext ai llm
openai anthropic langchain embeddings vector mcp model-context-protocol mcp-server agent agents chatbot machine-learning
monitoring metrics tracing opentelemetry telemetry analytics payment stripe ecommerce cms blog static-site documentation
browser dom jquery polyfill shim es6 esm commonjs module loader plugin framework-agnostic electron desktop mobile react-native
geolocation maps color colors terminal-colors ansi progress spinner prompt inquirer argv arguments uuid id random math number
http-client proxy rate-limit retry cors cookie headers url querystring encoding base64 buffer binary image-processing video audio
nodejs node npm monorepo build tooling git github ci""".split()
QUERIES = ['keywords:' + k for k in dict.fromkeys(KW)]
PAUSE = 2  # seconds between search requests
def run(q):
    out = []
    for frm in (0, 250, 500, 750):
        d = getj('https://registry.npmjs.org/-/v1/search?' + urllib.parse.urlencode({'text': q, 'size': 250, 'from': frm}))
        time.sleep(PAUSE)
        if not d or not d.get('objects'):
            break
        out += d['objects']
        if len(d['objects']) < 250:
            break
    return q, out
seen = {}
with cf.ThreadPoolExecutor(1) as ex:  # one request at a time: the search API refuses bursts (HTTP 429)
    for q, objs in ex.map(run, QUERIES):
        for o in objs:
            p = o['package']; n = p['name']
            if n in seen:
                seen[n]['matched_keywords'].append(q[9:]); continue
            l = p.get('links') or {}
            seen[n] = dict(name=n, description=p.get('description') or '', version=p.get('version'),
                latest_release=p.get('date'), license=p.get('license') or '', repo=norm_repo(l.get('repository')),
                homepage=l.get('homepage') or '', downloads_monthly=(o.get('downloads') or {}).get('monthly'),
                dependents=o.get('dependents'), updated=o.get('updated'), keywords=p.get('keywords') or [],
                matched_keywords=[q[9:]], score=o.get('score'), flags=o.get('flags'))
        print(q, len(objs), len(seen), file=sys.stderr, flush=True)
json.dump(list(seen.values()), open(RAW + '/npm_search.json', 'w'))
finish('npm search', len(seen))
