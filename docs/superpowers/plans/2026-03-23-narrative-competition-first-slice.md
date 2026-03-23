# Narrative Competition First Slice Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expose version-scoped narrative clusters through the API and render them on the event workbench.

**Architecture:** Keep the first narrative slice read-only. Use the existing `NarrativeCluster` model, add a dedicated narratives query route, extend the workbench read contract, and render a simple server-rendered narrative panel on the workbench.

**Tech Stack:** FastAPI, SQLAlchemy async, Next.js App Router, TypeScript, Vitest, pytest

---

### Task 1: Add narrative cluster API route

**Files:**
- Modify: `services/api/app/contracts.py`
- Modify: `services/api/app/application/core_records.py`
- Modify: `services/api/app/api/routes/analysis.py`
- Modify: `services/api/tests/test_analysis_queries_api.py`

- [ ] **Step 1: Write the failing API tests**
Add coverage proving:
- `GET /api/v1/events/{event_id}/narratives` returns seeded narrative clusters
- workbench responses include narrative data when clusters exist

- [ ] **Step 2: Run test to verify it fails**
Run: `python3 -m pytest tests/test_analysis_queries_api.py -q`
Expected: FAIL because the route/contract does not exist yet.

- [ ] **Step 3: Write minimal implementation**
Add narrative contracts, query logic, route wiring, and workbench aggregation.

- [ ] **Step 4: Run test to verify it passes**
Run the same pytest command and expect PASS.

### Task 2: Extend workbench DAL and page for narrative competition

**Files:**
- Modify: `apps/web/src/server/dal/workbench.ts`
- Modify: `apps/web/src/server/dal/workbench.test.ts`
- Modify: `apps/web/src/app/events/[eventId]/workbench/page.tsx`
- Modify: `apps/web/src/app/events/[eventId]/workbench/page.test.tsx`

- [ ] **Step 1: Write the failing web tests**
Add tests proving the workbench DAL normalizes `narratives` and the page renders a `Narrative competition` panel.

- [ ] **Step 2: Run tests to verify failure**
Run:
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/workbench.test.ts`
- `corepack pnpm --dir apps/web exec vitest run src/app/events/[eventId]/workbench/page.test.tsx`

- [ ] **Step 3: Write minimal implementation**
Normalize narrative clusters and render a simple panel in the workbench page.

- [ ] **Step 4: Run tests to verify pass**
Run the same Vitest commands and expect PASS.

### Task 3: Closeout verification

- [ ] **Step 1: Run focused regression verification**
Run:
- `python3 -m pytest tests/test_analysis_queries_api.py -q`
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/workbench.test.ts src/app/events/[eventId]/workbench/page.test.tsx`
- `corepack pnpm --dir apps/web typecheck`

- [ ] **Step 2: Manual QA**
Show one seeded narrative cluster via the narratives API and the workbench page output that renders it.
