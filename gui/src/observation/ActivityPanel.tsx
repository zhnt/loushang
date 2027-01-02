import { invoke } from "@tauri-apps/api/core";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { randomId } from "../client/randomId";
import type { WebLiveClient } from "../client/webLiveClient";
import "./activity.css";

type Status = { phase: "connecting" | "waiting" | "sharing" | "watching"; code?: string; cursors?: string[] };
type Request = { action: "watch" | "status" | "stop" } |
  { action: "share"; code: string; workspace: string; epoch: string; viewId: string };
type Call = (id: string, request: Request) => Promise<Status | null>;
const native: Call = (id, request) => invoke("pair_activity", { id, request });

export function ActivityPanel({ client, close, call = native }: {
  client?: Pick<WebLiveClient, "activityTarget">; close: () => void; call?: Call;
}) {
  const { t } = useTranslation("shell");
  const [code, setCode] = useState("");
  const [session, setSession] = useState<{ id: string; request: Request; owner: typeof client }>();
  const [status, setStatus] = useState<Status | null>();
  const [updates, setUpdates] = useState<number[]>([]);
  const target = client?.activityTarget?.();

  useEffect(() => {
    if (!session) return;
    const { id, request } = session;
    let active = true;
    let last: string[] | undefined;
    let next: number | undefined;
    let deadline: number | undefined;
    function stop() {
      if (!active) return;
      active = false;
      window.clearTimeout(next);
      window.clearTimeout(deadline);
      void call(id, { action: "stop" }).catch(() => {});
    }
    function disconnected() {
      if (!active) return;
      stop();
      setStatus(null);
      setSession(undefined);
    }
    async function poll(input: Request) {
      try {
        if (request.action === "share") {
          const current = client?.activityTarget?.();
          if (current?.viewId !== request.viewId || current.epoch !== request.epoch) return disconnected();
        }
        deadline = window.setTimeout(disconnected, 5000);
        const result = await call(id, input);
        if (!active) {
          if (input.action !== "status") void call(id, { action: "stop" }).catch(() => {});
          return;
        }
        window.clearTimeout(deadline);
        if (!result) return disconnected();
        if (result.phase === "watching") {
          const values = result.cursors;
          if (!values || values.length > 64 || (last && values.length !== last.length)) return disconnected();
          const previous = last;
          const now = Date.now();
          setUpdates((times) => values.map((value, index) =>
            previous && previous[index] !== value ? now : times[index] ?? 0));
          last = values;
        }
        setStatus(result);
        next = window.setTimeout(() => void poll({ action: "status" }), 500);
      } catch {
        disconnected();
      }
    }
    if (session.owner !== client) return disconnected();
    void poll(request);
    window.addEventListener("pagehide", disconnected);
    return () => { window.removeEventListener("pagehide", disconnected); stop(); };
  }, [call, session, client]);

  function begin(request: Request) {
    setCode("");
    setUpdates([]);
    setStatus({ phase: "connecting" });
    setSession({ id: randomId(), request, owner: client });
  }

  return <aside className="activity-panel" aria-label={t("observer.pair")}>
    <header><strong>{t("observer.pair")}</strong>
      <button type="button" onClick={close}>{t("observer.close")}</button></header>
    {!session ? <>
      {status === null && <p role="status">{t("observer.disconnected")}</p>}
      <p>{t("observer.description")}</p>
      <button type="button" onClick={() => begin({ action: "watch" })}>{t("observer.watch")}</button>
      {target && <form onSubmit={(e) => { e.preventDefault(); begin({ action: "share", code: code.trim(), ...target }); }}>
        <label>{t("observer.code")}<input value={code} maxLength={43} autoComplete="off" spellCheck={false}
          onChange={e => setCode(e.target.value)} /></label>
        <p>{t("observer.trust")}</p>
        <button type="submit" disabled={!code.trim()}>{t("observer.share")}</button>
      </form>}
    </> : <>
      {status?.phase === "waiting" ? <><p>{t("observer.instruction")}</p><code>{status.code}</code></>
        : status?.phase === "watching" ? <section className="activity-window">
          <header><strong>{t("observer.title")}</strong><span>{t("observer.readOnly")}</span></header>
          {!updates.length ? <div role="status">{t("observer.empty")}</div> :
            <ol>{updates.map((updated, index) => (
              <li key={index}>
                <span>{t("observer.member", { number: index + 1 })}</span>
                <span className={updated ? "changed" : undefined}>{updated
                  ? t("observer.changed", { time: new Date(updated).toLocaleTimeString() })
                  : t("observer.unchanged")}</span>
              </li>
            ))}</ol>}
        </section>
        : <p role="status">{status?.phase === "sharing" ? t("observer.sharing") : t("observer.connecting")}</p>}
      <button type="button" onClick={() => { setSession(undefined); setStatus(undefined); }}>{t("observer.stop")}</button>
    </>}
  </aside>;
}
