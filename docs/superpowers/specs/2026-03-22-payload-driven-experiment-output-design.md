# Payload-Driven Experiment Output Design

**Date:** 2026-03-22  
**Status:** Draft for implementation  
**Scope:** P1 follow-up slice — make experiment payloads shape compare output and expose compare entry from workbench

## Goal

Upgrade the first experiment compare slice from “compare-ready but synthetic” to “compare-ready and meaningfully shaped by the requested experiment payload,” while also making compare reachable from the workbench rather than only the operation page.

## Problem

The current code already guarantees that an experiment run can:

- create an experiment branch,
- materialize branch-scoped compare-pack data,
- expose compare through the operation page,
- return `compare_ready=true` in the normal path.

However, two important gaps remain:

1. `materialize_experiment_compare_pack()` currently writes fixed synthetic outputs and does not actually use the contents of `experiment_payload` to derive branch-specific results.
2. The compare entrypoint is still operationally narrow: workbench does not expose compare links for experiment branches, so compare is not yet a natural event-analysis surface.

## In scope

- make compare-pack generation deterministic but payload-driven
- support first-slice experiment payload influence through the existing request fields:
  - `branch_probability_overrides`
  - `actor_overrides`
  - `group_state_overrides`
- add a workbench compare entry for eligible experiment branches
- keep compare API/page contract intact

## Out of scope

- full economic simulation engine
- advice generation for experiment branches
- multiple experiment branch compare matrix
- experiment creation UI
- branch-tree editing UX
- new compare dimensions beyond group reactions, pricing state, market impacts

## Product behavior

For this slice, experiment outputs do not need to be “fully realistic,” but they must stop being hard-coded placeholders.

The user should be able to run an experiment and observe that:

- the compare page still becomes ready,
- the experiment side values reflect the requested payload in a deterministic way,
- the workbench exposes a direct compare link for that experiment branch.

## Payload interpretation rules

The first slice uses conservative, deterministic rules instead of a full simulation engine.

### Baseline rule

The experiment output generation starts from the requested `base_version_id` and the target branch identity.

### Override interpretation

#### 1. `group_state_overrides`

If a group-state override explicitly names a group and provides a replacement state/stance, that should take precedence for matching compare-pack rows.

This is the highest-signal way for a user to say “make this actor/group react differently,” so it should override the synthetic defaults directly.

#### 2. `actor_overrides`

Actor overrides should influence textual rationale / impact summaries and, when present, shift default stance wording toward a clearly altered reaction mode.

The first slice does not need actor-specific structural modeling; it only needs to ensure actor overrides visibly affect the experiment-side output.

#### 3. `branch_probability_overrides`

Probability overrides should influence numeric output intensity.

The simplest valid interpretation is:

- higher requested probability → higher squeeze / volatility / heat scores
- lower requested probability → lower intensity values

This keeps the branch probability meaningful without inventing a full scenario engine.

## Output derivation strategy

The compare-pack materializer should derive three branch-scoped outputs from a small deterministic ruleset.

### Group reactions

Derive from:

- requested group-state override if present
- otherwise from a payload-sensitive default stance map

Expected outcome:

- stance and group state visibly differ from baseline when payload changes
- rationale/evidence summary mention the type of intervention applied

### Pricing state

Derive from:

- branch probability intensity
- optional group-state override severity

Expected outcome:

- pricing `state` and risk scores vary in a bounded, deterministic way
- the branch never returns a random value unrelated to payload

### Market impacts

Derive from:

- pricing intensity
- optional actor/group override emphasis

Expected outcome:

- at least one stable market-impact row exists
- `heat_score` changes with payload intensity
- rationale/driver strings reflect the payload class that changed the branch

## API and web contract stability

The compare API and compare page contract should remain unchanged for this slice.

This is important because the previous slice already established that surface and the problem now is output quality and reachability, not transport shape.

## Workbench compare entry

The current workbench already renders the branch tree but treats `children` as opaque in the DAL/web layer.

This slice should:

- normalize branch tree children recursively in the workbench DAL,
- expose enough branch metadata in the workbench view model to identify experiment branches,
- render compare links for experiment branches that have an associated `base_version_id` in `trigger_conditions.experiment`.

The compare URL should use the existing route helper and point to the branch-specific compare page.

## Testing strategy

### Worker tests

Add tests proving:

- different payloads produce different compare-pack outputs
- `group_state_overrides` can alter experiment-side group state/stance
- probability changes alter pricing/heat intensity

### Web tests

Add tests proving:

- workbench DAL normalizes branch children recursively
- workbench page renders compare links for experiment branches with compare context

### Regression constraint

The existing compare API/page tests must remain green without changing their external contract expectations.

## Acceptance criteria

This slice is complete when:

1. Experiment compare-pack generation is visibly influenced by `experiment_payload` rather than fixed hard-coded outputs.
2. Changing payload intensity or overrides changes experiment-side compare output deterministically.
3. The compare API contract is unchanged.
4. The workbench page exposes compare links for eligible experiment branches.
5. Existing compare, operation, and worker regression tests still pass.

## Deferred work

- true domain simulation of macro/portfolio/geopolitical interventions
- experiment-specific advice generation
- compare ranking/scoring
- multi-branch experiment matrix
- experiment authoring UI
