import { chromium } from "/Users/mshengran/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs";
const browser = await chromium.launch({ executablePath: "/Users/mshengran/Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell" });
for (const name of ["v3", "v3_with_images", "v3_fixed_card", "wewrite"]) for (const width of [375, 390]) {
  const page = await browser.newPage({ viewport: { width, height: 812 }, deviceScaleFactor: 2 });
  await page.goto(`file://${process.cwd()}/${name}.html`);
  await page.waitForLoadState("load");
  const r = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth,
    images: [...document.images].map(i => ({ alt: i.alt, w: Math.round(i.getBoundingClientRect().width), ok: i.complete && i.naturalWidth > 0 })),
    wide: [...document.querySelectorAll("#js_content *")].filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 0.5).map(e => e.tagName).slice(0, 5),
    height: document.documentElement.scrollHeight }));
  console.log(name, width, JSON.stringify(r));
  await page.screenshot({ path: `${name}-${width}.png`, fullPage: true });
  await page.close();
}
await browser.close();
