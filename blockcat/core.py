"""Index and search over the block catalog (stdlib only: sqlite3 FTS5 + json)."""
import gzip, json, math, os, re, sqlite3

from .taxonomy import CAPABILITIES, FRAMEWORK_LANG, LANG_WORDS, classify, norm_name

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("BLOCKCAT_DATA", os.path.join(ROOT, "data"))

STOP = set("""a an the and or for to of in on with without from into using use via by my our your i we you need want
looking look find recommend suggest best good library libraries lib package packages module modules tool tools crate crates
gem gems some way how do does that which what is are be can should something simple small fast lightweight
python py javascript js node nodejs typescript ts rust go golang ruby php docker""".split())
INSTALL = {
    "npm": "npm install {n}", "PyPI": "pip install {n}", "crates.io": "cargo add {n}", "Packagist": "composer require {n}",
    "RubyGems": "gem install {n}", "Go": "go get {n}", "Docker Hub": "docker pull {n}", "MCP registry": None,
}


def catalog_path(data=None):
    """data/catalog.jsonl, or the gzipped copy that the repo ships."""
    p = os.path.join(data or DATA, "catalog.jsonl")
    return p if os.path.exists(p) or not os.path.exists(p + ".gz") else p + ".gz"


def db_path(data=None):
    return os.path.join(data or DATA, "blocks.db")


def build_index(data=None, db=None, quiet=False):
    """(Re)build the SQLite index from catalog.jsonl."""
    src, dst = catalog_path(data), db or db_path(data)
    tmp = dst + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.executescript("""
        CREATE TABLE blocks(id TEXT PRIMARY KEY, name TEXT, ecosystem TEXT, language TEXT, kind TEXT, roles TEXT,
            capabilities TEXT, primary_cap TEXT, project TEXT, listed INTEGER, rank REAL, score REAL,
            license_class TEXT, warnings TEXT, gates TEXT, plugin_host TEXT, is_primary INTEGER, project_size INTEGER,
            haystack TEXT, manifest TEXT);
        CREATE VIRTUAL TABLE fts USING fts5(id UNINDEXED, name, name_words, keywords, caps, summary,
            tokenize='porter unicode61');
        CREATE TABLE caps(block_id TEXT, cap TEXT, pos INTEGER);
    """)
    n = 0
    opener = gzip.open if src.endswith(".gz") else open
    with opener(src, "rt", encoding="utf-8") as f:
        for line in f:
            m = json.loads(line)
            caps = m.get("capabilities") or []
            cap_text = " ".join(f"{CAPABILITIES[c][0]} {CAPABILITIES[c][1]}" for c in caps if c in CAPABILITIES)
            ev = m["evidence"]
            links = m.get("links") or {}
            hay = " ".join([norm_name(m["name"]), " ".join(m.get("keywords") or []), m.get("summary") or ""]).lower()
            con.execute("INSERT INTO blocks VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                m["id"], m["name"], m["ecosystem"], m["language"], m["kind"], " ".join(m.get("roles") or []),
                " ".join(caps), caps[0] if caps else None, (m.get("links") or {}).get("project"), int(m["listed"]),
                ev["rank_p10"], ev["score"], m.get("license_class"), " ".join(ev.get("warnings") or []),
                " ".join(ev.get("gates") or []), links.get("plugin_host"), int(bool(links.get("primary_in_project", True))),
                links.get("project_size") or 1, hay, line))
            con.execute("INSERT INTO fts VALUES(?,?,?,?,?,?)", (
                m["id"], m["name"], norm_name(m["name"]), " ".join(m.get("keywords") or []), cap_text, m.get("summary") or ""))
            con.executemany("INSERT INTO caps VALUES(?,?,?)", [(m["id"], c, i) for i, c in enumerate(caps)])
            n += 1
    con.executescript("""CREATE INDEX caps_cap ON caps(cap); CREATE INDEX blocks_lang ON blocks(language);
                         CREATE INDEX blocks_project ON blocks(project);""")
    con.commit()
    con.close()
    os.replace(tmp, dst)
    if not quiet:
        print(f"indexed {n} blocks -> {dst}")
    return dst


def connect(data=None):
    p = db_path(data)
    if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(catalog_path(data)):
        build_index(data, quiet=True)
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def parse_query(q):
    """Pull language, capability and plain terms out of a natural-language request."""
    ql = q.lower()
    words = re.findall(r"[a-z0-9][a-z0-9.+#-]*", ql)
    lang = None
    for w in words:
        if LANG_WORDS.get(w):
            lang = LANG_WORDS[w]
            break
    if not lang:
        for w in words:
            if w in FRAMEWORK_LANG:
                lang = FRAMEWORK_LANG[w]
                break
    caps = classify("", "", q, weights=(0, 0, 2.0), min_score=1.0, max_caps=3)
    terms = [w.strip(".-") for w in words if w not in STOP and len(w.strip(".-")) > 1]
    return {"language": lang, "capabilities": caps, "terms": terms, "words": set(words)}


def _fts_query(terms):
    safe = [re.sub(r"[^a-z0-9]+", " ", t).strip() for t in terms]
    toks = [t for s in safe for t in s.split() if t]
    return " OR ".join(f'"{t}"*' if len(t) >= 4 else f'"{t}"' for t in dict.fromkeys(toks))


def _install(m):
    t = INSTALL.get(m["ecosystem"])
    if m["ecosystem"] == "MCP registry":
        pk = (m.get("links") or {}).get("package")
        return f"see package {pk}" if pk else "remote MCP server: see registry entry"
    return t.format(n=m["name"]) if t else None


def compact(m, why=None):
    ev = m["evidence"]
    mt = m.get("maintenance") or {}
    out = {
        "id": m["id"], "name": m["name"], "language": m["language"], "kind": m["kind"], "version": m.get("version"),
        "summary": (m.get("summary") or "")[:200], "capabilities": m.get("capabilities"),
        "rank": ev["rank_p10"], "score": ev["score"], "install": _install(m),
        "use": f'{ev["use"]["metric"]}: {int(ev["use"]["value"]):,}' if ev["use"].get("value") is not None else None,
        "last_release": mt.get("latest_release"), "license": m.get("license") or m.get("license_raw"),
        "repo": mt.get("repository"), "docs": mt.get("docs"),
    }
    if m.get("roles"):
        out["roles"] = m["roles"]
    if ev.get("warnings") or ev.get("gates"):
        out["warnings"] = (ev.get("gates") or []) + (ev.get("warnings") or [])
    links = m.get("links") or {}
    if links.get("also_in"):
        out["also_in"] = links["also_in"][:3]
    if why:
        out["why"] = why
    return out


GENERIC = set("server client handling handle support framework based parse parsing api app application service".split())


def _coverage(terms, hay):
    keys = [t for t in terms if t not in GENERIC] or terms
    if not keys:
        return 0.0
    hit = 0
    for t in keys:
        stem = t[:5] if len(t) > 5 else t
        if re.search(r"(?<![a-z0-9])" + re.escape(stem), hay):
            hit += 1
    return hit / len(keys)


def search(query, language=None, capability=None, kind=None, limit=10, include_hidden=False,
           permissive_only=False, per_project=1, data=None, con=None):
    """Rank blocks for a natural-language task. Returns {query_understanding, results}."""
    own = con is None
    con = con or connect(data)
    pq = parse_query(query)
    lang = language or pq["language"]
    qcaps = [(capability, 3.0)] if capability else pq["capabilities"]
    where, args = [], []
    if not include_hidden:
        where.append("b.listed = 1")
    if lang:
        where.append("b.language = ?")
        args.append(lang)
    if kind:
        where.append("b.kind = ?")
        args.append(kind)
    if permissive_only:
        where.append("b.license_class = 'permissive'")
    wsql = (" AND " + " AND ".join(where)) if where else ""

    cand = {}
    fq = _fts_query(pq["terms"])
    if fq:
        sql = (f"SELECT b.*, bm25(fts, 0, 5.0, 4.0, 3.0, 0.0, 1.5) AS bm FROM fts JOIN blocks b ON b.id = fts.id "
               f"WHERE fts MATCH ? {wsql} ORDER BY bm LIMIT 400")
        for r in con.execute(sql, [fq] + args):
            cand[r["id"]] = {"row": r, "bm": -r["bm"]}
    for c, _ in qcaps:
        sql = (f"SELECT b.* FROM caps c JOIN blocks b ON b.id = c.block_id WHERE c.cap = ? {wsql} "
               f"ORDER BY b.rank DESC LIMIT 150")
        for r in con.execute(sql, [c] + args):
            cand.setdefault(r["id"], {"row": r, "bm": 0.0})
    if not cand:
        if own:
            con.close()
        return {"query": query, "understood": {"language": lang, "capabilities": [c for c, _ in qcaps], "terms": pq["terms"]},
                "results": []}

    want_kind = None
    if not kind:
        if "mcp" in pq["words"] and ({"server", "servers"} & pq["words"]):
            want_kind = "mcp-server"
        elif {"container", "image", "docker"} & pq["words"]:
            want_kind = "service"
    max_bm = max(c["bm"] for c in cand.values()) or 1.0
    ranks = [c["row"]["rank"] for c in cand.values()]
    rmin, rmax = min(ranks), max(ranks)
    qcap_w = {c: s for c, s in qcaps}
    qcap_total = sum(qcap_w.values()) or 1.0
    words = pq["words"]
    term_set = set(pq["terms"])
    scored = []
    for bid, c in cand.items():
        r = c["row"]
        text = c["bm"] / max_bm
        bcaps = (r["capabilities"] or "").split()
        capm = 0.0
        matched = []
        for qc, w in qcap_w.items():
            if qc in bcaps:
                capm += w * (1.0 if bcaps.index(qc) == 0 else 0.7)
                matched.append(qc)
        capm /= qcap_total
        ev = min(1.0, max(0.0, (r["rank"] - 0.3) / 0.65))
        name_l = r["name"].lower()
        exact = 1.0 if (name_l in words or name_l in term_set) else 0.0
        cov = _coverage(pq["terms"], r["haystack"])
        s = 0.30 * text + 0.25 * capm + 0.30 * ev + 0.25 * cov + 0.25 * exact
        if want_kind and r["kind"] == want_kind:
            s *= 1.15
        if r["project_size"] and r["project_size"] >= 3:
            s *= 1.0 if r["is_primary"] else 0.85
        roles = set((r["roles"] or "").split())
        host = r["plugin_host"]
        if "plugin" in roles and not (host and host in words):
            s *= 0.85
        if "types" in roles and not ({"types", "stubs", "typing", "type"} & words):
            s *= 0.6
        if "possible-fork" in roles:
            s *= 0.7
        if "description-mentions-deprecation" in (r["warnings"] or ""):
            s *= 0.75
        if r["gates"]:
            s *= 0.3
        scored.append((s, bid, r, text, matched))
    del ranks, rmin, rmax
    scored.sort(key=lambda t: -t[0])

    out, per = [], {}
    for s, bid, r, text, matched in scored:
        p = r["project"]
        if p and per_project:
            if per.get(p, 0) >= per_project:
                continue
            per[p] = per.get(p, 0) + 1
        m = json.loads(r["manifest"])
        why = {"match": round(s, 3), "text": round(text, 2), "capabilities_matched": matched, "evidence_rank": r["rank"]}
        if p and per_project:
            why["project"] = p
        out.append(compact(m, why))
        if len(out) >= limit:
            break
    if own:
        con.close()
    return {"query": query,
            "understood": {"language": lang, "capabilities": [c for c, _ in qcaps], "terms": pq["terms"]},
            "results": out}


def get(block_id, data=None, con=None):
    own = con is None
    con = con or connect(data)
    r = con.execute("SELECT manifest FROM blocks WHERE id = ? OR lower(name) = lower(?) ORDER BY listed DESC, rank DESC LIMIT 1",
                    (block_id, block_id)).fetchone()
    if own:
        con.close()
    return json.loads(r["manifest"]) if r else None


def alternatives(block_id, limit=8, same_language=True, data=None):
    con = connect(data)
    m = get(block_id, con=con)
    if not m:
        con.close()
        return None
    caps = m.get("capabilities") or []
    if not caps or caps == ["other"]:
        con.close()
        return {"block": m["id"], "alternatives": []}
    args = [caps[0], m["id"]]
    lang_sql = ""
    if same_language:
        lang_sql = " AND b.language = ?"
        args.append(m["language"])
    proj = (m.get("links") or {}).get("project")
    rows = con.execute(f"SELECT b.manifest, b.project FROM caps c JOIN blocks b ON b.id = c.block_id WHERE c.cap = ? AND b.id != ? "
                       f"AND b.listed = 1 {lang_sql} ORDER BY c.pos, b.rank DESC LIMIT 200", args).fetchall()
    out, seen = [], set()
    for r in rows:
        if r["project"] and (r["project"] == proj or r["project"] in seen):
            continue
        seen.add(r["project"])
        out.append(compact(json.loads(r["manifest"])))
        if len(out) >= limit:
            break
    con.close()
    return {"block": m["id"], "capability": caps[0], "alternatives": out}


def capabilities(data=None):
    p = os.path.join(data or DATA, "taxonomy.json")
    return json.load(open(p))["capabilities"]


def to_yaml(obj, indent=0):
    """Tiny YAML emitter for manifests (no PyYAML dependency)."""
    pad = "  " * indent
    lines = []

    def scalar(v):
        if v is None:
            return "null"
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return repr(v) if isinstance(v, float) and not math.isfinite(v) else str(v)
        s = str(v)
        if s == "" or re.search(r"[:#\[\]{},&*!|>'\"%@`\n]|^[-?\s]|\s$", s) or s.lower() in ("null", "true", "false", "yes", "no"):
            return json.dumps(s, ensure_ascii=False)
        return s

    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (dict, list)) and v:
                lines.append(f"{pad}{k}:")
                lines.append(to_yaml(v, indent + 1))
            else:
                lines.append(f"{pad}{k}: {('{}' if isinstance(v, dict) else '[]') if isinstance(v, (dict, list)) else scalar(v)}")
    elif isinstance(obj, list):
        for v in obj:
            if isinstance(v, (dict, list)) and v:
                sub = to_yaml(v, indent + 1).lstrip()
                lines.append(f"{pad}- {sub}")
            else:
                lines.append(f"{pad}- {scalar(v)}")
    return "\n".join(lines)
