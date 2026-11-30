# Auto-learning

How knowledge enters the base without an explicit "save" command, and who approves what.

## The trigger

At the end of a significant task, run the review. Significant means at least one of:

- a bug whose root cause took real work to find
- a solution or workaround that will be needed again
- an architectural or dependency decision with tradeoffs
- a discovery about how a technology actually behaves
- a dependency, integration or performance finding
- a security lesson
- a repeated mistake, an anti-pattern, or a failed approach worth a `deadend`
- a workflow, tool or configuration that earned its place
- a project constraint or assumption nobody has written down

Routine edits, trivial fixes and restated documentation are never triggers.

## The review — seven questions, two minutes

1. What did we learn that we did not know when the task started?
2. Did an unexpected problem appear?
3. Did we find a root cause worth naming?
4. Did we make a decision with tradeoffs?
5. Is what we found reusable in another project?
6. Does an existing entry need updating — evidence, `verified_on`, `When not to use`?
7. Is any of this project-confidential?

All no → the KB report for this task is "nothing to save", possibly not even said aloud.

## The three levels

| Level | Content | Who approves | Mechanism |
|---|---|---|---|
| **A — auto-save** *(opt-in: "auto")* | verified while working, reusable beyond the project, non-sensitive, no conflict with an existing entry | nobody — it saves itself | write `entries/<id>.md` (schema in `references/schema.md`), then `kb.py lint && kb.py index` |
| **B — review first** *(the default)* | architectural decisions, unverified claims, conflicts with existing entries, project-derived nuance, unclear applicability | the user, seeing one line | `kb.py capture <id> …` → fill the typed body → one line to the user |
| **C — never** | secrets, tokens, keys, passwords, confidential project names, customer data, proprietary code | nobody, ever | never written anywhere in the base |

Level A still owes the reader the same evidence as a harvest: two of the five
selection criteria (CONVENTIONS.md), the type's required sections, `verified_on` set
honestly, and `origin: confidential` rules when the project is confidential. The
difference is timing, not standards.

**Before a Level A write, two gates:**

1. **Dedup — the idea may already be here.** `kb.py search <two or three words>` and
   `grep -ril "<phrase>" entries/`. If an entry covers the idea, **update that entry**
   instead: add this project to its `projects`, add the new evidence, bump
   `verified_on`, sharpen its `When not to use`. A second entry for the same idea is
   always a bug. (A genuine contradiction is different — write it as its own entry and
   `related`-link the pair.)
2. **The project must exist in the base.** `projects` must name a slug that has a
   profile. If the current project has none, run `kb.py link <slug>` first, and fill
   `What it is` / `Stack` from what this session actually read — never invented. No
   profile, no evidence, no entry.

**Level A examples:** a verified debugging fix with a named root cause; a confirmed
tool invocation that unblocked a build; a config that must be copied into the next
project.

**Level B examples:** "we chose X over Y for the whole system"; "seems to help but
ran once"; "contradicts `data-keyset-pagination` for this stack"; "depends on how
their nginx is configured".

## Capture mechanics

```bash
KB=~/Documents/dev-knowledge
python3 $KB/bin/kb.py capture <id> \
  --title "One sentence, a claim not a topic" \
  --type pitfall --domain backend \
  --project <slug> \
  --tags "locking, queues" --stack "php, mysql"
```

`capture` writes `pending/<id>.md` with full front matter and the type's required
sections left empty. Fill the body. Then:

- `kb.py pending` — list drafts, with `(body not filled)` marks
- `kb.py promote <id>` — publish into `entries/`, reindex; gate on `lint` after
- `kb.py promote <id> --discard` — drop it

`lint` does not scan `pending/` — drafts are drafts, not knowledge. An entry becomes
knowledge the moment it passes lint inside `entries/`.

## Promotion — project lesson to global knowledge

All of these must hold before a project lesson is generalized into a shared entry:

- reusable beyond its project
- verified, or confirmed a second time
- leaks nothing confidential or project-specific
- does not depend on conditions the reader cannot see — those go in `When not to use`
- does not duplicate an existing entry
- its limitations are written down

Generalize the wording, keep traceability (`projects` names where it was proven,
`related` links a project-specific variant), and leave project-only detail in the
profile. See CONVENTIONS.md § Promotion.

## The report

One line at the end of the turn, only when something happened:

- `KB: saved backend-xyz — <one clause>`
- `KB: updated <id> — bumped verified_on, added this project`
- `KB: draft <id> in pending/ — needs your call`
- `KB: <id> already covered this — used it in the plan`

No knowledge event → say nothing about the KB.

## Default mode: manual

Fresh installs default to **manual**: every capture is Level B — everything waits in
`pending/` for a command. Say "auto" to enable Level A for the session, and "manual
only" to switch back. Either way the end-of-task review still runs; the only thing
that changes is who approves the write.
