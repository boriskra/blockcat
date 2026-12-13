#!/usr/bin/env python3
"""Score the ranker on eval/tasks.json: hit@1, hit@3, MRR@10. Writes eval/results.md with --write."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from blockcat import core  # noqa: E402

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    tasks = json.load(open(os.path.join(here, "tasks.json")))["tasks"]
    con = core.connect()
    ids = {r[0] for r in con.execute("SELECT id FROM blocks")}
    agg = {}
    rows = []
    for t in tasks:
        res = core.search(t["q"], limit=10, con=con)
        got = [r["id"] for r in res["results"]]
        good = set(t["good"])
        pos = next((i for i, g in enumerate(got) if g in good), None)
        present = sum(g in ids for g in t["good"])
        keys = [t.get("set", "all")] + ([t.get("set", "all") + " (answerable)"] if present else [])
        for k in keys:
            a = agg.setdefault(k, [0, 0, 0, 0.0])
            a[0] += 1
            a[1] += pos == 0
            a[2] += pos is not None and pos < 3
            a[3] += 1.0 / (pos + 1) if pos is not None else 0.0
        rows.append((t.get("set", "all"), t["q"], pos, got[:3], present, len(good)))
    lines = ["# Ranking eval", "", "| set | tasks | hit@1 | hit@3 | MRR@10 |", "|---|---|---|---|---|"]
    for k, (n, h1, h3, mrr) in sorted(agg.items()):
        lines.append(f"| {k} | {n} | {h1}/{n} | {h3}/{n} | {mrr / n:.3f} |")
    lines += ["", "Answerable = at least one pre-written good answer is in this catalog build "
              "(container-image tasks are not answerable in the public build, which leaves out Docker Hub).",
              "", "| set | task | first good at | top 3 | good blocks in catalog |", "|---|---|---|---|---|"]
    for st, q, pos, top, present, total in rows:
        lines.append(f"| {st} | {q} | {pos + 1 if pos is not None else 'miss'} | {', '.join('`'+x+'`' for x in top)} | {present}/{total} |")
    txt = "\n".join(lines)
    print(txt)
    if "--write" in sys.argv:
        open(os.path.join(here, "results.md"), "w").write(txt + "\n")

if __name__ == "__main__":
    main()
