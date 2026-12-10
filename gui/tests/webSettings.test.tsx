import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { invoke } from "@tauri-apps/api/core";
import { WebSettings } from "../src/WebSettings";

vi.mock("@tauri-apps/api/core", () => ({ invoke: vi.fn() }));

it("warns before applying, then reports the active address", async () => {
  vi.mocked(invoke)
    .mockResolvedValueOnce({ bind: "127.0.0.1", port: 1422, ensure: true })
    .mockResolvedValueOnce({ state: "running", managed: true, url: "http://127.0.0.1:1423" });
  const applied = vi.fn();
  render(<WebSettings onApplied={applied} />);
  const address = await screen.findByLabelText("Listen address");
  const apply = screen.getByRole("button", { name: "Apply" });
  expect(apply).toHaveAccessibleDescription(/Browser connections will be interrupted/);
  fireEvent.change(address, { target: { value: "0.0.0.0" } });
  expect(apply).toHaveAccessibleDescription(/anyone who can reach this port.*without signing in/);
  fireEvent.change(screen.getByLabelText("Port"), { target: { value: "1423" } });
  fireEvent.click(screen.getByLabelText("Start automatically with local AppHost"));
  fireEvent.click(apply);
  await waitFor(() => expect(applied).toHaveBeenCalledOnce());
  expect(invoke).toHaveBeenLastCalledWith("web_settings", { settings: { bind: "0.0.0.0", port: 1423, ensure: false } });
  expect(screen.getByRole("status")).toHaveTextContent("http://127.0.0.1:1423");
});
