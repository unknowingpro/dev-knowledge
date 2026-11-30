---
id: backend-lock-across-network-call
type: pitfall
title: A database lock held across a network call wedges the queue silently
domain: backend
tags: [locking, queues, workers, timeouts, observability]
stack: [php, mysql]
verified_on: 2026-12-01
confidence: verified
status: active
origin: open
projects: [example-project]
related: []
---

## Symptom

A job finishes its local work, hands off to a network call — an upload, a webhook, an
API request — and then nothing: no error, no timeout, no log line. The worker process
sits at 0 % CPU and the queue stops. The tell: repeating the operation eventually
times out with a message naming the lock, and that message is what makes it diagnosable.

## Root cause

The lock — a `GET_LOCK`, an advisory lock, a row lock — wraps the network call, so it
can be held longer than its own acquisition timeout. With a single worker a partial
stall becomes a total one: the whole queue stops for everyone.

## Fix

Keep the critical section to the local, fast part. Encrypt, stage, and write under
the lock; release it before the network call. If two operations must serialise per
resource, key the lock on that resource and let unrelated work proceed.

## How to spot it early

- A worker at **0 % CPU with no error** is a wait, not a crash — look for locks
  before logs.
- Never hold any lock, advisory or row-level, across an HTTP call; grep the critical
  sections for the client in use.
- Name locks so the timeout message states its own cause.
