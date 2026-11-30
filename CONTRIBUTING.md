# Contributing

Thanks for helping. Two rules govern everything here:

1. **Standard library only.** `bin/kb.py` must run on Python 3.8+ with nothing
   installed — no pip packages, no network calls, no optional imports at module
   level. If a feature genuinely needs a dependency, open an issue first and make
   the case; the answer is usually "the agent can do that part".
2. **Docs and code must agree.** Most bugs in this repo have been contradictions
   between documents, not between documents and data. If you change what `kb.py`
   accepts (types, domains, required fields, exit codes), change `CONVENTIONS.md`,
   the skill `references/`, and the README in the same commit — and vice versa.

## Setting up

```bash
git clone https://github.com/unknowingpro/dev-knowledge
cd dev-knowledge
python3 bin/kb.py --kb "$PWD" lint    # the shipped base must pass out of the box
```

Never work against your own knowledge base while developing. Test against a copy:

```bash
cp -r . /tmp/kb-dev && python3 /tmp/kb-dev/bin/kb.py --kb /tmp/kb-dev <command>
```

## Before every commit

```bash
python3 bin/kb.py --kb "$PWD" lint | tail -1          # 0 errors
python3 bin/kb.py --kb "$PWD" index --check            # INDEX.md agrees with entries/
```

And if you touched anything a command does, run the round trip on the test copy —
`capture → pending → promote → lint` for write paths, `export` twice and diff for
determinism, `brief` for retrieval.

## Adding or changing a command

- Wire it in `main()` (parser + handler) and the docstring command list together.
- Writes must be **atomic** (`write_atomic`) so a concurrent reader never sees a
  half-written file.
- Anything that creates or edits files must end by telling the caller to run
  `lint`, and exit 1 on its own failure conditions — the CLI is a gate, not a
  suggestion.
- Skipped input is data: if a loader can't parse a file, report it with the file
  path and line; never fail silently, never crash on it.

## Adding an entry type or domain

Change `TYPES`/`DOMAINS` in `kb.py`, then in the same commit update
`CONVENTIONS.md` (front matter table and per-type sections), `skill/dev-knowledge`
references that name them, and the README tables. A new type needs required
sections that make its entries falsifiable — `When not to use` / `What to do
instead` are the sections that keep a base honest.

## Documentation claims

Every number and promise in the README ("15 commands", "twelve secret patterns",
"three samples") is checked by a reader. Grep the docs against the code before
submitting; the README is part of the test suite as far as we are concerned.

## What we do not accept

- Dependencies, network calls, or telemetry — see rule 1.
- Entry content for the shipped base (the samples are placeholders on purpose;
  your entries belong in *your* base).
- Silent behavior changes: anything that makes `lint` pass files it used to fail,
  or vice versa, needs a written justification in the PR.
