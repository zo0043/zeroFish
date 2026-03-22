// @ts-nocheck

const isVitest = Boolean(process.env.VITEST);

if (isVitest) {
  const { describe, it } = require("vitest");

  describe("events-workbench.spec", () => {
    it.skip("runs only in the Playwright harness", () => {});
  });
} else {
  const { test, expect } = require("@playwright/test");
  const { createHmac } = require("node:crypto");

  const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? process.env.BASE_URL ?? "http://127.0.0.1:3000";
  const workspaceId = process.env.DEMO_WORKSPACE_ID ?? "00000000-0000-0000-0000-000000000001";
  const sessionSecret = process.env.AUTH_SESSION_SECRET ?? "local-session-secret";

  test.use({ baseURL });

  async function seedReviewerSession(page) {
    await page.context().clearCookies();
    const sessionPayload = JSON.stringify({
      user_id: "reviewer@example.com",
      workspace_id: workspaceId,
      roles: ["risk_manager"],
      attributes: {},
    });
    const sessionSignature = createHmac("sha256", sessionSecret).update(sessionPayload).digest("hex");
    await page.context().addCookies([
      {
        name: "zf_session",
        value: sessionPayload,
        url: baseURL,
        sameSite: "Lax",
        httpOnly: false,
        secure: baseURL.startsWith("https://"),
      },
      {
        name: "zf_session_sig",
        value: sessionSignature,
        url: baseURL,
        sameSite: "Lax",
        httpOnly: false,
        secure: baseURL.startsWith("https://"),
      },
    ]);
  }

  async function openWorkbenchFromLiveEvents(page) {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Live event workbench" })).toBeVisible();

    const firstEventLink = page.locator('a[href^="/events/"]:not([href="/events/new"])').first();
    await expect(firstEventLink).toBeVisible();
    await firstEventLink.click();

    await expect(page.getByRole("heading", { name: "Event dashboard" })).toBeVisible();
    await page.getByRole("link", { name: "Open workbench" }).click();
    await expect(page).toHaveURL(/\/events\/[^/]+\/workbench$/);
  }

  test("navigates from live events into the workbench and shows the core operator modules", async ({ page }) => {
    await seedReviewerSession(page);
    await openWorkbenchFromLiveEvents(page);

    await expect(page.getByRole("heading", { name: "Reaction grid" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Pricing state" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Market impact priorities" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Current recommendations" })).toBeVisible();
    await expect(page.getByText("Current review status")).toBeVisible();
    await expect(page.getByRole("button", { name: "Approve" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Reject" })).toBeVisible();
  });
}
