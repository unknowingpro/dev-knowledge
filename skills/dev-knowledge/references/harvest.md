# Harvest

Turning a project into a handful of entries. Runs only when the user asks, and writes
only what they approve.

## 0. Identify the project

Slug: kebab-case of the repo folder or package name. If `projects/<slug>.md` exists
this is a re-harvest — start the git scan from its `last_harvest_commit`.

If the project is confidential, use an opaque `proj-xxxx` slug and record the `marker`
line so the next session can identify it without a name or a path. See
`confidential.md`.

## 1. Read what already exists, in this order

The project's `/docs` is the distilled output of the work. Reading it beats re-reading
the code.

| Order | Source | What to take |
|---|---|---|
| 1 | `docs/bugs/*.md` | cause and fix — ready-made `pitfall` entries |
| 2 | `docs/reports/*.md` | measured results and numbers — these earn `confidence: verified` |
| 3 | `docs/memories/MEMORY.md`, `sessions/*` | decisions, state, what was left open |
| 4 | `docs/notes/*` | environment and tooling facts. Never the credentials, only where they live |
| 5 | `docs/reviews/*.md` | a review comment made twice is a convention worth an entry |
| 6 | `docs/plans/*.md` | rejected approaches and why — `decision` entries |
| 7 | `git log --oneline <last_harvest_commit>..HEAD` | what actually shipped since last time |

No `/docs` in the project? Say so — the harvest will be thinner and the user should
know why. Fall back to the manifests, `git log`, the README and a quick read of the
architecture.

## 1b. Study the code when `/docs` is thin

`/docs` records what someone bothered to write down. It misses whatever felt obvious at the
time, and it stops being true the moment the code moves. Before writing `Landscape`,
`Architecture notes` or `Stack`, read the project itself:

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py study <project path>
```

Then the entry point it names, then one request end to end. `references/study.md` has the
bounded procedure. Twenty minutes for a project you have never seen; the module the task
touches, not the repository.

A project with no `/docs` is not a dead end — it is a study job. Say so, run `study`, and the
harvest will be thinner but honest.

## 2. Fingerprint the stack

`package.json`, `pubspec.yaml`, `requirements.txt`, `pyproject.toml`, `go.mod`,
`Cargo.toml`, `Dockerfile`, `docker-compose.yml`, `.nvmrc`, the CI workflow. You want
versions that carry a lesson — a major that forced a migration, a runtime that
constrained a choice — not a dependency dump. These become `stack` and `versions`.

## 2b. Library pass — never skip this one

The manifest says what was **used**; the docs say what was **learned about it**. Only the
second becomes an entry, but the first is how you find it.

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py deps <project path>
```

Then check the docs for the names that look load-bearing:

```bash
grep -ril "<library name>" <project>/docs | head
```

An entry is due when the docs say something a newcomer could not guess: a version that
changed the API, a flag that was mandatory, a rate limit, an adapter that saved rewriting a
provider, a library chosen over another for a stated reason.

**Every harvest produces at least one `library` or `tool` entry, or says in one line why
not.** A harvest that comes back with only traps and decisions is incomplete — and it is the
first thing the user notices, because "what did I use in that project, and why" is the
question the base exists to answer.

Also fill the `## Libraries` table in the project profile while you are here. Same three
columns, the ones that earned their place.

## 3. Choose the candidates

**Rejected approaches count as knowledge.** A plan that was tried and abandoned is a
`deadend` entry — what was tried, why it looked right, why it failed, what to do instead.
It is the entry nobody writes, which is why the same failing idea gets proposed again six
months later. Look for them in `/docs/plans` (abandoned plans) and in the review documents,
where the reasoning for dropping something is written down once and never again read.

Apply the test from `CONVENTIONS.md`: two of five — it cost about 30 minutes, it is
non-obvious, it applies elsewhere, it was a choice with trade-offs, it was tested.

Then subtract:

- Anything that only makes sense inside this project. That is `/docs`.
- Restated documentation.
- A fix that the framework's own error message handed over. Unless the message was
  actively misleading, and then the entry is about that.

**Cap at 6.** If the reading produced fifteen candidates, the project needs a tighter
filter, not a bigger base. Say which ones you dropped, in one line.

## 4. Deduplicate, always

For each candidate, before writing:

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py search <two or three words>
```

- **Same idea exists** → update it: add this project to `projects`, add the evidence,
  move `verified_on` to today, raise `confidence` if this project confirmed it.
- **Related but different** → write it, cross-link with `related`.
- **Contradicts an existing entry** → do not overwrite silently. Both may be true in
  different stacks: write the second, cross-link, and say in each what the other's
  `When not to use` covers. Tell the user either way.

## 5. Show the candidates and wait

The approval gate is not a formality. Present, in the chat:

```
Harvest — proj-a1b2 (since a1b2c3d)

1. pitfall-pgbouncer-session-set — transaction mode drops session SET (new)
2. data-pg-pool-sizing — pool size per worker, not per request (update: +1 project)
3. pattern-optimistic-ui-rollback — optimistic list mutations with rollback (new)

Dropped: 4 that only matter inside this project.
Write all, or say which numbers?
```

One line each: id, title, new or update. **No entry bodies before approval** — the
user is deciding what is worth keeping, and reading four full entries to make that
decision is not a fair ask.

## 6. Write

For each approved candidate:

1. Front matter from the schema. `verified_on` is today unless the evidence says it was
   verified earlier; `versions` from the manifest fingerprint.
2. Body with the sections its type requires. `When not to use` / `Revisit when` /
   `How to spot it early` are mandatory where the type says so.
3. Save to `entries/<id>.md`, or edit in place for an update.
4. For a confidential project, run the scrub checklist in `confidential.md` before
   saving, not after.

For the profile: create it from the template on a first harvest; otherwise update
`Stack`, `Architecture notes`, `Non-obvious`, `Entries` and `Open threads`, and leave
`Landscape` and `Run it` alone unless they changed. Set `last_harvest_commit` to HEAD
and `last_harvest_on` to today.

## 7. Gate on lint

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py lint && \
python3 ~/Documents/dev-knowledge/bin/kb.py index
```

Lint exits 1 on a broken entry. Fix it, or delete that entry and say so. Never report a
harvest while lint is failing — a base with one malformed file stops being trustworthy
and nobody will run the tool again.

Do not `&&` past a warning that matters, either. Read what lint printed.

## 8. Report

Four lines at most: how many written, how many updated, which one is likely to save the
most time next, and the new index size. Name the ids — they are the handles for every
later conversation.
