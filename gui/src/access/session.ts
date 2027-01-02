// The only copy of the Web login is scoped to this document and this listener.
const foreground = document.querySelector('meta[name="loushang-access"]')?.getAttribute("content") === "foreground";
let tab: string | undefined;
let closed = false;
let expiry: number | undefined;
const headers = { "Content-Type": "application/json", "X-Loushang-Client": "1" };
export const foregroundPage = () => foreground;
export const signedIn = () => foreground && !!tab && !closed;
export const ended = () => closed;
const endedEvent = new EventTarget();

export function onEnd(handle: () => void) {
  endedEvent.addEventListener("end", handle);
  return () => endedEvent.removeEventListener("end", handle);
}

export function signOut() {
  if (!foreground || closed) return;
  closed = true;
  const previous = tab;
  tab = undefined;
  window.clearTimeout(expiry);
  endedEvent.dispatchEvent(new Event("end"));
  if (previous) void fetch("/api/exit", {
    method: "POST", headers: { ...headers, "X-Loushang-Tab": previous },
    keepalive: true, body: "{}", redirect: "error", credentials: "omit",
  }).catch(() => {});
}
if (foreground) {
  window.addEventListener("pagehide", signOut);
  window.addEventListener("pageshow", event => { if (event.persisted) signOut(); });
}

export async function signIn(code: string) {
  if (!foreground || closed || tab) return false;
  const response = await fetch("/api/access", {
    method: "POST", headers, body: JSON.stringify({ code }), redirect: "error", credentials: "omit",
    signal: AbortSignal.timeout(5000),
  });
  const key = (await response.json()).result?.tab;
  if (!response.ok || closed || tab || typeof key !== "string" || !/^[0-9a-f]{64}$/.test(key)) return false;
  tab = key;
  expiry = window.setTimeout(signOut, 8 * 60 * 60 * 1000);
  return true;
}

export async function accessRequest<T>(route: "loushang" | "activity", body: object, keepalive = false): Promise<T> {
  const key = tab;
  if (!key || !signedIn()) throw new Error("host_unavailable");
  const response = await fetch("/api/" + route, {
    method: "POST", headers: { ...headers, "X-Loushang-Tab": key },
    body: JSON.stringify(body), redirect: "error", credentials: "omit", keepalive,
    signal: AbortSignal.timeout(route === "activity" ? 5000 : 110000),
  });
  const value = await response.json();
  if (key !== tab || closed) throw new Error("host_unavailable");
  if (response.status === 403 && route === "loushang") signOut();
  if (!response.ok || value.error) throw new Error(value.error ?? "host_unavailable");
  return value.result as T;
}
