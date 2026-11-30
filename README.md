# dev-knowledge

<p>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-blue"></a>
  <img alt="Python 3.8+" src="https://img.shields.io/badge/python-3.8%2B-informational">
  <img alt="dependencies" src="https://img.shields.io/badge/dependencies-0-success">
  <img alt="platform" src="https://img.shields.io/badge/storage-plain%20markdown-blueviolet">
</p>

A plain-markdown engineering knowledge base that lives across your projects. You
solve a hard problem once; the next project that touches the same ground reads the
answer — with its evidence, its version pin, and its limits — before it starts.

No runtime, no API keys, no embeddings, no vendor. Two portable agent skills plus
one standard-library CLI. Works with Claude Code, Codex, Cursor, Gemini CLI, or any
agent that can read a file and run a command.

- [Why](#why)
- [Quick start](#quick-start)
- [Agent support](#agent-support)
- [The loop](#the-loop)
- [What's inside](#whats-inside)
- [Commands](#commands)
- [The capture policy](#the-capture-policy)
- [Safety and privacy](#safety-and-privacy)
- [How it compares](#how-it-compares)
- [Pairing with a per-project `/docs` workflow](#pairing-with-a-per-project-docs-workflow)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)

## Why

Not a notes folder. Every claim in the base is an **entry** with a type, a domain, a
`verified_on` date, and — the part everyone skips — a stated limit (`When not to
use`). A lesson from 2024 that was true for React 17 says so, instead of silently
lying to a React 19 project. A superseded decision is kept, with a pointer to its
replacement, because the reasoning behind a decision that changed is worth as much
as the decision itself.

Retrieval is deliberately bounded: lookups read one generated index line per entry,
never the whole base. Capture is deliberately gated: nothing enters the base without
passing a linter that checks the schema, the internal links, twelve secret patterns,
a denylist of words you never want published, and confidentiality rules.

## Quick start

```bash
git clone https://github.com/unknowingpro/dev-knowledge ~/Documents/dev-knowledge
mkdir -p ~/.claude/skills
ln -s ~/Documents/dev-knowledge/skills/dev-knowledge ~/.claude/skills/dev-knowledge
ln -s ~/Documents/dev-knowledge/skills/dev-seed       ~/.claude/skills/dev-seed
```

`~/Documents/dev-knowledge` is the tools' default home. Clone anywhere else and set
`DEV_KNOWLEDGE_HOME=<path>` (or pass `--kb <path>` to any command). Then start a
**new** agent session — skills load at session start — and try:

```
what do I already know about pagination?
```

The base ships with one example project and three sample entries so `kb.py lint`
passes on the first run. Replace them with your own during your first harvest.

## Agent support

| Agent | Setup |
|---|---|
| **Claude Code** | symlink the two skills into `~/.claude/skills/` (above) |
| **Codex, Cursor, Gemini CLI, or any AGENTS.md agent** | add one line to the agent's instructions file: *Before starting a task, run `python3 ~/Documents/dev-knowledge/bin/kb.py brief <2-3 stack words>` and read only the matching entries.* |
| **Anything else** | the base is plain markdown at `$DEV_KNOWLEDGE_HOME`; point your tooling at it |

## The loop

**1. Recall before building.** Starting a project on a stack you have touched
before, ask the base what it already cost:

```text
$ kb.py brief php mysql docker

Seed - php, mysql, docker

Traps you will hit (1)
  backend-lock-across-network-call      1 proj  verified    2026-12-01 A database lock held across a network call wedges the queue silently

Patterns that fit (1)
  data-keyset-pagination                1 proj  verified    2026-12-01 Keyset pagination that cannot skip or repeat rows

Projects on a similar stack
  example-project       2 overlap  (mysql, php)

2 entries, 1 similar project. Read the traps first, then the profiles.
```

**2. Study before trusting.** `kb.py study <path>` maps an unfamiliar project in
seconds — real source languages, data directories masquerading as source, entry
points, manifests, and what the `docs/` folders actually contain. `kb.py deps`
lists what the manifests declare.

**3. Capture after significant work.** A task ends by teaching something — a root
cause, a decision with tradeoffs, a tool that earned its place. The skill runs a
two-minute review and saves by level (see [the capture policy](#the-capture-policy)):
a draft lands in `pending/`, you approve it with `kb.py promote <id>`, or you say
"auto" once and verified low-risk lessons start saving themselves.

**4. Harvest per project.** Study + deps + the project's own `/docs` become entries
— at most six per harvest, shown before anything is written, each surviving three
attacks: *could it mislead a project that only looks like this one? is it already
here? is it a guess?*

**5. Keep it honest.** `kb.py lint` gates every write. `kb.py stale` lists entries
due for re-verification. Nothing is silently deleted: old advice becomes
`deprecated` or `superseded`, with the history kept.

## What's inside

```
INDEX.md            generated: one line per entry — the only file a lookup reads
entries/            the knowledge: one flat file per lesson
pending/            drafts from the auto-review, published on your approval
projects/           one profile per project: stack, landscape, non-obvious traps
recommendations/    one opinionated page per domain — conclusions backed by entries
bin/kb.py           15 commands, stdlib only
skills/dev-knowledge the main skill (recall, harvest, study, capture, lint, audit)
skills/dev-seed      the onboarding skill: what does the base already know for this stack
denylist.txt        words that must never appear anywhere (client names, hosts)
```

Seven entry types:

| type | use it for |
|---|---|
| `library` | a library or plugin you adopted or rejected, and why |
| `solution` | a problem and the fix that worked |
| `pitfall` | a trap: symptom, root cause, fix, how to spot it next time |
| `decision` | a choice with trade-offs — this **is** your decision record |
| `pattern` | a reusable structure |
| `tool` | a CLI, editor or CI tool that earned its place |
| `deadend` | an approach that was tested and rejected — tried X, failed because Y, do Z instead |

## Commands

```bash
kb.py brief php mysql docker     # what the base already knows for a stack
kb.py search <words>             # rank entries by keyword
kb.py study <path>               # map a project folder: languages, data dirs, entry points
kb.py deps <path>                # libraries a project declares, from its manifests
kb.py onboard <path> <words>     # study + deps + brief for an unfamiliar project
kb.py link <slug> [ids...]       # stake a project profile and attach entries
kb.py refresh <slug> <path>      # git-based drift report: is a profile stale?
kb.py capture <id> --title …     # write a draft entry to pending/ (auto-learning)
kb.py pending                    # list drafts
kb.py promote <id> [--discard]   # publish a draft, or drop it
kb.py export                     # the whole base as one deterministic markdown file
kb.py stale [--months 9]         # entries due for re-verification
kb.py status                     # one screen on the health of the base
kb.py index [--check]            # rebuild / verify INDEX.md
kb.py lint                       # schema, links, secrets, denylist, confidentiality
```

## The capture policy

Three levels decide who approves a write:

| Level | Content | Who approves |
|---|---|---|
| **B — review** *(default)* | decisions, unverified claims, conflicts, project-derived nuance | you, via one line: `KB: draft <id> in pending/ — needs your call` |
| **A — auto-save** *(opt-in: say "auto")* | verified while working, reusable, non-sensitive, no conflict | nobody — it saves itself, gated on lint |
| **C — never** | secrets, tokens, confidential names, proprietary code | nobody, ever |

Before a Level A write the agent must search first and **update an existing entry**
rather than duplicating it, and the project must have a profile. Say "manual only"
to switch back, "auto" to enable Level A for a session.

## Safety and privacy

- **Denylist.** Add client names and internal domains to `denylist.txt`; lint fails
  any file containing one.
- **Confidential projects.** An `origin: confidential` profile carries an opaque
  slug `proj-xxxx` — no names, hosts, IPs or emails; `kb.py study` on it prints a
  hash marker instead of a path.
- **Secrets.** Twelve secret patterns (AWS keys, GitHub tokens, JWTs, assigned
  secrets, credentials in URLs, …) fail the lint before anything is published.
- **Nothing leaves your machine.** No network calls, no API keys, no telemetry, no
  embeddings. The base is a folder: put it in git, back it up, grep it.

## How it compares

| | dev-knowledge | MCP memory servers | LLM-wiki apps | A folder of notes |
|---|---|---|---|---|
| **Where knowledge lives** | plain markdown you own | a database or event log | a folder the app manages | plain markdown |
| **What you install** | two skills + one stdlib CLI | a server process | a desktop app or pip package | nothing |
| **Evidence discipline** | every entry: type, `verified_on`, confidence, `When not to use` | varies | varies | nothing enforced |
| **Write gating** | lint + denylist + confidentiality + approval levels | none | varies | none |
| **Works with** | any file-reading agent | any MCP client | the app itself | any agent |
| **Deadends recorded** | yes — a first-class type | no | no | no |

## Pairing with a per-project `/docs` workflow

If your projects keep a working-notes convention — `docs/memories/MEMORY.md`,
`docs/bugs/`, `docs/reports/`, `docs/plans/`, `docs/reviews/`, `docs/notes/` — the
harvest reads it directly: your per-project memory stays with the project, and the
lessons that transfer get promoted into this global base. If you don't, everything
works from code, manifests and `git log` alone.

## Documentation

| | |
|---|---|
| [CONVENTIONS.md](CONVENTIONS.md) | the schema: front matter, per-type sections, selection rules, precedence |
| [CONTRIBUTING.md](CONTRIBUTING.md) | how to set up, what every commit must pass, and the two standing rules |
| [skills/dev-knowledge/SKILL.md](skills/dev-knowledge/SKILL.md) | the main skill: recall, harvest, study, capture, lint, audit |
| [skills/dev-seed/SKILL.md](skills/dev-seed/SKILL.md) | the onboarding skill: seeding a new project from what the base knows |
| [references/auto-learning.md](skills/dev-knowledge/references/auto-learning.md) | the end-of-task review and the Level A/B/C capture policy |
| [references/schema.md](skills/dev-knowledge/references/schema.md) | entry and profile schemas, field by field |
| [references/confidential.md](skills/dev-knowledge/references/confidential.md) | confidential projects, denylist and secret handling |

## Contributing

Issues and PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). The short version:
stdlib-only Python forever, docs and code change in the same commit, test against a
copy of the base (never your own), and every doc claim has to agree with what
`kb.py lint` actually checks — the two drift apart quietly otherwise.

## License

[MIT](LICENSE)
