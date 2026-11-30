---
name: dev-seed
description: "Use when the user starts a new project or a new app in an empty folder — 'new project', 'start from scratch', 'let's build X', 'seed this from the old project', 'port this from <project>'. Runs kb.py brief over the dev-knowledge base, turns older projects' traps, decisions and working files into a short pre-flight list, and stakes the new project's profile so the next project can find it. A pure lookup — 'did I solve this before', 'what do I already know for this' — is served read-only by the same brief: no profile, no link."
---

# dev-seed

Starting a project is the moment the knowledge base pays for itself — or the moment the
same three traps get hit for the fourth time. This skill runs before any code exists.

It produces exactly one thing: a **seed brief**. Short, ordered by what will cost the most,
and honest about what the base does not know.

## When

Two different triggers arrive here, and they must not be confused:

- **A lookup** — "Did I solve this before?", "what do I already know for a stack like
  this?" — is **read-only**. Run `kb.py brief`, deliver the answer, stop at step 4.
  No profile, no link. Staking a profile for a question pollutes the base with
  projects that never happen.
- **A start** — a new project, an empty folder, "let's build X", porting or rebuilding
  something that exists in another project — runs the full flow below, including
  staking the profile (step 5).

Not this skill: continuing work inside an established project. That is `dev-knowledge`'s
recall, and it is cheaper.

## Steps

### 1. Name it, then ask at most three questions

Slug: kebab-case of the folder or package name.

Stack: what the project **will** be built with, not what it might be. Take it from the
request. Ask only what the folder cannot answer, and only these three:

1. Runtime and language.
2. Database.
3. Where it runs — local-only, a VPS, a container platform.

A question worth asking is one whose wrong answer sends the build somewhere else. "Do you
want tests?" is not one. If the request already answers them, ask nothing and say what you
assumed in one line.

### 2. Run brief

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py brief php mysql docker
```

Pass the stack words, not the product idea. Then:

- Read **all of the traps** it lists — they are the cheapest thing in the base.
- Read at most **three** other entries.
- Read up to **two** of the similar project profiles, and read their `Non-obvious` section
  first — it holds traps that were never written up as entries.

### 3. Hunt for the files, not the notes

The most useful thing an older project has is a working file that took a day to get right.
For every matched entry, look at the projects in its `projects` field and check whether the
real artefact still exists on disk.

Worth pointing at:

| Artefact | Why it is worth a path |
|---|---|
| `docker-compose.yml` | service order, which service to skip, health checks |
| `Dockerfile`, `.dockerignore` | the build that finally worked |
| a reverse-proxy or nginx config | the CORS and routing shape |
| the CI workflow | what actually gets checked |
| a `setup/`, `migrations/`, `scripts/` entry point | the order things must run in |
| the 3–5 files that encode the architecture | cheaper than a summary |

Three rules:

- **Point, do not paste.** A path plus one line of why. Quote at most ~15 lines, only when
  the exact bytes are the lesson.
- **Version-check the path.** If the old project is on a different major than the new one,
  say so and mark the file as a sketch, not a source.
- **Absolute paths only.** The new project must be able to open them; a relative path means
  nothing from another folder.

### 4. The seed brief

~12 lines, in this shape. Nothing else — it is a pre-flight list, not a plan.

```
Seed — <project>  (<stack words used>)

Traps you will hit
  1. <the trap>            <entry-id>
  2. <the trap>            <entry-id>

Already decided for you
  - <the decision>         <entry-id>   revisit if <the condition>

Files to start from
  <absolute path>  — <one line: what it settles>

Not covered
  - <what the base has nothing on>
```

Then two lines of prose at most: what you would do first, and why.

**The `Not covered` section is mandatory.** A brief that implies the base knows everything
teaches the user to trust it where it is blind. Say "nothing on background jobs" plainly.

### 5. Stake the project in the base — starts only

Only when step 1 established this is a real start, not a lookup:

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py link <slug>
python3 ~/Documents/dev-knowledge/bin/kb.py link <slug> <entry-id> [<entry-id>...]
```

The first creates `projects/<slug>.md`. Fill three sections by hand, because recall depends
on them: `What it is`, `Stack` (replace the `general` placeholder), `Landscape`. Leave
`Non-obvious` for the first real session — guessing it now is worse than empty.

The second attaches the entries that genuinely apply. Linking is not verifying: do not move
`verified_on` unless this project already ran the thing.

### 6. Stop there

No scaffolding, no files, no folder structure, no README. The brief is the deliverable.

If this was a lookup, stop after step 4 — no profile, no link. If it was a start and
the user wants the project created after the brief, that is a normal build and can
proceed immediately: the brief does not block it, it just stands in front of it.

## Hard rules

- **At most three questions**, and only the three above.
- **An empty brief is a valid answer.** "Nothing in the base matches Rust" plus a link is
  more useful than a forced match.
- **Never copy code between projects silently.** A version difference makes copied code a
  bug that looks like working code.
- **Versions decide.** An entry older than the new project's major line is a lead to
  re-verify, not a fact. Say which.
- **No secrets, no client names.** Paths are fine; contents are not.
- **Do not write into the new project** without a word from the user, and never into the
  old one at all.
- If the base has nothing, say so in one line and let the build proceed. Then offer a
  harvest at the end — that is how the next project gets seeded.

## References

| File | Read it when |
|---|---|
| `references/brief.md` | building the brief, or hunting for files worth pointing at |

Related: the `dev-knowledge` skill owns harvest, recall, lint and audit for the same base.
