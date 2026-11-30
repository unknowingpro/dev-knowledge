---
id: data-keyset-pagination
type: pattern
title: Keyset pagination that cannot skip or repeat rows
domain: data
tags: [pagination, sql, cursors, api]
stack: [sql]
verified_on: 2026-12-01
confidence: verified
status: active
origin: open
projects: [example-project]
related: []
---

## When to use

A list endpoint over a table that grows while people page through it — catalogues,
audit logs, feeds. Offset pagination drifts as soon as a row is inserted or deleted
above the current page.

## Structure

1. The keyset predicate matches the `ORDER BY` **exactly**, tiebreaker included:

   ```sql
   WHERE (key < :last_key) OR (key = :last_key AND id < :last_id)
   ORDER BY key DESC, id DESC
   ```

2. Every `ORDER BY` ends in a unique column (`id`) — two rows can never share a
   position.
3. `LIMIT per_page + 1`: the extra row proves another page exists. Emit `next_cursor`
   only when it came back; the last page returns `null`.
4. The cursor carries the **sort column and direction** with the key — a stale cursor
   from a different sort is dropped and the client restarts.
5. Sort column and direction come from **whitelisted constants**, never the request.

## Anti-patterns

- `LIMIT x OFFSET y` on a table being written to.
- A cursor holding only the key — switching sort silently paginates the wrong column.
- Counting rows to decide whether a next page exists — the second query keyset
  pagination exists to avoid.

## When not to use

A small or static table, or a UI that genuinely needs "page 7 of 40" with a stable
count. Keyset cannot jump to an arbitrary page.
