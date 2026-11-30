# Retrieve

Getting knowledge out. The design exists to make this cheap: one small file is always
the first read, everything else is on demand.

## Fast path — the default

1. Read `INDEX.md`.
2. Score the rows against the task:

| Match | Points |
|---|---|
| a `stack` item appears in the task or the project | 2 |
| the current project is in `projects` | 2 |
| a `tag` describes the problem | 1 |
| type is `pitfall` or `decision` | 1 |

3. Read the top entries — **at most 6**. Skip rows titled `(superseded)`.
4. Read `projects/<slug>.md` if it exists.
5. Report the ids used, in one line.

Should cost about one file read when nothing matches.

## Thorough path — when the user asks, or the first answer was thin

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py search postgres pool
python3 ~/Documents/dev-knowledge/bin/kb.py search "connection reset" --domain backend
```

`search` scores ids, titles, tags, stacks and bodies, filters superseded entries unless
`--all` is passed, and suggests close ids when nothing matches.

If that is thin too:

- `grep -ril "<error string>" entries/` — an error message is often the only reliable
  key, and it is not always in the tags.
- Read `projects/*.md` for projects on a similar stack — their `Non-obvious` section
  often names a trap before it was written up as an entry.
- Follow `related` and `[[id]]` links one hop only. Two hops is browsing.

## When the entry and the code disagree

The code wins. Always. The order is:

1. What the project's code and requirements say, read now.
2. The project's own `/docs` and profile.
3. A `verified` entry whose `When not to use` does not match this situation.
4. A `tested-once` entry, or any entry written against an older major version.
5. An `unverified` entry, a proposal, or a `deadend`.

So when an entry says one thing and the repository does another, the correct response is not
to follow the entry and not to ignore it either. Say it:

> The base says the pool size is per worker (`data-pg-pool-sizing`), but this code sizes it
> per request — so either the entry's condition does not apply here, or one of the two is
> wrong. Worth a line in `When not to use` at the next harvest.

That sentence is worth more than either outcome, because it is the only thing that keeps the
base from slowly becoming a list of things that used to be true.

Treat a `deprecated` entry as a warning, not a recommendation: read why it stopped being
good advice before doing anything similar.

## Reporting

- Name the id where it changed something: "pool size per worker, not per request
  (`data-pg-pool-sizing`)". Traceable, and it teaches the user the handle.
- Say the count: "two entries applied". It tells the user whether the base is earning
  its keep.
- **Never invent a fit.** If nothing matched, one line — "nothing in the KB covers
  this" — and move on. A marginal entry folded into the reasoning is invisible once it
  is inside the plan, which makes it worse than an empty result.
- If an entry was applied and turned out wrong here, say so at the end of the turn.
  That is how `When not to use` gets sharpened — say it, and the capture policy below
  decides whether it becomes an edit.

## When the work teaches something

Capture follows the **Level A/B/C policy** (`references/auto-learning.md`), not the old
save-only-on-command rule:

- **Level A** — *(opt-in: say "auto")* verified while working, reusable, non-sensitive,
  no conflict with an existing entry: search first and update an existing entry rather
  than duplicating; make sure the project has a profile (`link <slug>`); then save into
  `entries/`, gate on `kb.py lint && kb.py index`, and report in one line
  (`KB: saved <id> — <clause>`).
- **Level B** — an architectural decision, an unverified claim, a conflict with an
  existing entry, or project-derived nuance: `kb.py capture <id> …` puts a draft in
  `pending/`, and the user decides. One line to them, not a report.
- **Level C** — secrets, credentials, confidential project names: never written,
  anywhere, in any mode.

"manual only" from the user is the default anyway (fresh installs start at Level B);
Level A only runs after an explicit "auto".

## Using an entry in a plan

An entry is evidence, not an instruction. Carry it as a stated constraint:

> Pool size is per worker, not per request (`data-pg-pool-sizing`), so the worker count
> sets the connection budget.

If the entry's `When not to use` matches the current situation, say so and ignore it.
That section exists precisely so this decision is possible.

If an entry's `verified_on` is old, say "worth re-checking" rather than presenting it as
current. `kb.py stale` lists them.

## Linking without harvesting

When the user wants an existing entry attached to the current project:

1. Add the slug to the entry's `projects`.
2. Add one line under `Entries` in `projects/<slug>.md` with the id and a short reason.
3. Move `verified_on` to today if this project re-confirmed it, and raise `confidence`.
4. `kb.py lint && kb.py index`.

Do not write a new entry to record a link. The link is the point.
