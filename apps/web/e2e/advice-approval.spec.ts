// @ts-nocheck

const isVitest = Boolean(process.env.VITEST);

if (isVitest) {
  const { describe, it } = require("vitest");

  describe("advice-approval.spec", () => {
    it.skip("runs only in the Playwright harness", () => {});
  });
} else {
  const { test, expect } = require("@playwright/test");
  const { createHmac } = require("node:crypto");

  const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? process.env.BASE_URL ?? "http://127.0.0.1:3000";
  const workspaceId = process.env.DEMO_WORKSPACE_ID ?? "00000000-0000-0000-0000-000000000001";
  const sessionSecret = process.env.AUTH_SESSION_SECRET ?? "local-session-secret";

  test.use({ baseURL });

  async function seedSession(page, roles, userId) {
    await page.context().clearCookies();
    const sessionPayload = JSON.stringify({
      user_id: userId,
      workspace_id: workspaceId,
      roles,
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

  test("lets a reviewer approve advice and updates the visible review state", async ({ page }) => {
    await seedSession(page, ["risk_manager"], "reviewer@example.com");
    await openWorkbenchFromLiveEvents(page);

    await expect(page.getByText("Current review status")).toBeVisible();
    await page.getByRole("button", { name: "Approve" }).click();
    await expect(page.getByText("approved")).toBeVisible();
  });

  test("does not expose approval controls to an unauthorized researcher", async ({ page }) => {
    await seedSession(page, ["researcher"], "outsider@example.com");
    await openWorkbenchFromLiveEvents(page);

    await expect(page.getByRole("button", { name: "Approve" })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Reject" })).toHaveCount(0);
    await expect(page.getByText("Current recommendations")).toBeVisible();
  });
}
