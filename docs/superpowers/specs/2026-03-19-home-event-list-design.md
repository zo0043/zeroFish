# Home Event List MVP Design

**Goal:** Replace the placeholder web homepage with a live event list backed by `GET /api/v1/events`, while preserving a usable empty/error state for early MVP demos.

**Scope:**
- Use the existing API contract and backend event listing route.
- Add a minimal server-side DAL in `apps/web`.
- Render the homepage from live API data.
- Cover the data path and page rendering with automated tests.

**Approach:**
- Keep backend changes minimal. The current `list_events` route already supports pagination and empty results, so this slice focuses on the web application consuming that API correctly.
- Fetch data in a server-side DAL using `NEXT_PUBLIC_API_BASE_URL` and map the API response into a small homepage view model.
- Render a homepage that supports three states: populated list, empty list, and API unavailable.

**Components:**
- `apps/web/src/server/dal/events.ts`: fetch and normalize homepage event data.
- `apps/web/src/app/page.tsx`: server component that calls the DAL and renders the homepage.
- `apps/web/src/styles/globals.css`: homepage list/card styling.
- `apps/web/src/app/page.test.tsx`: page rendering tests.
- `apps/web/src/server/dal/events.test.ts`: DAL tests.

**Error Handling:**
- If the API call fails or returns a non-OK response, the homepage still renders with an explanatory empty/error state instead of throwing.

**Testing:**
- DAL tests verify successful normalization and graceful API failure handling.
- Page tests verify populated and empty/error rendering states.
