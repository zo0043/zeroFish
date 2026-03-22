// @ts-nocheck

const isVitest = Boolean(process.env.VITEST);

if (isVitest) {
  const { describe, it } = require("vitest");

  describe("audit-and-operation.spec", () => {
    it.skip("runs only in the Playwright harness", () => {});
  });
} else {
  const { test, expect } = require("@playwright/test");
  const { createHmac } = require("node:crypto");

  const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? process.env.BASE_URL ?? "http://127.0.0.1:3000";
  const operationId = process.env.ZEROFISH_E2E_OPERATION_ID ?? null;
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

  test("opens the event audit page and shows version references plus the action log", async ({ page }) => {
    await seedReviewerSession(page);
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "Live event workbench" })).toBeVisible();

    const firstEventLink = page.locator('a[href^="/events/"]:not([href="/events/new"])').first();
    await expect(firstEventLink).toBeVisible();
    await firstEventLink.click();

    await expect(page.getByRole("heading", { name: "Event dashboard" })).toBeVisible();
    await page.getByRole("link", { name: "Open audit trail" }).click();
    await expect(page).toHaveURL(/\/events\/[^/]+\/audit$/);
    await expect(page.getByRole("heading", { name: "Version references" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Action log" })).toBeVisible();
  });

  test("opens the operation page and shows workflow progress with next-step links", async ({ page }) => {
    test.skip(!operationId, "Set ZEROFISH_E2E_OPERATION_ID to run the seeded operation review flow.");

    await seedReviewerSession(page);
    await page.goto(`/operations/${operationId}`);

    await expect(page.getByRole("heading", { name: "Workflow linkage" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Continue the workflow" })).toBeVisible();
    await expect(page.getByText("Operation ID")).toBeVisible();
  });
}
