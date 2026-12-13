"""blocks: find building blocks for a task.

  blocks search "http client with retries" --lang python
  blocks show pkg:pypi/httpx            (block.yaml manifest)
  blocks alt pkg:pypi/requests          (alternatives with the same main capability)
  blocks caps                           (capability taxonomy)
  blocks index                          (rebuild data/blocks.db from data/catalog.jsonl)
  blocks mcp                            (run the MCP server on stdio)
"""
import argparse, json, sys

from . import core


def _print_results(res, as_json):
    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    u = res["understood"]
    print(f"# {res['query']}  [language={u['language'] or 'any'}; capabilities={', '.join(u['capabilities']) or '-'}]")
    for i, r in enumerate(res["results"], 1):
        warn = f"  warnings: {', '.join(r['warnings'])}" if r.get("warnings") else ""
        print(f"{i}. {r['name']} ({r['language']}, {r['version'] or '?'})  rank {r['rank']:.2f}  id {r['id']}")
        print(f"   {r['summary'][:140]}")
        print(f"   install: {r['install']}  |  {r['use'] or ''}  |  last release {r['last_release'] or '?'}  |  {r['license'] or 'license ?'}{warn}")
    if not res["results"]:
        print("no results; try fewer words, drop the language, or `blocks caps` to browse")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="blocks", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", help="catalog directory (default: repo data/ or $BLOCKCAT_DATA)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="rank blocks for a task described in plain words")
    s.add_argument("query", nargs="+")
    s.add_argument("--lang", help="python, javascript, rust, go, php, ruby, container, mcp")
    s.add_argument("--cap", help="capability id, see `blocks caps`")
    s.add_argument("--kind", choices=["library", "service", "mcp-server"])
    s.add_argument("--limit", type=int, default=8)
    s.add_argument("--permissive", action="store_true", help="only permissive licenses")
    s.add_argument("--all", action="store_true", help="include hidden blocks (platform binaries, internal, deprecated)")
    s.add_argument("--json", action="store_true")
    s2 = sub.add_parser("show", help="print a block's manifest")
    s2.add_argument("id")
    s2.add_argument("--json", action="store_true")
    s3 = sub.add_parser("alt", help="alternatives to a block")
    s3.add_argument("id")
    s3.add_argument("--any-language", action="store_true")
    s3.add_argument("--limit", type=int, default=8)
    s3.add_argument("--json", action="store_true")
    s4 = sub.add_parser("caps", help="list capabilities")
    s4.add_argument("--json", action="store_true")
    sub.add_parser("index", help="rebuild the SQLite index")
    sub.add_parser("mcp", help="run the MCP server (stdio)")
    a = ap.parse_args(argv)

    if a.cmd == "search":
        res = core.search(" ".join(a.query), language=a.lang, capability=a.cap, kind=a.kind, limit=a.limit,
                          include_hidden=a.all, permissive_only=a.permissive, data=a.data)
        _print_results(res, a.json)
    elif a.cmd == "show":
        m = core.get(a.id, data=a.data)
        if not m:
            sys.exit(f"no block {a.id!r}; ids look like pkg:pypi/httpx, pkg:npm/%40scope/name, mcp:io.github.x/y")
        print(json.dumps(m, ensure_ascii=False, indent=1) if a.json else core.to_yaml(m))
    elif a.cmd == "alt":
        r = core.alternatives(a.id, limit=a.limit, same_language=not a.any_language, data=a.data)
        if r is None:
            sys.exit(f"no block {a.id!r}")
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=1))
        else:
            _print_results({"query": f"alternatives to {r['block']}", "understood": {"language": None,
                            "capabilities": [r.get("capability", "")]}, "results": r["alternatives"]}, False)
    elif a.cmd == "caps":
        caps = core.capabilities(a.data)
        if a.json:
            print(json.dumps(caps, indent=1))
        else:
            for c in caps:
                print(f"{c['id']:28} {c.get('listed_blocks', 0):6}  {c['label']}: {c['description']}")
    elif a.cmd == "index":
        core.build_index(a.data)
    elif a.cmd == "mcp":
        from .mcp_server import serve
        serve(a.data)


def run():
    try:
        main()
    except BrokenPipeError:  # e.g. `blocks caps | head`
        import os
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


if __name__ == "__main__":
    run()
