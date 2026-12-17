#!/usr/bin/env python3
"""Run the blockcat CLI from wherever it is installed.

Usage: python3 scripts/blocks.py <blocks arguments>
  e.g. python3 scripts/blocks.py search "http client with retries" --lang python --json

Looks for blockcat in this order:
  1. the `blocks` command on PATH (pip install -e <blockcat checkout>)
  2. $BLOCKCAT_HOME, a blockcat checkout
  3. the checkout this skill sits in (skills/blockcat/ inside the repo, or an installed plugin)
"""
import os
import shutil
import subprocess
import sys

args = sys.argv[1:]

exe = shutil.which("blocks")
if exe:
    sys.exit(subprocess.call([exe] + args))

here = os.path.dirname(os.path.realpath(__file__))
candidates = [os.environ.get("BLOCKCAT_HOME"), os.path.normpath(os.path.join(here, "..", "..", ".."))]
for root in candidates:
    if root and os.path.isfile(os.path.join(root, "blockcat", "cli.py")):
        env = dict(os.environ)
        env["PYTHONPATH"] = root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        sys.exit(subprocess.call([sys.executable, "-m", "blockcat"] + args, env=env))

sys.stderr.write(
    "blockcat not found. Clone the blockcat repository and run `pip install -e .` in it, "
    "or set BLOCKCAT_HOME to the checkout.\n")
sys.exit(2)
