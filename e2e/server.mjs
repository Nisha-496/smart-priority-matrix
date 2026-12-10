// Starts the app on a spare port with a throwaway database filled with demo data.
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const backend = `${root}backend`;
const output = `${root}e2e/output`;
const python = process.platform === "win32" ? `${backend}/.venv/Scripts/python.exe` : `${backend}/.venv/bin/python`;

export async function startApp(extraEnv = {}) {
  if (!existsSync(`${root}frontend/dist`)) throw new Error("Run `npm run build` in frontend first.");
  mkdirSync(output, { recursive: true });
  rmSync(`${output}/e2e.db`, { force: true });
  const env = {
    ...process.env,
    DATABASE_URL: `sqlite:///${output.replaceAll("\\", "/")}/e2e.db`,
    AI_BASE_URL: "", AI_MODEL: "", AI_API_KEY: "", PRODUCTION: "false",
    ...extraEnv,
  };
  execFileSync(python, ["seed_demo.py"], { cwd: backend, env });
  const server = spawn(python, ["-m", "uvicorn", "app.main:app", "--port", "8765"], { cwd: backend, env, stdio: "ignore" });
  const url = "http://127.0.0.1:8765";
  for (let i = 0; i < 60; i++) {
    try {
      if ((await fetch(`${url}/api/health`)).ok) return { url, output, root, stop: () => server.kill() };
    } catch { /* not ready yet */ }
    await new Promise((r) => setTimeout(r, 500));
  }
  server.kill();
  throw new Error("The server did not start");
}
