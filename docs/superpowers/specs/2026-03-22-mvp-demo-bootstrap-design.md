# MVP Demo Bootstrap Design

**Date:** 2026-03-22  
**Status:** Draft for implementation  
**Scope:** Fresh-run MVP usability slice

## Goal

Make a fresh local bootstrap materially closer to a runnable MVP by ensuring the repo can produce one demo-ready event after bootstrap and by aligning smoke/demo docs with the current event-creation contract.

## Problem

The repo already has documented startup commands and smoke/demo scripts, but today:

- `bootstrap` seeds group templates only
- a fresh database may have no event to open in dashboard/workbench
- smoke scripts still treat missing events as a hard failure path
- some docs still assume older create-event constraints

This makes the MVP feel less runnable than the code actually is.

## In scope

- add an idempotent `seed_demo_event.py` script in `services/api/scripts`
- invoke it from `just bootstrap` after migrations and group-template seeding
- document the same fallback sequence in `README.md`
- align `scripts/load/api-smoke.sh`, `scripts/load/workbench-read.sh`, and `scripts/e2e/demo-flow.md` with the current no-initial-evidence event-creation contract

## Out of scope

- browser login UI
- full demo data pack beyond one minimal event
- production deployment changes
- broader P1 feature work

## Design

The new seed script should be idempotent and operate directly on the database using API-side models/session.

It should create, when absent:

- one demo event in the configured demo workspace
- one initial event version
- one base branch
- minimal supporting analysis rows sufficient for dashboard/workbench reads to return usable data
- refreshed dashboard/workbench projections for that event/version

The script should not create multiple demo events on repeated runs; it should reuse the same slug and print whether it created or reused the event.

## Acceptance criteria

This slice is complete when:

1. `just bootstrap` leaves a fresh database with at least one demo event usable by dashboard/workbench flows.
2. `api-smoke.sh` and `workbench-read.sh` no longer fail purely because no event exists after bootstrap.
3. `README.md` and `scripts/e2e/demo-flow.md` describe the current bootstrap/demo path accurately.
4. The implementation is idempotent and safe to rerun.
