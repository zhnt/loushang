// Opt-in Chromium interoperability. All data stays on a new local listener.
import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import assert from "node:assert/strict";
import { once } from "node:events";
import { fileURLToPath } from "node:url";

const command = createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const mode = process.argv[2] ?? "standalone";
const web = spawn("script", ["-qefc", 'exec "$LOUSHANG_WEB_BIN" --service-activity --dist "$PROBE_ASSETS"', "/dev/null"], {
  env: { ...process.env, PROBE_ASSETS: fileURLToPath(new URL("../dist", import.meta.url)) },
  stdio: ["pipe", "pipe", "inherit"],
});
const exited = once(web, "exit");
const output = createInterface({ input: web.stdout })[Symbol.asyncIterator]();
let browser;
try {
  const address = (await output.next()).value?.match(/http:\/\/127\.0\.0\.1:\d+\//)?.[0];
  assert.ok(address, "foreground listener");
  const login = (await output.next()).value?.match(/[0-9a-f]{32}$/)?.[0];
  assert.ok(login, "one-use login");
  browser = await chromium.launch({ env: { ...process.env, LD_LIBRARY_PATH: process.env.BROWSER_LIBS ?? "" } });
  const context = await browser.newContext({ locale: "en-US", viewport: { width: 1260, height: 840 } });
  await context.route("**/*", route => route.request().url().startsWith(address) ? route.continue() : route.abort());
  const page = await context.newPage();
  page.setDefaultTimeout(20000);
  const button = name => page.getByRole("button", { name, exact: true });
  const panel = async () => {
    await button("Account menu").click();
    await button("Settings").click();
    await button("Host").click();
    await button("Pair activity").click();
  };
  const response = await page.goto(address);
  assert.equal(response.headers()["cache-control"], "no-store");
  await page.getByLabel("Login code").fill(login);
  await button("Open this tab").click();
  await button("Account menu").waitFor();
  const second = await context.newPage();
  await second.goto(address);
  await second.getByLabel("Login code").fill(login);
  await second.getByRole("button", { name: "Open this tab" }).click();
  await second.getByRole("alert").waitFor();
  await second.close();
  if (mode === "share") {
    if (await page.locator(".collapsed-rail").count()) await button("Toggle sidebar").click();
    await button("Browser fixture").click();
    await page.waitForResponse(r => r.url().endsWith("/api/loushang") && r.request().postDataJSON()?.operation === "live");
  }
  await panel();
  assert.equal(await button("Watch another client").count(),0);
  if (mode === "handoff") {
    const code = (await command.next()).value;
    await page.getByLabel("Transfer code").fill(code);
    await button("Receive control").click();
    await button("Accept control").click();
    await page.locator(".activity-panel").waitFor({ state: "hidden" });
    await page.waitForFunction(() => !document.querySelector(".activity-panel"));
    await panel();
    await button("Give control").click();
    console.log("ready");
    const offered = page.locator(".activity-panel code");
    await offered.waitFor();
    console.log(await offered.textContent());
    await button("Confirm transfer").click({ timeout: 90000 });
    await page.getByText("Control transferred", { exact: true }).waitFor();
  } else if (mode === "share") {
    const code = (await command.next()).value;
    await page.getByLabel("Pairing code").fill(code);
    await button("Share this workspace").click();
    await button("Share this workspace’s activity").click();
    await page.getByText(/Sharing activity/).waitFor();
    console.log("ready");
    await command.next();
    await button("Stop").click();
    await page.getByText(/confirmed the stop/).waitFor();
  } else {
    await button("Watch service activity").click();
    const code = page.locator(".activity-panel code");
    await code.waitFor();
    if (mode === "watch") {
      console.log(await code.textContent());
      await button("Watch read-only activity").click();
      await page.getByText("Read only", { exact: true }).waitFor();
      console.log("ready");
      await command.next();
    } else {
      assert.match(await code.textContent(), /^S1-/);
      await button("Stop").click();
    }
  }
  await page.goto("about:blank");
  const [status] = await exited;
  assert.equal(status,0);
  console.log("closed");
} finally {
  await browser?.close();
  if (web.exitCode === null) web.kill();
  process.stdin.destroy();
}
