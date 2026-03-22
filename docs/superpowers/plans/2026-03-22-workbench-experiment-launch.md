# Workbench Experiment Launch Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the workbench compare metadata seam and add a minimal workbench-side experiment launch flow that redirects into the existing operation page.

**Architecture:** Reuse the existing experiment API, compare page, and operation detail flow. Extend the workbench branch tree contract with optional compare metadata, then add a thin launch DAL and a small workbench form that submits the current version plus a minimal payload.

**Tech Stack:** FastAPI, SQLAlchemy async, Next.js App Router, TypeScript, Vitest, pytest

---

### Task 1: Add workbench compare metadata to the backend branch tree

**Files:**
- Modify: `services/api/app/contracts.py`
- Modify: `services/api/app/read_models/workbench.py`
- Modify: `services/api/tests/test_analysis_queries_api.py`

- [ ] **Step 1: Write the failing API test**

Add coverage proving workbench branch tree nodes expose `compare_context` for experiment branches with `base_version_id`, and `null` for base branches.

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/test_analysis_queries_api.py -q`
Expected: FAIL because `BranchTreeNode` does not currently include compare metadata.

- [ ] **Step 3: Write minimal implementation**

Extend the branch tree contract and workbench read-model builder to emit optional `compare_context` from `trigger_conditions.experiment.base_version_id`.

- [ ] **Step 4: Run test to verify it passes**

Run the same pytest command and expect PASS.

### Task 2: Add a minimal experiment launch DAL

**Files:**
- Create: `apps/web/src/server/dal/create-experiment.ts`
- Create: `apps/web/src/server/dal/create-experiment.test.ts`

- [ ] **Step 1: Write the failing DAL tests**

Add tests proving the DAL:
- submits `base_version_id`
- optionally includes one primary-branch probability override
- sends an idempotency key
- returns a page-friendly error when launch fails

- [ ] **Step 2: Run tests to verify failure**

Run: `corepack pnpm --dir apps/web exec vitest run src/server/dal/create-experiment.test.ts`
Expected: FAIL because the DAL does not exist yet.

- [ ] **Step 3: Write minimal implementation**

Implement a thin server DAL that posts to `/api/v1/events/{eventId}/experiments`.

- [ ] **Step 4: Run tests to verify pass**

Run the same Vitest command and expect PASS.

### Task 3: Add workbench-side launch UI and redirect behavior

**Files:**
- Modify: `apps/web/src/app/events/[eventId]/workbench/page.tsx`
- Modify: `apps/web/src/app/events/[eventId]/workbench/page.test.tsx`
- Modify: `apps/web/src/server/auth/permissions.ts` only if a helper is needed and does not already exist

- [ ] **Step 1: Write the failing page tests**

Add coverage proving:
- users with `modifyBranch` see the launch form
- users without `modifyBranch` do not
- successful submission redirects to `/operations/[operationId]`

- [ ] **Step 2: Run tests to verify failure**

Run: `corepack pnpm --dir apps/web exec vitest run src/app/events/[eventId]/workbench/page.test.tsx`
Expected: FAIL because launch UI and redirect behavior do not exist yet.

- [ ] **Step 3: Write minimal implementation**

Render a small launch form on the workbench using the current `versionId` and current primary branch id. Submit through a server action and redirect to the operation page.

- [ ] **Step 4: Run tests to verify pass**

Run the same Vitest command and expect PASS.

### Task 4: Closeout verification

**Files:**
- Modify: `scripts/e2e/demo-flow.md`

- [ ] **Step 1: Run focused regression verification**

Run:
- `python3 -m pytest tests/test_analysis_queries_api.py tests/test_experiment_api.py -q`
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/create-experiment.test.ts src/server/dal/workbench.test.ts src/app/events/[eventId]/workbench/page.test.tsx src/server/dal/compare.test.ts src/app/events/[eventId]/compare/page.test.tsx`
- `corepack pnpm --dir apps/web typecheck`

- [ ] **Step 2: Manual QA**

Execute a workbench-side experiment launch smoke path and show:
- the request payload shape
- the accepted operation id
- the resulting compare reachability context

- [ ] **Step 3: Update demo flow**

Document the workbench-side experiment launch and compare path in `scripts/e2e/demo-flow.md`.
