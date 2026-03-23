# Narrative Competition First Slice Design

**Date:** 2026-03-23  
**Status:** Draft for implementation  
**Scope:** P1 first narrative-competition slice — expose narrative clusters in API and workbench

## Goal

Deliver the first visible narrative-competition capability by exposing structured narrative clusters for an event version and showing them on the workbench.

## Why this slice

The product docs require the system to distinguish original event impact from narrative amplification and counter-narratives, but the current codebase already only has the `NarrativeCluster` persistence model. There is no read API, no DAL, and no UI surface for users to consume it.

The safest first slice is therefore a read-only one:

- branchless / version-scoped narrative cluster retrieval
- workbench display
- no new ingestion or social-media pipeline

## In scope

- add a narrative cluster response contract
- add `GET /api/v1/events/{event_id}/narratives`
- include narrative clusters in the workbench read path
- render a `Narrative competition` panel in the workbench

## Out of scope

- narrative ingestion pipeline
- cross-platform propagation modeling
- KOL graph analysis
- automatic narrative extraction from evidence
- compare-page narrative delta

## Product behavior

For a given event version, the user should be able to see a list of narrative clusters that distinguish:

- fact-driven clusters
- dominant narrative clusters
- counter-narrative clusters

Each cluster should show:

- label
- kind
- prominence score
- velocity score
- source diversity score
- noise risk flag

## Architecture choice

### Why read-only first

The repo already contains the table/model for `NarrativeCluster`, but not the generation path. Exposing the read path first is the smallest productful step and prepares the contract/UI for later narrative generation work.

### Why version-scoped rather than branch-scoped

The current `NarrativeCluster` model is version-scoped, not branch-scoped. This first slice should respect the existing model rather than introducing branch semantics prematurely.

## Backend design

### New contract

Add a dedicated narrative cluster response contract with fields directly reflecting the existing model.

### New route

Add `GET /api/v1/events/{event_id}/narratives` under the analysis/event query surface.

Expected behavior:

- event + optional version_id input
- returns `items: []` when none exist, not 404
- preserves existing auth boundary for event read access

### Workbench aggregation

Extend the workbench DTO/read path to include `narratives` as an additional read-only section. This is acceptable in the first slice because narratives are version-scoped and small.

## Web design

### DAL

Extend the workbench DAL normalization to map `narratives` into a workbench view model.

### UI

Add a new panel on the workbench page titled `Narrative competition`.

Panel content:

- one card per cluster
- display label, cluster kind, scores, and risk flag

No client-side interactivity is required in this first slice.

## Testing strategy

### Backend

Add API tests for:

- narratives route returns seeded clusters
- workbench route includes narratives when available

### Web

Add DAL and page tests for:

- narrative normalization
- workbench narrative panel rendering

## Acceptance criteria

This slice is complete when:

1. The API exposes narrative clusters for an event version.
2. The workbench DTO includes narratives.
3. The workbench page renders a narrative competition panel.
4. Empty narratives are represented as an empty list, not a broken page.

## Deferred work

- automatic cluster generation
- propagation speed modeling
- KOL amplification
- platform migration
- compare-page narrative deltas
