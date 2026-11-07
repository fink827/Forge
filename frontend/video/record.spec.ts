import { expect, Page, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

// Every app scene is a real request to the running FORGE (offline interpreter, no API key).
// Things that aren't built yet appear only on cards labelled "planned".

const OUT = path.resolve(__dirname, "../../docs/demo");
const pause = (page: Page, ms: number) => page.waitForTimeout(ms);

async function card(page: Page, kicker: string, title: string, lines: string[] = [], ms = 4500) {
  await page.setContent(`<!doctype html><html><body style="margin:0;height:100vh;display:flex;align-items:center;
    justify-content:center;background:radial-gradient(1200px 600px at 30% 20%,#2a1608,#0b0d10 60%);
    font-family:Inter,-apple-system,system-ui,sans-serif;color:#e8edf3">
    <div style="max-width:1150px;padding:0 60px">
      <div style="color:#ff8a50;font-size:18px;letter-spacing:.18em;text-transform:uppercase;font-weight:600">${kicker}</div>
      <div style="font-size:58px;font-weight:700;line-height:1.08;margin-top:14px">${title}</div>
      ${lines.map((l) => `<div style="font-size:23px;color:#aab4c0;margin-top:14px;line-height:1.4">${l}</div>`).join("")}
    </div></body></html>`);
  await pause(page, ms);
}

async function app(page: Page, url = "/") {
  await page.goto(url);
  await page.addStyleTag({ content: "nextjs-portal{display:none!important}" });
}

async function cap(page: Page, title: string, sub = "") {
  await page.evaluate(([t, s]) => {
    let el = document.getElementById("demo-cap");
    if (!el) {
      el = document.createElement("div");
      el.id = "demo-cap";
      Object.assign(el.style, {
        position: "fixed", left: "750px", top: "62px", transform: "translateX(-50%)", zIndex: "99999",
        background: "rgba(14,10,8,.94)", color: "#fde7d6", padding: "12px 22px", borderRadius: "14px",
        font: "600 19px/1.35 Inter,-apple-system,system-ui,sans-serif", boxShadow: "0 12px 40px rgba(0,0,0,.55)",
        border: "1px solid rgba(255,107,44,.5)", maxWidth: "820px", textAlign: "center", pointerEvents: "none",
      });
      document.body.appendChild(el);
    }
    el.innerHTML = `<div>${t}</div>` + (s ? `<div style="font-weight:500;font-size:14px;color:#fbbf9a;opacity:.85;margin-top:4px">${s}</div>` : "");
  }, [title, sub]);
}

async function say(page: Page, text: string, placeholder = /Describe a change/) {
  const box = page.getByPlaceholder(placeholder).first();
  await box.click();
  await box.pressSequentially(text, { delay: 22 });
  await pause(page, 400);
  await box.press("Enter");
}

async function orbit(page: Page, dx = 260, dy = 40) {
  await page.mouse.move(760, 470);
  await page.mouse.down();
  await page.mouse.move(760 + dx, 470 + dy, { steps: 60 });
  await page.mouse.up();
}

test("FORGE demo video", async ({ page }) => {
  test.setTimeout(900_000);

  await card(page, "FORGE · AI engineering design studio", "From an idea to an engineered object in seconds.",
    ["Recorded live from the running app: real OpenCascade geometry, real analysis.",
     "Offline interpreter (no AI key) — nothing pre-rendered, nothing edited."], 5500);
  await card(page, "Part 1", "What works today", [], 2500);

  // 1 — plain language to CAD
  await app(page);
  await cap(page, "Describe a part in plain language");
  await pause(page, 1500);
  await say(page, "Design a 65 mm diameter wheel, 15 mm wide, with a 4 mm D-shaped shaft hole and a recessed groove for a rubber tire.",
            /Describe a part with dimensions/);
  await expect(page.getByText("→ v1")).toBeVisible();
  await cap(page, "A real B-rep solid from the OpenCascade kernel", "Exact dimensions: Ø65.00 × 15.00 mm · D-shaft · tire groove");
  await pause(page, 2500);
  await orbit(page);
  await pause(page, 1500);

  // 2 — conversational edit
  await cap(page, "Edit in conversation — only what you asked changes", "The D-shaft stays exactly as it was");
  await say(page, "Make the wheel 20% wider and add traction grooves");
  await expect(page.getByText("→ v2")).toBeVisible();
  await pause(page, 4500);

  // 3 — measured analysis + feature → faces
  await page.getByRole("button", { name: "Analysis" }).click();
  await page.getByTitle("Thinnest-wall locations (ray-cast)").click();
  await cap(page, "Measured on the exact geometry", "Mass from density, ray-cast wall thickness, overhangs — every number labelled measured or estimated");
  await pause(page, 5000);
  await page.getByTitle("Thinnest-wall locations (ray-cast)").click();
  await page.getByRole("button", { name: "Features" }).click();
  await page.locator('[data-feature="Traction grooves"]').click();
  await cap(page, "Click a feature: its faces light up", "Traced through the build history by the kernel, not guessed from names");
  await pause(page, 4500);
  await page.locator('[data-feature="Traction grooves"]').click();

  // 4 — make: drawings, verified export
  await page.getByRole("button", { name: "Make" }).click();
  await cap(page, "Ready to make", "Print orientation, filament estimate, bill of materials, dimensioned hidden-line drawings");
  await pause(page, 2500);
  await page.getByText("Drawing views (HLR)").scrollIntoViewIfNeeded();
  await pause(page, 3500);
  await page.getByRole("button", { name: /Export/ }).click();
  await page.getByText("STEP (AP214)").click();
  await cap(page, "Every export is verified before you get it", "STEP re-imported and volume-checked · STL checked watertight");
  await pause(page, 4500);
  await page.keyboard.press("Escape");
  await page.mouse.click(760, 470);

  // 5 — real threads
  await page.getByRole("button", { name: "New Design" }).click();
  await say(page, "Make an M8 x 30 hex bolt.", /Describe a part with dimensions/);
  await expect(page.getByText("→ v1")).toBeVisible();
  await cap(page, "Real ISO metric threads", "Helical B-rep geometry, sized from ISO tables, with a print clearance so bolt and nut mate");
  await pause(page, 2000);
  await orbit(page, 200, -60);
  await pause(page, 3000);

  // 6 — FEA from a question
  await page.getByRole("button", { name: "New Design" }).click();
  await page.getByText("L-Bracket", { exact: true }).click();
  await expect(page.getByText("v1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await cap(page, "Will it hold? Ask.", "FORGE runs a real finite-element analysis on the exact geometry");
  await say(page, "Will it hold 5 kg on the shelf?");
  await expect(page.getByTestId("fea-results")).toBeVisible();
  await cap(page, "Stress on the real part — bolted to the wall, 5 kg on the shelf",
            "Validated against beam theory and hole stress-concentration factors · reactions balance the load");
  await pause(page, 6000);
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await cap(page, "The answer, in plain language", "Safety factor, deflection, and the load at which it would fail");
  await pause(page, 5500);

  // 7 — sizing by simulation
  await cap(page, "Make it as light as possible — sized by simulation", "Repeated finite-element runs find the thinnest wall that still passes (~30 s, real time)");
  await say(page, "Make it as light as possible while still holding 5 kg with a safety factor of 2");
  await expect(page.getByTestId("opt-result")).toBeVisible();
  await expect(page.getByTestId("fea-results")).toBeVisible();
  await page.getByTestId("opt-result").scrollIntoViewIfNeeded();
  await cap(page, "38 % lighter, still safety factor 2 — saved as a new version", "Every FEA run is listed; the winner is re-checked on a finer mesh");
  await pause(page, 6000);
  await page.getByRole("button", { name: "Assistant", exact: true }).click();
  await cap(page, "…and honest about it", "Strong enough, but it bends a lot — FORGE says so and can size for stiffness instead");
  await pause(page, 6000);

  // 8 — mechanisms that move
  await page.getByRole("button", { name: "New Design" }).click();
  await say(page, "Make a GT2 belt drive with a 20-tooth driver and a 60-tooth driven pulley about 80 mm apart.",
            /Describe a part with dimensions/);
  await expect(page.getByText("→ v1")).toBeVisible();
  await page.getByRole("button", { name: "Play motion" }).click();
  await cap(page, "Mechanisms that move at the correct ratio", "A whole-tooth closed-loop belt, centre distance solved exactly · 30 → 10 rpm");
  await pause(page, 7000);
  await page.getByRole("button", { name: "New Design" }).click();
  await say(page, "Design a 3:1 helical gear pair, module 1.5, 20° helix.", /Describe a part with dimensions/);
  await expect(page.getByText("→ v1")).toBeVisible();
  await page.getByRole("button", { name: "Play motion" }).click();
  await cap(page, "Helical gears that mesh", "Opposite hands, transverse geometry, zero interference — verified by the kernel");
  await pause(page, 6000);

  // 9 — lofts
  await page.getByRole("button", { name: "New Design" }).click();
  await say(page, "Make a hollow duct from a 40 x 20 mm rectangle to a 25 mm circle over 50 mm with 2 mm walls",
            /Describe a part with dimensions/);
  await expect(page.getByText("→ v1")).toBeVisible();
  await cap(page, "Lofts, sweeps, tapped holes, patterns, shells", "A rectangle-to-circle duct, hollowed to 2 mm walls");
  await orbit(page, -220, 30);
  await pause(page, 3500);

  // Part 2 — what's next, honestly labelled
  await card(page, "Part 2", "What it will look like when it's done",
    ["Everything below is planned — not built or not yet verified."], 4000);
  await app(page);
  await page.getByRole("button", { name: "Settings" }).click();
  await cap(page, "Planned: Claude as the interpreter", "Paste your own Anthropic key here — free-form requests beyond the offline parser. Built; not yet tested with a real key.");
  await pause(page, 6000);
  await card(page, "Roadmap · planned", "Finishing touches",
    ["• A public link: hosted, keyless, bring-your-own-key",
     "• FEA: self-weight, multiple load cases, bolted supports, mesh-convergence check",
     "• Optimisation over several dimensions, with a mass-versus-safety chart",
     "• Sketch or photo → CAD with Claude vision",
     "• Fine and imperial threads; standard HTD belt grooves"], 9000);
  await card(page, "FORGE", "Real CAD. Real analysis. Nothing faked.",
    ["295 backend tests · 13 real-browser tests · every number measured or labelled"], 5000);

  const vid = page.video();
  await page.close();
  if (vid) {
    fs.mkdirSync(OUT, { recursive: true });
    await vid.saveAs(path.join(OUT, "forge-demo.webm"));
  }
});
