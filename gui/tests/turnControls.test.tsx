/** Running text must stay separate from normal submits and the stop button. */
import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { MessageComposer } from "../src/MessageComposer";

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
  expect(change).toHaveBeenLastCalledWith("previous");
  view.rerender(<MessageComposer {...props} text="previous" />);
  fireEvent.keyDown(editor, { key: "ArrowDown" });
  expect(change).toHaveBeenLastCalledWith("unfinished");
});
