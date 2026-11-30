# Study — reading a project instead of guessing

A profile built from `MEMORY.md` describes what someone once wrote down. A profile built from
the code describes what is true now. `Landscape` and `Architecture notes` have to come from
the second, or they are just a second copy of a note that may already be stale.

**The rule: every line of `Landscape` must be defensible by pointing at a path you opened.**

## Step 1 — the digest

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py study <project path>
```

One page: how many files, which languages actually dominate, the top directories, the entry
points that exist, the manifests, and an inventory of `docs/`. Five seconds on a 43,000-file
project. It is not a summary of the code — it is the map of where to start reading.

Two things it tells you that a directory listing does not:

- **Which directories are data, not source** — `storage/ 42,120 files` in a Laravel app is
  runtime state, not architecture. It is also why the disk fills.
- **Which `docs/` folders have material** — `memories 2, reports 4, reviews 3` is a project
  that has been worked on properly; `docs nope` is one that has never been documented.

## Step 2 — the map someone already drew

Read, in this order, and stop at the first one that exists:

1. `docs/Architecture.md` — usually the best single file in the project.
2. `README.md` — what it claims to be. Claims are not evidence; check later.
3. `docs/CLAUDE.md` or `docs/OPERATIONS.md` — the operational truth.
4. `docs/memories/MEMORY.md` — decisions and traps.

## Step 3 — the entry point

Open the entry point the digest named. Do not assume what it does from its name.

Then follow one real request end to end: route → handler → service → the thing that touches
the database or the filesystem. **One path, all the way.** Five half-explored modules teach
nothing; one complete path teaches the wiring that the rest shares.

## Step 4 — the five files

`Landscape` exists to answer "which five files do I always open in this project". You can only
write that after step 3, and the answer is usually: the entry point, the router or route file,
the main service or model, the config, and the thing that is weird.

## Step 5 — the libraries, separately

```bash
python3 ~/Documents/dev-knowledge/bin/kb.py deps <project path>
```

Not part of the reading — it is a manifest scrape, and it is the only honest source for the
`Libraries` table.

## The budget

About twenty minutes of reading for a project the agent has never seen. If it is taking
longer, the target is too big: study the module the task touches, not the repository.

## Studying an external project

When the thing worth learning from is not one of yours — a library, a reference
implementation, a competitor — clone it into the project's own `docs/study/<repo>/` and read
it from disk. Do not read it through a browser. That keeps the citation checkable and matches
the house convention.

## Never

- Never infer architecture from directory names. `app/` means nothing until you read what is
  registered in it.
- Never call a file "the main entry point" without opening it.
- Never write a `Landscape` line you cannot defend by pointing at a path.
- Never study the whole repository when the task touches one module.
