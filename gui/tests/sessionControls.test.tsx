import { sha256 } from "@noble/hashes/sha2.js";
import { StrictMode } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { HarnessGui } from "../src/App";
import { createMockAppClient } from "./support/mockAppClient";
import type { ClientSnapshot, HarnessClientUiPort } from "../src/client/model";
import { SessionControls } from "../src/SessionControls";
import { askSideQuestion, type SessionCommandData, type SessionOperationPort } from "../src/client/sessionOperations";

const scope = { sessionId: "session-a", serviceInstanceId: "host", connectionEpoch: "1" };
const info: SessionCommandData = { status: "ok", session: {
  session_id: scope.sessionId, session_name: "Canonical name", active_tool_count: 1, is_compacting: false,
  context: { accuracy: "estimated", tokens: 512, context_window: 4096 },
} };

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () { this.open = true; };
});

test("projects allowed and active tools and waits for authoritative readback", async () => {
  let active = true;
  const request = vi.fn<SessionOperationPort>(async (_, operation) => {
    if (operation.action === "queue") return { data: { version: "empty", steering: [], followUp: [] } };
    if (operation.action === "tools") return { data: { status: "ok", available_tools: [
      { name: "read", description: "Read project files", allowed: true, active },
      { name: "prohibited", allowed: false, active: false },
    ] } };
    if (operation.action === "setTool") {
      active = operation.active;
      return { executionId: "exec-tool" };
    }
    if (operation.action === "lookup") return {
      state: { executionId: "exec-tool", status: "succeeded", interruptRequested: false, outcome: { errorCode: null } },
    };
    throw new Error("unexpected operation");
  });
  const fixture = createMockAppClient();
  const sample = await fixture.snapshot();
  const snapshot: ClientSnapshot = {
    ...sample, connection: "connected", capabilities: [],
    source: { kind: "live", serviceInstanceId: scope.serviceInstanceId, connectionEpoch: scope.connectionEpoch, muxSpaceId: "tools" },
    sessions: sample.sessions.map((session) => ({
      ...session, status: "idle",
      execution: {
        id: "previous", status: "succeeded", revision: 2, interruptRequested: false,
        sourceStatus: "succeeded", finalCursor: 1, truncated: false,
      },
    })),
  };
  const client: HarnessClientUiPort = {
    snapshot: async () => snapshot, subscribe: () => () => {},
    interrupt: fixture.interrupt, submitText: fixture.submitText,
    sessionOperation: request,
  };
  render(<HarnessGui client={client} />);
  fireEvent.click(await screen.findByRole("button", { name: "Session actions" }));
  expect(screen.getByRole("group", { name: "Tools" })).toBeVisible();
  fireEvent.click(screen.getByRole("menuitem", { name: "Manage tools" }));

  const allowed = await screen.findByRole("checkbox", { name: /read/i });
  expect(allowed).toBeEnabled();
  expect(allowed).toBeChecked();
  expect(screen.getByRole("checkbox", { name: /prohibited/i })).toBeDisabled();
  fireEvent.click(allowed);
  await waitFor(() => expect(screen.getByRole("checkbox", { name: /read/i })).not.toBeChecked());
  expect(request.mock.calls.map(([, action]) => action.action)).toEqual(["queue", "tools", "setTool", "lookup", "tools"]);
});

test("opens live permissions locally and keeps scope, confirmation and stale revocation authoritative", async () => {
  const sample = await createMockAppClient().snapshot();
  const a = sample.sessions[0];
  let full = false;
  let revoked = false;
  let changeId = "";
  let release!: () => void;
  const received = new Promise<void>((resolve) => { release = resolve; });
  const request = vi.fn<SessionOperationPort>(async (_, action) => {
    if (action.action !== "permissions") return null;
    if (action.command.startsWith("inspect:grants:")) return { data: { grantPage: {
      page: 0, pages: 1, total: revoked ? 0 : 1,
      items: revoked ? [] : [{ scope: "project", id: "old", capability: "git.push", actor: "policy", summary: "Push to origin" }],
    } } };
    if (action.command.startsWith("change:")) {
      changeId = action.command.split(":")[1];
      if (action.command.endsWith(":set-profile:project:full_access")) {
        full = true;
        await received;
        throw new Error("reply lost after commit");
      }
      if (action.command.endsWith(":revoke-policy:old")) revoked = true;
    }
    return { data: { permissions: { changeId,
      current: full ? "full_access" : "standard", profiles: [
        { id: "standard", enabled: true }, { id: "cautious", enabled: true }, { id: "full_access", enabled: true },
      ], scopes: ["session", "project", "user"], pending: [], revoked: revoked ? false : undefined,
    } } };
  });
  const submitText = vi.fn();
  const client: HarnessClientUiPort = {
    snapshot: async () => ({ ...sample, connection: "connected", selectedSessionId: a.id,
      sessions: [{ ...a, status: "idle", execution: null }],
      source: { kind: "live", serviceInstanceId: "host", connectionEpoch: "1", muxSpaceId: "mux" } }),
    sessionModels: async () => ({ currentId: "test", models: [
      { id: "test", provider: "test", endpointId: "test", modelId: "test", label: "Test", supportsThinking: false },
    ] }),
    subscribe: () => () => {}, submitText, interrupt: vi.fn(), respondInteraction: vi.fn(), sessionOperation: request,
  };
  render(<HarnessGui client={client} />);
  const input = await screen.findByRole("textbox");
  fireEvent.change(input, { target: { value: "/permissions" } });
  fireEvent.keyDown(input, { key: "Enter" });
  const summary = await screen.findByText("Permissions · Standard");
  await screen.findByText("Project grants · 1");
  await waitFor(() => {
    expect(summary.closest("details")).toHaveAttribute("open");
    expect(screen.getByRole("combobox", { name: "Permission mode" })).toBeEnabled();
  });
  expect(submitText).not.toHaveBeenCalled();
  expect(input).toHaveValue("");
  fireEvent.keyDown(summary, { key: "p" });
  fireEvent.keyDown(summary, { key: "3" });
  fireEvent.keyDown(summary, { key: "Enter" });
  expect(screen.getByRole("alert")).toHaveTextContent("Full access");
  expect(full).toBe(false);
  fireEvent.keyDown(summary, { key: "n" });
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  fireEvent.keyDown(summary, { key: "Enter" });
  fireEvent.keyDown(summary, { key: "y" });
  expect(full).toBe(true);
  fireEvent.change(input, { target: { value: "wait" } });
  expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
  fireEvent.keyDown(input, { key: "Enter" });
  expect(submitText).not.toHaveBeenCalled();
  release();
  await screen.findByText("Project default set to Full access. Active in this session.");
  await waitFor(() => expect(summary).toHaveTextContent("Permissions · Full access"));
  await screen.findByText("Project grants · 1");
  expect(screen.getByRole("button", { name: "Send" })).toBeEnabled();
  const beforeExpansion = request.mock.calls.length;
  fireEvent.keyDown(summary, { key: "Tab" });
  const revoke = screen.getByRole("button", { name: "Revoke" });
  expect(revoke).toHaveFocus();
  fireEvent(revoke.closest("details")!, new Event("toggle"));
  expect(request).toHaveBeenCalledTimes(beforeExpansion);
  fireEvent.click(revoke);
  await screen.findByText("This grant is no longer active.");
  expect(screen.queryByText("Push to origin")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Session actions" }));
  expect(screen.getByRole("menuitem", { name: "Permissions · Full access" })).toBeVisible();
  expect(request.mock.calls.flatMap(([, op]) => op.action === "permissions" && op.command.startsWith("change:")
    ? [op.command.split(":").slice(2).join(":")] : []))
    .toEqual(["set-profile:project:full_access", "revoke-policy:old"]);
});

test("navigates across retained pages and expands a grant by scope and ID", async () => {
  const sample = await createMockAppClient().snapshot();
  const session = { ...sample.sessions[0], status: "idle" as const, execution: null };
  const entry = (n: number) => ({ id: String(n), actor: "policy", capability: "git.push",
    scope: "project" as const, summary: "Repository " + n, truncated: n === 11 });
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action !== "permissions") return null;
    if (!op.command) return { data: { permissions: {
      current: "standard", profiles: [{ id: "standard", enabled: true }], scopes: ["session", "project"], pending: [],
    } } };
    if (op.command === "inspect:grant:project:11") return { data: { grant: {
      ...entry(11), truncated: false, summary: "Repository 11 with full target",
    } } };
    const page = op.command === "inspect:grants:1" ? 1 : 0;
    return { data: { grantPage: { page, pages: 2, total: 11,
      items: page ? [entry(11)] : Array.from({ length: 10 }, (_, i) => entry(i + 1)),
    } } };
  });
  render(<HarnessGui client={{
    snapshot: async () => ({ ...sample, connection: "connected", selectedSessionId: session.id, sessions: [session],
      source: { kind: "live", serviceInstanceId: "host", connectionEpoch: "1", muxSpaceId: "mux" } }),
    subscribe: () => () => {}, submitText: vi.fn(), interrupt: vi.fn(), sessionOperation: request,
  }} />);
  const input = await screen.findByRole("textbox");
  fireEvent.change(input, { target: { value: "/permissions" } });
  fireEvent.keyDown(input, { key: "Enter" });
  await screen.findByText("Project grants · 10");
  fireEvent.keyDown(screen.getByText("Permissions · Standard"), { key: "Tab" });
  fireEvent.keyDown(document.activeElement!, { key: "End" });
  const last = await screen.findByText("Project grants · 1");
  expect(last.closest("details")).toHaveAttribute("open");
  const revoke = screen.getByRole("button", { name: "Revoke" });
  expect(revoke).toHaveFocus();
  fireEvent.click(screen.getByText("Full grant details"));
  expect(await screen.findByText("Repository 11 with full target")).toBeVisible();
  fireEvent.keyDown(revoke, { key: "ArrowUp" });
  await screen.findByText("Project grants · 10");
  expect(screen.getAllByRole("button", { name: "Revoke" })[9]).toHaveFocus();
  fireEvent.keyDown(document.activeElement!, { key: "Home" });
  expect(screen.getAllByRole("button", { name: "Revoke" })[0]).toHaveFocus();
  fireEvent.keyDown(document.activeElement!, { key: "PageDown" });
  await screen.findByText("Project grants · 1");
  expect(screen.getByRole("button", { name: "Revoke" })).toHaveFocus();
});

test("recovers compaction by the original ID after switching attachment and session", async () => {
  const pending = new Map();
  const request = vi.fn<SessionOperationPort>(async (address, operation) => {
    if (operation.action === "info") return {
      data: { ...info, session: { ...info.session!, session_id: address.sessionId } },
    };
    if (operation.action === "compact") throw new Error("connection lost after acceptance");
    if (operation.action === "lookup" && address.connectionEpoch === "2") return {
      state: { executionId: "compact-1", status: "succeeded", interruptRequested: false, outcome: { errorCode: null } },
    };
    return null;
  });
  const shared = { page: "info" as const, request, pending, canMutate: true, onClose: vi.fn() };
  const view = render(<SessionControls key="a-1" {...shared} scope={scope} pendingKey="host-a" />);
  expect(await screen.findByText("Canonical name")).toBeVisible();
  expect(screen.getByText("≈512 / 4,096")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Compact context" }));
  await screen.findByRole("button", { name: "Check result" });
  expect(screen.getByRole("button", { name: "Compact context" })).toBeDisabled();

  view.rerender(<SessionControls key="b-1" {...shared} scope={{ ...scope, sessionId: "session-b" }} pendingKey="host-b" />);
  expect(await screen.findByText("session-b")).toBeVisible();
  expect(screen.getByRole("button", { name: "Compact context" })).toBeEnabled();

  view.rerender(<SessionControls key="a-2" {...shared} scope={{ ...scope, connectionEpoch: "2" }} pendingKey="host-a" />);
  expect(await screen.findByText("Session operation completed.")).toBeVisible();
  const [submit] = request.mock.calls.filter(([, operation]) => operation.action === "compact");
  expect(request.mock.calls.filter(([, operation]) => operation.action === "compact")).toHaveLength(1);
  expect(request).toHaveBeenCalledWith({ ...scope, connectionEpoch: "2" }, {
    action: "lookup", submissionId: expect.any(String),
  });
  expect(request.mock.calls.filter(([, operation]) => operation.action === "lookup").map(([address, operation]) => [
    address.sessionId, "submissionId" in operation && operation.submissionId,
  ])).toEqual([["session-a", "submissionId" in submit[1] && submit[1].submissionId],
    ["session-a", "submissionId" in submit[1] && submit[1].submissionId]]);
  expect(pending.size).toBe(0);
});

test("renames a session once and displays the name returned by the host", async () => {
  let name = "Canonical name";
  const request = vi.fn<SessionOperationPort>(async (_, operation) => {
    if (operation.action === "info") return { data: { ...info, session: { ...info.session!, session_name: name } } };
    if (operation.action === "rename") return { executionId: "rename-1" };
    if (operation.action === "lookup") {
      name = "Confirmed title";
      return { state: { executionId: "rename-1", status: "succeeded", interruptRequested: false, outcome: null } };
    }
    throw new Error("unexpected operation");
  });
  render(<SessionControls page="info" scope={scope} request={request} pending={new Map()}
    pendingKey="host-a" canMutate onClose={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Rename" }));
  const input = screen.getByRole("textbox", { name: "Name" });
  expect(input).toHaveValue("Canonical name");
  fireEvent.change(input, { target: { value: "  " } });
  expect(screen.getByRole("button", { name: "Save" })).toBeDisabled();
  fireEvent.change(input, { target: { value: "  New title  " } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Confirmed title")).toBeVisible();
  expect(request).toHaveBeenCalledWith(scope, { action: "rename", name: "New title", submissionId: expect.any(String) });
  expect(request.mock.calls.map(([, op]) => op.action)).toEqual(["info", "rename", "lookup", "info"]);
});

test("keeps compaction instructions and LSP stop targets on guarded command submissions", async () => {
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action === "info") return { data: info };
    if (op.action === "lsp") return { data: { status: "ok", enabled: true, servers: [
      { definition_id: "python", workspace_root: "C:\\My project's files", state: "ready",
        open_document_count: 1, request_count: 2, timeout_count: 0, replacement_count: 0, discarded_diagnostic_publications: 0 },
    ] } };
    if (op.action === "lookup") return { state: {
      status: "succeeded", executionId: "execution", interruptRequested: false, outcome: null,
    } };
    return { executionId: "execution" };
  });
  const props = { scope, request, canMutate: true, pending: new Map(), pendingKey: "host-a", onClose: vi.fn() };
  const view = render(<SessionControls key="info" page="info" {...props} />);
  fireEvent.change(await screen.findByLabelText("Compaction instructions (optional)"), { target: { value: "Keep decisions" } });
  fireEvent.click(screen.getByText("Compact context"));
  expect(request).toHaveBeenCalledWith(scope, { action: "compact", instructions: "Keep decisions", submissionId: expect.any(String) });
  await screen.findByText("Session operation completed.");
  view.rerender(<SessionControls key="lsp" page="lsp" {...props} />);
  fireEvent.click(await screen.findByText("Stop server"));
  expect(request).toHaveBeenCalledWith(scope, { action: "stopLsp", args: `stop 'python' 'C:\\My project'"'"'s files'`, submissionId: expect.any(String) });
});

test("shows the selected extension and diagnostics through a read-only command", async () => {
  const request = vi.fn<SessionOperationPort>(async () => ({ data: {
    status: "ok", extension: { id: "lint", name: "Lint", enabled: true,
      permissionLevel: "safe", diagnostics: [{ code: "missing_tool" }] },
  } }));
  render(<SessionControls page="extensions" args="lint" scope={scope} request={request} pending={new Map()}
    pendingKey="host-a" canMutate onClose={vi.fn()} />);
  expect(await screen.findByText("Lint")).toBeVisible();
  expect(screen.getByText(/missing_tool/)).toBeVisible();
  expect(request).toHaveBeenCalledWith(scope, { action: "command", name: "extensions", args: "lint" });
});

test("uses the full Host invocation to choose read or confirmed submit for new commands", async () => {
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action === "catalog") return { data: { catalog: [{ name: "stats", source: "builtin",
      aliases: [], unavailableReason: null, readOnly: op.prefix === "/stats show" }] } };
    if (op.action === "lookup") return { state: { status: "succeeded", interruptRequested: false,
      executionId: "op", outcome: null }, data: { message: "Cleared" } };
    return "submissionId" in op ? { executionId: "op" } : { data: { message: "Read result" } };
  });
  const props = { scope, request, pending: new Map(), pendingKey: "host-a", onClose: vi.fn(), canMutate: true,
    page: "command" as const, name: "stats" };
  const view = render(<SessionControls key="show" {...props} args="show" />);
  expect(await screen.findByText(/Read result/)).toBeVisible();
  expect(request).toHaveBeenLastCalledWith(scope, { action: "command", name: "stats", args: "show" });
  view.rerender(<SessionControls key="clear" {...props} args="clear" />);
  const confirm = await screen.findByRole("button", { name: "Confirm command" });
  expect(request).toHaveBeenLastCalledWith(scope, { action: "catalog", prefix: "/stats clear" });
  fireEvent.click(confirm);
  expect(await screen.findByText(/Cleared/)).toBeVisible();
  expect(request).toHaveBeenCalledWith(scope, { action: "command", name: "stats", args: "clear", submissionId: expect.any(String) });
});

test("closing a pending shell cannot relabel its result as the next command", async () => {
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action === "catalog") return { data: { catalog: [{ name: "shell", source: "builtin",
      aliases: [], unavailableReason: null, readOnly: false }] } };
    if (op.action === "lookup") return { state: { status: "succeeded", interruptRequested: false,
      executionId: "first", outcome: null }, data: { command: "shell", output: "previous output" } };
    return { executionId: "first" };
  });
  const props = { scope, request, pending: new Map(), pendingKey: "host-a", onClose: vi.fn(), canMutate: true,
    page: "command" as const, name: "shell" };
  const view = render(<SessionControls key="first" {...props} args="printf one" />);
  fireEvent.click(await screen.findByRole("button", { name: "Confirm command" }));
  view.rerender(<SessionControls key="next" {...props} args="printf two" />);
  expect(await screen.findByRole("button", { name: "Confirm command" })).toBeEnabled();
  expect(screen.queryByText("previous output")).toBeNull();
  expect(request.mock.calls.filter(([, op]) => op.action === "command")).toHaveLength(1);
  expect(request.mock.calls.some(([, op]) => op.action === "lookup")).toBe(true);
});

test("an explicit missing receipt unlocks controls and reuses the original ID only for the same command", async () => {
  const pending = new Map();
  const request = vi.fn<SessionOperationPort>(async (address, op) => {
    if (op.action === "info") return { data: info };
    if (op.action === "compact") throw new Error("connection lost");
    if (op.action === "lookup" && address.connectionEpoch === "2") return { notFound: true };
    return null;
  });
  const shared = { page: "info" as const, request, pending, canMutate: true, onClose: vi.fn(), pendingKey: "a" };
  const view = render(<SessionControls key="first" {...shared} scope={scope} />);
  fireEvent.click(await screen.findByRole("button", { name: "Compact context" }));
  await screen.findByRole("button", { name: "Check result" });
  view.rerender(<SessionControls key="second" {...shared} scope={{ ...scope, connectionEpoch: "2" }} />);
  const compact = await screen.findByRole("button", { name: "Compact context" });
  await waitFor(() => expect(compact).toBeEnabled());
  const submits = () => request.mock.calls.flatMap(([, op]) => op.action === "compact" ? [op.submissionId] : []);
  expect(submits()).toHaveLength(1);
  fireEvent.change(screen.getByLabelText("Compaction instructions (optional)"), { target: { value: "different" } });
  fireEvent.click(compact);
  await waitFor(() => expect(compact).toBeEnabled());
  fireEvent.change(screen.getByLabelText("Compaction instructions (optional)"), { target: { value: "" } });
  fireEvent.click(compact);
  await waitFor(() => expect(compact).toBeEnabled());
  expect(submits()).toHaveLength(3);
  expect(submits()[1]).not.toBe(submits()[0]);
  expect(submits()[2]).toBe(submits()[0]);
});

test("StrictMode keeps the same side question alive through effect replay", async () => {
  const calls: string[] = [];
  const request: SessionOperationPort = async (_, op) => {
    if (op.action === "catalog") return { data: { catalog: [{ name: "btw", source: "builtin",
      aliases: [], unavailableReason: null, readOnly: true }] } };
    if (op.action !== "command") throw Error();
    calls.push(op.name === "aside" ? op.args : op.name);
    return { data: op.name === "btw" ? { questionId: "q" } : { answer: "Answer here" } };
  };
  const side = askSideQuestion(scope, request, "hi");
  render(<StrictMode><SessionControls side={side} page="command" name="btw" args="hi" scope={scope} request={request}
    pending={new Map()} pendingKey="host" canMutate onClose={vi.fn()} /></StrictMode>);
  expect(await screen.findByText("Answer here")).toBeVisible();
  side.close();
  expect(calls).toEqual(["btw", "get q"]);
});

test("a late question ID is cancelled once under its original scope", async () => {
  let resolve!: (data: { data: SessionCommandData }) => void;
  const pending = new Promise<{ data: SessionCommandData }>((done) => { resolve = done; });
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action === "catalog") return { data: { catalog: [{ name: "btw", source: "builtin",
      aliases: [], unavailableReason: null, readOnly: true }] } };
    return pending;
  });
  const side = askSideQuestion(scope, request, "question");
  await waitFor(() => expect(request).toHaveBeenCalledTimes(2));
  side.close();
  resolve({ data: { questionId: "old" } });
  await side.receipt;
  side.close();
  expect(request).toHaveBeenCalledTimes(3);
  expect(request).toHaveBeenLastCalledWith(scope, { action: "command", name: "aside", args: "cancel old" });
});

test("reopens a sibling from a receipt and retries a corrupt draft without resubmitting", async () => {
  const text = "汉".repeat(6000) + "a".repeat(256143) + "🙂";
  const bytes = new TextEncoder().encode(text);
  const digest = Array.from(sha256(bytes), (b) => b.toString(16).padStart(2, "0")).join("");
  const open = vi.fn().mockResolvedValue(undefined);
  const receipts = new Map([[JSON.stringify(["origin", "tree"]), "submission"]]);
  let corrupt = true;
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action === "lookup" && op.submissionId === "submission") {
      return { state: { executionId: "tree", status: "succeeded", interruptRequested: false, outcome: null },
        data: { command: "tree", createdSessionId: "copy", createdContinuityId: "cid",
          draftRef: { version: 1, source: "original", size: bytes.length, sha256: digest } } };
    }
    if (op.action !== "command" || op.name !== "tree" || "submissionId" in op) throw Error();
    const offset = Number(op.args.split(":")[1]);
    if (op.args !== `draft-v1:${offset}:${digest}:original`) throw Error();
    const page = bytes.slice(offset, offset + 8192);
    if (corrupt) page[0] = 0;
    return { data: { offset, chunk: btoa(String.fromCharCode(...page)) } };
  });
  render(<SessionControls page="command" name="tree" scope={scope} request={request}
    pending={new Map()} historyReceipts={receipts} pendingKey="origin" canMutate onClose={vi.fn()} onHistoryChange={open} />);
  const resume = await screen.findByRole("button", { name: "Open new session" });
  fireEvent.click(resume);
  await screen.findByRole("alert");
  expect(open).not.toHaveBeenCalled();
  expect(receipts.size).toBe(1);
  corrupt = false;
  fireEvent.click(resume);
  await waitFor(() => expect(open).toHaveBeenCalledWith("copy", text, "cid", expect.any(Function)));
  expect(receipts.size).toBe(1);
  open.mock.calls[0][3](); // The target is bound and the editor has accepted the draft.
  expect(receipts.size).toBe(0);
});

test("a rejected side question never displays an answering status", async () => {
  const request: SessionOperationPort = async (_, op) => op.action === "catalog"
    ? { data: { catalog: [{ name: "btw", source: "builtin", aliases: [], unavailableReason: null, readOnly: true }] } }
    : { data: { status: "error", command: "btw" } };
  const side = askSideQuestion(scope, request, "question");
  render(<SessionControls page="command" name="btw" side={side} scope={scope} request={request}
    pending={new Map()} pendingKey="host" canMutate onClose={vi.fn()} />);
  expect(await screen.findByRole("alert")).toBeVisible();
  expect(screen.queryByRole("status")).toBeNull();
});


test("a missing navigation result can be read again after another command opens a sibling", async () => {
  const pending = new Map();
  const receipts = new Map<string, string>();
  const open = vi.fn().mockResolvedValue(undefined);
  const state = { executionId: "exec", status: "succeeded" as const, interruptRequested: false, outcome: null };
  let recovered = false;
  const request = vi.fn<SessionOperationPort>(async (_, op) => {
    if (op.action !== "lookup") throw Error("do not resubmit");
    if (op.submissionId === "fork-id") return { state, data: {
      command: "fork", createdSessionId: "sibling", createdContinuityId: "cid",
    } };
    if (op.submissionId !== "tree-id") throw Error();
    return recovered ? { state, data: { command: "tree", selected: "leaf", draft: "original" } } : { state };
  });
  const show = (name: string) => render(<SessionControls page="command" name={name} scope={scope} request={request}
    pending={pending} historyReceipts={receipts} pendingKey="origin" canMutate onClose={vi.fn()} onHistoryChange={open} />);
  const start = (name: string) => pending.set("origin", { id: name + "-id", action: "command", commandName: name,
    panelKey: JSON.stringify(["command", name, null, ""]), retryKey: name });
  start("tree");
  const tree = show("tree");
  await screen.findByRole("button", { name: "Check result" });
  expect(screen.queryByText("Session operation completed.")).toBeNull();
  expect(pending.size).toBe(0);
  tree.unmount();
  start("fork");
  const other = show("info");
  await waitFor(() => expect(receipts.size).toBe(2));
  other.unmount();
  const fork = show("fork");
  fireEvent.click(await screen.findByRole("button", { name: "Open new session" }));
  await waitFor(() => expect(open).toHaveBeenCalledOnce());
  open.mock.calls[0][3]();
  expect([...receipts.values()]).toEqual(["tree-id"]);
  fork.unmount();
  show("tree");
  const check = await screen.findByRole("button", { name: "Check result" });
  recovered = true;
  fireEvent.click(check);
  fireEvent.click(await screen.findByRole("button", { name: "Continue conversation" }));
  await waitFor(() => expect(open).toHaveBeenLastCalledWith(undefined, "original", undefined, expect.any(Function)));
  expect(request.mock.calls.some(([, op]) => op.action === "command")).toBe(false);
});
