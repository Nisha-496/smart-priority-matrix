// Checks the connection to a real language model. Default: Ollama on this computer.
//   npm run test:ai        (override with AI_BASE_URL, AI_MODEL, AI_API_KEY)
import { chromium } from "playwright-core";
import { startApp } from "./server.mjs";

const app = await startApp({
  AI_BASE_URL: process.env.AI_BASE_URL ?? "http://127.0.0.1:11434/v1",
  AI_MODEL: process.env.AI_MODEL ?? "qwen2.5:3b",
  AI_API_KEY: process.env.AI_API_KEY ?? "",
  AI_TIMEOUT: "240",
});
const browser = await chromium.launch({ channel: process.env.BROWSER ?? "msedge" });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  page.setDefaultTimeout(300_000);
  await page.goto(app.url);
  await page.getByLabel("Email").fill("demo@example.com");
  await page.getByLabel("Password", { exact: true }).fill("demo12345");
  await page.getByRole("button", { name: "Log in" }).click();
  await page.locator("nav button", { hasText: "AI Assistant" }).click();
  await page.getByRole("checkbox").check();

  const questions = [
    "What should I work on first and why?",
    "Which task is blocking the most work?",
    "I only have 4 hours today. What should I do?",
  ];
  for (const [i, question] of questions.entries()) {
    await page.getByPlaceholder("What should I prioritise this week?").fill(question);
    const started = Date.now();
    const [response] = await Promise.all([
      page.waitForResponse((r) => r.url().endsWith("/recommendations") && r.request().method() === "POST"),
      page.getByRole("button", { name: "Get recommendations" }).click(),
    ]);
    const data = await response.json();
    console.log(`\nQ: ${question}\n   source=${data.source} (${Math.round((Date.now() - started) / 1000)}s) ${data.notice}`);
    console.log(`   summary: ${data.summary}`);
    for (const item of data.items) console.log(`   - ${item.title} [${item.suggested_priority}]: ${item.reason}`);
    if (i === 0) {
      await page.getByRole("button", { name: "Get recommendations" }).waitFor();
      await page.locator("ol li").first().waitFor();
      await page.screenshot({ path: `${app.root}docs/screenshots/11-ai-model.png` });
    }
  }

  await page.locator("nav button", { hasText: "Risks" }).click();
  await page.getByRole("checkbox").check();
  for (const button of [page.getByRole("button", { name: "Summarise risks" }),
    page.getByRole("button", { name: "Suggest mitigation" }).first()]) {
    const [response] = await Promise.all([
      page.waitForResponse((r) => /summary|mitigation/.test(r.url())),
      button.click(),
    ]);
    const data = await response.json();
    console.log(`\nsource=${data.source}\n${data.text}`);
  }
} finally {
  await browser.close();
  app.stop();
}
