# Payload-Driven Experiment Output Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make experiment payloads deterministically shape compare-pack outputs and add compare entrypoints to the event workbench.

**Architecture:** Keep compare API/page contracts stable. Upgrade worker compare-pack generation to derive output from existing experiment payload fields, and upgrade the workbench web layer to normalize branch-tree children and surface compare links for eligible experiment branches.

**Tech Stack:** FastAPI, SQLAlchemy async, Temporal workflows/activities, Next.js App Router, TypeScript, Vitest, pytest

---

### Task 1: Make compare-pack generation payload-driven

**Files:**
- Modify: `services/workflow-worker/app/activities/experiments.py`
- Modify: `services/workflow-worker/tests/test_activity_foundations.py`

- [ ] **Step 1: Write the failing tests**

Add tests proving:
- `group_state_overrides` changes experiment branch group state/stance
- changing probability overrides changes pricing/heat intensity

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_activity_foundations.py -q`
Expected: FAIL because compare-pack output is currently fixed synthetic data.

- [ ] **Step 3: Write minimal implementation**

Update compare-pack derivation so it reads the existing payload fields and deterministically affects:
- group reaction rows
- pricing state
- market impact rows

- [ ] **Step 4: Run test to verify it passes**

Run the same pytest command and expect PASS.

- [ ] **Step 5: Commit**

```bash
git add services/workflow-worker/app/activities/experiments.py services/workflow-worker/tests/test_activity_foundations.py
git commit -m "feat(worker): derive compare packs from experiment payloads"
```

### Task 2: Expose compare entrypoints from workbench branch tree

**Files:**
- Modify: `apps/web/src/server/dal/workbench.ts`
- Modify: `apps/web/src/server/dal/workbench.test.ts`
- Modify: `apps/web/src/app/events/[eventId]/workbench/page.tsx`
- Modify: `apps/web/src/app/events/[eventId]/workbench/page.test.tsx`

- [ ] **Step 1: Write the failing tests**

Add tests proving:
- branch tree children are normalized recursively
- eligible experiment branches render compare links from the workbench page

- [ ] **Step 2: Run tests to verify failure**

Run:
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/workbench.test.ts`
- `corepack pnpm --dir apps/web exec vitest run src/app/events/[eventId]/workbench/page.test.tsx`

Expected: FAIL because workbench children are opaque and no compare link exists.

- [ ] **Step 3: Write minimal implementation**

Normalize branch children into a typed workbench view model and render compare links for branches whose experiment metadata contains `base_version_id`.

- [ ] **Step 4: Run tests to verify pass**

Run the same Vitest commands and expect PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/server/dal/workbench.ts apps/web/src/server/dal/workbench.test.ts apps/web/src/app/events/[eventId]/workbench/page.tsx apps/web/src/app/events/[eventId]/workbench/page.test.tsx
git commit -m "feat(web): add compare links to workbench branches"
```

### Task 3: Closeout verification

**Files:**
- Modify: `services/api/tests/test_experiment_api.py` (only if compare-related payload expectations need adjustment)

- [ ] **Step 1: Run focused regression verification**

Run:
- `python3 -m pytest tests/test_activity_foundations.py tests/test_experiment_api.py -q`
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/workbench.test.ts src/app/events/[eventId]/workbench/page.test.tsx src/server/dal/compare.test.ts src/app/events/[eventId]/compare/page.test.tsx`
- `corepack pnpm --dir apps/web typecheck`

- [ ] **Step 2: Manual QA**

Run a real experiment payload smoke and show that:
- payload changes experiment-side output
- workbench can link into compare

- [ ] **Step 3: Commit**

Commit any final regression-only adjustments needed by the slice.
