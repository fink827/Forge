import { expect, test } from "@playwright/test";

// The hackathon demo, driven through the UI exactly as a judge would do it.
test("NL wheel → edit → measurements → verified exports", async ({ page, request }) => {
  await page.goto("/");
  await expect(page.getByText("From an idea to an")).toBeVisible();

  // Step 1–2: natural language → real CAD
  const prompt = page.getByPlaceholder(/Describe a part with dimensions/).first();
  await prompt.fill("Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a recessed groove for a rubber tire.");
  await prompt.press("Enter");
  await expect(page.getByText("→ v1")).toBeVisible();
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.getByText("X 65.00 mm")).toBeVisible();
  await expect(page.getByText("Z 15.00 mm")).toBeVisible();

  // Step 3–4: conversational edit preserves the shaft interface
  const edit = page.getByPlaceholder(/Describe a change/);
  await edit.fill("Make the wheel 20% wider and add traction grooves");
  await edit.press("Enter");
  await expect(page.getByText("→ v2")).toBeVisible();
  await expect(page.getByText("Z 18.00 mm")).toBeVisible();
  await page.getByRole("button", { name: "Params" }).click();
  await expect(page.locator('input[title^="Shaft diameter"]')).toHaveValue("4");
  await expect(page.locator('input[title^="Outer diameter of the wheel rim"]')).toHaveValue("65");

  // Step 5: real measurements
  await page.getByRole("button", { name: "Analysis" }).click();
  await expect(page.getByText("exact B-rep").first()).toBeVisible();
  await expect(page.getByText("Min wall (ray-cast)").first()).toBeVisible();

  // Make tab: HLR drawings render as SVG polylines
  await page.getByRole("button", { name: "Make" }).click();
  await expect(page.getByText("Recommended:").first()).toBeVisible();
  await expect.poll(async () => page.locator("aside polyline").count()).toBeGreaterThan(100);

  // Step 6: exports carry passing verification (same workspace headers as the UI)
  const headers = await page.evaluate(() => ({ "X-Forge-Client": localStorage.getItem("forge.client") || "" }));
  const projects = await (await request.get("/api/projects", { headers })).json();
  const p = projects[0];
  for (const fmt of ["step", "stl"]) {
    const r = await request.get(`/api/projects/${p.id}/versions/${p.head_version_id}/export/${fmt}`, { headers });
    expect(r.status()).toBe(200);
    expect(JSON.parse(r.headers()["x-forge-verification"]).ok).toBe(true);
  }

  // Undo returns to v1 geometry
  await page.getByTitle("Undo (⌘Z)").click();
  await expect(page.getByText("Z 15.00 mm")).toBeVisible();
});

test("invalid parameter edit is rejected and reverted", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Spur Gear", { exact: true }).click();
  const teeth = page.locator('input[title^="Number of teeth"]');
  await expect(teeth).toHaveValue("24");
  await teeth.fill("10");
  await teeth.press("Enter");
  await expect(page.getByText(/will undercut/).first()).toBeVisible();
  await expect(teeth).toHaveValue("24");
});

test("workspaces are private per browser", async ({ page, browser }) => {
  await page.goto("/");
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  const other = await browser.newContext();
  const p2 = await other.newPage();
  await p2.goto("/");
  await expect(p2.getByText("No projects yet")).toBeVisible();
  await other.close();
});
