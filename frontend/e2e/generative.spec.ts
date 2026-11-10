import { expect, test } from "@playwright/test";
import fs from "node:fs";
import { orangePixels } from "./helpers";

// Generative design: a real topology-optimisation run on the default bracket (draft grid),
// watched live, verified by the separate FEA, and downloaded as STL. No mocks.

test("generative design: optimise a bracket live, verified result, STL download", async ({ page }) => {
  test.setTimeout(150_000);
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "FEA", exact: true }).click();
  await page.getByTestId("fea-mode-generate").click();
  const panel = page.getByTestId("gen-panel");
  await expect(panel.getByText(/Topology optimisation/)).toBeVisible();
  await expect(page.getByTestId("gen-run")).toBeDisabled();  // nothing to hold or load yet
  await page.waitForTimeout(800);
  expect(await orangePixels(page)).toBeLessThan(300);  // the plain part has no orange in it

  await panel.getByRole("button", { name: "Suggest" }).click();
  await expect(panel.getByText(/bolted to a wall through its 2 upright holes/i)).toBeVisible();
  await expect(page.getByTestId("gen-target-label")).toContainText("60 %");
  await page.getByTestId("gen-res-draft").click();
  await page.getByTestId("gen-run").click();

  // live: phases, iterations streaming into the chart, and a Cancel button
  await expect(page.getByTestId("gen-live")).toBeVisible();
  await expect(page.getByTestId("gen-cancel")).toBeVisible();
  await expect(page.getByTestId("gen-live").getByTestId("gen-chart")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("gen-live")).toContainText(/iteration \d+/);
  await expect(page.getByTestId("gen-live")).toContainText(/voxels of [\d.]+ mm/);

  // result: lighter, verified by the independent FEA, labelled as a mesh
  const result = page.getByTestId("gen-result");
  await expect(result).toBeVisible({ timeout: 90_000 });
  const saved = parseFloat((await page.getByTestId("gen-mass-saved").textContent()) || "0");
  expect(saved).toBeGreaterThan(25);
  expect(saved).toBeLessThan(50);  // the target was 60 % of the original mass
  const sf = parseFloat((await page.getByTestId("gen-sf").textContent()) || "0");
  expect(sf).toBeGreaterThan(0.5);
  await expect(page.getByTestId("gen-verified")).toContainText("Checked by a different solver");
  await expect(page.getByTestId("gen-verified")).toContainText("10-node quadratic tetrahedron");
  await expect(page.getByTestId("gen-notice")).toContainText("Generated mesh, not B-rep");
  await expect(page.getByTestId("gen-notice")).toContainText("no STEP");
  await expect(page.getByTestId("gen-checks")).toContainText(/watertight · 1 shell · [\d,]+ triangles/);

  // the viewport shows the generated shape (orange), and the original on request
  await page.waitForTimeout(1200);
  const shown = await orangePixels(page);
  expect(shown).toBeGreaterThan(15_000);
  await page.getByTestId("gen-view-original").click();
  await page.waitForTimeout(800);
  expect(await orangePixels(page)).toBeLessThan(shown / 10);
  await page.getByTestId("gen-view-both").click();
  await page.getByTestId("gen-stress").check();
  await expect(page.getByText("von Mises stress · verification FEA")).toBeVisible();

  // download: a real, non-empty STL that the server re-read before sending
  const [dl] = await Promise.all([page.waitForEvent("download"), page.getByTestId("gen-download-stl").click()]);
  expect(dl.suggestedFilename()).toMatch(/_generative\.stl$/);
  const file = await dl.path();
  const bytes = fs.readFileSync(file);
  expect(bytes.length).toBeGreaterThan(100_000);
  expect(bytes.readUInt32LE(80) * 50 + 84).toBe(bytes.length);  // binary STL: header + 50 bytes per triangle
  await expect(page.getByTestId("gen-export-note")).toContainText(/watertight\. Triangle mesh, not B-rep/);
});
