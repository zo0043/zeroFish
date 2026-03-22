# Compare Delta Summary Design

**Date:** 2026-03-22  
**Status:** Draft for implementation  
**Scope:** P1 follow-up slice — add a delta-summary layer to the existing compare page

## Goal

Make the compare page answer “what changed?” directly, without requiring the operator to manually scan two columns of raw data.

## In scope

- add a delta-summary section to the existing compare page
- derive summary items entirely from existing compare payload fields already returned by the current compare API
- highlight:
  - changed group-reaction stances
  - pricing-state change
  - strongest heat-score delta

## Out of scope

- compare API contract changes
- backend scoring/ranking
- advice comparison
- richer experiment platform work

## Design

The summary is a pure web-layer derivation.

The compare DAL should normalize enough information for the page to compute summary entries without re-querying or changing API shape. The page should then render a compact `Delta summary` panel ahead of the raw side-by-side sections.

Summary generation rules:

1. If any group’s `T1D` stance differs between baseline and experiment, emit one item per changed group.
2. If pricing state label differs, emit one pricing item.
3. If market impacts exist on both sides, emit one item for the asset with the largest absolute heat-score change.
4. If no differences are found, render an explicit “No material delta detected yet.” message.
5. If compare is not ready, do not render summary items; keep the existing empty-state behavior.

## Acceptance criteria

This slice is complete when:

1. The compare page renders a `Delta summary` section for ready comparisons.
2. Group stance changes, pricing-state changes, and top heat-score delta are summarized when present.
3. The compare API contract is unchanged.
4. Existing raw side-by-side compare sections still render.
5. Tests prove summary text is derived from real compare payload values.
