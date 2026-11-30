# Confidential projects

Some projects are client work or under NDA. The knowledge is still worth keeping — the
*lesson* is not confidential, the *identity* is.

**When unsure whether a project is confidential, treat it as if it were.** An alias
costs one line. A leaked client name cannot be undone.

## Three layers of protection

1. **`denylist.txt`** — the hard gate. Every term in it is a `lint` error anywhere in the
   base, front matter and body alike. Put client names, product code names, internal
   hosts and company domains here. It is the only place in the base that reveals what it
   is protecting, so do not ship it to a shared drive.
2. **`origin: confidential`** — turns on the strict checks. Emails, IPs and internal
   hostnames become lint errors rather than warnings, and the profile slug must be
   opaque.
3. **The scrub checklist below** — the layer a regex cannot do: judgement about what a
   sentence reveals even when no pattern fires.

## Opaque slugs

- Confidential projects use `proj-<something>`; lint enforces the shape.
- `projects/<slug>.md` is the profile. `slug`, `display` and every `projects` field in
  entries use the alias only.
- No mapping from alias to real name anywhere in the base. It lives in the user's head
  and in that project's own non-KB records.
- **No `local_path`.** A path like `~/Downloads/acme-app` names the client. That is what
  the marker is for:

```bash
printf '%s' "$PWD" | shasum -a 1 | cut -c1-8
```

Store it as `marker: 4f1c9a2e`. The next session runs the same command and matches. It
identifies the project and reveals nothing. If it does not match, ask the user which
profile applies.

## Scrub checklist — run before saving, not after

| Leak | Replace with |
|---|---|
| client, brand or product name, company domain | "the client", "the product", `example.com` |
| subdomain, internal host, staging URL | "the staging host" |
| database, table, bucket, queue names | the generic role: "the orders table" |
| customer names, emails, user ids, sample rows | remove entirely — never a real value |
| API keys, tokens, webhook secrets, cert fingerprints | remove entirely |
| absolute paths containing the name | the project-relative path |
| commit hashes and PR numbers of a private repo | the date, and "the fix commit" |
| screenshots | do not attach; describe what was on screen |

Check every code snippet too. One hard-coded hostname defeats the whole exercise, and
`Snippet` blocks are exactly where people paste a real config.

## What is still worth writing

Plenty. Confidentiality constrains the identity, not the lesson:

- A library that beat another, with measured numbers.
- A framework trap, its cause and the fix.
- An architecture decision and the constraint that forced it.
- A Docker or deploy shape that finally worked.

All of it is portable with the names stripped, and it is exactly the knowledge the base
exists for.

## Before the base ever leaves this machine

If it is pushed to a remote, moved to a shared drive, or attached to a message:

```bash
cd ~/Documents/dev-knowledge
python3 bin/kb.py lint
grep -rniE "acme|clientname|\.internal|api[_-]?key|secret|token|password" entries projects
```

Lint must pass and the grep must come back empty. The grep is a sanity check, not a
guarantee: read the hits, do not just count them.
