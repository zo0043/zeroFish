# MVP Demo Bootstrap Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make a fresh bootstrap leave the repo with one demo-ready event and align the smoke/demo path with the current event-creation contract.

**Architecture:** Add one API-side idempotent seeding script and wire it into bootstrap. Keep the smoke/demo path changes narrowly focused on event availability and contract wording.

**Tech Stack:** Python 3.12, FastAPI/SQLAlchemy models, just, bash scripts, Markdown docs

---

### Task 1: Add idempotent demo event seed script

**Files:**
- Create: `services/api/scripts/seed_demo_event.py`
- Test: `services/api/tests/test_demo_seed.py`

- [ ] **Step 1: Write the failing test**
Add pytest coverage proving the seed script creates one event on first run and reuses it on second run.

- [ ] **Step 2: Run test to verify failure**
Run: `python3 -m pytest tests/test_demo_seed.py -q`
Expected: FAIL because the script does not exist yet.

- [ ] **Step 3: Write minimal implementation**
Seed one event, one version, one base branch, minimal analysis rows, and refresh projections.

- [ ] **Step 4: Run test to verify pass**
Run the same pytest command and expect PASS.

### Task 2: Wire demo seed into bootstrap and runtime contract tests

**Files:**
- Modify: `justfile`
- Modify: `README.md`
- Modify: `services/api/tests/test_runtime_contract_smoke.py`

- [ ] **Step 1: Write the failing runtime contract assertion**
Add/adjust assertions so bootstrap is expected to run the demo-event seed step.

- [ ] **Step 2: Run test to verify failure**
Run: `python3 -m pytest tests/test_runtime_contract_smoke.py -q`

- [ ] **Step 3: Write minimal implementation**
Wire the new script into `just bootstrap` and the documented fallback commands.

- [ ] **Step 4: Run test to verify pass**
Run the same pytest command and expect PASS.

### Task 3: Align smoke and demo scripts

**Files:**
- Modify: `scripts/load/api-smoke.sh`
- Modify: `scripts/load/workbench-read.sh`
- Modify: `scripts/e2e/demo-flow.md`

- [ ] **Step 1: Update smoke/demo behavior**
Make the scripts and demo flow assume a bootstrap-seeded event and current no-initial-evidence event creation contract.

- [ ] **Step 2: Run focused verification**
Run:
- `python3 -m pytest tests/test_demo_seed.py tests/test_runtime_contract_smoke.py -q`

- [ ] **Step 3: Manual QA**
Execute the seed script twice and show that it creates or reuses the same demo event idempotently.
