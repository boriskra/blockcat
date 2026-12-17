"""Shared helper: run the blockcat CLI and return parsed JSON.

Finds blockcat the same way scripts/blocks.py does: the `blocks` command on
PATH, then $BLOCKCAT_HOME, then the checkout this skill sits in.
"""
import json
import os
import shutil
import subprocess
import sys


class CatalogError(RuntimeError):
    pass


def _command():
    exe = shutil.which("blocks")
    if exe:
        return [exe], None
    here = os.path.dirname(os.path.realpath(__file__))
    for root in (os.environ.get("BLOCKCAT_HOME"), os.path.normpath(os.path.join(here, "..", "..", ".."))):
        if root and os.path.isfile(os.path.join(root, "blockcat", "cli.py")):
            env = dict(os.environ)
            env["PYTHONPATH"] = root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
            return [sys.executable, "-m", "blockcat"], env
    raise CatalogError(
        "blockcat not found. Clone the blockcat repository and run `pip install -e .` in it, "
        "or set BLOCKCAT_HOME to the checkout.")


def blocks(*args):
    """Run `blocks <args> --json`. Returns parsed JSON, or None when the CLI reports no such block."""
    cmd, env = _command()
    p = subprocess.run(cmd + list(args) + ["--json"], env=env, capture_output=True, text=True)
    if p.returncode != 0:
        if "no block" in (p.stderr + p.stdout):
            return None
        raise CatalogError((p.stderr or p.stdout).strip() or "blocks exited with %d" % p.returncode)
    out = p.stdout
    start = out.find("{")
    if start < 0:
        raise CatalogError("unexpected output from blocks: " + out[:200])
    return json.loads(out[start:])
