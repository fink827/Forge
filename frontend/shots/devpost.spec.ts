import { expect, Page, test } from "@playwright/test";
import path from "node:path";

const OUT = path.resolve(__dirname, "../../docs/screenshots");
const shot = (page: Page, name: string) => page.screenshot({ path: path.join(OUT, `${name}.png`) });

/** Let WebGL settle (env map, damping) before capturing. */
async function settle(page: Page, ms = 1500) {
  await page.waitForLoadState("networkidle");
  // hide the Next.js dev-mode badge so it doesn't appear in published images
  await page.addStyleTag({ content: "nextjs-portal{display:none!important}" });
  await page.waitForTimeout(ms);
}

async function wheelDemo(page: Page) {
  await page.goto("/");
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a recessed groove for a rubber tire.");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible();
  const edit = page.getByPlaceholder(/Describe a change/);
  await edit.fill("Make the wheel 20% wider and add traction grooves");
  await edit.press("Enter");
  await expect(page.getByText("→ v2")).toBeVisible();
  await expect(page.getByText("Z 18.00 mm")).toBeVisible();
}

test("01 landing", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("From an idea to an")).toBeVisible();
  await settle(page, 600);
  await shot(page, "01-landing");
});

test("02–05 wheel demo, analysis, drawings, compare", async ({ page }) => {
  await wheelDemo(page);
  await settle(page);
  await shot(page, "02-wheel-conversational-edit");

  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText("Min wall (ray-cast)").first()).toBeVisible();
  await page.getByTitle("Thinnest-wall locations (ray-cast)").click();
  await settle(page, 800);
  await shot(page, "03-analysis-measured-vs-estimated");

  await page.getByRole("button", { name: "Make" }).click();
  await expect.poll(async () => page.locator("aside polyline").count()).toBeGreaterThan(100);
  await page.getByText("Drawing views (HLR)").scrollIntoViewIfNeeded();
  await settle(page, 600);
  await shot(page, "04-make-drawings-print-orientation");

  // Version compare: ghost of v1 over v2
  await page.getByTitle("Thinnest-wall locations (ray-cast)").click();
  await page.getByRole("button", { name: "Design History" }).click();
  const v1 = page.locator("aside .group").filter({ hasText: "v1" }).first();
  await v1.hover();
  await v1.getByText("Compare with current").click();
  await expect(page.getByTitle("Close comparison")).toBeVisible();
  // pull the camera back so the comparison card doesn't cover the part
  await page.mouse.move(900, 380);
  for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, 120); await page.waitForTimeout(80); }
  await settle(page, 1500);
  await shot(page, "05-version-compare");
});

test("06 gear pair assembly", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Gear Pair (assembly)", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText("Contact ratio").first()).toBeVisible();
  await settle(page);
  await shot(page, "06-gear-pair-assembly");
});
