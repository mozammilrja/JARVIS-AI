// Never use the user's data, credentials or models for this test.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createInterface } from "node:readline";
import { resolve } from "node:path";
import { writeFile } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { createServer } from "vite";

const backend = spawn(
  process.env.JARVIS_TEST_PYTHON || resolve(".venv/bin/python"),
  ["-u", "tests/e2e/backend.py"],
  { env: { ...process.env, PYTHONPATH: resolve("apps/backend") }, stdio: ["ignore", "pipe", "inherit"] },
);
let browser, server;
const checked = [];
try {
  const reader = createInterface({ input: backend.stdout });
  const [line] = await Promise.race([
    once(reader, "line"),
    once(backend, "exit").then(() => {
      throw new Error("Fixture failed to start");
    }),
  ]);
  const { port, token } = JSON.parse(line);
  const base = "http://127.0.0.1:" + port + "/api/v1";
  process.env.VITE_JARVIS_TOKEN = token;
  process.env.VITE_JARVIS_PORT = String(port);
  server = await createServer({ root: resolve("apps/desktop"), envDir: false, logLevel: "error" });
  await server.listen();
  browser = await chromium.launch({ headless: true });
  const context = await browser.newContext();
  const page = await context.newPage();
  page.setDefaultTimeout(12000);
  const failures = [];
  page.on("pageerror", (error) => failures.push(error.name));
  const root = "http://127.0.0.1:1420/";
  const btn = (name) => page.getByRole("button", { name, exact: true });
  const scan = async (label) => {
    const { violations } = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    checked.push({
      label,
      violations: violations.map((v) => ({ id: v.id, impact: v.impact, count: v.nodes.length })),
    });
    for (const v of violations) console.log(label, v.id, v.nodes[0]?.target);
  };
  await page.goto(root);
  await page.getByRole("heading", { name: "Welcome to JARVIS" }).waitFor();
  await scan("setup");
  for (let i = 0; i < 5; i++) await btn("Continue").click();
  await btn("Finish setup").click();
  await page.waitForURL(root + "#/");
  await page.goto(root + "#/chat");
  await btn("New conversation").click();
  await page.getByLabel("Message", { exact: true }).fill("Say hello");
  await btn("Send").click();
  await page.getByText("ok", { exact: true }).first().waitFor();
  await scan("chat");
  const request = async (path, method, json) =>
    fetch(base + path, {
      method,
      headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
      body: JSON.stringify(json),
    });
  expect(
    (await request("/tools/system.get_metrics/override", "PUT", { mode: "force_approval" })).status,
  ).toBe(200);
  expect((await request("/tools/execute", "POST", { tool: "system.get_metrics", args: {} })).status).toBe(
    403,
  );
  await page.goto(root + "#/security/approvals");
  await btn("Reject").waitFor();
  await scan("approvals");
  await btn("Reject").click();
  await page.getByText("Nothing waiting for approval").waitFor();
  await page.goto(root + "#/automation");
  await btn("Clone disabled").first().waitFor();
  await scan("workflows");
  const cloned = page.waitForResponse((r) => r.url().endsWith("/instantiate"));
  await btn("Clone disabled").first().click();
  expect((await cloned).ok()).toBeTruthy();
  await page.goto(root + "#/voice");
  await btn("Hold to talk · Ctrl+Space").waitFor();
  await scan("voice");
  await page.goto(root + "#/vision");
  await btn("Analyze locally").waitFor();
  await scan("vision");
  await page.keyboard.press("Control+Shift+Escape");
  await page.getByText("STOPPED", { exact: true }).first().waitFor();
  expect(failures).toEqual([]);
  await writeFile(
    ".jarvis/evidence/desktop-e2e.json",
    JSON.stringify(
      { browser: browser.version(), fixture: "Isolated SQLite, simulated model and desktop", checked },
      null,
      2,
    ) + "\n",
  );
  expect(checked.flatMap((c) => c.violations)).toEqual([]);
  console.log("Passed desktop journeys and six automated accessibility scans.");
} finally {
  await browser?.close();
  await server?.close();
  backend.kill();
}
