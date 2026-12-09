import { expect, test, type Page } from "@playwright/test";
import { appName } from "../../src/branding";

const hoverGray = "rgb(236, 236, 235)";
const focusGray = "rgb(104, 108, 114)";
const previewAccountId = "local-" + "a".repeat(64);

async function simulateDesktop(page: Page, managed = false) {
  await page.addInitScript(({ managed, previewAccountId }) => {
    Object.assign(window, {
      isTauri: true,
      __LOUSHANG_MANAGED_TEST__: managed,
      resizeRequests: [] as unknown[],
      devtoolsRequests: [] as string[],
      __TAURI_EVENT_PLUGIN_INTERNALS__: { unregisterListener: () => {} },
      __TAURI_OS_PLUGIN_INTERNALS__: { platform: "linux" },
      __TAURI_INTERNALS__: {
        metadata: { currentWindow: { label: "main" }, currentWebview: { label: "main" } },
        transformCallback: () => 1,
        unregisterCallback: () => {},
        invoke: async (command: string, args: unknown) => {
          if (command === "plugin:window|start_resize_dragging") {
            (window as unknown as { resizeRequests: unknown[] }).resizeRequests.push(args);
          }
          if (command === "open_devtools") {
            (window as unknown as { devtoolsRequests: string[] }).devtoolsRequests.push(command);
          }
          if (command === "plugin:os|locale") return "en-US";
          if (command === "plugin:event|listen") return 1;
          if (command === "fixture_bridge_handshake") throw new Error("Fixture bridge disabled");
          if (managed && command === "offline_account") return { name: "desktop-user", id: previewAccountId };
          if (managed && command === "web_settings") return args && "settings" in (args as object)
            ? { state: "running", managed: true, url: "http://127.0.0.1:1423" }
            : { bind: "127.0.0.1", port: 1422, ensure: true };
          if (managed && command === "client_settings") {
            const { request } = args as { request: { operation: string; request?: { operation: string; action: string } } };
            if (request.request?.operation === "workspace" && request.request.action === "navigation") return { projects: [], temporarySessions: [] };
            if (request.operation === "connections/list") return {
              selectedId: "local",
              connections: [{ id: "local", name: "Local", kind: "local", selected: true, workspace: "/preview" }],
            };
            if (request.operation === "environment") return { supported: true, workspace: "/preview", connectionId: "local" };
            return {
              state: "exited", workspace: "/preview", errorCode: "unclean_exit", pid: 1234,
              instanceId: "host-instance-" + "a".repeat(48), serviceInstanceId: "service-instance-" + "b".repeat(48),
            };
          }
          return false;
        },
      },
    });
  }, { managed, previewAccountId });
}

for (const width of [700, 1440]) {
  test(`web omits desktop chrome and can reopen the sidebar at ${width}px`, async ({ page }, info) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "GUI development" })).toBeVisible();
    await expect(page.locator(".native-frame")).toHaveCount(0);
    await expect(page.locator(".window-controls")).toHaveCount(0);
    expect((await page.locator("main").boundingBox())!.y).toBe(0);
    const reopen = page.getByRole("button", { name: "Toggle sidebar" });
    await expect(reopen).toBeVisible();
    const rail = page.getByLabel("Collapsed sidebar", { exact: true });
    await expect(rail).toBeVisible();
    expect((await rail.boundingBox())!.width).toBe(48);
    const avatar = rail.getByRole("button", { name: "Account menu" });
    await expect(avatar).toBeVisible();
    expect((await avatar.boundingBox())!.y).toBeGreaterThan(800);
    await avatar.hover();
    await expect(avatar).toHaveCSS("background-color", hoverGray);
    await avatar.click();
    const openSettings = page.getByRole("button", { name: "Settings", exact: true });
    await openSettings.hover();
    await expect(openSettings).toHaveCSS("background-color", hoverGray);
    await expect(openSettings).toBeFocused();
    await expect(openSettings).toHaveCSS("outline-style", "none");
    await openSettings.click();
    const settings = page.getByRole("dialog", { name: "Settings" });
    await expect(settings.getByRole("combobox", { name: "Interface language" })).toHaveText("Follow system");
    const general = settings.getByRole("button", { name: "General", exact: true });
    await general.hover();
    await expect(general).toHaveCSS("background-color", hoverGray);
    await settings.getByRole("button", { name: "Close settings" }).click();
    await expect(avatar).toBeFocused();
    await expect(avatar).toHaveCSS("outline-style", "none");
    await page.screenshot({ path: info.outputPath("collapsed-rail.png"), fullPage: true });
    await reopen.click();
    await expect(page.getByLabel("Workspace and Session navigation", { exact: true })).toBeVisible();
    await expect(page.locator(".brand-row").getByRole("button", { name: "Toggle sidebar" })).toBeFocused();
    const accountFooter = page.locator(".rail-footer");
    await accountFooter.hover();
    await expect(accountFooter).toHaveCSS("background-color", hoverGray);
    await accountFooter.press("Enter");
    await expect(openSettings).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(accountFooter).toBeFocused();
    await expect(accountFooter).toHaveCSS("outline-style", "solid");
    await expect(accountFooter).toHaveCSS("outline-color", focusGray);
    await expect(accountFooter).toHaveCSS("outline-offset", "-2px");
    await accountFooter.click();
    await expect(openSettings).toHaveCSS("outline-style", "none");
    await openSettings.click();
    const closeSettings = settings.getByRole("button", { name: "Close settings" });
    await expect(closeSettings).toHaveCSS("outline-style", "none");
    await closeSettings.click();
    await expect(accountFooter).toBeFocused();
    await expect(accountFooter).toHaveCSS("outline-style", "none");
    const navigation = page.getByLabel("Workspace and Session navigation", { exact: true });
    await page.reload();
    await expect(navigation).toBeVisible();
    await page.getByRole("button", { name: "Toggle sidebar" }).click();
    await expect(reopen).toBeFocused();
    await page.reload();
    await expect(rail).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    await page.screenshot({ path: info.outputPath("web-shell.png"), fullPage: true });
  });
}

test("desktop shell renders menus and Session history with a simulated native bridge", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  // Exercise the desktop fixture shell independently of managed Host startup.
  await page.route(/LocalHostGate\.tsx(?:[?]|$)/, (route) => route.fulfill({
    contentType: "application/javascript",
    body: 'export { default } from "/src/App.tsx";',
  }));
  // DOM acceptance only: these stubs do not establish actual OS window behavior.
  await simulateDesktop(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await page.getByRole("button", { name: "Toggle sidebar" }).click();
  await expect(page.locator(".brand-name")).toHaveText(appName);
  await expect(page.getByRole("heading", { name: "GUI development" })).toBeVisible();
  await expect(page.locator(".native-frame")).toBeVisible();
  await page.locator('.window-resize-edge[data-edge="SouthEast"]').click();
  expect(await page.evaluate(() => (window as unknown as { resizeRequests: unknown[] }).resizeRequests)).toEqual([expect.objectContaining({ value: "SouthEast" })]);
  await expect(page.locator(".native-frame").getByRole("button", { name: "Toggle sidebar" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Back", exact: true })).toBeDisabled();
  await page.getByRole("button", { name: "Operational ontology · Idle" }).click();
  await page.getByRole("button", { name: "Back", exact: true }).click();
  await expect(page.getByRole("heading", { name: "GUI development" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Forward", exact: true })).toBeEnabled();
  await page.getByRole("button", { name: "File", exact: true }).click();
  await page.getByRole("menuitem", { name: "Focus message input" }).click();
  await expect(page.getByRole("textbox")).toBeFocused();
  await page.getByRole("button", { name: "View", exact: true }).click();
  await expect(page.getByRole("menuitemcheckbox", { name: /Toggle sidebar/ })).toBeVisible();
  await expect(page.getByRole("menuitem", { name: "Open terminal" })).toBeDisabled();
  await expect(page.getByRole("menuitem", { name: "Toggle full screen" })).toBeDisabled();
  await page.screenshot({ path: info.outputPath("desktop-menu.png"), fullPage: true });
  await page.keyboard.press("Escape");
  const sidebarScroll = page.locator(".workspace-scroll");
  await expect(sidebarScroll).toHaveCSS("scrollbar-color", "auto");
  await page.locator(".rail-footer").click();
  await expect(sidebarScroll).toHaveCSS("scrollbar-color", "rgba(0, 0, 0, 0) rgba(0, 0, 0, 0)");
  await page.keyboard.press("Escape");
  await expect(sidebarScroll).toHaveCSS("scrollbar-color", "auto");
  const help = page.getByRole("button", { name: "Help", exact: true });
  await help.hover();
  await expect(help).toHaveCSS("background-color", hoverGray);
  await help.press("ArrowDown");
  await expect(sidebarScroll).toHaveCSS("scrollbar-color", "rgba(0, 0, 0, 0) rgba(0, 0, 0, 0)");
  await expect(page.getByRole("menuitem", { name: "Documentation" })).toBeDisabled();
  const about = page.getByRole("menuitem", { name: `About ${appName}` });
  await about.hover();
  await expect(about).toHaveCSS("background-color", hoverGray);
  await page.keyboard.press("Escape");
  await expect(help).toBeFocused();
  await expect(sidebarScroll).toHaveCSS("scrollbar-color", "auto");
  await expect(help).toHaveCSS("outline-color", focusGray);
  await expect(help).toHaveCSS("outline-offset", "-2px");
  await page.screenshot({ path: info.outputPath("help-keyboard-focus.png"), fullPage: true });
  await help.click();
  await page.getByRole("menuitem", { name: "Developer Tools" }).click();
  expect(await page.evaluate(() => (window as unknown as { devtoolsRequests: string[] }).devtoolsRequests)).toEqual(["open_devtools"]);
  await expect(page.getByRole("menu", { name: "Help" })).toHaveCount(0);
  await help.click();
  await about.click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(sidebarScroll).toHaveCSS("scrollbar-color", "rgba(0, 0, 0, 0) rgba(0, 0, 0, 0)");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("button", { name: "File", exact: true }).click();
  await page.getByRole("menuitem", { name: "Settings", exact: true }).click();
  await page.getByRole("dialog", { name: "Settings" }).getByRole("combobox", { name: "Interface language" }).click();
  await page.getByRole("option", { name: "简体中文" }).click();
  await expect(page.getByRole("dialog", { name: "设置" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.keyboard.press("Control+,");
  await expect(page.getByRole("dialog", { name: "设置" })).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "切换侧边栏" }).click();
  await page.setViewportSize({ width: 1440, height: 720 });
  for (const [label, filename] of [["文件", "file"], ["编辑", "edit"], ["视图", "view"], ["帮助", "help"]]) {
    await page.getByRole("button", { name: label, exact: true }).click();
    const bounds = (await page.getByRole("menu", { name: label }).boundingBox())!;
    expect(bounds.y + bounds.height).toBeLessThanOrEqual(720);
    await page.screenshot({ path: info.outputPath(`menu-${filename}-zh.png`), fullPage: true });
    await page.keyboard.press("Escape");
  }
  expect(errors).toEqual([]);
});

test("offline startup keeps the new conversation centered and editable on resize", async ({ page }) => {
  await page.setViewportSize({ width: 560, height: 420 });
  await simulateDesktop(page, true);
  await page.goto("/");
  const welcome = page.getByRole("heading", { name: "What would you like to work on?" });
  const workspace = page.getByLabel("Session transcript").locator(".transcript-content");
  const input = page.getByRole("textbox", { name: "Message for New Session" });
  await expect(welcome).toBeVisible();
  await input.fill("Saved while offline");
  await expect(page.getByRole("button", { name: "Send", exact: true })).toBeDisabled();
  const sidebar = page.locator(".sidebar-container:not([hidden]), .collapsed-rail");
  async function expectCentered() {
    const [transcript, heading] = await Promise.all([workspace.boundingBox(), welcome.boundingBox()]);
    expect(heading!.x + heading!.width / 2).toBeCloseTo(transcript!.x + transcript!.width / 2, 0);
    expect(heading!.y + heading!.height / 2).toBeCloseTo(transcript!.y + transcript!.height / 2, 0);
    await expect(input).toHaveValue("Saved while offline");
    await expect(input).toBeInViewport({ ratio: 1 });
  }
  for (const width of [560, 760, 761, 1024, 1440, 1920]) {
    await page.setViewportSize({ width, height: width < 800 ? 420 : 900 });
    await expectCentered();
    if (width <= 760) continue; // At narrow widths the open sidebar overlays the workspace.
    await sidebar.getByRole("button", { name: "Toggle sidebar" }).click();
    await expect(page.locator(".sidebar-container")).toBeVisible();
    await expectCentered();
    await sidebar.getByRole("button", { name: "Toggle sidebar" }).click();
    await expect(page.locator(".collapsed-rail")).toBeVisible();
  }
});

test("a stopped AppHost offers a centered start action without covering the draft", async ({ page }) => {
  await page.setViewportSize({ width: 800, height: 480 });
  await page.addInitScript(() => Object.assign(window, { __LOUSHANG_MANAGED_TEST__: true }));
  let finishStart!: () => void;
  const startPending = new Promise<void>((resolve) => { finishStart = resolve; });
  await page.route("**/api/loushang", async (route) => {
    const input = route.request().postDataJSON();
    let result: object = {};
    if (input.operation === "environment") result = { supported: true, workspace: "" };
    else if (input.operation === "manage") {
      if (input.action === "start") {
        await startPending;
        result = { state: "running", manageable: true, serviceInstanceId: "test-host" };
      } else result = { state: "not_running", manageable: true };
    } else if (input.action === "navigation") result = { projects: [], temporarySessions: [] };
    return route.fulfill({ json: { result } });
  });

  await page.goto("/");
  const transcript = page.getByLabel("Session transcript");
  const start = transcript.getByRole("button", { name: "Start and connect" });
  const editor = page.getByRole("textbox", { name: "Message for New Session" });
  await expect(start).toBeVisible();
  await expect(transcript.getByText("Host not running")).toBeVisible();
  await expect(page.locator(".conversation-pane .diagnostic")).toHaveCount(0);
  const [area, button] = await Promise.all([transcript.boundingBox(), start.boundingBox()]);
  expect(button!.x + button!.width / 2).toBeCloseTo(area!.x + area!.width / 2, 0);
  await editor.fill("Keep my draft");
  await start.click();
  await expect(page.getByText("Connecting", { exact: true })).toBeVisible();
  await expect(start).toBeHidden();
  finishStart();
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await expect(editor).toHaveValue("Keep my draft");
});

test("General and Host share a fixed dialog with scrollable content in a short window", async ({ page }, info) => {
  await page.setViewportSize({ width: 680, height: 360 });
  await simulateDesktop(page, true);
  await page.goto("/");
  const accountMenu = page.getByRole("button", { name: "Account menu" });
  await accountMenu.click();
  const account = page.getByRole("region", { name: "Local account" });
  await expect(account.getByText("desktop-user")).toBeVisible();
  await expect(page.getByText(previewAccountId).filter({ visible: true })).toHaveCount(0);
  await page.screenshot({ path: info.outputPath("account-menu.png") });
  await account.getByRole("button", { name: /desktop-user.*Account details/ }).press("Enter");
  const details = page.getByRole("dialog", { name: "Account details" });
  await expect(details.getByText(previewAccountId)).toBeVisible();
  await page.setViewportSize({ width: 360, height: 360 });
  const copyId = details.getByRole("button", { name: "Copy local account ID" });
  await expect(copyId).toBeInViewport({ ratio: 1 });
  await expect(details).toBeInViewport({ ratio: 1 });
  await page.screenshot({ path: info.outputPath("account-details.png") });
  await page.context().grantPermissions(["clipboard-read", "clipboard-write"]);
  await copyId.click();
  await expect(details.getByRole("status")).toHaveText("Copied");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(previewAccountId);
  await page.keyboard.press("Escape");
  await expect(details).toBeHidden();
  await expect(accountMenu).toBeFocused();
  await page.setViewportSize({ width: 680, height: 360 });
  await accountMenu.click();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const settings = page.getByRole("dialog", { name: "Settings" });
  const generalBounds = await settings.boundingBox();
  await expect(settings.getByText(previewAccountId)).toHaveCount(0);
  await settings.getByRole("combobox", { name: "Markdown theme" }).click();
  const options = settings.getByRole("listbox", { name: "Markdown theme" });
  const bounds = (await options.boundingBox())!;
  expect(bounds.y + bounds.height).toBeLessThanOrEqual(generalBounds!.y + generalBounds!.height);
  await expect(options.getByRole("option", { name: "Loushang Minimal" })).toBeVisible();
  await settings.getByRole("combobox", { name: "Markdown theme" }).press("Escape");
  await settings.getByRole("button", { name: "Host", exact: true }).click();
  expect(await settings.boundingBox()).toEqual(generalBounds);
  const host = settings.getByRole("region", { name: "Host", exact: true });
  const identity = host.getByRole("region", { name: "Host information" });
  await expect(identity.getByText("1234")).toBeVisible();
  await expect(identity.getByText("Service instance ID")).toBeVisible();
  expect(await host.evaluate((element) => element.scrollHeight > element.clientHeight)).toBe(true);
  expect(await settings.evaluate((element) => element.scrollHeight <= element.clientHeight)).toBe(true);
  await identity.scrollIntoViewIfNeeded();
  await expect(settings.getByRole("button", { name: "Close settings" })).toBeInViewport();
  await page.screenshot({ path: info.outputPath("host-details.png") });
  await settings.getByRole("button", { name: "General" }).click();
  expect(await settings.boundingBox()).toEqual(generalBounds);
  await page.setViewportSize({ width: 920, height: 700 });
  await settings.getByRole("button", { name: "Host", exact: true }).click();
  await host.evaluate((element) => { element.scrollTop = 0; });
  await page.screenshot({ path: info.outputPath("host-settings.png") });
});

test("composer keeps controls aligned and uses Enter to send at a narrow width", async ({ page }) => {
  await page.setViewportSize({ width: 700, height: 900 });
  await page.goto("/");
  await page.getByRole("button", { name: "Toggle sidebar" }).click();
  await page.getByRole("button", { name: "Operational ontology · Idle" }).click();
  const input = page.getByRole("textbox", { name: "Message for Operational ontology" });
  const send = page.getByRole("button", { name: "Send", exact: true });
  const controls = [
    page.getByRole("button", { name: "Attach file unavailable" }),
    page.getByRole("button", { name: "Session model" }),
    send,
  ];
  const centers = await Promise.all(controls.map(async (control) => {
    const box = (await control.boundingBox())!;
    return box.y + box.height / 2;
  }));
  expect(Math.max(...centers) - Math.min(...centers)).toBeLessThan(1);

  await input.fill("First line");
  await input.press("Control+Enter");
  await input.pressSequentially("Second line");
  await expect(input).toHaveValue("First line\nSecond line");
  await expect(send).toBeEnabled();
  await input.press("Enter");
  await expect(input).toHaveValue("");
  await expect(page.getByRole("article", { name: "user message" }).filter({ hasText: "First line Second line" })).toBeVisible();
});

test("composer rewraps a draft when its parent narrows without a resize observer loop", async ({ page }) => {
  const resizeErrors: string[] = [];
  page.on("pageerror", (error) => {
    if (error.message.includes("ResizeObserver")) resizeErrors.push(error.message);
  });
  await page.setViewportSize({ width: 1360, height: 900 });
  await page.goto("/");
  await page.getByRole("button", { name: "Toggle sidebar" }).click();
  await page.getByRole("button", { name: "Operational ontology · Idle" }).click();
  const input = page.locator("#message-input");
  const height = () => input.evaluate((element) => element.clientHeight);
  const empty = await height();
  const draft = "The composer needs enough room for a draft with wrapped lines. ".repeat(9);
  await input.fill(draft);
  await expect.poll(height).toBeGreaterThan(empty);
  const wide = await height();
  await page.setViewportSize({ width: 560, height: 900 });
  await expect.poll(height).toBeGreaterThan(wide);
  await expect(input).toHaveValue(draft);
  await page.setViewportSize({ width: 1360, height: 900 });
  await expect.poll(height).toBe(wide);
  await input.fill("");
  await expect.poll(height).toBe(empty);
  expect(resizeErrors).toEqual([]);
});


test("desktop Web settings fit a narrow window and show the restart warning", async ({ page }, info) => {
  await page.setViewportSize({ width: 620, height: 680 });
  await simulateDesktop(page, true);
  await page.goto("/");
  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("button", { name: "Settings", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Settings" });
  await dialog.getByRole("button", { name: "Web", exact: true }).click();
  await expect(dialog.getByLabel("Listen address")).toHaveValue("127.0.0.1");
  await dialog.getByLabel("Port", { exact: true }).fill("1423");
  const apply = dialog.getByRole("button", { name: "Apply", exact: true });
  await expect(apply).toHaveAccessibleDescription(/Browser connections will be interrupted/);
  await apply.focus();
  await page.keyboard.press("Enter");
  await expect(dialog.getByRole("status")).toContainText("http://127.0.0.1:1423");
  expect(await dialog.evaluate(node => node.scrollWidth <= node.clientWidth)).toBe(true);
  await dialog.screenshot({ path: info.outputPath("web-settings.png") });
});
