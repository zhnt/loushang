import enShell from "../i18n/locales/en-US/shell.json";
import zhShell from "../i18n/locales/zh-CN/shell.json";
import enWorkspace from "../i18n/locales/en-US/workspace.json";
import zhWorkspace from "../i18n/locales/zh-CN/workspace.json";
import { appName } from "../branding";
import { useEffect, useRef } from "react";
import { invoke, isTauri } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { listen } from "@tauri-apps/api/event";

export type TrayAction = "enable" | "info" | "reconnect" | "start" | "stop" | "restart";
export type TrayConnection = "connected" | "connecting" | "disconnected" | "unknown";
export interface TrayHost {
  id: string;
  name: string;
  selected: boolean;
  connection: TrayConnection;
  service: "running" | "stopped" | "starting" | "stopping" | "unknown";
  busy: boolean;
  manageable: boolean;
  canStop?: boolean;
  canEnable?: boolean;
  configureStart?: boolean;
  webUrl?: string;
}
export interface TrayModel { userName: string; language: string; hosts: TrayHost[] }
export function availableTrayAction(host: TrayHost, action: TrayAction): boolean {
  if (action === "info") return true;
  if (host.busy) return false;
  if (action === "enable") return !host.selected && host.canEnable !== false;
  // Reconnect is also the recovery path when status/identity is unavailable.
  if (action === "reconnect") return true;
  if (!host.manageable) return false;
  if (action === "start") return host.service === "stopped" || host.configureStart === true;
  return host.service === "running" && host.canStop !== false;
}
export function trayProjection(model: TrayModel, revision: number) {
  const chinese = model.language.startsWith("zh");
  const shell = chinese ? zhShell : enShell;
  const text = shell.tray;
  const separator = chinese ? "：" : ": ";
  const current = model.hosts.find((host) => host.selected);
  return {
    revision, userName: model.userName || text.user,
    currentLabel: current ? `${text.current}${separator}${current.name} · ${text[current.connection]}` : text.none,
    showLabel: text.showLabel, webLabel: text.webLabel, manageLabel: text.manageLabel,
    quitLabel: shell.quitApp.replace("{{appName}}", () => appName), enableLabel: text.enableLabel, infoLabel: text.infoLabel,
    reconnectLabel: text.reconnectLabel, stopLabel: text.stopLabel,
    restartLabel: (chinese ? zhWorkspace : enWorkspace).localHost.restart,
    webLocal: current?.id === "local",
    webUrl: current?.webUrl ?? null,
    hosts: model.hosts.map((host) => ({
      id: host.id, label: `${host.name}${host.selected ? " ✓" : ""} · ${text[host.connection]}`,
      serviceLabel: `${text.service}${separator}${text[host.service]}`,
      startLabel: host.configureStart ? `${text.startLabel}…` : text.startLabel,
      enable: availableTrayAction(host, "enable"), reconnect: availableTrayAction(host, "reconnect"),
      start: availableTrayAction(host, "start"), stop: availableTrayAction(host, "stop"),
      restart: availableTrayAction(host, "restart"),
    })),
  };
}
export function ownsSystemTray() {
  return isTauri() && getCurrentWindow().label === "main";
}

let nextRevision = 0;
let updates: Promise<unknown> = Promise.resolve();
/** Serializes projections and ignores clicks from menus replaced during Host changes. */
export function useSystemTray(model: TrayModel, action: (hostId: string, action: TrayAction) => void, onError: (error: string) => void) {
  const latest = useRef({ model, action, onError });
  latest.current = { model, action, onError };
  const revision = useRef(0);
  const ready = useRef<Promise<unknown>>(Promise.resolve());
  useEffect(() => {
    if (!ownsSystemTray()) return;
    let active = true;
    const release = listen<{ revision: number; hostId: string; action: TrayAction }>("gui://tray-host-action", ({ payload }) => {
      if (!active || payload.revision !== revision.current) return;
      const host = latest.current.model.hosts.find((item) => item.id === payload.hostId);
      if (host && ["enable", "info", "reconnect", "start", "stop", "restart"].includes(payload.action) && availableTrayAction(host, payload.action)) {
        latest.current.action(payload.hostId, payload.action);
      }
    }, { target: "main" });
    ready.current = release;
    const errors = listen<string>("gui://tray-error", ({ payload }) => { if (active) latest.current.onError(payload); }, { target: "main" });
    return () => { active = false; void release.then((stop) => stop()); void errors.then((stop) => stop()); };
  }, []);
  const key = JSON.stringify(trayProjection(model, 0));
  useEffect(() => {
    if (!ownsSystemTray()) return;
    const current = ++nextRevision;
    revision.current = current;
    const projection = trayProjection(latest.current.model, current);
    updates = updates.catch(() => {}).then(async () => {
      await ready.current;
      if (revision.current === current) await invoke("sync_tray", { projection });
    }).catch((error) => { console.warn("Unable to update system tray", error); });
  }, [key]);
}
