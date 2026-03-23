# Experiment Advice Output Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate branch-scoped advice for experiment runs and surface/review it from the compare page.

**Architecture:** Extend the worker compare-pack materialization step to also create experiment advice rows. Extend branch-aware advice reads and compare-side payload normalization, then render experiment advice on the compare page using existing review UI and review endpoints.

**Tech Stack:** FastAPI, SQLAlchemy async, Temporal workflows/activities, Next.js App Router, TypeScript, Vitest, pytest

---

### Task 1: Generate branch-scoped advice in experiment materialization

**Files:**
- Modify: `services/workflow-worker/app/activities/experiments.py`
- Modify: `services/workflow-worker/tests/test_activity_foundations.py`

- [ ] **Step 1: Write the failing worker tests**

Add tests proving experiment output materialization creates branch-scoped `AdviceCardRecord` rows and ties them to the experiment branch.

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_activity_foundations.py -q`
Expected: FAIL because experiment materialization does not yet create advice.

- [ ] **Step 3: Write minimal implementation**

Generate one or more deterministic experiment advice cards during compare-pack materialization.

- [ ] **Step 4: Run test to verify it passes**

Run the same pytest command and expect PASS.

### Task 2: Make compare advice branch-aware and expose it in the compare API

**Files:**
- Modify: `services/api/app/contracts.py`
- Modify: `services/api/app/application/core_records.py`
- Modify: `services/api/tests/test_analysis_queries_api.py`

- [ ] **Step 1: Write the failing API tests**

Add tests proving compare responses now include experiment-side advice and that branch-aware advice reads respect branch context.

- [ ] **Step 2: Run tests to verify failure**

Run: `python3 -m pytest tests/test_analysis_queries_api.py -q`
Expected: FAIL because compare side payloads do not yet include advice.

- [ ] **Step 3: Write minimal implementation**

Extend compare-side assembly to fetch branch-aware advice and return it in the compare payload.

- [ ] **Step 4: Run tests to verify pass**

Run the same pytest command and expect PASS.

### Task 3: Render and review experiment advice on the compare page

**Files:**
- Modify: `apps/web/src/server/dal/compare.ts`
- Modify: `apps/web/src/server/dal/compare.test.ts`
- Modify: `apps/web/src/app/events/[eventId]/compare/page.tsx`
- Modify: `apps/web/src/app/events/[eventId]/compare/page.test.tsx`

- [ ] **Step 1: Write the failing web tests**

Add tests proving the compare page renders experiment advice cards and keeps the existing review controls working.

- [ ] **Step 2: Run tests to verify failure**

Run:
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/compare.test.ts`
- `corepack pnpm --dir apps/web exec vitest run src/app/events/[eventId]/compare/page.test.tsx`

Expected: FAIL because compare DAL/page do not yet expose advice.

- [ ] **Step 3: Write minimal implementation**

Normalize compare-side advice and render experiment advice with the existing `AdviceApprovalPanelClient`.

- [ ] **Step 4: Run tests to verify pass**

Run the same Vitest commands and expect PASS.

### Task 4: Closeout verification

- [ ] **Step 1: Run focused regression verification**

Run:
- `python3 -m pytest tests/test_activity_foundations.py tests/test_analysis_queries_api.py tests/api/test_advice_review.py -q`
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/compare.test.ts src/app/events/[eventId]/compare/page.test.tsx`
- `corepack pnpm --dir apps/web typecheck`

- [ ] **Step 2: Manual QA**

Show that an experiment run results in experiment-side advice visible on compare, and that review actions still work on that advice.
