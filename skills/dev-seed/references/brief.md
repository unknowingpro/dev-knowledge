# The seed brief

The brief is the whole output of seeding. It is read once, before any code exists, by
someone deciding where to start. Everything here serves that moment.

## Format

```
Seed - php, mysql, docker

Traps you will hit (1)
  backend-lock-across-network-call      1 proj  verified    2026-12-01 A database lock held across a network call wedges the queue silently

Patterns that fit (1)
  data-keyset-pagination                1 proj  verified    2026-12-01 Keyset pagination that cannot skip or repeat rows

Projects on a similar stack
  example-project       2 overlap  (mysql, php)
                       projects/example-project.md

2 entries, 1 similar project. Read the traps first, then the profiles.
```

## Ordering

1. **Traps** by cost, not by recency. The one that lost a day goes first.
2. **Decisions** that constrain the build. A decision that is still open goes in
   `Not covered` instead — reading it as closed is worse than not reading it.
3. **Files** most central first: the one that gets the thing running beats a utility.
4. **Not covered** last, and never empty.

## What to cut

A brief is read in thirty seconds or not at all. Cut on every pass:

- Anything the user already said in the request.
- Any entry whose `When not to use` matches this project — mention it in one clause or drop it.
- Explanations. The entry holds the explanation; the brief holds the pointer.
- More than two files per concern.

If a brief runs past about 15 lines, one of two things is wrong: the stack words were too
broad, or entries are being listed that do not bear on the build. Narrow the words, do not
shorten the lines.

## Picking the stack words for `kb.py brief`

The words are the retrieval key. Practical rules:

- Pass 3–6 words: the language, the framework if it is decided, the database, the runtime.
- Do **not** pass the product idea ("invoice", "scanner"). It matches tags, not stacks, and
  pulls in unrelated entries — the tags are problem words, and a problem word is almost
  always too generic to seed a project.
- Never pass a version (`php8.2`). The matcher is substring-based and a version narrows it
  to nothing.
- If the first brief is empty, widen once with the platform (`linux`, `macos`, `docker`).
  If that is empty too, the base genuinely has nothing and the honest answer is one line.

## Hunting for files

`kb.py brief` gives ids. The files take a second look, and this is where most of the value
is — a working `docker-compose.yml` is worth more than any paragraph about it.

Where to look, in order of payoff:

1. The project profile's `Landscape` section — it names the folders that matter.
2. The entry's `Evidence` line — it usually names the report, and the report names the file.
3. `git log --oneline -20` in the old project — the last real fixes are the recent traps.
4. The project's own `docs/bugs/` — a bug report that ends in a file path is a pointer.

Check the file still exists before offering it. A path from a session six months old may be
a dead folder; offering a dead path costs more trust than offering nothing.

## When the new project contradicts the base

This happens and it is the most valuable case: the user wants Prisma, the base says Drizzle
won on edge. Do not bury it.

```
Already decided for you
  - Drizzle over Prisma on edge runtimes    backend-drizzle-edge
    contradicts what you asked for — the measurement was bundle size at cold start;
    if this is not on edge, the reason does not apply and Prisma is fine.
```

State the reason, not just the verdict. Then leave the decision with the user. A base that
argues with the plan is useful; one that silently agrees is a rubber stamp.
