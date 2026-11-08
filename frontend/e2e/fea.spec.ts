import { expect, test } from "@playwright/test";

// Finite-element analysis, convergence and load-driven sizing (stream A).

test("FEA: suggested supports on a bracket, solve, stress results and legend", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  await page.getByRole("button", { name: "Suggest" }).click();
  await page.getByRole("button", { name: "Run analysis" }).click();
  const results = page.getByTestId("fea-results");
  await expect(results).toBeVisible({ timeout: 90_000 });
  await expect(results.getByText("Safety factor")).toBeVisible();
  await expect(results.getByText(/reactions -?0\.0 \/ -?0\.0 \/ 50\.0 N/)).toBeVisible();  // equilibrium
  await expect(page.getByText("von Mises stress")).toBeVisible();  // legend over the viewport
  // changing the design invalidates the result
  await page.getByRole("button", { name: "Params" }).click();
  const thick = page.locator("div.grid", { has: page.getByText("Thickness", { exact: true }) }).locator("input").first();
  await thick.fill("5");
  await thick.press("Enter");
  await expect(page.getByText("v2", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  await expect(page.getByText(/design changed since this analysis/)).toBeVisible();
});

test("FEA: self-weight as a body force, and a streamed mesh-convergence check", async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  await page.getByRole("button", { name: "Suggest" }).click();
  await page.getByTestId("fea-gravity").check();
  await page.getByRole("button", { name: "Run analysis" }).click();
  await expect(page.getByText(/incl\. weight 0\.1\d+ N/)).toBeVisible({ timeout: 90_000 });  // ≈ 11 g of PLA
  await expect(page.getByText(/Includes the part's own weight/)).toBeVisible();
  const conv = page.getByTestId("fea-convergence");
  await conv.getByRole("button", { name: "Check" }).click();
  await expect(conv.getByRole("button", { name: /[12]\/3 meshes/ })).toBeVisible({ timeout: 60_000 });  // rows stream in
  await expect(conv).toContainText(/Normal → fine mesh: p99 stress changes [\d.]+ %/, { timeout: 120_000 });
  await expect(conv.locator("tbody tr")).toHaveCount(3);
});

test("plain-language load check runs FEA and answers in the chat", async ({ page }) => {
  test.setTimeout(150_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  const box = page.getByPlaceholder(/Describe a change/);
  await box.fill("Will it hold 5 kg on the shelf?");
  await box.press("Enter");
  await expect(page.getByTestId("fea-results")).toBeVisible({ timeout: 120_000 });
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await expect(page.getByText(/safety factor \d+\.\d\d against PETG's tensile strength/)).toBeVisible();
  await expect(page.getByText(/under 49 N \(≈ 5\.0 kg\)/)).toBeVisible();
  await expect(page.getByText("FEA · gmsh + scikit-fem")).toBeVisible();
});

test("sizing from plain language: lightest bracket for 5 kg at SF 2, saved as a new version", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  const box = page.getByPlaceholder(/Describe a change/);
  await box.fill("Make it as light as possible while still holding 5 kg with a safety factor of 2");
  await box.press("Enter");
  // the search streams in: runs appear (and the trade-off chart draws) before it finishes
  await expect(page.getByTestId("opt-live")).toContainText(/[2-9] FEA runs so far/, { timeout: 120_000 });
  await expect(page.getByTestId("opt-live").getByTestId("opt-chart")).toBeVisible();
  await expect(page.getByTestId("opt-result")).toBeVisible({ timeout: 200_000 });
  await expect(page.getByTestId("opt-result").getByTestId("opt-chart")).toBeVisible();
  await expect(page.getByTestId("opt-result")).toContainText(/Thickness 4 → 2\.\d mm/);
  await expect(page.getByText("v2", { exact: true })).toBeVisible();
  await expect(page.getByTestId("fea-results")).toBeVisible({ timeout: 90_000 });
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await expect(page.getByText(/finite-element runs:/)).toBeVisible();
});
