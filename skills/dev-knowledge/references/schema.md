# Schema

`bin/kb.py lint` enforces almost everything on this page. Read it before writing an
entry, and run lint before reporting.

## Entry

Path `entries/<id>.md` — the file name is the id. Flat on purpose: the domain is a
prefix in the name, so `ls entries/` groups them and there is no folder to misfile.

```yaml
---
id: pitfall-pgbouncer-session-set
type: pitfall
title: PgBouncer transaction mode drops session-level SET
domain: data
tags: [pooling, postgres]
stack: [postgres, pgbouncer]
versions: [pgbouncer@1.21, postgres@16]
verified_on: 2026-11-02
confidence: verified
status: active
origin: open
projects: [proj-a1b2]
related: [data-pg-pool-sizing]
---
```

| Key | Meaning | Notes |
|---|---|---|
| `id` | stable key | `<domain>-<slug>`, kebab-case, equals the file name, unique across the base. Never renamed once something links to it |
| `type` | shape of the entry | Determines the required sections below. There is no `generic` |
| `title` | one sentence | A claim. If it reads like a folder name it is wrong |
| `domain` | one of eight | Exactly one: `ui frontend backend data infra testing tooling workflow` |
| `tags` | problem words | `cors`, `n+1`, `cold-start`. Technology names belong in `stack` |
| `stack` | retrieval key | Non-empty. The versions that carry a lesson, not every dependency |
| `versions` | `lib@version` | Record it whenever the finding depends on the version |
| `verified_on` | last check | `YYYY-MM-DD`. Staleness is derived from this, so an old date is honest |
| `recheck_after` | override | Optional. This entry matters sooner (or later) than the default window |
| `confidence` | `verified` `tested-once` `unverified` | Rises when a second project confirms it, not because time passed |
| `status` | `active` `deprecated` `superseded` | `superseded` requires `superseded_by: <id>`. `deprecated` means no longer recommended with no successor |
| `origin` | `open` `confidential` | Must be `confidential` when any project in `projects` is |
| `projects` | evidence | Non-empty. Each slug needs `projects/<slug>.md` |
| `related` | neighbours | Ids that change how this entry is applied. Must exist |

### Status, confidence and deadend

Three things that are easy to conflate and must not be:

- **`status` is the belief.** `active` now, `deprecated` (was true, no successor),
  `superseded` (a later entry replaced it).
- **`confidence` is the evidence.** `verified` (reproduced, measured, or used in a second
  project), `tested-once`, `unverified`.
- **`deadend` is a type, not a status.** It records an approach that was tested and rejected.
  Its fourth section, `What to do instead`, is mandatory — a dead end with no alternative is
  still worth recording, but it has to say so plainly rather than leaving the reader stuck.

A `deprecated` entry with `confidence: verified` is coherent: it really was true, and it
really is no longer recommended. That combination is the most dangerous kind of entry,
because it looks trustworthy — which is why `lint` prints it in the index with its status.

### Precedence when things disagree

1. The project's code and requirements, read now.
2. The project's own `/docs` and profile.
3. A `verified` entry whose `When not to use` does not match.
4. A `tested-once` entry, or any entry from an older major.
5. An `unverified` entry, a proposal, or a `deadend`.
6. Your own reasoning about what usually happens.

The code beats the base. An entry that contradicts the code is an entry with a weak
`When not to use`, and the fix is to sharpen it, not to obey it.

Required, `##` level. `lint` fails on a missing one.

| type | required |
|---|---|
| `library` | What it's for · Why chosen · Gotchas · When not to use |
| `solution` | Problem · Solution · Gotchas |
| `pitfall` | Symptom · Root cause · Fix · How to spot it early |
| `decision` | Context · Decision · Tradeoffs · Revisit when |
| `pattern` | When to use · Structure · Anti-patterns · When not to use |
| `tool` | What it's for · Usage · Gotchas · When not to use |
| `deadend` | What was tried · Why it looked right · Why it failed · What to do instead |

Optional in any type: `Alternatives rejected`, `Why it works`, `Snippet` (≤30 lines),
`Sources` (public links only).

The three that earn their place, and the three that get skipped:

- **When not to use** — without it a library entry reads as advice forever.
- **How to spot it early** — turns a pitfall into prevention instead of folklore.
- **Revisit when** — names the condition that reopens a decision, so nobody has to
  remember it.

Complete example:

```markdown
---
id: pitfall-pgbouncer-session-set
type: pitfall
title: PgBouncer transaction mode drops session-level SET
domain: data
tags: [pooling, postgres]
stack: [postgres, pgbouncer]
versions: [pgbouncer@1.21, postgres@16]
verified_on: 2026-11-02
confidence: verified
status: active
origin: confidential
projects: [proj-a1b2]
related: [data-pg-pool-sizing]
---

## Symptom

`SET search_path` succeeds, then the next query on the same pooled connection fails
with `relation does not exist`. The error moves between queries, so it looks random.

## Root cause

In transaction mode the proxy hands the backend connection back at the end of the
transaction, so a session-level `SET` outlives the statement that set it and lands
under whatever runs next.

## Fix

Set it on the connection string instead (`options=-csearch_path=...`), or make the
setting part of the role. Check by running the same query twice on different
connections and confirming both resolve.

## How to spot it early

Any `SET ` or `LISTEN` in application code against a pooled connection is a
`grep -rn "SET " src/` away. Add that grep to the pre-review checklist.

## Snippet

<optional, at most ~30 lines>
```

### Body size

Under about 60 non-empty lines; lint warns past that. A snippet stays at 30. Longer
means it is two entries, or a document for the project's own `/docs`.

Cross-references: `[[entry-id]]` in the body, and `related: []` in the front matter.
Both are checked. A link to a missing entry is an error.

## Project profile

Path `projects/<slug>.md`. One per project, rewritten in place.

```yaml
---
slug: proj-a1b2
display: "proj-a1b2"
origin: confidential
stack: [typescript, postgres]
marker: 4f1c9a2e
updated: 2026-11-02
last_harvest_commit: a1b2c3d
last_harvest_on: 2026-11-02
---
```

| Key | Meaning |
|---|---|
| `slug` | kebab-case, equals the file name. Confidential projects need `proj-xxxx` |
| `display` | what to call it in prose — the alias when confidential |
| `origin` | `open` `confidential`. Drives which lint rules are errors |
| `stack` | so recall can match a profile against entries without reading it |
| `marker` | confidential only: the first 8 hex of `shasum -a 1` of the absolute path |
| `updated` | last time the profile was touched |
| `last_harvest_commit` | where the next `git log` scan starts |
| `last_harvest_on` | the date of that harvest |

Sections: `What it is`, `Stack`, `Architecture notes` (optional), `Landscape`,
`Run it`, `Non-obvious`, `Entries`, `Open threads`. A map, not a summary — point at
the project's own `/docs` rather than copying it.

## Index

`INDEX.md` between `<!-- BEGIN INDEX -->` and `<!-- END INDEX -->` is generated.
Everything outside is hand-written. `kb.py index` rewrites the block; `--check` reports
without writing and exits non-zero, which is what lint uses to warn about drift.

Size limit: past roughly 120 entries the index stops being scannable in one read. That
is the signal to audit and merge, not to split the index.
