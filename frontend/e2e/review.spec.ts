import { expect, test } from "@playwright/test";

// Design review: fixes for warnings and failures, each confirmed on the rebuilt part
// (backend/forge/review.py). Real backend, real CAD kernel, no mocks.

test("design review: a thin-walled enclosure is fixed in one click, and the rebuilt part's checks are shown before → after", async ({ page }) => {
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("an enclosure 80 x 50 x 30 mm with 1 mm walls");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 30_000 });

  // the chat tab says so without being asked, and the Analysis tab carries the count
  await expect(page.getByTestId("review-strip")).toContainText("2 checks need attention: 1 can be fixed now");
  await expect(page.getByTestId("review-badge")).toHaveText("2");
  await page.getByTestId("strip-review").click();

  const card = page.getByTestId("review-card");
  await expect(card.getByTestId("review-summary")).toHaveText("2 checks need attention: 1 can be fixed now, 1 is a measurement taken again after a fix.");
  await expect(card.getByTestId("fix-wall")).toContainText("Wall thickness 1 → 1.6 mm");          // the exact change, before anything is applied
  await expect(card.getByTestId("nofix-wall_raycast")).toContainText("Measured again after every fix");
  await expect(page.getByTestId("check-wall")).toHaveAttribute("data-status", "fail");
  await expect(page.getByTestId("check-wall_raycast")).toContainText("min 1.00 mm");

  await card.getByTestId("fix-all").click();
  const last = page.getByTestId("review-last");
  await expect(last).toBeVisible({ timeout: 60_000 });
  await expect(last).toContainText("→ v2");
  await expect(last).toContainText("Wall thickness 1 → 1.6 mm");
  const rows = last.getByTestId("fix-table");
  await expect(rows).toContainText(/Wall thickness\s*fail\s*pass/);
  await expect(rows).toContainText(/Measured minimum wall \(ray-cast\)\s*warn\s*pass/);
  await expect(rows).toContainText("min 1.60 mm");                                               // read from the rebuilt part
  await expect(card.getByTestId("review-summary")).toHaveText("No warnings or failures are left.");
  await expect(page.getByTestId("review-badge")).toHaveCount(0);
  await expect(page.getByTestId("check-wall")).toHaveAttribute("data-status", "pass");
  await expect(page.getByTestId("check-wall_raycast")).toHaveAttribute("data-status", "pass");

  // the fix is an ordinary version: in the parameters, in Design History, in the chat, and undoable
  await page.getByRole("button", { name: "Params" }).click();
  await expect(page.locator('input[title^="Side wall thickness"]')).toHaveValue("1.6");
  await page.getByRole("button", { name: "Assistant" }).click();
  await expect(page.getByText(/Design review changed Wall thickness 1 → 1\.6 mm .* The part was rebuilt and every check run again: 2 now pass/)).toBeVisible();
  await expect(page.getByText("Design review · rules, verified by rebuild")).toBeVisible();        // not labelled as an interpreter
  await expect(page.getByTestId("review-strip")).toHaveCount(0);
  await page.getByRole("button", { name: /Design History/ }).click();
  await expect(page.getByText("Design review: Wall thickness 1 → 1.6 mm")).toBeVisible();
  await page.getByRole("button", { name: "Undo" }).click();
  await expect(page.getByTestId("review-strip")).toContainText("2 checks need attention", { timeout: 30_000 });
});

test("design review: “fix the warnings” in the chat reshapes a wheel; a fix that changes a fit is left as the user's call", async ({ page }) => {
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("a 65 mm wheel, 15 mm wide, with an 11 mm round bore and a 1.5 mm web");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("review-strip")).toContainText("3 checks need attention: 3 can be fixed now");
  const edit = page.getByPlaceholder(/Describe a change/);
  await edit.fill("fix the warnings");
  await edit.press("Enter");
  await expect(page.getByText("→ v2")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(/Design review changed Hub diameter 14 → 15\.1 mm .*Web thickness 1\.5 → 2 mm .*Web position center → flush .*3 now pass/)).toBeVisible();
  await expect(page.getByText("No warnings or failures are left.")).toBeVisible();
  await expect(page.getByTestId("review-strip")).toHaveCount(0);
  await page.getByRole("button", { name: "Params" }).click();
  await expect(page.locator('input[title^="Outer diameter of the central hub"]')).toHaveValue("15.1");

  // a bracket too narrow for its holes: both cures change how it fits, so nothing is applied for the user
  await page.getByRole("button", { name: "New Design" }).click();
  await prompt.fill("a bracket 12 mm wide with 4.3 mm holes");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByTestId("review-strip")).toContainText("1 check needs attention");
  await expect(page.getByTestId("strip-fix")).toHaveCount(0);
  await page.getByTestId("strip-review").click();
  const card = page.getByTestId("review-card");
  await expect(card.getByTestId("review-summary")).toHaveText("1 check needs attention: 1 needs your decision.");
  await expect(card.getByTestId("fix-all")).toHaveCount(0);
  await expect(card.getByTestId("fix-edge_dist")).toContainText("Width 12 → 15.1 mm");
  await expect(card.getByTestId("fix-edge_dist")).toContainText("Hole Ø 4.3 → 3.4 mm");
  await expect(card.getByTestId("fix-edge_dist").getByText("your call")).toHaveCount(2);
  await card.getByTestId("fix-edge_dist-0").click();                                             // the user decides: wider
  await expect(page.getByTestId("review-last")).toContainText("→ v2", { timeout: 60_000 });
  await expect(page.getByTestId("review-last")).toContainText(/Hole-to-side-edge distance\s*warn\s*pass/);
  await expect(card.getByTestId("review-summary")).toHaveText("No warnings or failures are left.");

  // with a warning present, the Analysis tab's count takes no room: the six labels still fit the 340 px panel
  await page.getByRole("button", { name: "Undo" }).click();
  await expect(page.getByTestId("review-badge")).toHaveText("1", { timeout: 30_000 });
  await page.setViewportSize({ width: 1100, height: 900 });
  const clipped = await page.evaluate(() => ["Assistant", "Params", "Features", "Analysis", "FEA", "Make"].filter((l) => {
    const b = document.querySelector<HTMLButtonElement>(`aside button[aria-label="${l}"]`)!;
    const span = b.querySelector("span")!;
    const r = b.getBoundingClientRect(), panel = b.closest("aside")!.getBoundingClientRect();
    return b.scrollWidth > b.clientWidth || span.scrollWidth > Math.ceil(span.getBoundingClientRect().width) || r.left < panel.left - 0.5 || r.right > panel.right + 0.5;
  }));
  expect(clipped).toEqual([]);
});
