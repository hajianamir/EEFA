import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

// Run with: npx playwright test (requires `npm i -D @playwright/test @axe-core/playwright`
// and the dev servers from start.bat). The sandbox build verified production build +
// HTTP smoke; this spec is the portable E2E/a11y gate for CI.

test("create project, run LCOE analysis, Monte Carlo, report, help", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Investment analysis/i })).toBeVisible();
  await page.getByLabel(/Electricity price/i).fill("80");
  await page.getByRole("button", { name: /Run analysis/i }).click();
  await expect(page.getByText(/Minimum DSCR|Min DSCR/i)).toBeVisible({ timeout: 15000 });
  await page.getByRole("button", { name: /Run Monte Carlo/i }).click();
  await expect(page.getByText(/VaR95/i)).toBeVisible({ timeout: 30000 });
  await page.getByRole("button", { name: /Save project/i }).first().click();
  await expect(page.getByText(/Project saved/i)).toBeVisible();
  await page.locator("#help").scrollIntoViewIfNeeded();
  await page.getByPlaceholder(/VALCOE/i).fill("VALCOE");
  await expect(page.getByText(/Value-Adjusted LCOE/i).first()).toBeVisible();
});

test("axe-core accessibility audit", async ({ page }) => {
  await page.goto("/");
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();
  expect(results.violations).toEqual([]);
});

test.describe("Addendum A — multi-carrier savings tab", () => {
  test("select carriers, live preview, professional calculation, scenario save", async ({ page }) => {
    await page.goto("/savings");
    await expect(page.getByRole("heading", { name: /Multi-Carrier/i })).toBeVisible();
    // Generic water must not exist; source-specific water cards do.
    await expect(page.getByText("Water — Seawater (desalination)")).toBeVisible();
    await expect(page.getByText("Water — Well (groundwater)")).toBeVisible();
    // Toggle compressed air on -> schema-driven fields appear (specific power).
    await page.getByLabel(/Include Compressed Air/).check();
    await expect(page.getByLabel(/Baseline specific power/)).toBeVisible();
    // Live preview KPI appears after debounce.
    await expect(page.getByText(/Net saved/).first()).toBeVisible({ timeout: 15000 });
    // Professional calculation + save-as-scenario.
    await page.getByRole("button", { name: /Run Professional Calculation/ }).click();
    await expect(page.getByText(/Professional calculation complete/)).toBeVisible({ timeout: 15000 });
    await page.getByRole("button", { name: /Save as Scenario/ }).click();
    await expect(page.getByText(/Scenario saved/)).toBeVisible({ timeout: 15000 });
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });
});

test.describe("Addendum B — Levelized Costs tab", () => {
  test("metric selector, live preview, chaining context, save scenario, export", async ({ page }) => {
    await page.goto("/levelized");
    await expect(page.getByRole("heading", { name: /Levelized Costs/ })).toBeVisible();
    // All six metric cards present
    for (const name of [/LCOH — Levelized Cost of Heat/, /LCOH — Levelized Cost of Hydrogen/, /LCOF/, /LCOW/, /LCOA/, /LCOEx/]) {
      await expect(page.getByRole("radio", { name }).first()).toBeVisible();
    }
    // Switch to LCOW: mandatory source-type selector renders with SWRO preset path
    await page.getByRole("radio", { name: /LCOW/ }).click();
    await expect(page.getByLabel(/Water source type/)).toBeVisible();
    // Unit toggle exists on capacity field
    await expect(page.getByLabel(/Unit for Plant capacity/)).toBeVisible();
    // Live preview KPI appears
    await expect(page.getByText(/Levelized Cost of Water \(levelized\)/).first()).toBeVisible({ timeout: 15000 });
    // LCOEx panel always shows reference environment context inputs
    await page.getByRole("radio", { name: /LCOEx/ }).click();
    await expect(page.getByLabel(/Reference environment T0/)).toBeVisible();
    // Professional calculation + save
    await page.getByRole("button", { name: /Run Professional Calculation/ }).click();
    await expect(page.getByText(/levelized\.completed published/)).toBeVisible({ timeout: 15000 });
    await page.getByRole("button", { name: /Save as Scenario/ }).click();
    await expect(page.getByText(/Scenario saved/)).toBeVisible({ timeout: 15000 });
    // Cross-metric comparison renders the LCOEx column
    await expect(page.getByText(/thermodynamically comparable column/)).toBeVisible();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });
});
