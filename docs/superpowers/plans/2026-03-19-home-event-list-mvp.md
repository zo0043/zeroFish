# Home Event List MVP Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a homepage that displays live events from the existing API and remains usable when no events or API data are available.

**Architecture:** The web homepage stays server-rendered. A focused DAL function fetches `GET /api/v1/events`, normalizes the contract payload into a homepage model, and the page renders that model with explicit populated and empty/error states.

**Tech Stack:** Next.js App Router, TypeScript, Vitest, FastAPI contract types via `@zerofish/contracts`

---

### Task 1: Add failing DAL tests

**Files:**
- Create: `apps/web/src/server/dal/events.test.ts`
- Test: `apps/web/src/server/dal/events.ts`

- [ ] **Step 1: Write the failing test**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Write minimal DAL implementation**
- [ ] **Step 4: Run DAL tests to verify they pass**
- [ ] **Step 5: Commit**

### Task 2: Add failing homepage rendering tests

**Files:**
- Create: `apps/web/src/app/page.test.tsx`
- Modify: `apps/web/src/app/page.tsx`
- Modify: `apps/web/src/styles/globals.css`
- Modify: `apps/web/package.json`

- [ ] **Step 1: Write the failing test**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Write minimal homepage implementation**
- [ ] **Step 4: Run homepage tests to verify they pass**
- [ ] **Step 5: Commit**

### Task 3: Run verification

**Files:**
- Modify: `apps/web/src/app/page.tsx`
- Modify: `apps/web/src/server/dal/events.ts`
- Modify: `apps/web/src/styles/globals.css`

- [ ] **Step 1: Run `npx --yes corepack@0.34.1 pnpm web:test`**
- [ ] **Step 2: Run `npx --yes corepack@0.34.1 pnpm web:typecheck`**
- [ ] **Step 3: Review `git diff --stat`**
- [ ] **Step 4: Commit the final MVP slice**
