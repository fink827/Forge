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
  await page.getByText("Spur / Helical Gear", { exact: true }).click();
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

/** Count viewport pixels in the feature-highlight colour (cyan) by reading back the WebGL canvas. */
async function cyanPixels(page: import("@playwright/test").Page) {
  return page.evaluate(() => {
    const c = document.querySelector("canvas") as HTMLCanvasElement;
    const o = document.createElement("canvas");
    o.width = c.width; o.height = c.height;
    const ctx = o.getContext("2d")!;
    ctx.drawImage(c, 0, 0);
    const d = ctx.getImageData(0, 0, o.width, o.height).data;
    let n = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i + 2] - d[i] > 60 && d[i + 1] - d[i] > 40) n++;
    return n;
  });
}

test("feature tree highlights the faces a feature created", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Motor Wheel", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Features" }).click();
  await page.waitForTimeout(800);
  const before = await cyanPixels(page);
  await page.locator('[data-feature="Tire groove"]').click();
  await expect(page.getByText(/^Feature:/)).toBeVisible();
  await expect(page.locator('[data-feature="Tire groove"]')).toContainText(/\d+ faces/);
  await expect.poll(() => cyanPixels(page)).toBeGreaterThan(before + 2000);
  // clicking again clears the highlight
  await page.locator('[data-feature="Tire groove"]').click();
  await expect(page.getByText(/^Feature:/)).toHaveCount(0);

  // reverse direction: pick a face → "Created by feature"
  await page.getByTitle("Select face (S)").click();
  const box = (await page.locator("canvas").boundingBox())!;
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await expect(page.getByText("Created by feature:")).toBeVisible();
});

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

test("sidebar shows kernel-rendered project thumbnails that follow the head version", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Motor Wheel", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  const thumb = page.locator("aside img[data-thumb]").first();
  await expect(thumb).toBeVisible();
  const v1 = await thumb.getAttribute("src");
  expect(v1).toMatch(/^data:image\/svg\+xml/);
  const edit = page.getByPlaceholder(/Describe a change/);
  await page.getByRole("button", { name: "Assistant" }).click();
  await edit.fill("Add six evenly spaced mounting holes");
  await edit.press("Enter");
  await expect(page.getByText("→ v2")).toBeVisible();
  await expect.poll(() => thumb.getAttribute("src")).not.toBe(v1);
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

test("guided demo tour drives the real app end to end", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/");
  await page.getByRole("button", { name: /Run the 60-second guided demo/ }).click();
  const cap = page.getByTestId("tour-caption");
  await expect(cap).toContainText("1/6");
  await expect(cap).toContainText("2/6", { timeout: 60_000 });
  await expect(page.getByText("Z 18.00 mm")).toBeVisible({ timeout: 60_000 });       // the edit really happened
  await expect(cap).toContainText("5/6", { timeout: 60_000 });
  await expect(page.getByTestId("fea-results")).toBeVisible({ timeout: 120_000 });   // real FEA ran
  await expect(cap).toContainText("6/6", { timeout: 90_000 });
  await expect(page.getByTestId("motion-rpm")).toContainText("Driven pulley 10 rpm", { timeout: 60_000 });
  await expect(cap).toContainText("Your turn", { timeout: 30_000 });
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
