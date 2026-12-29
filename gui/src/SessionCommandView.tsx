/** Presentation and client file selection for shared Hosted history and side actions. */
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { archivePort } from "./client/sessionArchive";
import type { SessionCommandData, SessionOperationPort, SessionOperationScope } from "./client/sessionOperations";

interface Props {
  data?: SessionCommandData;
  name: string;
  args: string;
  request: SessionOperationPort;
  scope: SessionOperationScope;
  enabled: boolean;
  submit: (args: string) => void;
  open: (id?: string, text?: string, continuityId?: string) => Promise<void>;
}

export function SessionCommandView({ data, name, args, request, scope, enabled, submit, open }: Props) {
  const { t, i18n } = useTranslation("session");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [saved, setSaved] = useState(false);
  const [answer, setAnswer] = useState("");
  const [older, setOlder] = useState<SessionCommandData[]>([]);
  const picker = useRef<HTMLInputElement>(null);
  const mounted = useRef(false);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const { sessionId, serviceInstanceId, connectionEpoch } = scope;
  const question = data?.questionId;
  useEffect(() => {
    if (!question) return;
    let active = true;
    let finished = false;
    const control = (verb: string) => request({ sessionId, serviceInstanceId, connectionEpoch },
      { action: "command", name: "aside", args: verb + " " + question });
    async function poll() {
      while (active) {
        const reply = await control("get");
        if (!active) return;
        if (!reply?.data?.pending) {
          if (!reply?.data?.answer) throw Error("question_failed");
          finished = true;
          setAnswer(reply.data.answer);
          return;
        }
        await new Promise((resolve) => setTimeout(resolve, 350));
      }
    }
    const timer = setTimeout(() => void poll().catch(() => { if (active) setError(true); }), 0);
    return () => {
      active = false;
      clearTimeout(timer);
      if (!finished) void control("cancel").catch(() => {});
    };
  }, [question, sessionId, serviceInstanceId, connectionEpoch, request]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(false);
    try { await action(); } catch { setError(true); } finally { setBusy(false); }
  }
  const port = archivePort(scope, request);
  const next = (older[older.length - 1] ?? data)?.next;
  const nodes = [data, ...older].flatMap((page) => page?.nodes ?? []);
  const disabled = !enabled || busy;
  const choose = (format: string) => <button type="button" disabled={disabled} className="secondary-button"
    onClick={() => submit(format)}>{format.toUpperCase()}</button>;
  return <>
    {name === "recovery" && data?.results && <p className="session-controls-hint">
      {t("history.results", { ...data.results })}
    </p>}
    {data?.createdSessionId ? <div className="session-name">
      <button className="secondary-button" disabled={busy} onClick={() => void run(() => open(data.createdSessionId, data.draft, data.createdContinuityId))}>{t("history.open")}</button>
    </div> : data?.selected ? <div className="session-name">
      <button className="secondary-button" disabled={busy} onClick={() => void run(() => open(undefined, data.draft))}>{t("history.resume")}</button>
    </div> : name === "export" ? <>
      {data?.token ? <div className="session-name">
        <button className="secondary-button" disabled={busy || saved}
          onClick={() => void run(async () => setSaved(await port.save(data, i18n.language.startsWith("zh"))))}>
          {saved ? t("history.saved") : t("history.save")}</button>
      </div> : <div className="session-name">{choose("html")}{choose("jsonl")}{choose("zip")}</div>}
      <p className="session-controls-hint">{t("history.archive")}</p>
    </> : name === "import" ? <div className="session-name">
      <input hidden ref={picker} type="file" accept=".jsonl,.zip" onChange={(event) => {
        const file = event.target.files?.[0];
        event.target.value = "";
        if (file) void run(async () => { const receipt = await port.upload(file); if (mounted.current) submit(receipt); });
      }} />
      <button type="button" className="secondary-button" disabled={disabled} onClick={() => picker.current?.click()}>{t("history.file")}</button>
    </div> : data?.nodes ? <>
      <p className="session-controls-hint">{t(data.detached ? "history.detached" : name === "tree" ? "history.tree" : "history.branch")}</p>
      <ul className="session-tool-list">{nodes.map((node) => <li key={node.id}>
        <button className="project-chat" disabled={disabled || data.detached} onClick={() => submit(node.id)}>{node.text}</button>
        <div className="session-tool-description">{node.active && t("history.current")} {node.parent && node.parent.slice(0, 8) + " → "}{node.id.slice(0, 8)}</div>
      </li>)}</ul>
      {next != null && <div className="session-name"><button className="secondary-button" disabled={busy} onClick={() => void run(async () => {
        const reply = await request(scope, { action: "command", name, args: "page:" + next });
        if (!reply?.data?.nodes) throw Error("page_failed");
        setOlder([...older, reply.data]);
      })}>{t("history.more")}</button></div>}
    </> : name === "btw" ? <>
      <strong>{args}</strong>
      {answer ? <pre style={{ whiteSpace: "pre-wrap" }}>{answer}</pre> : !error && <p role="status">{t("history.asking")}</p>}
    </> : data?.output != null ? <>
      <pre style={{ whiteSpace: "pre-wrap" }}>{data.output}</pre>
      <small>{t("turn.exit", { code: data.exitCode ?? "—" })} {data.truncated && t("turn.earlier")}</small>
    </> : data && data.status !== "error" && !data.catalog && <pre>{JSON.stringify(data, null, 2)}</pre>}
    {busy && <p role="status">{t("sessionControls.loading")}</p>}
    {(error || (name === "btw" && data?.status === "error")) && <p role="alert">{t("history.failed")}</p>}
  </>;
}
