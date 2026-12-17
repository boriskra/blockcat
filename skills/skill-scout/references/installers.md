# Ways to install a skill

`skillscout.py install` is the default here because it works offline once
the files are fetched, copies plain files only, and records the source. The
other routes below exist and are sometimes the better fit. Whichever route is
used, steps 4 to 6 of the skill (judge the source, vet, ask) come first.

## Where harnesses look for skills

| Harness | Project | User |
| --- | --- | --- |
| Claude Code | `.claude/skills/<name>/` | `~/.claude/skills/<name>/` |
| Most others that read the open format | `.agents/skills/<name>/` | `~/.agents/skills/<name>/` |

A skill is the folder that holds `SKILL.md`. The folder name must equal the
`name` in its frontmatter. When unsure where a harness reads from, check its
docs, or use `--dest`.

## A skills package manager

Several collections document installing through a Node-based skills
installer. If the user already uses one:

```
npx skills add <owner>/<repo>@<commit> --skill <name> -a <agent> --copy
npx skills add <owner>/<repo> --list
npx skills find <words>
```

- Pin to the commit you vetted, not a branch.
- Prefer `--copy` over symlinks so the installed files cannot change under
  you.
- Running `npx` downloads and runs that installer package, and that includes
  its `find` and `--list` commands. That is itself an install on the user's
  machine, so ask first unless the tool is already there.
- Such tools may send usage data by default. Check the tool's docs for the
  switch that turns it off and tell the user what it is set to.

Skills installed this way do not appear in `.blockcat/skills.lock.json`.
`skillscout.py list` shows them under "installed some other way".

## Claude Code plugins

A plugin can carry skills, and also commands, hooks and MCP servers that run
code without being asked each time. Installing one is the user's decision
and the user's action:

```
/plugin marketplace add <owner>/<repo>
/plugin install <plugin>@<marketplace>
```

Give the user these lines, say what the plugin contains beyond skills, and
let them run them. To take only one skill from a plugin repository, fetch it
and install that skill folder with `skillscout.py` instead.

## By hand

Copy the skill folder into the skills directory. This is what
`skillscout.py install` does, minus the scan and the record, so prefer the
script.

## Updating and removing

- `skillscout.py list` flags skills whose files changed since install.
- Update by fetching the new commit, vetting it and running `install
  --force` after the user agrees.
- `skillscout.py remove <name>` deletes a skill it installed. For skills
  installed another way, use that tool's own remove command.
