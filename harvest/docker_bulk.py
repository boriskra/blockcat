import os
import sys, json, re, urllib.parse, concurrent.futures as cf
from common import *
KW = """'' database postgres mysql redis mongo cache queue kafka rabbitmq nats broker search elasticsearch opensearch vector
proxy nginx traefik envoy haproxy gateway api web server http node python java golang rust php ruby dotnet
monitoring prometheus grafana logging fluentd loki tracing jaeger opentelemetry metrics exporter alertmanager
auth keycloak oauth identity vault secrets certificate dns backup storage minio s3 object ftp mail smtp
ci jenkins gitlab runner build registry git kubernetes operator controller helm sidecar init ingress csi
ml ai llm ollama inference jupyter notebook tensorflow pytorch model embedding analytics etl airflow spark flink
cms wordpress ghost wiki nextcloud media streaming video image pdf chrome browser selenium playwright scraper
mqtt iot homeassistant vpn wireguard network firewall scanner security trivy sonarqube test mock wiremock
workflow scheduler cron temporal n8n bpm form chat matrix notification webhook alpine ubuntu debian base runtime""".split()
KW = ['' if k == "''" else k for k in KW]
seen = {}
def run(k):
    res = []
    for frm in (0, 100):
        d = getj('https://hub.docker.com/api/search/v3/catalog/search?' + urllib.parse.urlencode(
            dict(query=k, type='image', page_size=100, **({'from': frm} if frm else {}), sort='pull_count', order='desc')))
        if not d or not d.get('results'): break
        res += d['results']
    return k, res
with cf.ThreadPoolExecutor(4) as ex:
    for k, res in ex.map(run, KW):
        for r in res:
            rp = (r.get('rate_plans') or [{}])[0].get('repositories') or [{}]
            rp = rp[0] if rp else {}
            n = r.get('slug') or r['name']  # the slug is the repository path; the name can be a display title ('Envoy' for dhi/envoy)
            if n in seen: continue
            seen[n] = dict(name=n, description=r.get('short_description') or '', source=r.get('source'),
                publisher=(r.get('publisher') or {}).get('name'), star_count=r.get('star_count'),
                pull_bucket=rp.get('pull_count'), is_official=rp.get('is_official'), last_pushed=rp.get('last_pushed_at'),
                archived=r.get('archived') or rp.get('archived'), created=r.get('created_at'), query=k)
        print(k, len(res), len(seen), file=sys.stderr, flush=True)
def bucket(b):
    if not b: return 0
    m = re.match(r'([\d.]+)([KMB])?', b)
    return float(m.group(1)) * {'K': 1e3, 'M': 1e6, 'B': 1e9, None: 1}[m.group(2)] if m else 0
def detail(it):
    if bucket(it['pull_bucket']) < 1e6: return it
    ns, _, nm = it['name'].rpartition('/')
    ns = ns or 'library'
    d = getj('https://hub.docker.com/v2/repositories/%s/%s/' % (ns, nm or it['name']))
    if d:
        it.update(pull_count=d.get('pull_count'), last_updated=d.get('last_updated'), full_desc_len=len(d.get('full_description') or ''),
            status=d.get('status_description'), date_registered=d.get('date_registered'))
    return it
with cf.ThreadPoolExecutor(6) as ex:
    out = list(ex.map(detail, list(seen.values())))
write_jsonl(RAW + '/docker.jsonl', out)
finish('Docker Hub', len(out))
