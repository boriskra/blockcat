import csv,sys
W='/home/user/work/'
excl={'Graphify-Labs/graphify':'tool (code knowledge graph) with a skill wrapper',
'thedotmack/claude-mem':'memory plugin, not skills','heygen-com/hyperframes':'video editor app; its skills are an add-on',
'vercel-labs/agent-browser':'browser CLI','mksglu/context-mode':'context plugin, not skills',
'shanraisshan/claude-code-best-practice':'guide/docs','hesreallyhim/awesome-claude-code':'link list',
'VoltAgent/awesome-openclaw-skills':'link list','VoltAgent/claude-code-skills':'link list',
'vercel-labs/skills':'installer CLI (npx skills); its one skill is find-skills',
'multica-ai/andrej-karpathy-skills':'a single CLAUDE.md, not a skill; no commits since Apr 20'}
repo={r[0]:r for r in csv.reader(open(W+'repos.tsv'),delimiter='\t')}
act={r[0]:r for r in csv.reader(open(W+'act.tsv'),delimiter='\t')}
ins={r[0]:r for r in csv.reader(open(W+'installs.tsv'),delimiter='\t')}
rows=[]
for k,r in repo.items():
  if k in excl: continue
  a=act.get(k)
  d=dict(repo=k,stars=int(r[1]),forks=int(r[2]),created=r[4],pushed=r[5],archived=r[6],lic=r[7],desc=r[8],
    iss=int(a[1]),prs=int(a[2]),ua=int(a[3]),c90=int(a[4]) if a[4].isdigit() else None,
    inst=int(ins[k][1]) if k in ins else None, instd=ins[k][2] if k in ins else '')
  rows.append(d)
def pct(key):
  v=[d[key] for d in rows if d[key] is not None]
  for d in rows:
    x=d[key]; d['p_'+key]=None if x is None else sum(1 for y in v if y<x)/(len(v)-1) + 0.5*(sum(1 for y in v if y==x)-1)/(len(v)-1)
for k in ['stars','forks','ua','inst']: pct(k)
for d in rows:
  ps=[d['p_'+k] for k in ['stars','forks','ua','inst'] if d['p_'+k] is not None]
  d['score']=sum(ps)/len(ps); d['n']=len(ps)
rows.sort(key=lambda d:-d['score'])
w=csv.writer(open(W+'ranked.tsv','w'),delimiter='\t')
w.writerow(['rank','repo','score','stars','forks','users90','issues90','prs90','commits90','installs','inst_date','created','pushed','desc'])
for i,d in enumerate(rows,1):
  w.writerow([i,d['repo'],round(d["score"]*100,1),d['stars'],d['forks'],d['ua'],d['iss'],d['prs'],d['c90'],d['inst'],d['instd'],d['created'],d['pushed'],d['desc']])
