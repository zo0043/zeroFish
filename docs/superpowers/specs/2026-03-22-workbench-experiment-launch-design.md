# Workbench Experiment Launch Design

**Date:** 2026-03-22  
**Status:** Draft for implementation  
**Scope:** P1 follow-up slice — close the workbench compare seam and add a minimal workbench-side experiment launch flow

## Goal

Make the event workbench the natural operator home for experiment work by:

1. closing the backend seam that exposes compare metadata on workbench branches, and
2. adding the smallest possible “Run experiment” launch path from the workbench to the existing experiment API.

## Problem

The current compare stack is almost useful end-to-end, but two gaps remain:

- the workbench web layer now expects branch-level compare metadata, while the backend workbench contract/read-model still does not emit it
- the user can consume compare results, but there is no natural web-side launch path for creating a new experiment from the workbench itself

This leaves compare partially reachable and experiment creation still API/operation-centric.

## In scope

- add `compare_context` to workbench branch tree nodes
- populate that context for experiment branches from persisted branch metadata
- add a minimal experiment-launch DAL + server action for `POST /api/v1/events/{eventId}/experiments`
- add a lightweight workbench form/button that launches an experiment from the current workbench version
- redirect successful experiment requests to `/operations/[operationId]`

## Out of scope

- arbitrary parent-branch selection
- rich experiment composer UI
- multi-branch launch workflows
- actor/group override builders in the browser
- compare ranking/scoring or advice generation

## Product behavior

The workbench page will expose two experiment-related behaviors:

1. existing experiment branches in the branch tree gain stable compare links through backend-provided `compare_context`
2. a minimal “Run experiment” action lets a user launch a new experiment from the current workbench version and current primary branch assumptions, then redirects to the operation page

The launch form should be intentionally small:

- experiment name
- optional probability for the current primary branch

No branch picker and no advanced override builder in this slice.

## Backend design

### Workbench contract seam

`BranchTreeNode` must grow an optional `compare_context` object with:

- `branch_id`
- `version_id`

This field should be `null` for non-experiment branches and present for experiment branches whose metadata includes a stable `base_version_id`.

### Workbench read-model population

When building the branch tree for the workbench:

- inspect `trigger_conditions.experiment`
- if `base_version_id` exists, populate `compare_context` for that branch
- keep the rest of the branch tree shape unchanged

This is a read-model augmentation only; no schema migration is needed.

### Experiment launch API usage

The slice should reuse the existing `POST /api/v1/events/{event_id}/experiments` endpoint exactly as-is.

The workbench launch path must submit:

- `base_version_id`: current workbench `versionId`
- `name`: required user input
- `branch_probability_overrides`: optional single override for the current primary branch only

This matches real backend behavior today, because experiment creation still resolves the parent branch implicitly from the current primary branch.

## Web design

### New DAL

Add a server-only DAL for launching experiments, following the same shape as `create-event.ts`:

- resolve session
- send idempotent POST
- normalize accepted response
- return `{ operationId, eventId, error }`

### Workbench action surface

The workbench page should include a small launch card visible only for users with `modifyBranch` permission.

The form should:

- require experiment name
- optionally collect a probability override for the current primary branch
- submit through a server action
- redirect to `/operations/{operationId}` on success

### Error handling

If workbench is unavailable or the current version is missing, the action must not guess a version.

The launch control should render a disabled/unavailable state instead of silently falling back.

## Testing strategy

### Backend

Add tests proving workbench branch tree nodes expose `compare_context` only for eligible experiment branches.

### Web

Add tests for:

- workbench DAL recursive branch tree normalization with compare context
- experiment launch DAL payload shape and idempotency header
- workbench page launch form visibility based on `modifyBranch`
- redirect behavior to operation page after accepted launch

## Acceptance criteria

This slice is complete when:

1. Workbench branch tree API responses can carry `compare_context` for experiment branches.
2. The workbench page renders compare links from backend-provided compare metadata.
3. A user with branch-modification permission can launch an experiment from the workbench.
4. The launch request uses the current workbench `versionId` and at most one primary-branch probability override.
5. A successful launch redirects to the operation page.

## Deferred work

- branch picker
- advanced override builder UI
- multi-experiment launch queue
- experiment templates or saved presets
