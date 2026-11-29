import { expect, test } from "@playwright/test";

// Finite-element analysis, convergence and load-driven sizing.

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
  // the answer is the fine mesh's, and says how much the normal mesh differs
  await expect(page.getByText(/From the fine mesh; the normal mesh gives \d+\.\d\d/)).toBeVisible();
  await expect(page.getByText("FEA · gmsh + scikit-fem")).toBeVisible();
});

test("sizing from plain language: lightest bracket for 5 kg at SF 2, saved as a new version", async ({ page }) => {
  test.setTimeout(420_000);  // the answer is confirmed on the fine mesh (about a minute on an idle Mac, 2–3× that here)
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
  await expect(page.getByTestId("opt-result")).toBeVisible({ timeout: 360_000 });
  await expect(page.getByTestId("opt-result").getByTestId("opt-chart")).toBeVisible();
  await expect(page.getByTestId("opt-result")).toContainText(/Thickness 4 → 2\.\d mm/);
  await expect(page.getByText("v2", { exact: true })).toBeVisible();
  await expect(page.getByTestId("fea-results")).toBeVisible({ timeout: 90_000 });
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await expect(page.getByText(/finite-element runs:/)).toBeVisible();
});

test("FEA: two load cases on a bracket, the governing one and the envelope", async ({ page }) => {
  test.setTimeout(150_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  await page.getByRole("button", { name: "Suggest" }).click();
  await page.getByTestId("fea-add-case").click();  // 25 N sideways (+Y) on the same faces
  await page.getByRole("button", { name: "Run analysis (2 load cases)" }).click();
  const table = page.getByTestId("fea-case-table");
  await expect(table).toBeVisible({ timeout: 90_000 });
  await expect(table.locator("tbody tr")).toHaveCount(3);  // two cases and the envelope
  await expect(page.getByTestId("fea-case-0")).toContainText("50 N −Z");
  await expect(page.getByTestId("fea-case-1")).toContainText("25 N +Y");
  await expect(table.getByText("governs")).toHaveCount(1);
  // the headline tiles are the governing case; its reactions balance its own load
  await expect(page.getByTestId("fea-shown-case")).toContainText("load case “50 N −Z”");
  await expect(page.getByTestId("fea-results").getByText(/reactions -?0\.0 \/ -?0\.0 \/ 50\.0 N/)).toBeVisible();
  await page.getByTestId("fea-case-1").click();
  await expect(page.getByTestId("fea-results").getByText(/reactions -?0\.0 \/ -25\.0 \/ -?0\.0 N/)).toBeVisible();
  await expect(page.getByTestId("fea-legend-case")).toHaveText("Load case: 25 N +Y");
  await page.getByTestId("fea-case-envelope").click();
  await expect(page.getByTestId("fea-legend-case")).toHaveText("Envelope of 2 load cases");
  await expect(page.getByText(/2 load cases on the same supports/)).toBeVisible();
});

test("FEA: vibration modes of a bolted bracket", async ({ page }) => {
  test.setTimeout(180_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  await page.getByTestId("fea-kind-modal").click();
  await expect(page.getByTestId("modal-support-note")).toContainText("free in space");
  await page.getByRole("button", { name: "Suggest" }).click();
  await expect(page.getByTestId("modal-support-note")).toContainText("2 fixed faces");
  await page.getByTestId("modal-run").click();
  const results = page.getByTestId("modal-results");
  await expect(results).toBeVisible({ timeout: 90_000 });
  await expect(page.getByTestId("modal-table").locator("tbody tr")).toHaveCount(6);
  const f1 = await page.getByTestId("modal-f1").innerText();
  expect(f1).toMatch(/^\d{3} Hz$/);  // a few hundred hertz for a bolted PETG bracket
  await expect(page.getByTestId("modal-legend")).toContainText(`Mode 1 · ${f1}`);
  await page.getByTestId("modal-row-3").click();
  await expect(page.getByTestId("modal-legend")).toContainText("Mode 3 ·");
  await page.getByTestId("modal-animate").uncheck();
  await expect(results).toContainText("Fixed faces are held rigidly");
});

test("FEA: a face can be put on a sliding support, and a face has one role at a time", async ({ page }) => {
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Make a 60 x 40 x 20 mm block");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  const slider = page.getByTestId("fea-pick-slider"), fixed = page.getByTestId("fea-pick-fixture");
  await expect(slider).toContainText("Sliding faces (rollers, pins)");
  await slider.click();
  await expect(page.getByText(/Click faces in the viewport to put them on sliding supports/)).toBeVisible();
  const box = (await page.locator("canvas").first().boundingBox())!;
  const mid = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
  await page.mouse.click(mid.x, mid.y);                       // the block fills the middle of the view
  await expect(slider.locator("span").last()).toHaveText("1");
  await fixed.click();
  await page.mouse.click(mid.x, mid.y);                       // the same face, now fixed instead
  await expect(fixed.locator("span").last()).toHaveText("1");
  await expect(slider.locator("span").last()).toHaveText("0");
  // generative design says it leaves sliding supports out
  await slider.click();
  await page.mouse.click(mid.x, mid.y);
  await expect(slider.locator("span").last()).toHaveText("1");
  await page.getByTestId("fea-mode-generate").click();
  await expect(page.getByTestId("gen-sliders-note")).toContainText("1 sliding support is left out");
});
