import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ActivityPanel } from "../src/observation/ActivityPanel";

async function advance(ms: number) {
  await act(async () => { await vi.advanceTimersByTimeAsync(ms); });
}

afterEach(() => { vi.useRealTimers(); });

it("watches without local control, hides cursor values and stops on disconnect", async () => {
  vi.useFakeTimers();
  const call = vi.fn()
    .mockResolvedValueOnce({ phase: "waiting", code: "123-code" })
    .mockResolvedValueOnce({ phase: "watching", cursors: ["18446744073709551614"] })
    .mockResolvedValueOnce({ phase: "watching", cursors: ["18446744073709551615"] })
    .mockResolvedValue(null);
  render(<ActivityPanel call={call} close={vi.fn()} />);
  expect(screen.queryByText("Share this workspace")).toBeNull();
  fireEvent.click(screen.getByText("Watch another client"));
  await advance(0);
  expect(screen.getByText("123-code")).toBeVisible();
  await advance(500);
  expect(screen.getByText("Read only")).toBeVisible();
  expect(screen.getByText("Session 1")).toBeVisible();
  expect(screen.getByText("No changes seen yet")).toBeVisible();
  await advance(500);
  expect(screen.getByText(/^Change seen at/)).toBeVisible();
  expect(screen.queryByText(/184467/)).toBeNull();
  await advance(7000);
  expect(screen.getByRole("status")).toHaveTextContent("disconnected");
  expect(screen.queryByText("Session 1")).toBeNull();
  expect(call).toHaveBeenCalledTimes(5);
});

it("discards a late sample after silence", async () => {
  vi.useFakeTimers();
  let settle!: (value: unknown) => void;
  const call = vi.fn().mockResolvedValueOnce({ phase: "watching", cursors: [] })
    .mockImplementationOnce(() => new Promise((resolve) => { settle = resolve; }))
    .mockResolvedValue(null);
  render(<ActivityPanel call={call} close={vi.fn()} />);
  fireEvent.click(screen.getByText("Watch another client"));
  await advance(0);
  expect(screen.getByRole("status")).toHaveTextContent("No sessions");
  await advance(5600);
  await act(async () => { settle({ phase: "watching", cursors: ["1"] }); });
  expect(screen.getByRole("status")).toHaveTextContent("disconnected");
  expect(call).toHaveBeenCalledTimes(3);
});

it("shares only the original view and stops on epoch change", async () => {
  vi.useFakeTimers();
  const call = vi.fn().mockResolvedValue({ phase: "sharing" });
  const target = { workspace: "local", viewId: "view", epoch: "1" };
  const client = { activityTarget: () => ({ ...target }) };
  render(<ActivityPanel client={client} call={call} close={vi.fn()} />);
  fireEvent.change(screen.getByLabelText("Pairing code"), { target: { value: "123-code" } });
  fireEvent.click(screen.getByText("Share this workspace"));
  await advance(0);
  expect(call).toHaveBeenCalledWith(expect.any(String), { action: "share", code: "123-code", ...target });
  target.epoch = "2";
  await advance(500);
  expect(call).toHaveBeenLastCalledWith(expect.any(String), { action: "stop" });
  expect(screen.getByRole("status")).toHaveTextContent("disconnected");
});
