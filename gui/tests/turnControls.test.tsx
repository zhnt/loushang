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
