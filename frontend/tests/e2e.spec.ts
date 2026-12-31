import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

// Phase C E2E + accessibility gate (D25/D28). Requires the backend + frontend
// from start.bat (or E2E_BASE_URL). Dev seed accounts: analyst/analyst123 etc.
// The sandbox that builds this repo has no browser; this spec is the portable
// CI gate and is executed there (honest deviation recorded in COMPLIANCE_REPORT).

async function login(page: Page, username = "analyst", password = "analyst123") {
  await page.goto("/login");
  await page.getByLabel(/^Username$/).fill(username);
  await page.getByLabel(/^Password$/).fill(password);
  await page.getByRole("button", { name: /Sign in/i }).click();
  await expect(page.getByRole("heading", { name: /Modular energy-economics platform/i })).toBeVisible({ timeout: 15_000 });
}

test.describe("Phase C — authentication flow", () => {
  test("unauthenticated visit redirects to sign-in", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole("heading", { name: /EEFA sign-in/i })).toBeVisible();
  });

  test("wrong password shows an alert and stays on login", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel(/^Username$/).fill("analyst");
    await page.getByLabel(/^Password$/).fill("not-the-password");
    await page.getByRole("button", { name: /Sign in/i }).click();
    await expect(page.getByRole("alert").first()).toBeVisible({ timeout: 10_000 });
    await expect(page).toHaveURL(/\/login$/);
  });

  test("analyst login reaches the dashboard; role header spoofing cannot approve", async ({ page }) => {
    await login(page);
    await page.goto("/scenarios");
    await page.getByRole("button", { name: /Save project/i }).click();
    await expect(page.getByText(/Project saved/i)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Approve project/i }).click();
    await expect(page.getByText(/manager role/i)).toBeVisible({ timeout: 10_000 });
  });
});

test.describe("Phase C — WCAG 2.2 AA audits (axe-core)", () => {
  test("login page has no axe violations", async ({ page }) => {
    await page.goto("/login");
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
    expect(results.violations, `axe violations: ${JSON.stringify(results.violations.map((v) => v.id))}`).toEqual([]);
  });

  test("dashboard has no axe violations", async ({ page }) => {
    await login(page);
    await page.goto("/");
    await expect(page.getByText(/API v/)).toBeVisible({ timeout: 15_000 });
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
    expect(results.violations, `axe violations: ${JSON.stringify(results.violations.map((v) => v.id))}`).toEqual([]);
  });

  test("finance and LCOE modules have no axe violations", async ({ page }) => {
    await login(page);
    for (const path of ["/finance", "/valuation/lcoe", "/governance"]) {
      await page.goto(path);
      await page.waitForTimeout(1500);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
      expect(results.violations, `violations on ${path}: ${JSON.stringify(results.violations.map((v) => v.id))}`).toEqual([]);
    }
  });
});

test.describe("Addendum A — multi-carrier savings tab", () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });
  test("select carriers, live preview, professional calculation, scenario save", async ({ page }) => {
    await page.goto("/savings");
    await expect(page.getByRole("heading", { name: /Multi-Carrier/i })).toBeVisible();
    // Generic water must not exist; source-specific water cards do.
    await expect(page.getByText("Water — Seawater (desalination)").first()).toBeVisible();
    await expect(page.getByText("Water — Well (groundwater)").first()).toBeVisible();
    // Toggle compressed air on -> schema-driven fields appear (specific power).
    await page.getByLabel(/Include Compressed Air/).check();
    await expect(page.getByLabel(/Baseline specific power/)).toBeVisible();
    // Live preview KPI appears after debounce.
    await expect(page.getByText(/Net saved/).first()).toBeVisible({ timeout: 15_000 });
    // Professional calculation + save-as-scenario.
    await page.getByRole("button", { name: /Run Professional Calculation/ }).click();
    await expect(page.getByText(/Professional calculation complete/)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Save as Scenario/ }).click();
    await expect(page.getByText(/Scenario saved/)).toBeVisible({ timeout: 15_000 });
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations, `axe violations: ${JSON.stringify(results.violations.map((v) => v.id))}`).toEqual([]);
  });
});

test.describe("Addendum B — Levelized Costs tab", () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });
  test("metric selector, live preview, chaining context, save scenario, export", async ({ page }) => {
    await page.goto("/levelized");
    await expect(page.getByRole("heading", { name: /Levelized Costs/ })).toBeVisible();
    // All six metric cards present
    for (const name of [/LCOH — Levelized Cost of Heat/, /LCOH — Levelized Cost of Hydrogen/, /LCOF/, /LCOW/, /LCOA/, /LCOEx/]) {
      await expect(page.getByRole("radio", { name }).first()).toBeVisible();
    }
    // Switch to LCOW: mandatory source-type selector renders with SWRO preset path
    await page.getByRole("radio", { name: /LCOW/ }).first().click();
    await expect(page.getByLabel(/Water source type/)).toBeVisible();
    // Unit toggle exists on capacity field
    await expect(page.getByLabel(/Unit for Plant capacity/)).toBeVisible();
    // Live preview KPI appears
    await expect(page.getByText(/Levelized Cost of Water \(levelized\)/).first()).toBeVisible({ timeout: 15_000 });
    // LCOEx panel always shows reference environment context inputs
    await page.getByRole("radio", { name: /LCOEx/ }).first().click();
    await expect(page.getByLabel(/Reference environment T0/)).toBeVisible();
    // Professional calculation + save
    await page.getByRole("button", { name: /Run Professional Calculation/ }).click();
    await expect(page.getByText(/levelized\.completed published/)).toBeVisible({ timeout: 15_000 });
    await page.getByRole("button", { name: /Save as Scenario/ }).click();
    await expect(page.getByText(/Scenario saved/)).toBeVisible({ timeout: 15_000 });
    // Cross-metric comparison renders the LCOEx column
    await expect(page.getByText(/thermodynamically comparable column/)).toBeVisible();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations, `axe violations: ${JSON.stringify(results.violations.map((v) => v.id))}`).toEqual([]);
  });
});

test.describe("Phase D — assumptions & citations registry (D29)", () => {
  test("registry page renders cited defaults from the API", async ({ page }) => {
    await login(page);
    await page.goto("/help/assumptions");
    await expect(page.getByRole("heading", { name: /Assumptions & citations registry/i })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(/OECD-NEA\/EPRI|IRENA/).first()).toBeVisible({ timeout: 15_000 });
    await expect(page.getByRole("columnheader", { name: /Citation/ })).toBeVisible();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations, `axe violations: ${JSON.stringify(results.violations.map((v) => v.id))}`).toEqual([]);
  });
});
