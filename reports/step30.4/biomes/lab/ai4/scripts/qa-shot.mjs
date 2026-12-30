// qa-shot.mjs — temporary visual/runtime QA: serves dist and screenshots the viewer.
import path from "node:path";
import { fileURLToPath } from "node:url";
import { preview } from "vite";
import { chromium } from "playwright";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const out = path.join(root, "tmp-proto");
const errors = [];

const server = await preview({ root, preview: { port: 4317, strictPort: true } });
console.log("preview on", server.resolvedUrls?.local?.[0] ?? "http://localhost:4317/");

const browser = await chromium.launch({ headless: true, args: ["--no-sandbox", "--disable-dev-shm-usage"] });

async function checkDesktop() {
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("console", (m) => { if (m.type() === "error") errors.push("console.error: " + m.text()); });
  page.on("pageerror", (e) => errors.push("pageerror: " + e.message));
  await page.goto("http://localhost:4317/", { waitUntil: "networkidle" });
  await page.waitForSelector("#stage-card img", { timeout: 15000 });
  await page.waitForTimeout(1600);
  await page.screenshot({ path: path.join(out, "app-viewport.png") });
  await page.locator("#stage-card").screenshot({ path: path.join(out, "app-stage.png") });
  await page.locator("aside").first().screenshot({ path: path.join(out, "app-sidebar-objects.png") });

  // switch stage view -> arena.png
  await page.getByRole("button", { name: /arena\.png/ }).first().click();
  await page.waitForTimeout(700);
  await page.locator("#stage-card").screenshot({ path: path.join(out, "app-view-arena.png") });
  // preview with hero view
  await page.getByRole("button", { name: /Превью с героем/ }).first().click();
  await page.waitForTimeout(700);
  await page.locator("#stage-card").screenshot({ path: path.join(out, "app-view-preview.png") });
  // back to scene
  await page.getByRole("button", { name: /^Сцена/ }).first().click();
  await page.waitForTimeout(400);

  // drag the hero
  const hero = page.getByAltText(/Перетаскиваемый герой/);
  const box = await hero.boundingBox();
  if (box) {
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2 + 150, box.y + box.height / 2 + 60, { steps: 10 });
    await page.mouse.up();
    await page.waitForTimeout(500);
    await page.locator("#stage-card").screenshot({ path: path.join(out, "app-after-drag.png") });
    const coords = await page.locator("#stage-card").getByText(/hero\.x/).textContent().catch(() => "n/a");
    console.log("hero coords after drag:", coords);
  }

  // sidebar tabs
  await page.getByRole("button", { name: /Метрики/ }).first().click();
  await page.waitForTimeout(500);
  await page.locator("aside").first().screenshot({ path: path.join(out, "app-tab-metrics.png") });
  await page.getByRole("button", { name: /Скачать/ }).first().click();
  await page.waitForTimeout(500);
  await page.locator("aside").first().screenshot({ path: path.join(out, "app-tab-downloads.png") });
  await page.getByRole("button", { name: /Раскладка/ }).first().click();
  await page.waitForTimeout(500);
  await page.locator("aside").first().screenshot({ path: path.join(out, "app-tab-layout.png") });
  await page.close();
}

async function checkMobile() {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  page.on("pageerror", (e) => errors.push("mobile pageerror: " + e.message));
  await page.goto("http://localhost:4317/", { waitUntil: "networkidle" });
  await page.waitForSelector("#stage-card img", { timeout: 15000 });
  await page.waitForTimeout(1400);
  await page.screenshot({ path: path.join(out, "app-mobile-top.png") });
  await page.locator("#stage-card").screenshot({ path: path.join(out, "app-mobile-stage.png") });
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(out, "app-mobile-bottom.png") });
  await page.close();
}

await checkDesktop();
await checkMobile();
await browser.close();
await server.httpServer.close();

console.log("\nBROWSER ERRORS:", errors.length ? "\n - " + errors.join("\n - ") : "none");
console.log("QA SHOTS DONE → tmp-proto/app-*.png");
process.exit(errors.some((e) => /pageerror|SyntaxError|TypeError|ReferenceError/.test(e)) ? 2 : 0);
