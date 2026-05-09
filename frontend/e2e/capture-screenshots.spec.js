import path from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "@playwright/test";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..", "..");
const screenshotsDir = path.join(root, "docs", "screenshots");
const sampleCsv = path.join(root, "backend", "sample_transactions.csv");

test("capture app screenshots", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("http://localhost:3000", { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(screenshotsDir, "upload.png"), fullPage: false });

  await page.locator('input[type="file"]').setInputFiles(sampleCsv);
  await page.getByText("Budget Recommendations").waitFor({ timeout: 60000 });
  await page.screenshot({ path: path.join(screenshotsDir, "dashboard.png"), fullPage: false });

  await page.locator("#anomalies").scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(screenshotsDir, "anomalies.png"), fullPage: false });

  await page.locator("#budget").scrollIntoViewIfNeeded();
  await page.screenshot({ path: path.join(screenshotsDir, "budget.png"), fullPage: false });

  await page.locator('input[placeholder="Ask anything..."]').fill("Kategori apa yang paling boros?");
  await page.getByRole("button", { name: "Send" }).click();
  await page.getByText("Kategori terbesar").waitFor({ timeout: 30000 });
  await page.screenshot({ path: path.join(screenshotsDir, "chat.png"), fullPage: false });
});
