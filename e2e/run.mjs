// End-to-end browser test. Uses the installed Microsoft Edge (set BROWSER=chrome to change).
//   cd frontend; npm run build; cd ../e2e; npm install; npm test
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
import { startApp } from "./server.mjs";

const app = await startApp();
const browser = await chromium.launch({ channel: process.env.BROWSER ?? "msedge" });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 850 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    // Refused requests (401, 409, 422) are expected parts of this test.
    if (m.type() === "error" && !m.text().startsWith("Failed to load resource")) errors.push(m.text());
  });
  page.on("dialog", (d) => d.accept());
  const nav = (name) => page.locator("nav button", { hasText: name }).click();
  const shot = (name) => page.screenshot({ path: `${app.root}docs/screenshots/${name}.png` });
  const step = (s) => console.log("OK", s);
  const login = async (password) => {
    await page.getByLabel("Email").fill("demo@example.com");
    await page.getByLabel("Password", { exact: true }).fill(password);
    await page.getByRole("button", { name: "Log in" }).click();
  };
  const download = async (link) => {
    const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: link }).click()]);
    return readFileSync(await file.path(), "utf8");
  };
  const check = (condition, message) => { if (!condition) throw new Error(message); };

  await page.goto(app.url);
  await page.getByRole("button", { name: "Log in" }).waitFor();
  await shot("01-login");
  await login("wrong-password");
  await page.getByText("Wrong email or password").waitFor();
  await login("demo12345");
  await page.getByText("Open tasks by quadrant").waitFor();
  check(!(await page.evaluate(() => document.cookie)).includes("session"), "cookie readable by scripts");
  await page.reload();
  await page.getByText("Total tasks").waitFor();
  await shot("02-dashboard"); step("login, session survives reload");

  await nav("Tasks");
  await page.getByLabel("Title").fill("Temporary task");
  await page.getByRole("button", { name: "Add task" }).click();
  const card = page.locator("article", { hasText: "Temporary task" });
  await card.getByRole("button", { name: "Edit" }).click();
  await page.getByLabel("Title").fill("Temporary task edited");
  await page.getByRole("button", { name: "Save changes" }).click();
  await page.getByText("Temporary task edited").waitFor();
  await card.getByRole("button", { name: "Delete" }).click();
  await card.waitFor({ state: "detached" });
  await page.getByLabel("Filter by status").selectOption("In Progress");
  check((await page.locator("article").count()) === 1, "status filter");
  await page.getByLabel("Filter by status").selectOption("All");
  check((await download("Download CSV")).includes("Fix login security issue"), "task CSV");
  await shot("03-tasks"); step("task add, edit, delete, filter, CSV");

  await nav("Matrix");
  await page.getByLabel("Move Change button colour").selectOption("schedule");
  await page.getByPlaceholder("Why?").fill("Client asked for it");
  await page.getByRole("button", { name: "Confirm" }).click();
  await page.getByText("Moved manually").waitFor();
  await page.locator(".task", { hasText: "Send meeting reminder" }).dragTo(page.locator(".quadrant.defer"));
  await page.getByPlaceholder("Why?").fill("Not needed this week");
  await page.getByRole("button", { name: "Confirm" }).click();
  await page.locator(".quadrant.defer", { hasText: "Send meeting reminder" }).waitFor();
  await shot("04-matrix"); step("matrix move and drag");

  await nav("Dependencies");
  await page.getByLabel("This task…").selectOption({ label: "Database design" });
  await page.getByLabel("…this task").selectOption({ label: "Testing" });
  await page.getByRole("button", { name: "Add dependency" }).click();
  await page.getByText("circular dependency").waitFor();
  await page.locator(".tree").getByRole("button", { name: "Database design" }).click();
  await page.getByText("is delayed").waitFor();
  await shot("05-dependencies"); step("cycle refused, delay impact");

  await nav("Risks");
  await page.getByLabel("Risk", { exact: true }).fill("Temporary risk");
  await page.getByRole("button", { name: "Add risk" }).click();
  const risk = page.locator("article", { hasText: "Temporary risk" });
  await risk.getByRole("button", { name: "Delete" }).click();
  await risk.waitFor({ state: "detached" });
  await page.getByRole("button", { name: "Summarise risks" }).click();
  await page.getByText("open risk(s)").waitFor();
  check((await download("Download CSV")).includes("Database integration delay"), "risk CSV");
  await shot("06-risks"); step("risk add, delete, summary, CSV");

  await nav("AI Assistant");
  await page.getByRole("button", { name: "Get recommendations" }).click();
  const items = page.locator("ol li");
  await items.first().getByRole("button", { name: "Accept" }).click();
  await page.getByText("You accepted this").waitFor();
  await items.nth(1).getByRole("button", { name: "Reject" }).click();
  await page.getByText("Please give a reason").waitFor();
  await items.nth(1).getByRole("textbox").fill("Waiting for client");
  await items.nth(1).getByRole("button", { name: "Reject" }).click();
  await page.getByText("You rejected this").waitFor();
  await shot("07-assistant"); step("recommend, accept, reject");

  await nav("History");
  await page.getByRole("cell", { name: "Waiting for client" }).waitFor();
  check((await download("Download CSV")).includes("Waiting for client"), "decision CSV");
  await shot("08-history"); step("history and CSV");

  await nav("Settings");
  await page.getByLabel("Weight: importance").fill("30");
  await page.getByText("must be 100").waitFor();
  await page.getByLabel("Weight: urgency").fill("30");
  await page.getByRole("button", { name: "Save rules" }).click();
  await page.getByText("Scoring rules saved.").waitFor();
  step("scoring settings");

  await page.getByPlaceholder("New project name").fill("Second project");
  await page.getByRole("button", { name: "Add project" }).click();
  await page.locator("header select").selectOption({ label: "Second project" });
  await nav("Settings");
  await page.getByRole("button", { name: "Delete this project" }).click();
  await page.locator("header select option", { hasText: "Second project" }).waitFor({ state: "detached" });
  step("create and delete project");

  await page.setViewportSize({ width: 390, height: 800 });
  await nav("Matrix");
  await page.locator(".task").first().waitFor();
  await shot("09-mobile"); step("narrow screen");
  await page.setViewportSize({ width: 1280, height: 850 });

  await nav("Account");
  await page.getByText("(demo@example.com)").waitFor();
  await shot("10-account");
  const mine = JSON.parse(await download("Download all my data (JSON)"));
  check(mine.account.email === "demo@example.com" && mine.projects.length === 1, "data export");
  await page.getByLabel("Current password").fill("demo12345");
  await page.getByLabel("New password (at least 8 characters)").fill("demo67890");
  await page.getByRole("button", { name: "Change password" }).click();
  await page.getByText("Password changed.").waitFor();
  await page.getByRole("button", { name: "Log out" }).click();
  await login("demo67890");
  await page.getByText("Total tasks").waitFor();
  await nav("Account");
  await page.getByLabel("Enter your password to confirm").fill("demo67890");
  await page.getByRole("button", { name: "Delete my account" }).click();
  await page.getByRole("button", { name: "Log in" }).waitFor();
  await login("demo67890");
  await page.getByText("Wrong email or password").waitFor();
  step("export, password change, logout, delete account");

  check(errors.length === 0, `console errors: ${errors.join(" | ")}`);
  console.log("ALL PASSED");
} finally {
  await browser.close();
  app.stop();
}
