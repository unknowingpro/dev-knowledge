# Recommendations

`entries/` is what the base knows. `recommendations/` is what it **concludes**. The second is
read in a minute and the first is not, so the second is what actually changes a decision.

## The rule that keeps it honest

Every row in `Reach for` and `Avoid` cites an entry: `| … | [[entry-id]] |`. If you cannot
cite one, the recommendation is a preference — and a preference goes in `Not decided yet`, in
this shape:

```markdown
- **Fastify vs Express for a new TypeScript service.** One project in the base uses
  Fastify and one uses Express. One project is not a recommendation.
```

That line is more useful than a confident row, because it tells the reader exactly how much
weight to give it.

## Shape

```markdown
---
domain: backend
updated: 2026-11-30
---
# Backend recommendations

<one line: what this page is for>

## Reach for
| area | pick | over | because | entry |
|---|---|---|---|---|
| <situation> | <use this> | <what people reach for instead> | <one clause> | [[entry-id]] |

## Avoid
| don't | because | entry |
|---|---|---|
| <the trap> | <the cost> | [[entry-id]] |

## External references
| what | link | why it is here |
|---|---|---|

## Not decided yet
- **<question>.** <what evidence exists, and why it is not enough.>
```

`because` is one clause. The reason lives in the entry; the table is the pointer.

## Refreshing a page

Recommendations are the part of the base that goes stale fastest, because they compress and
compression loses the conditions.

Refresh a page when:

- A new entry lands in that domain — decide whether it earns a row or contradicts one.
- An entry behind a row becomes `deprecated` or `superseded`.
- `kb.py stale` reports any entry the page cites.

Then bump the page's `updated`. Do not add a row you cannot cite, and do not delete the
`Not decided yet` section to tidy up — it is the most honest part of the page.

## Splitting a page

One page per domain, matching the eight domain names. When a page passes about twenty rows,
the domain is doing two jobs and one of them is probably a domain of its own — but that is a
schema change, not a copy-paste.

## What never goes on this page

- A secret, a client name, or an internal host. Same rules as an entry; `lint` scans these
  files too.
- A version pin without the reason. "Use just_audio 0.10.6" is not advice; "0.10.6 replaced
  `ConcatenatingAudioSource` with `setAudioSources`" is.
- A link with no line saying why it is here.
