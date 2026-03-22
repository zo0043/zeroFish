# Experiment Advice Output Design

**Date:** 2026-03-22  
**Status:** Draft for implementation  
**Scope:** P1 next slice — generate and expose experiment-specific advice through the compare flow

## Goal

Add the first experiment-specific review output by letting experiment branches produce branch-scoped advice cards that are visible and reviewable from the compare page.

## Why this slice

The current system already supports:

- launching experiments from the workbench
- producing branch-scoped compare data
- navigating from operation to compare
- approving/rejecting advice through existing review endpoints and UI

What is still missing is a branch-specific recommendation layer for experiments. Operators can currently see differences, but they still cannot consume a concrete experiment-side recommendation.

## In scope

- generate branch-scoped `AdviceCard` rows for experiment branches
- make advice reads branch-aware for compare use
- extend compare API to return branch-specific advice on both baseline and experiment sides
- render and review experiment advice directly on the compare page using existing advice review flows

## Out of scope

- workbench branch-aware advice projection
- experiment-specific scoring/ranking
- a new standalone advice UI
- changes to the existing review endpoint semantics
- broad advice-platform redesign

## Product behavior

After a successful experiment run, the compare page should show:

- baseline compare data
- experiment compare data
- experiment-specific advice cards, with the same approve/reject review controls already used on workbench

The first slice does not need to create a rich set of recommendations. It only needs to create one or more coherent branch-scoped advice cards whose content is clearly tied to the experiment branch.

## Architecture choice

### Why compare, not workbench

The compare surface is already branch-aware and already sits on the normal experiment path. Workbench remains primary-branch-oriented in both read-model shape and user expectation.

Adding experiment advice to compare lets us ship a contained branch-specific feature without refactoring workbench projection semantics.

### Why reuse existing review infrastructure

Advice review already exists and is keyed by `advice_id`, not by page type. Reusing the existing API and client review UI keeps this slice small.

## Backend design

### Worker-side advice generation

Extend the experiment output materialization step so it also writes branch-scoped `AdviceCardRecord` rows.

The generated cards should:

- use `event_id`, `event_version_id = base_version_id`, and `branch_id = experiment branch id`
- start in `review_status = draft`
- derive title/thesis/major_risks from the existing compare-pack outcome and `experiment_payload`
- use existing advice fields only; no schema change required

The generation can remain simple and deterministic in this slice.

### Branch-aware advice reads

`list_advice` in `core_records.py` must support an optional `branch_id`.

For compare use:

- baseline side should read baseline-branch advice plus any shared advice where `branch_id IS NULL`
- experiment side should read experiment-branch advice plus any shared advice where `branch_id IS NULL`

This preserves compatibility with existing event/version-scoped advice while enabling branch-specific output.

### Compare contract changes

The compare contract should add `advice` to each side payload, not create a new endpoint.

This keeps the compare page as the single experiment-read surface.

## Web design

### Compare DAL

Extend `apps/web/src/server/dal/compare.ts` to normalize branch-side advice lists and review metadata.

### Compare page

Render experiment advice in its own section, preferably after delta summary and before raw market detail blocks. Reuse `AdviceApprovalPanelClient` for review actions.

For the first slice, baseline-side advice can be shown or omitted depending on layout pressure; experiment-side advice is the must-have.

### Review actions

Do not add new review endpoints. Reuse the existing approve/reject actions already wired for workbench advice review.

## Acceptance criteria

This slice is complete when:

1. Successful experiment runs persist at least one branch-scoped advice card.
2. `GET /events/{eventId}/compare` returns advice for the experiment side.
3. The compare page renders experiment advice cards.
4. The existing approve/reject review flow works for experiment advice cards.
5. Existing non-experiment advice review behavior remains unchanged.
