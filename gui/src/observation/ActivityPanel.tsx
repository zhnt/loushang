import { signedIn, accessRequest } from "../access/session";
import { invoke } from "@tauri-apps/api/core";
import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { randomId } from "../client/randomId";
import type { WebLiveClient } from "../client/webLiveClient";
import "./activity.css";

type Status = {
  phase: "connecting" | "waiting" | "confirm" | "sharing" | "watching" | "stopping" | "stopped" | "disconnected" | "received" | "transferred" | "unconfirmed";
  mux?: string;
  workspace?: string;
  viewId?: string;
  code?: string;
  cursors?: string[];
  pid?: number;
};
type Adopt = (workspace: string, id: string) => void;
type Start = { action: "give"; workspace: string; epoch: string; viewId: string } |
  { action: "receive"; code: string } | { action: "watch" | "serviceWatch" } |
  { action: "share" | "serviceShare"; code: string; workspace: string; epoch: string; viewId: string };
type Request = Start | { action: "status" | "stop" | "confirm" };
type Call = (id: string, request: Request) => Promise<Status | null>;
type Client = Pick<WebLiveClient, "activityTarget" | "retireControl">;
type Session = { id: string; request: Start; service: boolean; owner?: Client };
const native: Call = (id, request) => signedIn()
  ? accessRequest("activity", { id, request }, request.action === "stop")
  : invoke("pair_activity", { id, request });

function ActivityLink({ session, client, call, finish, ready, adopt }: {
  adopt?: Adopt;
  session: Session; client?: Client; call: Call;
  finish: (id: string, result?: Status["phase"]) => void;
  ready: (id: string) => void;
}) {
  const { t } = useTranslation("shell");
  const [status, setStatus] = useState<Status>({ phase: "connecting" });
  const [updates, setUpdates] = useState<number[]>([]);
  const submit = useRef<(action: "stop" | "confirm") => void>(() => {});
  const { id, request, service } = session;
  const transfer = request.action === "give" || request.action === "receive";
  const received = useRef(adopt);
  received.current = adopt;
  useEffect(() => {
    let committed = false;
    let active = true;
    let last: string[] | undefined;
    let next: number | undefined;
    let deadline: number | undefined;
    let serial = 0;
    function stop() {
      if (!active) return;
      active = false;
      window.clearTimeout(next);
      window.clearTimeout(deadline);
      if (serial) void call(id, { action: "stop" }).catch(() => {});
    }
    function disconnected() {
      if (!active) return;
      stop();
      finish(id, committed ? "unconfirmed" : "disconnected");
    }
    async function poll(input: Request) {
      if (!active) return;
      const revision = ++serial;
      window.clearTimeout(next);
      window.clearTimeout(deadline);
      try {
        if (!committed && "viewId" in request) {
          const current = client?.activityTarget?.();
          if (current?.viewId !== request.viewId || current.epoch !== request.epoch ||
              current.workspace !== request.workspace) return disconnected();
        }
        if (input.action === "confirm" && request.action === "give") {
          committed = true;
          client?.retireControl?.();
        }
        deadline = window.setTimeout(disconnected, 5000);
        const result = await call(id, input);
        if (!active) {
          if (input === request) void call(id, { action: "stop" }).catch(() => {});
          return;
        }
        if (revision !== serial) return;
        window.clearTimeout(deadline);
        if (!result || result.phase === "disconnected") return disconnected();
        if (result.phase === "received" && result.workspace && result.viewId) {
          active = false;
          finish(id, "received");
          received.current?.(result.workspace, result.viewId);
          return;
        }
        if (result.phase === "transferred") {
          active = false;
          finish(id, "transferred");
          return;
        }
        if (result.phase === "stopped") {
          active = false;
          finish(id, "stopped");
          return;
        }
        if (result.phase === "watching") {
          const values = result.cursors;
          if (!values || values.length > 64 || (last && values.length !== last.length)) return disconnected();
          const previous = last;
          const now = Date.now();
          setUpdates((times) => values.map((value, index) =>
            previous && previous[index] !== value ? now : times[index] ?? 0));
          last = values;
        }
        if (result.phase === "sharing" || result.phase === "watching") ready(id);
        setStatus(result);
        next = window.setTimeout(() => void poll({ action: "status" }), 500);
      } catch {
        if (revision === serial) disconnected();
      }
    }
    submit.current = (action) => {
      if (action === "stop" && !service) {
        stop();
        finish(id);
        return;
      }
      setStatus({ phase: action === "stop" ? "stopping" : "connecting" });
      void poll({ action });
    };
    if (session.owner !== client) return disconnected();
    queueMicrotask(() => { if (active) void poll(request); });
    window.addEventListener("pagehide", disconnected);
    return () => { window.removeEventListener("pagehide", disconnected); stop(); };
  }, [call, session, client, finish, ready, request, id, service]);

  return <section className="activity-link">
    {service && <strong>{transfer ? t("observer.control") : t("observer.service")}</strong>}
    {status.phase === "confirm" && status.pid ? <>
      <p>{transfer && status.mux ? t("observer.checkControl", { mux: status.mux, pid: status.pid }) : t("observer.consent", { pid: status.pid })}</p>
      <button type="button" disabled={transfer && !status.mux} onClick={() => submit.current("confirm")}>
        {request.action === "give" ? t("observer.giveYes") : request.action === "receive" ? t("observer.receiveYes")
          : "viewId" in request ? t("observer.allowShare") : t("observer.allowWatch")}
      </button>
    </> : status.phase === "waiting" ? <>
      <p>{transfer ? t("observer.transferInstruction") : service ? t("observer.serviceInstruction") : t("observer.instruction")}</p><code>{status.code}</code>
    </> : status.phase === "watching" ? <section className="activity-window">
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
    </section> : <p role="status">{status.phase === "sharing" ? t("observer.sharing")
      : status.phase === "stopping" ? t("observer.stopping") : t("observer.connecting")}
      {status.pid && <span> · PID {status.pid}</span>}</p>}
    <button type="button" disabled={status.phase === "stopping"} onClick={() => submit.current("stop")}>
      {t("observer.stop")}
    </button>
  </section>;
}

export function ActivityPanel({ client, close, call = native, adopt }: {
  adopt?: Adopt;
  client?: Client; close: () => void; call?: Call;
}) {
  const { t } = useTranslation("shell");
  const [transferCode, setTransferCode] = useState("");
  const [code, setCode] = useState("");
  const [links, setLinks] = useState<Session[]>([]);
  const [pending, setPending] = useState<string>();
  const [outcome, setOutcome] = useState<Status["phase"]>();
  const target = client?.activityTarget?.();
  const ready = useCallback((id: string) => setPending(value => value === id ? undefined : value), []);
  const finish = useCallback((id: string, phase?: Status["phase"]) => {
    setLinks(values => values.filter(item => item.id !== id));
    ready(id);
    setOutcome(phase);
  }, [ready]);
  function begin(request: Start) {
    const id = randomId();
    setCode("");
    setTransferCode("");
    setOutcome(undefined);
    setPending(id);
    setLinks(values => [...values, { id, request, service: ["receive", "give"].includes(request.action) || request.action.startsWith("service"),
      owner: "viewId" in request ? client : undefined }]);
  }
  return <aside className="activity-panel" aria-label={t("observer.pair")}>
    <header><strong>{t("observer.pair")}</strong>
      <button type="button" onClick={close}>{t("observer.close")}</button></header>
    {links.map(link => <ActivityLink key={link.id} session={link} call={call} adopt={adopt}
      client={"viewId" in link.request ? client : undefined} finish={finish} ready={ready} />)}
    {outcome === "disconnected" && <p role="status">{t("observer.disconnected")}</p>}
    {outcome === "unconfirmed" && <p role="status">{t("observer.unconfirmed")}</p>}
    {outcome === "transferred" && <p role="status">{t("observer.transferred")}</p>}
    {outcome === "stopped" && <p role="status">{t("observer.stopped")}</p>}
    {!pending && links.length < 8 && links.every(link => link.service) && <>
      {!signedIn() && !links.length && <>
        <p>{t("observer.description")}</p>
        <button type="button" onClick={() => begin({ action: "watch" })}>{t("observer.watch")}</button>
      </>}
      {links.every(link => "viewId" in link.request) &&
        <button type="button" onClick={() => begin({ action: "serviceWatch" })}>{t("observer.serviceWatch")}</button>}
      {adopt && <>
        {!signedIn() && <p>{t("observer.transferSetup")}</p>}
        {target && <button type="button" onClick={() => begin({ action: "give", ...target })}>{t("observer.give")}</button>}
        <form onSubmit={event => { event.preventDefault(); begin({ action: "receive", code: transferCode }); }}>
          <label>{t("observer.transferCode")}<input autoComplete="off" spellCheck={false} maxLength={35}
            value={transferCode} onChange={e => setTransferCode(e.target.value)} /></label>
          <button type="submit" disabled={!/^T1-[0-9a-f]{32}$/.test(transferCode)}>{t("observer.receive")}</button>
        </form>
      </>}
      {target && <form onSubmit={(e) => {
        e.preventDefault();
        begin({ action: code.trim().startsWith("S1-") ? "serviceShare" : "share", code: code.trim(), ...target });
      }}>
        <label>{t("observer.code")}<input value={code} maxLength={46} autoComplete="off" spellCheck={false}
          onChange={e => setCode(e.target.value)} /></label>
        <p>{t("observer.trust")}</p>
        {!signedIn() && code.trim().startsWith("S1-") && <p>{t("observer.enableService")}</p>}
        <button type="submit" disabled={!code.trim() || ((signedIn() || !!links.length) && !code.trim().startsWith("S1-"))}>
          {t("observer.share")}
        </button>
      </form>}
    </>}
  </aside>;
}
