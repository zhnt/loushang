import { accessRequest, foregroundPage } from "../access/session";
import { invoke, isTauri } from "@tauri-apps/api/core";

export async function webRequest<T>(request: Record<string, unknown>, connectionId?: string): Promise<T> {
  const bound = connectionId ? { operation: "host/request", connectionId, request } : request;
  if (isTauri()) return invoke<T>("client_settings", { request: connectionId ? bound : { operation: "remote-call", request } });
  if (foregroundPage()) return accessRequest<T>("loushang", bound, request.operation === "live" && request.action === "close");
  const response = await fetch("/api/loushang", {
    method: "POST", headers: { "Content-Type": "application/json", "X-Loushang-Client": "1" },
    body: JSON.stringify(bound), keepalive: request.operation === "live" && request.action === "close", signal: AbortSignal.timeout(110_000),
  });
  const value = await response.json();
  if (!response.ok || value.error) throw new Error(value.error ?? "host_unavailable");
  return value.result as T;
}

export function sharedSettings<T>(request: Record<string, unknown>): Promise<T> {
  return isTauri() ? invoke<T>("client_settings", { request }) : webRequest<T>(request);
}
