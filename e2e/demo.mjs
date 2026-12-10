// Records a captioned, silent walkthrough to docs/demo/demo.webm.
//   npx playwright-core install ffmpeg   (once)
//   npm run demo
import { rmSync } from "node:fs";
import { chromium } from "playwright-core";
import { startApp } from "./server.mjs";

const app = await startApp();
const browser = await chromium.launch({ channel: process.env.BROWSER ?? "msedge" });
const size = { width: 1280, height: 720 };
try {
  const context = await browser.newContext({ viewport: size, recordVideo: { dir: app.output, size } });
  const page = await context.newPage();
  const pause = (ms = 2500) => page.waitForTimeout(ms);
  const caption = async (text) => {
    await page.evaluate((value) => {
      let box = document.getElementById("caption");
      if (!box) {
        box = document.body.appendChild(document.createElement("div"));
        box.id = "caption";
        box.style.cssText = "position:fixed;left:50%;bottom:20px;transform:translateX(-50%);background:#111c;" +
          "color:#fff;padding:12px 20px;border-radius:8px;font:18px system-ui;z-index:9;max-width:90%";
      }
      box.textContent = value;
    }, text);
    await pause();
  };
  const nav = async (name, text) => { await page.locator("nav button", { hasText: name }).click(); await caption(text); };
  const scroll = async () => { await page.mouse.wheel(0, 500); await pause(); await page.mouse.wheel(0, -2000); };

  await page.goto(app.url);
  await caption("Smart Priority Matrix: decide what to do first, and why");
  await page.getByLabel("Email").pressSequentially("demo@example.com", { delay: 40 });
  await page.getByLabel("Password", { exact: true }).pressSequentially("demo12345", { delay: 40 });
  await page.getByRole("button", { name: "Log in" }).click();
  await page.getByText("Total tasks").waitFor();
  await caption("Dashboard: overdue work, blocked work and critical risks at a glance");
  await scroll();
  await nav("Tasks", "Every task gets a transparent score from 0 to 100");
  await page.locator("summary").first().click();
  await caption("The score breakdown shows exactly how it was calculated");
  await nav("Matrix", "Eisenhower matrix: quadrant and score are separate ideas");
  await page.getByLabel("Move Change button colour").selectOption("schedule");
  await page.getByPlaceholder("Why?").pressSequentially("Client asked for it", { delay: 40 });
  await page.getByRole("button", { name: "Confirm" }).click();
  await caption("A manual move needs a reason, and is recorded");
  await nav("Dependencies", "Dependencies show what blocks what");
  await page.locator("main form select").nth(0).selectOption({ label: "Database design" });
  await page.locator("main form select").nth(1).selectOption({ label: "Testing" });
  await page.getByRole("button", { name: "Add dependency" }).click();
  await caption("Circular dependencies are refused");
  await page.locator(".tree").getByRole("button", { name: "Database design" }).click();
  await scroll();
  await nav("Risks", "Risk register: severity = probability x impact");
  await scroll();
  await nav("AI Assistant", "Suggestions with reasons. Without an AI model, fixed rules are used");
  await page.getByRole("button", { name: "Get recommendations" }).click();
  await page.locator("ol li").first().waitFor();
  await pause();
  await page.locator("ol li").first().getByRole("button", { name: "Accept" }).click();
  await caption("Nothing changes until a person accepts, edits or rejects");
  await nav("History", "Every decision and change is kept");
  await scroll();
  await nav("Account", "Privacy: export your data, change password or delete the account");
  await scroll();
  await caption("Built with React, FastAPI and PostgreSQL");

  const video = page.video();
  await context.close();
  rmSync(`${app.root}docs/demo/demo.webm`, { force: true });
  await video.saveAs(`${app.root}docs/demo/demo.webm`);
  console.log("Saved docs/demo/demo.webm");
} finally {
  await browser.close();
  app.stop();
}
