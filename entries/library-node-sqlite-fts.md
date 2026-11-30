---
id: library-node-sqlite-fts
type: library
title: node:sqlite with FTS5 is enough for a single-user service — no ORM, no native build, no server
domain: backend
tags: [sqlite, storage, dependencies, search]
stack: [node, typescript, sqlite]
versions: [node@26]
links: [https://nodejs.org/api/sqlite.html]
verified_on: 2026-12-01
confidence: verified
status: active
origin: open
projects: [example-project]
related: []
---

## What it's for

The storage layer of a small service: a real SQL database, in-process, with full-text
search, and nothing to install.

## Why chosen

A single-user service needs SQL, FTS5 and WAL and nothing else — `node:sqlite` gives
all three from the runtime. Dependency list stays empty: no ORM, no native module to
rebuild per Node major, no server to run or back up. Backup is copying a folder.

## Alternatives rejected

- **An ORM** — for a handful of tables the ORM is larger than the queries.
- **`better-sqlite3`** — a native module: a compiler in CI and a rebuild per Node
  major, for a feature the runtime already has.

## Gotchas

- **The class was renamed**: newer Node exposes `DatabaseSync` where older had
  `Database`. Import defensively:

  ```ts
  import { Database, DatabaseSync } from 'node:sqlite';
  const Db = Database ?? (DatabaseSync as typeof Database);
  ```

- WAL means three files (`-wal`, `-shm`) — copy the folder, not just the `.db`.
- It is synchronous: fine for one process; blocks the event loop on a big query.
- Enable FTS5 explicitly at table creation; present but not automatic.

## When not to use

More than one writer process, a write-heavy workload, or data on a network filesystem
— WAL locking is not reliable over a network share.
