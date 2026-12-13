"""Minimal MCP server over stdio (JSON-RPC 2.0, newline-delimited), stdlib only.

Tools (all read-only): search_blocks, get_block, find_alternatives, list_capabilities.
Run:  python -m blockcat.mcp_server   or   blocks mcp
"""
import json, sys, traceback

from . import __version__, core

PROTOCOLS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
RO = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}

TOOLS = [
    {"name": "search_blocks",
     "description": ("Find reusable building blocks (libraries, container images, MCP servers) for a coding task. "
                     "Describe the need in plain words, e.g. 'HTTP client with retries in Python'. Results are ranked by "
                     "text and capability match plus public evidence of use and maintenance, with install commands. "
                     "Language is inferred from the query unless given."),
     "inputSchema": {"type": "object", "properties": {
         "query": {"type": "string", "description": "What the block must do"},
         "language": {"type": "string", "enum": ["python", "javascript", "rust", "go", "php", "ruby", "container", "mcp"]},
         "capability": {"type": "string", "description": "Capability id from list_capabilities, e.g. net.http-client"},
         "kind": {"type": "string", "enum": ["library", "service", "mcp-server"]},
         "limit": {"type": "integer", "minimum": 1, "maximum": 25, "default": 8},
         "permissive_only": {"type": "boolean", "default": False}},
         "required": ["query"]},
     "annotations": RO},
    {"name": "get_block",
     "description": "Get one block's full manifest (block.yaml fields: capabilities, maintenance, license, evidence, links, unverified fields).",
     "inputSchema": {"type": "object", "properties": {
         "id": {"type": "string", "description": "Block id (purl like pkg:pypi/httpx) or exact package name"},
         "format": {"type": "string", "enum": ["json", "yaml"], "default": "json"}},
         "required": ["id"]},
     "annotations": RO},
    {"name": "find_alternatives",
     "description": "List alternatives to a block that share its main capability, best evidence first.",
     "inputSchema": {"type": "object", "properties": {
         "id": {"type": "string"}, "any_language": {"type": "boolean", "default": False},
         "limit": {"type": "integer", "minimum": 1, "maximum": 25, "default": 8}},
         "required": ["id"]},
     "annotations": RO},
    {"name": "list_capabilities",
     "description": "List the capability taxonomy (id, label, description, number of listed blocks).",
     "inputSchema": {"type": "object", "properties": {}},
     "annotations": RO},
]


def _call(name, args, data):
    if name == "search_blocks":
        return core.search(args["query"], language=args.get("language"), capability=args.get("capability"),
                           kind=args.get("kind"), limit=min(int(args.get("limit", 8)), 25),
                           permissive_only=bool(args.get("permissive_only")), data=data)
    if name == "get_block":
        m = core.get(args["id"], data=data)
        if m is None:
            raise KeyError(f"no block {args['id']!r}")
        return core.to_yaml(m) if args.get("format") == "yaml" else m
    if name == "find_alternatives":
        r = core.alternatives(args["id"], limit=min(int(args.get("limit", 8)), 25),
                              same_language=not args.get("any_language"), data=data)
        if r is None:
            raise KeyError(f"no block {args['id']!r}")
        return r
    if name == "list_capabilities":
        return {"capabilities": core.capabilities(data)}
    raise ValueError(f"unknown tool {name}")


def handle(msg, data=None):
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:  # notification
        return None
    try:
        if method == "initialize":
            req = (msg.get("params") or {}).get("protocolVersion")
            result = {"protocolVersion": req if req in PROTOCOLS else PROTOCOLS[0],
                      "capabilities": {"tools": {"listChanged": False}},
                      "serverInfo": {"name": "blockcat", "version": __version__},
                      "instructions": "Call search_blocks with the task in plain words; then get_block for the manifest of a pick."}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = msg.get("params") or {}
            try:
                out = _call(p.get("name"), p.get("arguments") or {}, data)
                text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False)
                result = {"content": [{"type": "text", "text": text}], "isError": False}
                if isinstance(out, dict):
                    result["structuredContent"] = out
            except (KeyError, ValueError) as e:
                result = {"content": [{"type": "text", "text": str(e)}], "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}
    except Exception as e:  # noqa: BLE001
        traceback.print_exc(file=sys.stderr)
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}


def serve(data=None):
    core.connect(data).close()  # build the index up front if needed
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            out = handle(msg, data)
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    serve()
