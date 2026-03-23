# P0 demo flow

This flow is the current reproducible P0 operator path. It matches the routes, seeded identities, and API surfaces that exist in the repo today.

## Preconditions

- Copy `.env.example` to `.env`.
- Start the dependency baseline with `just staging-up`, or `docker compose -f infra/docker/docker-compose.yml up -d` if `just` is unavailable.
- Run `just bootstrap` when `corepack` and `just` are installed.
- Start the app processes with the canonical commands from the repo root:
  - API: `cd services/api && uvicorn app.main:app --reload`
  - worker: `cd services/workflow-worker && python -m app.main`
  - web: `corepack pnpm --dir apps/web dev`
- Seed or preserve a reviewer session that matches the current contract:
  - `user_id`: `reviewer@example.com`
  - `workspace_id`: `00000000-0000-0000-0000-000000000001`
  - `workspace_slug`: `ws_demo`
  - `roles`: `risk_manager`

## Flow

1. Create an event through `POST /api/v1/events` with an `Idempotency-Key` header.
   - If you used `just bootstrap`, you may reuse the seeded `P0 Demo Event` instead of creating a fresh event.
   - Minimal request body:
      ```json
       {
         "title": "P0 demo event",
         "kind": "policy"
       }
      ```
    - Record the returned `event_id`, `operation_id`, and `workflow_id`.
    - Initial evidence is optional in the current repo state; attach evidence later in the flow if needed.

2. Wait for intake to settle.
   - Poll `GET /api/v1/operations/{operation_id}` until the operation moves out of `accepted` or `running`, or note that the worker path is not advancing in the current environment.
   - The accepted async chain name remains `request -> dispatch -> worker -> projection -> UI`.

3. Open the dashboard at `/events/{eventId}`.
   - Confirm the page heading is `Event dashboard`.
   - Confirm the page links onward to the workbench.

4. Open the workbench at `/events/{eventId}/workbench`.
   - Confirm the page shows `Reaction grid`, `Pricing state`, `Market impact priorities`, and `Current recommendations`.
   - If the reviewer session is active, confirm `Approve` and `Reject` controls are visible.
   - If branch modification is allowed, confirm the page also shows a `Run experiment` control.

5. Launch a minimal experiment from the workbench.
   - Submit an experiment name and optionally adjust the primary branch probability.
   - Confirm the UI redirects to `/operations/{operationId}` after the request is accepted.
   - Record the resulting experiment `operation_id`.

6. Attach evidence and trigger replay.
   - Use `POST /api/v1/events/{event_id}/evidence` with `trigger_replay: true` and at least one `manual_entries` item.
   - Example body:
     ```json
     {
       "manual_entries": [
         {
           "source_type": "manual_input",
           "source_name": "demo-note",
           "title": "Operator note",
           "content": "Replay triggered during the P0 closeout demo."
         }
       ],
       "trigger_replay": true
     }
     ```
   - Record the replay `operation_id` from the accepted response.

7. Review operation progress.
   - Open `/operations/{operationId}` for the replay or experiment operation.
   - Confirm the page shows `Workflow linkage`, `Continue the workflow`, and the operation metadata.
   - For experiment operations, confirm the page links onward to compare when branch context is available.
   - If no stable operation id is available from the UI alone, use the API response value. That matches the current repo contract and the existing e2e assumption.

8. Open compare from the operation or workbench path.
   - Confirm the compare page renders baseline vs experiment branch data.
   - Confirm the comparison reflects the experiment payload rather than a fixed default branch output.

9. Approve advice.
   - Return to `/events/{eventId}/workbench`.
   - Use the `Approve` control as `reviewer@example.com` in `ws_demo`.
   - Confirm the visible review state changes to `approved`.

10. Review audit output.
   - Open `/events/{eventId}/audit`.
   - Confirm the page shows `Version references` and `Action log`.
   - Look for the latest approval or evidence-related audit entry and record the correlation id if one is present.

## Notes for this repo state

- The current Playwright specs seed the `zf_session` cookie directly. There is no browser login UI in the tracked P0 flow.
- The audit path is permission-gated. The outsider session should land on the unauthorized boundary instead of seeing audit content.
- The local harness used for this task still has known tooling gaps, so the closeout report should distinguish repo-complete artifacts from environment-complete demo execution.
