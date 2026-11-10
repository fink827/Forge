import { expect, test } from "@playwright/test";

// Part families from plain language (new families add their tests here).

test("custom part: shell from plain language, measured wall, feature highlight", async ({ page }) => {
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Make a 60 x 40 x 20 mm block, hollow with 2 mm walls");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible();
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText(/Shell wall \(feature 1\)/)).toBeVisible();
  // measured ray-cast wall agrees with the requested 2 mm shell
  await expect(page.getByText("Min wall (ray-cast)").locator("..")).toContainText(/2\.0\d mm|1\.9\d mm/);
  await page.getByRole("button", { name: "Features" }).click();
  await page.locator('[data-feature="1. shell"]').click();
  await expect(page.getByText(/^Feature:/)).toBeVisible();
});

test("timing pulley from plain language; bearing housing restyled via parameters", async ({ page }) => {
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Make a 20-tooth GT2 pulley for a 6 mm belt with a 5 mm D-shaft bore and two M3 set screws.");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible();
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText(/OD Ø12\.224 mm/).first()).toBeVisible();
  await expect(page.getByText("Groove profile is community-measured")).toBeVisible();
  // purchased hardware inferred from the design appears in the in-app BOM
  await page.getByRole("button", { name: "Make" }).click();
  await expect(page.getByText(/GT2 2 mm timing belt, 6 mm wide/)).toBeVisible();
  await expect(page.getByText("Set screw (tap Ø2.5)")).toBeVisible();

  await page.getByRole("button", { name: "New Design" }).click();
  await page.getByText("Bearing Housing", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  const style = page.locator("div.grid", { has: page.getByText("Style", { exact: true }) }).locator("select");
  await style.selectOption("pillow_block");
  await expect(page.getByText("v2", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Features" }).click();
  await expect(page.locator('[data-feature="Base slots"]')).toBeVisible();
});

test("real ISO thread: bolt from plain language, thread feature highlight, simplified drawing note", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Make an M8 x 30 hex bolt.");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText(/Tensile stress area/).first()).toBeVisible();
  await expect(page.getByText(/ISO 68-1 basic profile/)).toBeVisible();
  await page.getByRole("button", { name: "Features" }).click();
  await expect(page.locator('[data-feature="Thread"]')).toBeVisible();
  await page.getByRole("button", { name: "Make" }).click();
  await expect(page.getByText(/ISO 6410 convention/)).toBeVisible({ timeout: 30_000 });
});

test("belt drive: whole-tooth belt, solved centre distance, motion preview at the right ratio", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText(/closed loops come in whole teeth/)).toBeVisible();
  await page.getByRole("button", { name: "Play motion" }).click();
  await expect(page.getByTestId("motion-rpm")).toHaveText(/Driver pulley 30 rpm · Driven pulley 10 rpm/);
  await expect(page.getByRole("button", { name: "Pause motion" })).toBeVisible();
});

test("assembly: motor mount from plain language, measured mates, exploded view, and a deliberate clash", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Make a NEMA 17 motor mount assembly with a 4 mm plate and an 8 mm output shaft 60 mm long.");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByTestId("assembly-interference")).toContainText("No two parts overlap: 36 pairs");
  const mates = page.getByTestId("assembly-mates").locator("tbody tr");
  await expect(mates).toHaveCount(17);
  await expect(page.getByTestId("assembly-mates").getByText("✓")).toHaveCount(17);
  await expect(page.getByTestId("assembly-mates")).toContainText("Ø5.000 in Ø5.150: 0.150 mm diametral clearance");
  await expect(page.getByText("4 × ISO 4762 M3×8").first()).toBeVisible();  // the screws FORGE picked
  // exploded view: the slider is there for an assembly and moves
  const explode = page.getByTestId("explode-slider");
  await explode.fill("1");
  await expect(explode).toHaveValue("1");
  await explode.fill("0");
  // the BOM counts the purchased screws together and lists the motor once
  await page.getByRole("button", { name: "Make" }).click();
  await expect(page.getByText("ISO 4762 M3×8 socket head cap screw")).toBeVisible();
  await expect(page.getByText(/NEMA 17 stepper motor/)).toBeVisible();
  // a screw that is too long runs into the motor: found, measured and failed
  await page.getByRole("button", { name: "Params" }).click();
  const len = page.locator("div.grid", { has: page.getByText("Motor screw length", { exact: true }) }).locator("input").first();
  await len.fill("12");
  await len.press("Enter");
  await expect(page.getByText("v2", { exact: true })).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByTestId("assembly-interference")).toContainText("4 overlaps between parts");
  await expect(page.getByTestId("assembly-interference")).toContainText("Motor × Screw 1: 24.41 mm³");
  await expect(page.getByText(/the screw bottoms out before it clamps/)).toBeVisible();
});
