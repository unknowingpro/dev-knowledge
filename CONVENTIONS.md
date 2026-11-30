# Conventions

`bin/kb.py lint` enforces the mechanical parts. The judgement parts are here.

## Entry front matter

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

| Key | Required | Values |
|---|---|---|
| `id` | yes | `<domain>-<slug>`, kebab-case, equal to the file name, unique, never renamed |
| `type` | yes | `library` `solution` `pitfall` `decision` `pattern` `tool` `deadend` |
| `title` | yes | one sentence, a claim not a topic |
| `domain` | yes | `ui` `frontend` `backend` `data` `infra` `security` `design` `api` `testing` `tooling` `workflow` — the same eleven `kb.py` accepts |
| `tags` | yes | problem words — `pooling`, `cors`, `cold-start`. Not technology words |
| `stack` | yes | retrieval key: languages, frameworks, libraries, runtimes. Must not be empty |
| `versions` | no | `lib@version` for each thing whose version the entry depends on |
| `verified_on` | yes | `YYYY-MM-DD` — when it was last checked to actually work |
| `recheck_after` | no | `YYYY-MM-DD`, overrides the staleness window for this entry |
| `confidence` | yes | `verified` `tested-once` `unverified` |
| `status` | yes | `active` `deprecated` `superseded` (with `superseded_by: <id>`) |
| `origin` | yes | `open` `confidential` |
| `projects` | yes | non-empty; every slug needs a `projects/<slug>.md` |
| `related` | no | ids of neighbouring entries; must exist |
| `links` | no | `https://` URLs for the package, repo or doc the entry is about. Public hosts only — lint rejects local addresses |

**Why `verified_on` and not `updated`.** Staleness should be measured from the last
time someone actually checked the thing, not from the last typo fix. `kb.py stale`
derives the age from it instead of storing a `stale` flag, because a stored flag and a
date drift apart and then disagree.

**Why `superseded` and not deletion.** A decision that changed is more useful than no
decision. Mark it `superseded` with `superseded_by`, and `search` hides it by default
(`--all` shows it).

## Entry body — sections per type

Fixed headings, `##` level. `lint` fails when one is missing.

| type | required sections |
|---|---|
| `library` | What it's for · Why chosen · Gotchas · When not to use |
| `solution` | Problem · Solution · Gotchas |
| `pitfall` | Symptom · Root cause · Fix · How to spot it early |
| `decision` | Context · Decision · Tradeoffs · Revisit when |
| `pattern` | When to use · Structure · Anti-patterns · When not to use |
| `tool` | What it's for · Usage · Gotchas · When not to use |
| `deadend` | What was tried · Why it looked right · Why it failed · What to do instead |

Optional anywhere: `Alternatives rejected`, `Why it works`, `Snippet` (≤30 lines),
`Sources` (public links only).

Three of those sections are the ones that keep the base from rotting, and they are
the ones people skip:

- **When not to use** — without it a library entry reads as advice forever.
  `Skip when` for the types where it fits.
- **How to spot it early** — turns a pitfall into prevention instead of folklore.
- **Revisit when** — names the condition that would reopen a decision, so nobody has
  to remember it.

Keep the body under about 60 non-empty lines. Longer is two entries, or a document
that belongs in the project's own `/docs`.

Cross-references: `[[entry-id]]` in the body and `related: []` in the front matter.
Both are checked by `lint`; a link to a missing entry is an error, not a note.

## Project profile

Path `projects/<slug>.md`, one per project, rewritten in place, never appended to.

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

- `marker` — confidential projects only. `printf '%s' "$PWD" | shasum -a 1 | cut -c1-8`
  identifies the project in the next session without a name or a path.
- `last_harvest_commit` — the next harvest reads `git log` from this commit.
- `refresh` — `kb.py refresh <slug> <path>` gives a git-based drift report (commits
  since `updated`, touched manifests, new `/docs`). A stale profile is refreshed in
  place; decision history is never overwritten.
- `personal.md` exists as the profile for learnings that have evidence but no repo.

## Status and confidence are two different questions

**`status` is about the belief.** **`confidence` is about the evidence.** They are not
interchangeable and neither one substitutes for the other.

| status | means | what a reader does |
|---|---|---|
| `active` | believed true today | use it, subject to its `When not to use` |
| `deprecated` | was true, no longer recommended, and nothing replaced it | read why, then do not reuse it |
| `superseded` | a later entry replaced it | follow `superseded_by` |

`deprecated` is not `superseded`. A superseded entry has a successor; a deprecated one just
stopped being good advice. Forcing the second case into the first is how a base acquires
entries nobody trusts.

`deadend` is a **type**, not a status: it records an approach that was tested and rejected.
"Tried X, it failed because Y" is as valuable as "X works", and it is the thing nobody writes
down — which is why the same failing idea gets proposed every six months.

## Decision records

A `type: decision` entry **is** the decision record. Its `id` is the record id,
`verified_on` is the date, `Context` states the problem and constraints, `Tradeoffs`
holds the alternatives considered and rejected (use the optional `Alternatives
rejected` section when they deserve their own), and `Revisit when` names the trigger
that reopens it. Related components live in `related` and in the `projects` list.

A changed decision is never an overwrite: write the new decision as its own entry,
mark the old one `superseded` with `superseded_by`, and let the pair carry the
history. The reviewer of the old entry can always see both sides.

## Recommendations — the layer above the entries

`entries/` holds evidence. `recommendations/<domain>.md` holds the **conclusions** drawn from
it, one page per domain, kept short enough to read in a minute:

```
recommendations/backend.md     what to pick for a backend, and what to avoid
recommendations/ui.md          Flutter interface picks
recommendations/frontend.md    web bundles and browser constraints
```

Four rules, and `lint` enforces the first two:

1. **Every row in `Reach for` and `Avoid` cites an entry with `[[id]]`.** A recommendation
   without evidence is a preference, and preferences belong in `Not decided yet` with a
   sentence saying what evidence is missing.
2. **The file name is the domain.** `recommendations/ui.md` must say `domain: ui`, and the
   domain must be one of the eleven `kb.py` accepts; a page exists per domain that
   has earned enough rows.
3. **`External references` is a different table on purpose.** A repo or doc we studied is a
   lead, not a finding — it sits there with a link and a line on why, and it earns a row in
   `Reach for` only once an entry backs it.
4. **`Not decided yet` is never empty.** A recommendations page with no open questions is one
   nobody has used.

Recommendations are not entries: they carry no `verified_on` of their own. The page's
`updated` date is when its rows were last reconciled with the entries, and the entries carry
the evidence.


When two things disagree, this order decides, top to bottom:

1. The current project's requirements and code, read now.
2. The current project's own `/docs` and its profile.
3. A `verified` entry whose `When not to use` does not match the situation.
4. A `tested-once` entry, or any entry from an older major version.
5. An `unverified` entry, a proposal, or a `deadend`.
6. Your own reasoning about what usually happens.

Lower never overrides higher. If a `verified` entry contradicts what the code is doing, the
code is right and the entry has a `When not to use` that needs sharpening — say that out loud
rather than quietly obeying the entry.

`Architecture notes` (optional), `Landscape`, `Run it`, `Deploy`, `Non-obvious`, `Entries`,
`Open threads`.

`Libraries` is `| library | version | why it is here |` — the ones that earned their place,
not the whole manifest (`kb.py deps` prints the whole manifest). It answers "what did I use
in that project" without opening the project. A profile is a map: point at things, never
copy what the project's own `/docs` already says.

## Selection — what earns an entry

Two of five:

1. It took more than about 30 minutes.
2. It is non-obvious — the docs are silent or misleading.
3. It applies to other projects.
4. It was a choice with trade-offs.
5. It was tested and works.

Cap: **6 new entries per harvest.** Beyond that the harvest starts inventing things.
The extras belong in the project's own `/docs`.

## Capture levels (auto-learning)

The base no longer grows only on command. Three levels decide who approves what:

| Level | Content | Who approves | Mechanism |
|---|---|---|---|
| A | verified while working, reusable, non-sensitive, no conflict with an existing entry | nobody — saves itself | write `entries/<id>.md` + `lint && index` |
| B | architectural decisions, unverified claims, conflicts, project-derived nuance, unclear applicability | the user, via one line | `kb.py capture <id> …` → `pending/` |
| C | secrets, credentials, confidential names, proprietary code, customer data | nobody, ever | never written; lint + denylist back this up |

Level A owes the reader the same evidence as a harvest: two of the five criteria
above, the type's required sections, `verified_on` set honestly. The difference is
timing, not standards. **Fresh installs default to manual**: every write is Level B
until the user says "auto", which enables Level A for the session; "manual only"
switches back.

`pending/` is the staging folder for Level B. `capture` writes the draft with full
front matter and an empty typed body; the agent fills it; `promote <id>` moves it
into `entries/` and reindexes; `promote <id> --discard` drops it. `lint` does not
scan `pending/` — an entry becomes knowledge the moment it passes lint inside
`entries/`.

## Never saved

- Secrets, tokens, keys, passwords, certificates, connection strings.
- Emails, IPs, internal hosts, customer data.
- The real name of a confidential project.
- Official documentation restated in the agent's own words.
- Anything that only matters inside one project — that is `/docs`.
- Code longer than about 30 lines. Point at the file.
- A guess. If it was never run it needs `confidence: unverified` and a sentence saying
  so — and it should usually just be left out.

## Deduplication and growth

Before writing, look for the idea:

```bash
python3 bin/kb.py search <two or three words>
grep -ril "<phrase>" entries
```

**If it exists, update it.** Add the project to `projects`, add the evidence, move
`verified_on` to today, raise `confidence` if this project confirmed it. A second
entry for the same idea is always a bug.

**Contradiction is different from duplication.** Two entries that disagree in different
stacks are both true, and the pair is the valuable part — write the second one, link
them with `related`, and say in each what the other's `When not to use` covers.

**Promotion.** A project lesson becomes shared knowledge only when **all** of these hold:
it is reusable beyond its project; it is verified or confirmed a second time; it leaks
nothing confidential or project-specific; it does not depend on conditions the reader
cannot see (those go in `When not to use`); it does not duplicate an existing entry;
and its limitations are written down. Generalize the wording before promoting, keep
traceability — the `projects` list names where it was proven, and `related` links a
project-specific variant when one exists — and leave project-only detail in the
profile. An entry proven in a second project moves to `confidence: verified`, and its
`projects` list is what turns a note into a rule.

**Pruning.** `kb.py stale` lists entries past their window; re-verify and bump
`verified_on`, or delete. An entry nobody re-verifies in a year is a liability.
