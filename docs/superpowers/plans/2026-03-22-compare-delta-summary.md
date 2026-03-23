# Compare Delta Summary Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a small delta-summary layer to the compare page so operators can immediately see what changed between baseline and experiment.

**Architecture:** Keep compare transport unchanged. Add summary derivation in the web compare DAL/page layer only, and verify it with focused Vitest coverage plus one manual smoke.

**Tech Stack:** Next.js App Router, TypeScript, Vitest

---

### Task 1: Add compare summary derivation to the web DAL

**Files:**
- Modify: `apps/web/src/server/dal/compare.ts`
- Modify: `apps/web/src/server/dal/compare.test.ts`

- [ ] **Step 1: Write the failing DAL tests**

Add tests proving the normalized compare view model exposes summary-ready differences for:
- changed group stance
- changed pricing state
- top heat-score delta

- [ ] **Step 2: Run test to verify it fails**

Run: `corepack pnpm --dir apps/web exec vitest run src/server/dal/compare.test.ts`
Expected: FAIL because the compare DAL does not yet derive summary information.

- [ ] **Step 3: Write minimal implementation**

Normalize the existing compare payload into a view model that includes summary items or enough summary-ready structure for the page.

- [ ] **Step 4: Run test to verify it passes**

Run the same Vitest command and expect PASS.

### Task 2: Render the delta summary in the compare page

**Files:**
- Modify: `apps/web/src/app/events/[eventId]/compare/page.tsx`
- Modify: `apps/web/src/app/events/[eventId]/compare/page.test.tsx`

- [ ] **Step 1: Write the failing page tests**

Add tests proving the compare page:
- renders `Delta summary`
- shows summary lines when differences exist
- shows a no-delta message when no summary items exist

- [ ] **Step 2: Run tests to verify failure**

Run: `corepack pnpm --dir apps/web exec vitest run src/app/events/[eventId]/compare/page.test.tsx`
Expected: FAIL because the compare page does not yet render summary output.

- [ ] **Step 3: Write minimal implementation**

Render the summary section above the existing raw compare sections.

- [ ] **Step 4: Run tests to verify pass**

Run the same Vitest command and expect PASS.

### Task 3: Closeout verification

- [ ] **Step 1: Run focused regression verification**

Run:
- `corepack pnpm --dir apps/web exec vitest run src/server/dal/compare.test.ts src/app/events/[eventId]/compare/page.test.tsx`
- `corepack pnpm --dir apps/web typecheck`

- [ ] **Step 2: Manual QA**

Run a real compare smoke and show both the summary output and the raw compare values it was derived from.
