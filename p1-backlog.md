# P1 backlog handoff

## Why these items stay in P1

These follow-up items extend the product beyond the closed P0 contract. They should not be pulled back into P0 closeout work.

## Backlog items

### Historical event learning framework

- Build a repeatable way to ingest, index, and learn from historical events instead of focusing only on live and manually replayed event flows.

### Deep counterfactual experiments

- Extend replay support into richer experiment branches, compare multiple intervention paths, and present experiment-specific review outputs.

### Cross-event invariant discovery

- Add analysis that searches for recurring signals and structural patterns across multiple events, not only within one event workbench.

### Dynamic calibration and bias learning

- Add feedback loops that calibrate model confidence, branch probabilities, and advice quality over time using observed outcomes.

### Enhanced portfolio risk mapping

- Extend portfolio impact mapping beyond the current P0 read surfaces so operators can inspect richer cross-asset and cross-scenario exposure relationships.

## Platform follow-up that should stay out of P0

- Replace the staging reference compose baseline with image-based deployment assets.
- Wire a project-local Playwright runner in `apps/web`.
- Add a Node 20 pinned local toolchain story so web build verification is reproducible outside CI.
