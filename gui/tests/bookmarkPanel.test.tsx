/** Bookmark panel regressions using the same session command port as the live GUI. */
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { HarnessGui } from "../src/App";
import { BookmarkPanel } from "../src/BookmarkPanel";
import { createMockAppClient } from "./support/mockAppClient";
import type { HarnessClientUiPort } from "../src/client/model";
import type { SessionCommandData, SessionOperationPort } from "../src/client/sessionOperations";

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function () { this.open = true; };
});

const fullText = "长原文-第一页-" + "内容".repeat(20);
const pageTwo = "长原文-第二页-结尾";
const firstId = "rec-early-user";

test("a pin outside the current results keeps its name and draft across searches", async () => {
  const request: SessionOperationPort = async (_, operation) => {
    if (operation.action !== "command" || operation.name !== "bookmark") return null;
    const payload = JSON.parse(operation.args);
    if (payload.op === "show" && payload.recordId === firstId) {
      return { data: {
        v: 1, op: "show", revision: 3, bookmark: { recordId: firstId, name: "原始问题" },
        record: { recordId: firstId, role: "user", text: "question" },
      } };
    }
    return { data: {
      v: 1, op: "list", revision: 4, complete: true,
      bookmarks: [{ recordId: "other", name: payload.query ?? "initial", role: "assistant", text: "reply" }],
    } };
  };
  render(<BookmarkPanel request={request} enabled
    scope={{ sessionId: "test", serviceInstanceId: "host", connectionEpoch: "1" }}
    target={{ recordId: firstId, role: "user", text: "question" }} />);
  const name = await screen.findByDisplayValue("原始问题");
  fireEvent.change(name, { target: { value: "编辑中的名称" } });
  fireEvent.change(screen.getByRole("searchbox"), { target: { value: "other result" } });
  await screen.findByText("other result");
  expect(name).toHaveValue("编辑中的名称");
});

test("a late bookmark search cannot overwrite a newer result", async () => {
  let finishFirst!: () => void;
  const first = new Promise<void>((resolve) => { finishFirst = resolve; });
  const request: SessionOperationPort = async (_, operation) => {
    if (operation.action !== "command" || operation.name !== "bookmark") return null;
    const { query } = JSON.parse(operation.args) as { query?: string };
    if (query === "old") await first;
    return { data: {
      v: 1, op: "list", revision: 3, complete: true,
      bookmarks: [{ recordId: firstId, name: query ?? "initial", role: "user", text: "message" }],
    } };
  };
  render(<HarnessGui client={await liveClient(request)} />);
  fireEvent.click(await screen.findByRole("button", { name: "Bookmarks" }));
  const search = await screen.findByRole("searchbox", { name: "Search bookmarks" });
  fireEvent.change(search, { target: { value: "old" } });
  fireEvent.change(search, { target: { value: "new" } });
  await screen.findByText("new");
  await act(async () => { finishFirst(); });
  expect(screen.getByText("new")).toBeInTheDocument();
  expect(screen.queryByText("old")).not.toBeInTheDocument();
});

async function liveClient(request: SessionOperationPort): Promise<HarnessClientUiPort> {
  const sample = await createMockAppClient().snapshot();
  const session = { ...sample.sessions[0], status: "idle" as const, execution: null };
  return {
    snapshot: async () => ({
      ...sample,
      connection: "connected",
      selectedSessionId: session.id,
      sessions: [session],
      source: { kind: "live", serviceInstanceId: "host", connectionEpoch: "1", muxSpaceId: "mux" },
    }),
    subscribe: () => () => {},
    submitText: vi.fn(),
    interrupt: vi.fn(),
    sessionOperation: request,
  };
}

test("bookmark panel pages long original text and keeps the draft after closing", async () => {
  const calls: string[] = [];
  const request = vi.fn<SessionOperationPort>(async (_, operation) => {
    if (operation.action !== "command" || operation.name !== "bookmark") return null;
    const payload = JSON.parse(operation.args) as { v: number; op: string; recordId?: string; cursor?: string };
    calls.push(`${payload.op}:${payload.cursor ?? ""}`);
    if (payload.op === "list") {
      return { data: {
        v: 1, op: "list", revision: 3, complete: true,
        bookmarks: [{ recordId: firstId, name: "早期决定", role: "user", text: "长原文" }],
      } satisfies SessionCommandData };
    }
    if (payload.op === "show" && !payload.cursor) {
      return { data: {
        v: 1, op: "show", revision: 3, textOffset: 0, textComplete: false, nextText: "show:3:rec-early-user:9:abc",
        bookmark: { recordId: firstId, name: "早期决定" },
        record: { recordId: firstId, role: "user", text: fullText },
        previous: null, next: { recordId: "rec-next", text: "下一条" },
      } satisfies SessionCommandData };
    }
    if (payload.op === "show" && payload.cursor === "show:3:rec-early-user:9:abc") {
      return { data: {
        v: 1, op: "show", revision: 3, textOffset: 9, textComplete: true,
        bookmark: { recordId: firstId, name: "早期决定" },
        record: { recordId: firstId, role: "user", text: pageTwo },
        previous: null, next: { recordId: "rec-next", text: "下一条" },
      } satisfies SessionCommandData };
    }
    throw Error("unexpected " + operation.args);
  });
  render(<HarnessGui client={await liveClient(request)} />);
  const input = await screen.findByRole("textbox");
  fireEvent.change(input, { target: { value: "keep this draft" } });

  // The work dock is open by default; switch to the bookmarks tab.
  fireEvent.click(await screen.findByRole("button", { name: "Bookmarks" }));
  await screen.findByText("早期决定");
  fireEvent.click(screen.getByText("早期决定"));
  await screen.findByText(fullText);
  expect(screen.getByText("下一条")).toBeInTheDocument();

  // Continue reading the long original text.
  fireEvent.click(screen.getByRole("button", { name: "Read more" }));
  await waitFor(() => expect(screen.getByText(fullText + pageTwo)).toBeInTheDocument());
  expect(calls).toContain("show:show:3:rec-early-user:9:abc");

  // Close the dock; the draft in the composer must be untouched.
  fireEvent.click(screen.getByRole("button", { name: "Close Work Dock" }));
  await waitFor(() => expect(screen.getByRole("textbox")).toHaveValue("keep this draft"));
});
