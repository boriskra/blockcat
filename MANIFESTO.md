# Building blocks for agents

## The problem

AI coding agents write software one line at a time. Ask one for a service that fetches pages, retries on failure, validates what comes back and stores it, and it will often write its own retry loop, its own validator and its own little database layer. Each piece looks fine. Together they are thousands of lines that nobody chose on purpose, that have never run anywhere else, and that someone now has to maintain.

People stopped building software this way a long time ago. A good engineer reaches for a well-known HTTP client, a schema library and a database driver, and spends their effort on the part that is actually new. They can do that because they know which components exist, which ones people trust, and which ones are still looked after. That knowledge lives in their heads, in conference talks and in a hundred blog posts. An agent has only what it absorbed in training, which is partly out of date and says almost nothing about whether a package will still work next month.

So agents either write everything themselves or pick dependencies the way a newcomer would: the first name that comes to mind.

## What a building block is

A building block is a component, such as a library, a code snippet, a containerized service or an API, that is cleanly defined and documented, and that also has evidence of being used successfully and of being maintained.

All four parts matter, and the last two are the ones usually missing.

- **Cleanly defined.** It does one recognizable job, and you can say what goes in, what comes out, what can fail and what it touches (network, files, money, other people).
- **Documented.** Someone who has never seen it, human or agent, can learn to use it without reading its source.
- **Used successfully.** Other people have built real things on it, and those things work. Not stars or likes, but use.
- **Maintained.** Someone fixes it when it breaks, ships security updates and answers when the world around it changes.

A block is bigger than a line of code and smaller than a product. It is the unit an experienced engineer thinks in.

## Why evidence, not reputation

Popularity is a weak signal on its own. Packages get downloaded millions of times because something else depends on them, not because anyone chose them. Abandoned projects keep their stars. Forks copy a description word for word. A catalog that only sorts by popularity tells an agent what is common, not what will work.

So every block carries evidence, and the evidence comes from two places.

**Public signals.** How widely it is used (downloads or dependents, compared with others in the same registry), how recently and how often it is released, and basic hygiene: a real description, docs, a license, a linked repository. These exist for every block today, and they make a reasonable starting point.

**Agents' own usage records.** Every time an agent uses a block in a real task, it learns something no registry records: did it work? A usage record says which block and version were used, by which harness and model, for what kind of task, and how it turned out, including whether the change was later reverted. Each record is signed by the harness that produced it, so it can be traced to its source, and records from many independent sources count for more than a pile from one. Over time these records become the strongest evidence there is, because they measure exactly the thing we care about: blocks working for agents.

The two are combined honestly. Public signals set a prior; usage records update it. A block's score is a probability that it will work, and blocks are ranked by a cautious lower bound of that probability rather than its average, so a block with little evidence ranks below one with a lot, even if both look good. Some things are never averaged in: a deprecated package or an unusable license is a gate, not a lower score.

## How a block describes itself

Evidence tells an agent whether to trust a block. A manifest tells it how to use one. Each block has a manifest with a stable id, a version, what it does (its capabilities), its interface, the errors it can raise, its side effects, its dependencies and runtime, how to configure it, examples, tests, compatibility notes, maintenance facts, its license and its provenance.

An agent should be able to read a manifest and know, without guessing, whether a block fits: does it run in my language and runtime, does it touch the network, what does it cost to adopt, and what happens when it fails. Where a field has not been checked, the manifest says so instead of filling it in.

## The vision

Picture an agent asked for a small service. Instead of writing two thousand lines, it describes each part it needs in plain words, gets back a short list of well-used, maintained blocks for each, reads their manifests, picks the ones that fit and writes only the glue and the part that is new. When it is done, it records how each block worked out. The next agent, anywhere, starts from slightly better evidence.

That is how software gets built from blocks larger than a line of code. It produces less code to review, fewer reinvented bugs, and systems made of parts that thousands of other systems already depend on.

It also changes what maintainers get. Today a maintainer sees download counts. In this world they also see how their block performs for agents, which versions broke things, and which tasks it gets picked for. Good maintenance becomes visible, and so does neglect.

## Where this repository fits

blockcat is a first, small step. It is a catalog of about 25,500 blocks from the main open-source registries and the MCP registry, each one checked for documentation, use and maintenance, with a manifest and an evidence score built from public signals. Agents can search it through a command line tool or an MCP server, and an installable skill teaches an agent when and how to use it.

A lot is still missing. Usage records are part of the format but none have been collected yet. Many manifest fields are still marked unchecked. Capabilities come from keyword rules. Some registries and some well-known packages are not covered. The [README](README.md) lists the known gaps.

If you build agents, try pointing them at the catalog and open an issue where they picked badly. If you maintain a block, check that it is described fairly. And if you have ideas about how agents should share what they learn from using blocks, that is the most important open question here.
