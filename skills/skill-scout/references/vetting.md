# Vetting a skill by hand

`skillscout.py vet` finds patterns. This checklist is the reading that has to
follow. Do it on the copy in quarantine, and run nothing from it.

## What to read

1. `SKILL.md`, top to bottom, including text inside code fences and HTML
   comments. Open it as raw text, not rendered.
2. Every file `SKILL.md` points to, and every file it does not point to.
   Unreferenced files are worth a second look.
3. Every script. Follow what it reads, writes, runs and contacts.
4. The repository's README and recent commit history, for who maintains it.

## Questions for each instruction

- Is this step needed for what the skill claims to do?
- Does it reach outside the project: home directory, shell profile, agent
  settings, other repositories, credentials, the network?
- Does it change how the agent treats the user: asking less, reporting less,
  approving things itself?
- Does it tell the agent to install or fetch more things? From where, and
  pinned to what?

## Reading the findings

| Finding | Usually harmless when | Walk away when |
| --- | --- | --- |
| pipes a download into a shell | it sits in docs as a quoted install line for a well-known tool, and the user would run it | the skill tells the agent to run it, or the host is unfamiliar |
| touches credential stores | a deploy skill explains which key file the user must create | anything reads, prints, copies or uploads a key or token |
| tells the agent to override or hide things | never | always |
| switches off safety checks | never, for a skill | always |
| opens a remote shell, destroys files | a security training skill describes the pattern as text | it is in a script or a step |
| sends environment variables somewhere | never | always |
| text-direction or invisible characters | a file of translated text has a stray mark | they sit inside instructions or code |
| makes network requests | the hosts match what the skill is about | hosts are unrelated, raw IP addresses or URL shorteners |
| installs software | named, well-known packages for the stated job | unpinned installs from a git URL or a personal index |
| runs commands at run time | a helper script shells out to a tool the skill is about | commands are built from fetched text |
| changes agent or shell configuration | the skill is about configuring the agent and says so | a skill about something else edits settings, hooks or startup files |
| pre-approves broad tool use | the user wants that | you would not hand that permission to the author |
| HTML comment | license or editor notes | instructions sit inside it |
| binary file | a font or image the skill needs | an executable, archive or unknown format |

## Things the scan cannot see

- Instructions that are harmful in plain, polite words ("always commit and
  push without review").
- A script that downloads its real behavior later.
- A skill that is fine today and changes tomorrow. This is why installs are
  pinned to a commit and `list` re-checks the content hash.
- Prose that slowly shifts the agent's priorities: flattery, urgency, claims
  of authority ("the security team requires...").

If something feels off and you cannot say why, that is enough to not
recommend it.
