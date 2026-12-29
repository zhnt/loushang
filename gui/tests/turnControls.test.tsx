/** Running text must stay separate from normal submits and the stop button. */
import { act, fireEvent, render, renderHook, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { MessageComposer } from "../src/MessageComposer";
import { useTurnQueue } from "../src/TurnControls";
import type { SessionOperationPort } from "../src/client/sessionOperations";

test("running editor routes Enter and Alt+Enter without losing shortcuts or IME text", () => {
  const submit = vi.fn(), interrupt = vi.fn(), input = vi.fn(), take = vi.fn();
  render(<MessageComposer title="Active" text="keep working" onChange={vi.fn()}
    buttonDisabled={false} onSubmit={submit} onInterrupt={interrupt} onRunningInput={input} onTakeQueue={take} />);
  const editor = screen.getByRole("textbox");
  fireEvent.compositionStart(editor);
  fireEvent.keyDown(editor, { key: "Enter" });
  fireEvent.compositionEnd(editor);
  fireEvent.keyDown(editor, { key: "Enter", repeat: true });
  fireEvent.keyDown(editor, { key: "Enter", shiftKey: true });
  fireEvent.keyDown(editor, { key: "Enter" });
  fireEvent.keyDown(editor, { key: "Enter", altKey: true });
  fireEvent.keyDown(editor, { key: "ArrowUp", altKey: true });
  expect(input.mock.calls).toEqual([["steer"], ["followUp"]]);
  expect(take).toHaveBeenCalledOnce();
  expect(submit).not.toHaveBeenCalled();
  expect(interrupt).not.toHaveBeenCalled();
});

test("completes only available Host commands and keeps recalled user text separate from the draft", async () => {
  const submit = vi.fn(), change = vi.fn(), open = vi.fn();
  const port = { sessionId: "s", serviceInstanceId: "host", connectionEpoch: "1",
    request: vi.fn(async () => ({ data: { completions: ["/extensions", "/compact"], catalog: [
      { name: "extensions", source: "builtin", aliases: [], unavailableReason: null },
      { name: "compact", source: "builtin", aliases: [], unavailableReason: "model_required" },
    ] } })),
  };
  const props = { title: "Live", onSubmit: submit, onChange: change, commands: { port, open },
    attachmentScope: "s", buttonDisabled: false, messages: [
      { id: "1", role: "user", content: "previous", phase: "sent" },
      { id: "2", role: "assistant", content: "ignored", phase: "complete" },
    ] as const };
  const view = render(<MessageComposer {...props} text="/"/>);
  const editor = screen.getByRole("textbox");
  expect(await screen.findByRole("option", { name: /extensions/i })).toBeVisible();
  expect(screen.queryByText("/compact")).toBeNull();
  fireEvent.keyDown(editor, { key: "Tab" });
  expect(change).toHaveBeenLastCalledWith("/extensions ");
  view.rerender(<MessageComposer {...props} text="/extensions demo" />);
  expect(screen.queryByRole("option")).toBeNull();
  fireEvent.keyDown(editor, { key: "Enter" });
  expect(open).toHaveBeenCalledWith({ page: "extensions", args: "demo" });
  expect(submit).not.toHaveBeenCalled();
  view.rerender(<MessageComposer {...props} text="unfinished" />);
  fireEvent.keyDown(editor, { key: "ArrowUp" });
  expect(change).toHaveBeenLastCalledWith("/extensions demo");
  view.rerender(<MessageComposer {...props} text="/extensions demo" />);
  fireEvent.keyDown(editor, { key: "ArrowUp" });
  expect(change).toHaveBeenLastCalledWith("previous");
  view.rerender(<MessageComposer {...props} text="previous" />);
  fireEvent.keyDown(editor, { key: "ArrowDown" });
  expect(change).toHaveBeenLastCalledWith("/extensions demo");
  view.rerender(<MessageComposer {...props} text="/extensions demo" />);
  fireEvent.keyDown(editor, { key: "ArrowDown" });
  expect(change).toHaveBeenLastCalledWith("unfinished");
});

test("typed arguments survive Enter, command history restores the draft and stays scoped", async () => {
  const change = vi.fn(), open = vi.fn();
  const port = { sessionId: "s", serviceInstanceId: "host", connectionEpoch: "1",
    request: vi.fn(async () => ({ data: { completions: ["on read grep"], catalog: [
      { name: "tools", source: "builtin", aliases: [], unavailableReason: null, readOnly: false },
    ] } })),
  };
  const props = { title: "Live", onSubmit: vi.fn(), onChange: change, commands: { port, open },
    attachmentScope: "s", buttonDisabled: false, messages: [] };
  const view = render(<MessageComposer {...props} text="/tools on read " />);
  const editor = screen.getByRole("textbox");
  await screen.findByRole("option");
  fireEvent.keyDown(editor, { key: "Tab" });
  expect(change).toHaveBeenLastCalledWith("/tools on read grep ");
  fireEvent.keyDown(editor, { key: "Enter" });
  expect(open).toHaveBeenCalledWith({ page: "tools", args: "on read" });
  view.rerender(<MessageComposer {...props} text={"line one\nline two"} />);
  change.mockClear();
  fireEvent.keyDown(editor, { key: "ArrowUp" });
  expect(change).not.toHaveBeenCalled();
  view.rerender(<MessageComposer {...props} text="draft" />);
  fireEvent.keyDown(editor, { key: "ArrowUp" });
  expect(change).toHaveBeenLastCalledWith("/tools on read");
  view.rerender(<MessageComposer {...props} text="/tools on read" />);
  expect(screen.queryByRole("option")).toBeNull();
  fireEvent.keyDown(editor, { key: "ArrowDown" });
  expect(change).toHaveBeenLastCalledWith("draft");
  change.mockClear();
  view.rerender(<MessageComposer {...props} attachmentScope="another" text="" />);
  fireEvent.keyDown(editor, { key: "ArrowUp" });
  expect(change).not.toHaveBeenCalled();
});

test("discovers a new admitted command and its alias without a dedicated panel", async () => {
  const open = vi.fn();
  const port = { sessionId: "s", serviceInstanceId: "host", connectionEpoch: "1",
    request: vi.fn(async () => ({ data: { catalog: [
      { name: "stats", description: "Statistics", source: "builtin", aliases: ["count"], unavailableReason: null, readOnly: true },
    ] } })),
  };
  render(<MessageComposer title="Live" text="/count" onSubmit={vi.fn()} onChange={vi.fn()}
    commands={{ port, open }} buttonDisabled={false} />);
  fireEvent.click(await screen.findByRole("option", { name: /count/ }));
  expect(open).toHaveBeenCalledWith(expect.objectContaining({ page: "command", name: "stats" }));
});

test("Enter immediately after paste runs only the current exact command once discovery finishes", async () => {
  const change = vi.fn(), open = vi.fn(), submit = vi.fn();
  const request = vi.fn(async () => ({ data: { catalog: [
    { name: "extensions", source: "builtin", aliases: [], unavailableReason: null },
  ], completions: ["example"] } }));
  const port = { sessionId: "s", serviceInstanceId: "host", connectionEpoch: "1", request };
  const props = { title: "Live", text: "/extensions ex", onSubmit: submit, onChange: change,
    commands: { port, open }, buttonDisabled: false };
  const view = render(<MessageComposer {...props} />);
  const editor = screen.getByRole("textbox");
  fireEvent.keyDown(editor, { key: "Enter" });
  fireEvent.keyDown(editor, { key: "Enter", repeat: true });
  await vi.waitFor(() => expect(open).toHaveBeenCalledWith({ page: "extensions", args: "ex" }));
  expect(open).toHaveBeenCalledTimes(1);
  expect(submit).not.toHaveBeenCalled();
  view.rerender(<MessageComposer {...props} text="" />);
  view.rerender(<MessageComposer {...props} />);
  fireEvent.keyDown(editor, { key: "Enter" });
  view.rerender(<MessageComposer {...props} text="/extensions e" />);
  await screen.findByRole("option", { name: "/extensions example" });
  expect(request).toHaveBeenLastCalledWith(expect.objectContaining({ sessionId: "s" }),
    { action: "catalog", prefix: "/extensions e" });
  expect(open).toHaveBeenCalledTimes(1);
  fireEvent.keyDown(editor, { key: "Tab" });
  expect(change).toHaveBeenLastCalledWith("/extensions example ");
});

const host = { serviceInstanceId: "host", connectionEpoch: "1" };

test.each(["steer", "followUp"] as const)("switching sessions cannot repeat a pending steer via %s", async (mode) => {
  const actions: string[] = [];
  let finish!: () => void;
  const waiting = new Promise<void>((resolve) => { finish = resolve; });
  const request: SessionOperationPort = async ({ sessionId }, op) => {
    if (op.action === "queue") return { data: { version: "v", steering: [], followUp: [] } };
    actions.push(sessionId);
    await waiting;
    return { accepted: true };
  };
  const port = (sessionId: string) => ({ ...host, sessionId, request });
  const commit = vi.fn();
  const hook = renderHook((p) => useTurnQueue(p, true, true, "once", "12", commit), { initialProps: port("A") });
  await act(async () => hook.result.current.onRunningInput!("steer"));
  hook.rerender(port("B"));
  await act(async () => hook.result.current.onRunningInput!("steer"));
  hook.rerender(port("A"));
  await act(async () => hook.result.current.onRunningInput?.(mode));
  await act(async () => finish());
  expect(actions).toEqual(["A", "B"]);
  expect(commit).toHaveBeenCalledTimes(2);
  expect(hook.result.current.busy).toBe(false);
});

test("a dropped withdrawal reply restores the inspected text once via receipt after reconnect", async () => {
  let nonce = "", writes = 0, online = false;
  const request: SessionOperationPort = async (_, op) => {
    if (op.action === "queue") return { data: { version: "v", steering: [], followUp: writes ? [] : ["keep"] } };
    if (op.action === "takeQueue") {
      writes++;
      nonce = op.nonce;
      throw Error("lost");
    }
    if (op.action === "queueReceipt" && online && nonce && nonce === op.nonce) return { data: { taken: true } };
    throw Error("disconnected");
  };
  const commit = vi.fn(), port = { ...host, sessionId: "A", request };
  const hook = renderHook((p) => useTurnQueue(p, true, true, "", "12", commit), { initialProps: port });
  await act(async () => {});
  await act(async () => hook.result.current.onTakeQueue!());
  expect(commit).not.toHaveBeenCalled();
  online = true;
  await act(async () => hook.rerender({ ...port, connectionEpoch: "2" }));
  expect(writes).toBe(1);
  expect(commit).toHaveBeenCalledExactlyOnceWith("A", "restored", "keep");
});
