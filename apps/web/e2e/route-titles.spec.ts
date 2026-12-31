// @ts-nocheck

const isVitest = Boolean(process.env.VITEST);

if (isVitest) {
  const { describe, it } = require("vitest");

  describe("route-titles.spec", () => {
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

  async function seedSession(page, roles = ["risk_manager"], userId = "reviewer@example.com") {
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

  test("sets unique document titles across static and dynamic zeroFish routes", async ({ page }) => {
    await seedSession(page);

    // 1. Home route
    await page.goto("/");
    await expect(page).toHaveTitle("Live event workbench | zeroFish");

    // 2. Event creation route
    await page.getByRole("link", { name: "Create event" }).click();
    await expect(page).toHaveURL(/\/events\/new$/);
    await expect(page).toHaveTitle("Create live event | zeroFish");

    // Return home and open first event dashboard
    await page.getByRole("link", { name: "Back to live events" }).click();
    await expect(page).toHaveTitle("Live event workbench | zeroFish");

    const firstEventLink = page.locator('a[href^="/events/"]:not([href="/events/new"])').first();
    await expect(firstEventLink).toBeVisible();
    await firstEventLink.click();

    // 3. Event dashboard route
    await expect(page).toHaveURL(/\/events\/[^/]+$/);
    const eventUrl = new URL(page.url());
    const eventId = eventUrl.pathname.split("/")[2];
    const dashboardHeading = (await page.locator("h1").textContent())?.trim() ?? "";
    expect(dashboardHeading.length).toBeGreaterThan(0);
    await expect(page).toHaveTitle(`${dashboardHeading} | zeroFish`);

    // 4. Event workbench route
    await page.getByRole("link", { name: "Open workbench" }).click();
    await expect(page).toHaveURL(/\/events\/[^/]+\/workbench$/);
    const branchHeading = (await page.locator("h1").textContent())?.trim() ?? "";
    expect(branchHeading.length).toBeGreaterThan(0);
    await expect(page).toHaveTitle(`${branchHeading} | Event workbench | zeroFish`);

    // 5. Experiment compare route (use compare link if present, otherwise verify fallback title)
    const compareLink = page.locator('a[href*="/compare?"]').first();
    if ((await compareLink.count()) > 0) {
      await compareLink.click();
      await expect(page).toHaveURL(/\/events\/[^/]+\/compare\?/);
      const compareHeading = (await page.locator("h1").textContent())?.trim() ?? "";
      await expect(page).toHaveTitle(`${compareHeading} | Experiment comparison | zeroFish`);
    } else {
      await page.goto(`/events/${eventId}/compare`);
      await expect(page).toHaveTitle("Experiment comparison | zeroFish");
    }

    // 6. Event audit route
    await page.goto(`/events/${eventId}/audit`);
    await expect(page).toHaveTitle(`${eventId} | Event audit trail | zeroFish`);

    // 7. Operation status route
    if (operationId) {
      await page.goto(`/operations/${operationId}`);
      await expect(page).toHaveTitle(/\| Operation status \| zeroFish$/);
    } else {
      await page.goto("/operations/00000000-0000-0000-0000-000000000000");
      await expect(page).toHaveTitle("Operation status | zeroFish");
    }

    // 8. Unauthorized route
    await page.goto("/unauthorized");
    await expect(page).toHaveTitle("Access denied | zeroFish");
  });

  test("uses Access denied title on protected dynamic routes when unauthenticated", async ({ page }) => {
    await page.context().clearCookies();

    await page.goto("/events/11111111-1111-1111-1111-111111111111");
    await expect(page).toHaveTitle("Access denied | zeroFish");

    await page.goto("/events/11111111-1111-1111-1111-111111111111/audit");
    await expect(page).toHaveTitle("Access denied | zeroFish");

    await page.goto("/operations/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    await expect(page).toHaveTitle("Access denied | zeroFish");
  });
}
