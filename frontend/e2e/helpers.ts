// Shared helpers for the e2e specs.
import type { Page } from "@playwright/test";

export async function cyanPixels(page: Page) {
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

/** Pixels in the viewport that are clearly orange — the colour of a generated (topology-optimised) mesh. */
export async function orangePixels(page: Page) {
  return page.evaluate(() => {
    const c = document.querySelector("canvas") as HTMLCanvasElement;
    const o = document.createElement("canvas");
    o.width = c.width; o.height = c.height;
    const ctx = o.getContext("2d")!;
    ctx.drawImage(c, 0, 0);
    const d = ctx.getImageData(0, 0, o.width, o.height).data;
    let n = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i] > 120 && d[i] - d[i + 2] > 70 && d[i] - d[i + 1] > 25 && d[i + 1] > d[i + 2]) n++;
    return n;
  });
}
