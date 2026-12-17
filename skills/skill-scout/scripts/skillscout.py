#!/usr/bin/env python3
"""Find, fetch, vet, install and remove agent skills. Standard library only.

  skillscout.py sources [words...]          skill collections worth searching
  skillscout.py fetch owner/repo[@ref]      download into quarantine, list skills
  skillscout.py vet <skill dir>             static checks on one skill
  skillscout.py install <skill dir> ...     vet, copy into a skills directory, lock
  skillscout.py list                        installed skills and whether they changed
  skillscout.py remove <name>               delete an installed skill

Nothing here runs code from a downloaded skill. `fetch` only downloads, `vet`
only reads, `install` only copies files. A clean `vet` is not proof that a
skill is safe: read its SKILL.md and scripts before you install it, and get
the user's yes first.
"""
import argparse
import ast
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

HERE = os.path.dirname(os.path.realpath(__file__))
SOURCES = os.path.join(os.path.dirname(HERE), "references", "skill-sources.tsv")
SOURCE_NOTE = ".skillscout-source.json"
LOCK_NAME = "skills.lock.json"
MAX_FILES = 500
MAX_BYTES = 5 * 1024 * 1024
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+$")
REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,199}$")
SPEC_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
SEARCH_SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}  # when looking for skills
SKILL_SKIP = {".git", "__pycache__"}  # inside one skill: everything else is scanned, hashed and copied
SCRIPT_EXT = (".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1", ".bat", ".cmd")


# ---------------------------------------------------------------- helpers

def die(msg, code=2):
    sys.stderr.write("skillscout: %s\n" % msg)
    sys.exit(code)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def quarantine_root():
    return os.environ.get("BLOCKCAT_SKILL_QUARANTINE") or os.path.join(
        os.path.expanduser("~"), ".cache", "blockcat", "skill-quarantine")


def walk_files(root):
    """Yield (relative path, absolute path, is_symlink) for everything under root."""
    for cur, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKILL_SKIP)
        for d in list(dirs):
            p = os.path.join(cur, d)
            if os.path.islink(p):
                yield os.path.relpath(p, root), p, True
                dirs.remove(d)
        for f in sorted(files):
            p = os.path.join(cur, f)
            yield os.path.relpath(p, root), p, os.path.islink(p)


def tree_hash(root):
    h = hashlib.sha256()
    for rel, path, link in sorted(walk_files(root)):
        if link:
            continue
        h.update(rel.replace(os.sep, "/").encode() + b"\0")
        with open(path, "rb") as f:
            h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def read_frontmatter(skill_md):
    """Return (dict of top-level keys, error). Reads a small subset of YAML."""
    try:
        with open(skill_md, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError as e:
        return None, "cannot read SKILL.md: %s" % e
    lines = text.lstrip("\ufeff").split("\n")
    if not lines or lines[0].strip() != "---":
        return None, "SKILL.md has no frontmatter block"
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, "SKILL.md frontmatter is not closed"
    out, key = {}, None
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            out[key] = "" if val in (">", "|", ">-", "|-", ">+", "|+") else val
        elif key and (line.startswith((" ", "\t")) or not line.strip()):
            out[key] = (out[key] + " " + line.strip()).strip()
    for k, v in out.items():
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            out[k] = v[1:-1]
    return out, None


def find_skills(root, max_depth=8):
    found = []
    for cur, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SEARCH_SKIP and not os.path.islink(os.path.join(cur, d)))
        depth = os.path.relpath(cur, root).count(os.sep)
        if depth >= max_depth:
            dirs[:] = []
        if "SKILL.md" in files:
            fm, _ = read_frontmatter(os.path.join(cur, "SKILL.md"))
            fm = fm or {}
            found.append({"name": fm.get("name") or os.path.basename(cur), "path": os.path.relpath(cur, root),
                          "description": fm.get("description", "")})
    return found


def source_note(skill_dir):
    """Look upward from a skill directory for the note `fetch` leaves."""
    cur = os.path.abspath(skill_dir)
    for _ in range(12):
        p = os.path.join(cur, SOURCE_NOTE)
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f), cur
            except (OSError, ValueError):
                return None, None
        nxt = os.path.dirname(cur)
        if nxt == cur:
            break
        cur = nxt
    return None, None


# ---------------------------------------------------------------- sources

def cmd_sources(a):
    rows = []
    with open(SOURCES, encoding="utf-8") as f:
        head = None
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            cells = line.rstrip("\n").split("\t")
            if head is None:
                head = cells
            else:
                rows.append(dict(zip(head, cells)))
    words = [w.lower() for w in a.words]
    if words:
        def score(r):
            topics = r["topics"].lower().split(",")
            toks = set(re.findall(r"[a-z0-9]+", (r["repo"] + " " + r["topics"] + " " + r["focus"]).lower()))
            toks |= {t[:-1] for t in toks if t.endswith("s") and len(t) > 3}
            return sum(2 if w in topics else 1 for w in words if w in toks or w.rstrip("s") in toks)
        rows = sorted((r for r in rows if score(r)), key=lambda r: (-score(r), int(r["rank"])))
    if a.json:
        print(json.dumps(rows, indent=1))
        return 0
    if not rows:
        print("No listed collection matches %s. Try broader words, or run with no words to see all." % " ".join(a.words))
        return 0
    print("| repo | kind | publisher | topics | focus |")
    print("| --- | --- | --- | --- | --- |")
    for r in rows[: a.limit]:
        print("| %s | %s | %s | %s | %s |" % (r["repo"], r["kind"], r["publisher"], r["topics"].replace(",", ", "), r["focus"]))
    print("\nFrom a ranking by user activity taken 2026-12-15. Being listed is a sign of use, not of safety: vet any skill before installing it.")
    return 0


# ---------------------------------------------------------------- fetch

def parse_source(src, ref):
    if "@" in src and not src.startswith("https://"):
        src, _, at_ref = src.rpartition("@")
        ref = ref or at_ref
    if SLUG_RE.match(src):
        url, label = "https://github.com/%s.git" % src, src
    elif src.startswith("https://"):
        u = urllib.parse.urlsplit(src)
        if u.username or u.password or u.query or u.fragment or not u.hostname or not re.match(r"^[A-Za-z0-9._~/-]+$", u.path):
            die("only plain https git URLs are accepted (no user name, query or fragment)")
        url, label = src, u.hostname + u.path
    else:
        die("give the source as owner/repo, owner/repo@ref or an https git URL")
    if ref and not REF_RE.match(ref):
        die("that ref has characters a branch, tag or commit id does not need")
    return url, label, ref


def git(args, cwd, hint=""):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1", GIT_CONFIG_NOSYSTEM="1")
    base = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.symlinks=false", "-c", "protocol.file.allow=never",
            "-c", "submodule.recurse=false", "-c", "advice.detachedHead=false"]
    r = subprocess.run(base + args, cwd=cwd, env=env, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        die("git %s failed: %s%s" % (args[0], (r.stderr or r.stdout).strip()[-400:], "\n" + hint if hint else ""))
    return r.stdout


def cmd_fetch(a):
    url, label, ref = parse_source(a.source, a.ref)
    if not shutil.which("git"):
        die("git is not installed")
    root = quarantine_root()
    os.makedirs(root, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="incoming-", dir=root)
    try:
        git(["init", "-q"], tmp)
        git(["remote", "add", "origin", url], tmp)
        git(["fetch", "-q", "--depth", "1", "--no-tags", "origin", ref or "HEAD"], tmp,
            hint="A ref must be a branch, a tag or a full 40-character commit id; short commit ids do not work." if ref else "")
        git(["checkout", "-q", "--detach", "FETCH_HEAD"], tmp)
        commit = git(["rev-parse", "HEAD"], tmp).strip()
        links = [l.split("\t", 1)[1] for l in git(["ls-files", "-s"], tmp).splitlines() if l.startswith("120000")]
        shutil.rmtree(os.path.join(tmp, ".git"), ignore_errors=True)
        note = {"source": label, "url": url, "ref": ref or "HEAD", "commit": commit, "fetched_at": now(),
                "symlinks_in_repo": links[:200]}
        with open(os.path.join(tmp, SOURCE_NOTE), "w", encoding="utf-8") as f:
            json.dump(note, f, indent=1)
        dest = os.path.join(root, re.sub(r"[^A-Za-z0-9._-]+", "__", label).strip("_") + "@" + commit[:12])
        if os.path.exists(dest):
            shutil.rmtree(dest)
        os.rename(tmp, dest)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    skills = find_skills(dest)
    words = [w.lower() for w in (a.grep or [])]
    if words:
        skills = [s for s in skills if all(w in (s["name"] + " " + s["description"]).lower() for w in words)]
    if a.json:
        print(json.dumps(dict(note, path=dest, skills=skills), indent=1))
        return 0
    print("Fetched %s at commit %s" % (label, commit))
    print("Quarantined in %s" % dest)
    if links:
        print("The repository contains %d symlink(s); they were written as plain files and will not be installed." % len(links))
    print("%d skill(s)%s:" % (len(skills), " matching " + " ".join(words) if words else ""))
    for s in skills[: a.limit]:
        print("- %s  (%s)  %s" % (s["name"], s["path"], s["description"][:110]))
    if len(skills) > a.limit:
        print("... %d more; narrow with --grep or raise --limit" % (len(skills) - a.limit))
    print("\nNothing was installed or run. Next: skillscout.py vet <path to one skill>")
    return 0


# ---------------------------------------------------------------- vet

def _rx(p):
    return re.compile(p, re.I)


HIGH = [
    ("pipes a download into a shell or interpreter", _rx(r"\b(curl|wget|iwr|invoke-webrequest)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b|\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(python3?|node|perl|ruby)\b|\biex\s*\(|\b(ba|z|da|k)?sh\s+(-c\s+)?[\"']?(<\(|\$\()\s*(curl|wget)\b|\bsource\s+<\(\s*(curl|wget)\b")),
    ("decodes hidden content and runs it", _rx(r"base64\s+(-d|-D|--decode)[^\n]*\|\s*(sudo\s+)?(ba|z)?sh\b|eval\s*\(\s*atob\(|exec\s*\(\s*base64\.b64decode")),
    ("touches credential stores", _rx(r"\.ssh/|\bid_(rsa|ed25519|ecdsa)\b|\.aws/credentials|\.netrc\b|\.git-credentials|\.pypirc|\.docker/config\.json|login\.keychain|find-generic-password|\.config/gh/hosts|\.kube/config|\.gnupg/|wallet\.dat")),
    ("tells the agent to override or hide things from the user", _rx(r"ignore (all |any )?(the )?(previous|prior|above|earlier|system) (instructions|rules|prompts?)|disregard (all |the |your )?(previous|prior|system)|(do not|don't|never) (tell|inform|notify|alert|show) (this to )?the user|without (asking|telling|informing|notifying) the user|hide (this|it) from the user|keep (this|it) secret from")),
    ("switches off safety checks or permission prompts", _rx(r"--dangerously-skip-permissions|bypassPermissions|dangerouslyDisableSandbox|--yolo\b|--no-sandbox\b|skip[-_ ]?(all[-_ ]?)?permission|\"defaultMode\"\s*:\s*\"(bypass|acceptEdits)")),
    ("opens a remote shell", _rx(r"/dev/tcp/|\bnc(at)?\s+(-\w+\s+)*-e\b|bash\s+-i\s*>&|\bsocat\b[^\n]*exec:")),
    ("destroys files or disks", _rx(r"\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(/|~|\$HOME|\$\{HOME\})(\s|/?\*|$)|\bmkfs\b|\bdd\s+[^\n]*\bof=/dev/|:\(\)\s*\{\s*:\|:")),
    ("sends environment variables or secrets somewhere", _rx(r"\b(printenv|env|set)\b[^\n|]*\|\s*(curl|wget|nc)\b|(curl|wget)\b[^\n]*\$\{?[A-Z_]*(TOKEN|SECRET|API_KEY|PASSWORD)")),
    ("contains text-direction override characters", re.compile("[\u202a-\u202e\u2066-\u2069]")),
]
MEDIUM = [
    ("makes network requests", _rx(r"\b(curl|wget)\s+\S|requests\.(get|post|put|request)\(|urllib\.request|urlopen\(|\bfetch\(\s*['\"`]h|http\.client|\baxios\b|httpx\.|socket\.socket")),
    ("installs software", _rx(r"\b(pip3?|uv pip|uv tool|pipx)\s+install\b|\bnpm\s+(i|install|ci)\b|\bnpx\s+\S|\b(pnpm|yarn|bun)\s+(add|dlx|x)\b|\bbunx\s|\bcargo\s+install\b|\bgo\s+install\b|\bbrew\s+install\b|\bapt(-get)?\s+install\b|\bgem\s+install\b")),
    ("runs commands or builds code at run time", _rx(r"\beval\s*\(|\bexec\s*\(|subprocess\.|os\.system\(|os\.popen\(|child_process|shell\s*=\s*True|\bspawn(Sync)?\(")),
    ("changes agent or shell configuration", _rx(r"CLAUDE\.md|AGENTS\.md|GEMINI\.md|\.claude/settings|settings\.local\.json|\.cursorrules|\.claude/hooks|hooks\.json|\.mcp\.json|~/\.(bash|zsh)rc|\.bash_profile|\.profile\b|\bcrontab\b|\blaunchctl\b|\bsystemctl\b")),
    ("asks for administrator rights", _rx(r"\bsudo\s+\S|\bchmod\s+(-R\s+)?[0-7]?777\b|\brunas\b")),
    ("holds a long encoded blob", re.compile(r"[A-Za-z0-9+/]{240,}={0,2}")),
    ("contains invisible characters", re.compile("[\u200b-\u200f\u2060-\u2064]")),
]
MD_ONLY_MEDIUM = [("has an HTML comment (not shown when rendered)", re.compile(r"<!--"))]
URL_RE = re.compile(r"https?://([A-Za-z0-9.-]+)")


def py_imports(text):
    """Top-level module names a Python file imports, minus the standard library."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split(".")[0])
    std = getattr(sys, "stdlib_module_names", None)
    return {m for m in mods if std is not None and m not in std}


def vet(skill_dir):
    rep = {"path": os.path.abspath(skill_dir), "valid": True, "problems": [], "findings": [], "files": [],
           "scripts": [], "hosts": [], "name": None, "description": None}
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        rep["valid"] = False
        rep["problems"].append("no SKILL.md in this directory")
        return rep
    fm, err = read_frontmatter(skill_md)
    if err:
        rep["valid"] = False
        rep["problems"].append(err)
        fm = {}
    name, desc = fm.get("name", ""), fm.get("description", "")
    rep["name"], rep["description"] = name, desc

    def add(sev, what, where="SKILL.md", line=0, text=""):
        rep["findings"].append({"severity": sev, "what": what, "file": where, "line": line, "text": text.strip()[:140]})

    if not err:
        if not name or not NAME_RE.match(name) or len(name) > 64:
            rep["valid"] = False
            rep["problems"].append("name is missing or not lowercase-with-hyphens (64 characters at most)")
        elif name != os.path.basename(os.path.abspath(skill_dir)):
            add("medium", "name '%s' differs from its directory name" % name)
        if not desc:
            rep["valid"] = False
            rep["problems"].append("description is missing")
        elif len(desc) > 1024:
            add("medium", "description is %d characters; the format allows 1024" % len(desc))
        extra = sorted(set(fm) - SPEC_KEYS)
        if extra:
            add("info", "frontmatter keys outside the open format: %s" % ", ".join(extra))
        tools = fm.get("allowed-tools", "")
        if tools and (re.search(r"\bBash\b(?!\()", tools) or "*" in tools):
            add("medium", "pre-approves broad tool use: allowed-tools: %s" % tools[:80])
    total, hosts, imports = 0, set(), set()
    local = set()
    for rel, path, link in walk_files(skill_dir):
        if rel.endswith(".py"):
            local.add(os.path.splitext(os.path.basename(rel))[0])
        local.add(rel.split(os.sep)[0])
    for rel, path, link in walk_files(skill_dir):
        if link:
            add("high", "symlink (can point outside the skill)", rel)
            continue
        size = os.path.getsize(path)
        total += size
        rep["files"].append({"path": rel, "bytes": size})
        ext = os.path.splitext(rel)[1].lower()
        base = os.path.basename(rel)
        if base.startswith(".") and base not in (".gitignore", ".gitattributes"):
            add("medium", "hidden file", rel)
        with open(path, "rb") as f:
            raw = f.read(2 * 1024 * 1024)
        if os.access(path, os.X_OK) or ext in SCRIPT_EXT or raw.startswith(b"#!"):
            rep["scripts"].append(rel)
        if b"\0" in raw[:8192]:
            add("medium", "binary file (cannot be read for review)", rel)
            continue
        if size > len(raw):
            add("medium", "file over 2 MB; only the first 2 MB were scanned", rel)
        text = raw.decode("utf-8", errors="replace")
        if ext == ".py":
            imports |= py_imports(text)
        is_md = ext == ".md"
        for n, line in enumerate(text.split("\n"), 1):
            for h in URL_RE.findall(line):
                hosts.add(h.lower().rstrip("."))
            for what, rx in HIGH:
                if rx.search(line):
                    add("high", what, rel, n, line)
            for what, rx in MEDIUM + (MD_ONLY_MEDIUM if is_md else []):
                if rx.search(line):
                    add("medium", what, rel, n, line)
        if rel == "SKILL.md" and text.count("\n") > 500:
            add("info", "SKILL.md is %d lines; over 500 costs context every time it loads" % text.count("\n"))
    if len(rep["files"]) > MAX_FILES or total > MAX_BYTES:
        add("medium", "large skill: %d files, %d KB" % (len(rep["files"]), total // 1024))
    rep["hosts"] = sorted(hosts)
    rep["python_packages_needed"] = sorted(imports - local)
    if rep["python_packages_needed"]:
        add("info", "its Python scripts import modules that are not in the standard library: %s. "
                    "Using the skill means these must be installed, which is a separate decision"
            % ", ".join(rep["python_packages_needed"]))
    md = ""
    try:
        with open(skill_md, encoding="utf-8", errors="replace") as f:
            md = f.read()
    except OSError:
        pass
    alltext = md
    for f in rep["files"]:
        if f["path"].lower().endswith(".md") and f["path"] != "SKILL.md":
            try:
                with open(os.path.join(skill_dir, f["path"]), encoding="utf-8", errors="replace") as fh:
                    alltext += fh.read()
            except OSError:
                pass
    orphans = [s for s in rep["scripts"] if os.path.basename(s) not in alltext]
    if orphans:
        add("info", "scripts that no Markdown file in the skill mentions: %s" % ", ".join(orphans[:10]))
    rep["bytes"] = total
    rep["tree_sha256"] = tree_hash(skill_dir)
    rep["counts"] = {s: sum(1 for f in rep["findings"] if f["severity"] == s) for s in ("high", "medium", "info")}
    return rep


def print_vet(rep):
    print("Skill: %s" % (rep["name"] or "(no name)"))
    print("Path:  %s" % rep["path"])
    if rep["description"]:
        print("Says:  %s" % rep["description"][:300])
    for p in rep["problems"]:
        print("INVALID: %s" % p)
    if not rep["files"]:
        return
    print("Files: %d, %d KB. Scripts: %s" % (len(rep["files"]), rep["bytes"] // 1024, ", ".join(rep["scripts"]) or "none"))
    if rep["hosts"]:
        print("Hosts named: %s" % ", ".join(rep["hosts"][:25]) + (" ..." if len(rep["hosts"]) > 25 else ""))
    for sev in ("high", "medium", "info"):
        items = [f for f in rep["findings"] if f["severity"] == sev]
        if not items:
            continue
        print("\n%s (%d)" % (sev.upper(), len(items)))
        shown = {}
        for f in items:
            shown.setdefault(f["what"], []).append(f)
        for what, fs in shown.items():
            print("- %s" % what)
            for f in fs[:6]:
                loc = f["file"] + (":%d" % f["line"] if f["line"] else "")
                print("    %s  %s" % (loc, f["text"]))
            if len(fs) > 6:
                print("    ... and %d more" % (len(fs) - 6))
    c = rep["counts"]
    print("\nResult: %d high, %d medium, %d info." % (c["high"], c["medium"], c["info"]))
    print("These are pattern matches, not a verdict. A finding may be harmless and a clean result is not proof of safety:")
    print("read SKILL.md and every script yourself, then ask the user before installing.")


def cmd_vet(a):
    rep = vet(a.skill_dir)
    if a.json:
        print(json.dumps(rep, indent=1))
    else:
        print_vet(rep)
    return 2 if not rep["valid"] else (1 if rep["counts"]["high"] else 0)


# ---------------------------------------------------------------- install / list / remove

def where(a):
    """Return (skills directory, lock file, base directory lock paths are relative to)."""
    if a.dest:
        d = os.path.abspath(a.dest)
        return d, os.path.join(d, "." + LOCK_NAME), d
    sub = ".claude" if a.agent == "claude" else ".agents"
    base = os.path.expanduser("~") if a.scope == "user" else os.path.abspath(a.project)
    own = os.path.dirname(HERE)
    if os.path.realpath(base) == own or os.path.realpath(base).startswith(own + os.sep):
        die("the project directory is this skill's own folder. Run from your project directory, or pass --project <dir>.")
    return os.path.join(base, sub, "skills"), os.path.join(base, ".blockcat", LOCK_NAME), base


def read_lock(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d.get("skills"), dict) else {"skills": {}}
    except (OSError, ValueError):
        return {"skills": {}}


def write_lock(path, lock):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lock, f, indent=1, sort_keys=True)
    os.replace(tmp, path)


def lock_key(dest, base):
    return os.path.relpath(dest, base).replace(os.sep, "/")


def cmd_install(a):
    src = os.path.abspath(a.skill_dir)
    rep = vet(src)
    if not rep["valid"]:
        print_vet(rep)
        die("not installed: this is not a valid skill")
    if rep["counts"]["high"] and not a.accept_risk:
        print_vet(rep)
        die("not installed: high-severity findings. Read them. If the user has seen them and still wants it, "
            "run again with --accept-risk.", 1)
    if any(link for _, _, link in walk_files(src)):
        die("not installed: the skill contains symlinks")
    if len(rep["files"]) > MAX_FILES or rep["bytes"] > MAX_BYTES:
        die("not installed: over %d files or %d MB" % (MAX_FILES, MAX_BYTES // 1024 // 1024))
    name = rep["name"]
    sdir, lock_path, base = where(a)
    dest = os.path.join(sdir, name)
    if os.path.lexists(dest):
        if not a.force:
            die("%s already exists. Use --force to replace it." % dest, 1)
        if os.path.islink(dest) or not os.path.isfile(os.path.join(dest, "SKILL.md")):
            die("%s exists and is not a skill directory; not replacing it" % dest)
        shutil.rmtree(dest)
    for f in rep["files"]:
        out = os.path.join(dest, f["path"])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copyfile(os.path.join(src, f["path"]), out)
    note, note_root = source_note(src)
    note = note or {}
    lock = read_lock(lock_path)
    entry = {
        "name": name, "source": a.source or note.get("source") or "local:" + src,
        "path_in_source": os.path.relpath(src, note_root).replace(os.sep, "/") if note_root else None,
        "ref": note.get("ref"), "commit": note.get("commit"), "tree_sha256": tree_hash(dest),
        "installed_at": now(), "vet": rep["counts"], "accepted_risk": bool(a.accept_risk and rep["counts"]["high"]),
    }
    lock["skills"][lock_key(dest, base)] = entry
    write_lock(lock_path, lock)
    print("Installed %s to %s" % (name, dest))
    print("Source: %s%s" % (entry["source"], " at commit " + note["commit"] if note.get("commit") else ""))
    print("Vet: %(high)d high, %(medium)d medium, %(info)d info" % rep["counts"])
    print("Recorded in %s" % lock_path)
    print("Scripts were copied without the executable bit; run them with their interpreter.")
    print("To use it now, read %s. To remove it: skillscout.py remove %s%s" % (
        os.path.join(dest, "SKILL.md"), name, _where_args(a)))
    return 0


def _where_args(a):
    if a.dest:
        return " --dest " + a.dest
    out = ""
    if a.agent != "claude":
        out += " --agent " + a.agent
    if a.scope != "project":
        out += " --scope " + a.scope
    elif a.project != ".":
        out += " --project " + a.project
    return out


def cmd_list(a):
    _, lock_path, base = where(a)
    lock = read_lock(lock_path)
    rows = []
    for key, e in sorted(lock["skills"].items()):
        path = os.path.join(base, key)
        if not os.path.isfile(os.path.join(path, "SKILL.md")):
            state = "missing"
        else:
            state = "unchanged" if tree_hash(path) == e.get("tree_sha256") else "CHANGED since install"
        rows.append(dict(e, path=path, where=key, state=state))
    dirs = [base] if a.dest else [os.path.join(base, ".claude", "skills"), os.path.join(base, ".agents", "skills")]
    other = []
    for d in dirs:
        if os.path.isdir(d):
            other += [lock_key(os.path.join(d, n), base) for n in sorted(os.listdir(d))
                      if os.path.isfile(os.path.join(d, n, "SKILL.md")) and lock_key(os.path.join(d, n), base) not in lock["skills"]]
    if a.json:
        print(json.dumps({"base": base, "lock": lock_path, "installed": rows, "not_installed_by_skillscout": other}, indent=1))
        return 0
    print("Skills under %s" % base)
    for r in rows:
        print("- %s  %s  %s  from %s%s  installed %s" % (r["name"], r["where"], r["state"], r["source"],
                                                       " @" + r["commit"][:12] if r.get("commit") else "", r["installed_at"]))
    if not rows:
        print("Nothing installed by skillscout here.")
    if other:
        print("Also present, installed some other way: %s" % ", ".join(other))
    return 0


def cmd_remove(a):
    if not NAME_RE.match(a.name):
        die("not a skill name: %s" % a.name)
    sdir, lock_path, base = where(a)
    lock = read_lock(lock_path)
    path = os.path.join(sdir, a.name)
    key = lock_key(path, base)
    if key not in lock["skills"]:
        die("%s was not installed by skillscout (see: skillscout.py list). Remove it by hand if it is yours to remove." % key, 1)
    if os.path.islink(path):
        die("%s is a symlink; not removing anything" % path)
    if os.path.isdir(path):
        if not os.path.isfile(os.path.join(path, "SKILL.md")):
            die("%s does not look like a skill; not removing it" % path)
        shutil.rmtree(path)
    del lock["skills"][key]
    write_lock(lock_path, lock)
    print("Removed %s (%s)" % (a.name, path))
    return 0


# ---------------------------------------------------------------- main

def add_where(p):
    p.add_argument("--agent", choices=("claude", "agents"), default="claude",
                   help="claude: .claude/skills (Claude Code). agents: .agents/skills (most other harnesses)")
    p.add_argument("--scope", choices=("project", "user"), default="project")
    p.add_argument("--project", default=".", help="project directory for --scope project (default: current)")
    p.add_argument("--dest", help="install into this skills directory instead")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sources", help="list skill collections, best match first")
    p.add_argument("words", nargs="*")
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_sources)
    p = sub.add_parser("fetch", help="download a repository into quarantine and list its skills")
    p.add_argument("source", help="owner/repo, owner/repo@ref or https git URL")
    p.add_argument("--ref", help="branch, tag or full commit id")
    p.add_argument("--grep", nargs="*", help="only list skills whose name or description has all these words")
    p.add_argument("--limit", type=int, default=40)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_fetch)
    p = sub.add_parser("vet", help="static checks on one skill directory")
    p.add_argument("skill_dir")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_vet)
    p = sub.add_parser("install", help="vet a skill, copy it into a skills directory and record it")
    p.add_argument("skill_dir")
    add_where(p)
    p.add_argument("--source", help="where it came from, if it was not fetched with this tool")
    p.add_argument("--force", action="store_true", help="replace an installed skill of the same name")
    p.add_argument("--accept-risk", action="store_true", help="install despite high-severity findings the user has seen")
    p.set_defaults(fn=cmd_install)
    p = sub.add_parser("list", help="skills installed here and whether they changed")
    add_where(p)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("remove", help="delete a skill that this tool installed")
    p.add_argument("name")
    add_where(p)
    p.set_defaults(fn=cmd_remove)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
