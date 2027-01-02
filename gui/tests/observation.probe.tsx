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

it("requires a fresh service confirmation, survives an unrelated view and waits for stop", async () => {
  vi.useFakeTimers();
  const call = vi.fn().mockResolvedValueOnce({ phase: "waiting", code: "S1-first" })
    .mockResolvedValueOnce({ phase: "confirm", pid: 1024 })
    .mockResolvedValueOnce({ phase: "watching", cursors: ["3"] })
    .mockResolvedValueOnce({ phase: "stopping" })
    .mockResolvedValueOnce({ phase: "stopped" });
  const { rerender } = render(<ActivityPanel call={call} close={vi.fn()} />);
  fireEvent.click(screen.getByText("Watch service activity"));
  await advance(0);
  const id = call.mock.calls[0][0];
  expect(screen.queryByText("Watch read-only activity")).toBeNull();
  await advance(500);
  expect(screen.getByText(/Check PID 1024/)).toBeVisible();
  fireEvent.click(screen.getByText("Watch read-only activity"));
  await advance(0);
  expect(call).toHaveBeenLastCalledWith(id, { action: "confirm" });
  rerender(<ActivityPanel call={call} close={vi.fn()} client={{ activityTarget: () => undefined }} />);
  expect(screen.getByText("Session 1")).toBeVisible();
  fireEvent.click(screen.getByText("Stop"));
  await advance(0);
  expect(call).toHaveBeenLastCalledWith(id, { action: "stop" });
  expect(screen.queryByText("Session 1")).toBeNull();
  expect(screen.queryByText(/confirmed the stop/)).toBeNull();
  await advance(500);
  expect(screen.getByText(/confirmed the stop/)).toBeVisible();
});

it("addresses two service shares independently", async () => {
  vi.useFakeTimers();
  const call = vi.fn().mockResolvedValue({ phase: "sharing" });
  const target = {workspace:"local",viewId:"same",epoch:"1"};
  render(<ActivityPanel call={call} close={vi.fn()} client={{activityTarget: () => target}} />);
  for (const code of ["S1-one","S1-two"]) {
    fireEvent.change(screen.getByLabelText("Pairing code"),{target:{value:code}});
    fireEvent.click(screen.getByText("Share this workspace"));
    await advance(0);
    expect(call).toHaveBeenLastCalledWith(expect.any(String),{action:"serviceShare",code,...target});
  }
  expect(call.mock.calls[0][0]).not.toEqual(call.mock.calls[1][0]);
  call.mockResolvedValueOnce({phase:"stopped"});
  fireEvent.click(screen.getAllByText("Stop")[0]);
  await advance(0);
  expect(call).toHaveBeenLastCalledWith(call.mock.calls[0][0],{action:"stop"});
  expect(screen.getAllByText("Sharing activity")).toHaveLength(1);
});

it("starts exactly once during the development remount", async () => {
  vi.useFakeTimers();
  const call = vi.fn().mockResolvedValue({ phase: "waiting", code: "S1-unique" });
  render(<ActivityPanel call={call} close={vi.fn()} />, { reactStrictMode: true });
  fireEvent.click(screen.getByText("Watch service activity"));
  await advance(0);
  expect(call).toHaveBeenCalledTimes(1);
  expect(screen.getByText("S1-unique")).toBeVisible();
});

it("retires the original registration before the final confirmation, including lost replies", async () => {
  vi.useFakeTimers();
  const retireControl = vi.fn();
  const client = { activityTarget: () => ({ workspace: "dev", viewId: "old", epoch: "2" }), retireControl };
  const call = vi.fn().mockResolvedValueOnce({ phase: "confirm", pid: 94, mux: "dev" })
    .mockImplementationOnce(async () => {
      expect(retireControl).toHaveBeenCalledTimes(1);
      throw new Error("lost acknowledgement");
    }).mockResolvedValue(null);
  render(<ActivityPanel call={call} close={vi.fn()} client={client} adopt={vi.fn()} />);
  fireEvent.click(screen.getByText("Give control"));
  await advance(0);
  expect(retireControl).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText("Confirm transfer"));
  await advance(6000);
  expect(screen.getByText(/Transfer unconfirmed/)).toBeVisible();
  expect(call.mock.calls.filter(([, req]) => req.action === "confirm")).toHaveLength(1);
});

it("adopts only the registration returned after explicit consent", async () => {
  vi.useFakeTimers();
  const adopt = vi.fn();
  const call = vi.fn().mockResolvedValueOnce({ phase: "confirm", pid: 44, mux: "dev" })
    .mockResolvedValueOnce({ phase: "received", workspace: "@handoff-test", viewId: "new" });
  render(<ActivityPanel call={call} close={vi.fn()} adopt={adopt} />);
  fireEvent.change(screen.getByLabelText("Transfer code"), { target: { value: "T1-" + "1".repeat(32) } });
  fireEvent.click(screen.getByText("Receive control"));
  await advance(0);
  expect(adopt).not.toHaveBeenCalled();
  fireEvent.click(screen.getByText("Accept control"));
  await advance(0);
  expect(adopt).toHaveBeenCalledWith("@handoff-test", "new");
});
