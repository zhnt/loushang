// Live controller projections only. The Host owns input delivery and command lifetime.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { randomId } from "./client/randomId";
import { inspectQueue, type SessionCommandData, type SessionJob, type SessionOperationPort, type SessionOperationScope } from "./client/sessionOperations";

type Port = SessionOperationScope & { request: SessionOperationPort };
type Withdrawal = { version: string; nonce: string; text: string };
type Queue = { activity?: string; executionId?: string; elapsed?: number; version: string; steering: readonly string[]; followUp: readonly string[] };

/** A recovery suggestion is a draft. Only a normal send creates another turn. */
export function useFailedTurn(port: Port | undefined, executionId?: string) {
  const [read, setRead] = useState<{ port: Port; data: SessionCommandData }>();
  useEffect(() => {
    if (!port || !executionId) return;
    let active = true;
    const { request, ...scope } = port;
    void request(scope, { action: "command", name: "recovery", args: "" }).then((reply) => {
      const data = reply?.data;
      if (active && data?.executionId === executionId && data.command === "recovery" && data.results
        && [data.results.completed, data.results.skipped, data.results.errors].every((n) => Number.isSafeInteger(n) && n >= 0))
        setRead({ port, data });
    }).catch(() => {});
    return () => { active = false; };
  }, [port, executionId]);
  return read && read.port === port && read.data.executionId === executionId ? read.data : undefined;
}

/** Read on attachment changes and during execution. Never replay a write on reconnect. */
export function useTurnQueue(port: Port | undefined, running: boolean, enabled: boolean, text: string,
  observedCursor: string | undefined, commit: (sessionId: string, action: "sent" | "restored", value: string) => void,
  host = port?.serviceInstanceId) {
  const { t } = useTranslation("session");
  const [snapshot, setSnapshot] = useState<{ port: Port; queue?: Queue }>();
  const [revision, refresh] = useState(0);
  const [feedback, setFeedback] = useState<{ port: Port; message: string }>();
  // Ports are recreated on A → B → A. The original waiter still owns A.
  const key = JSON.stringify([host, port?.sessionId]);
  const writing = useRef(new Set<string>());
  const recovering = useRef(new Map<string, Withdrawal>());
  const currentHost = useRef(host);
  useLayoutEffect(() => {
    if (host && host !== currentHost.current) {
      recovering.current.clear();
      currentHost.current = host;
    }
  }, [host]);
  const queue = snapshot?.port === port ? snapshot?.queue : undefined;
  const busy = writing.current.has(key) || recovering.current.has(key);
  const ready = port && enabled && !busy;
  useEffect(() => {
    if (!port) return;
    const { request, ...scope } = port;
    let active = true;
    let timer: number | undefined;
    async function read() {
      const pending = recovering.current.get(key);
      if (pending) {
        // Reconnects may query the receipt, never resubmit the withdrawal.
        const reply = await request(scope, { action: "queueReceipt", version: pending.version,
          nonce: pending.nonce }).catch(() => null);
        if (!active || recovering.current.get(key) !== pending) return;
        if (!reply?.data?.taken && !reply?.data?.changed) {
          setSnapshot({ port: port! });
          return;
        }
        recovering.current.delete(key);
        if (reply.data.taken) commit(scope.sessionId, "restored", pending.text);
        else setFeedback({ port: port!, message: t("turn.changed") });
      }
      const data = await inspectQueue(request, scope, () => active).catch(() => undefined);
      if (!active) return;
      const value = data?.version && Array.isArray(data.steering) && Array.isArray(data.followUp)
        && data.steering.every((v) => typeof v === "string") && data.followUp.every((v) => typeof v === "string")
        ? { version: data.version, steering: data.steering, followUp: data.followUp,
            activity: data.activity, executionId: data.activity_id, elapsed: data.execution_elapsed } : undefined;
      setSnapshot({ port: port!, queue: value });
      if (running) timer = window.setTimeout(read, 1000);
    }
    void read();
    return () => { active = false; window.clearTimeout(timer); };
  }, [port, running, revision]);

  async function write(action: "steer" | "followUp" | "takeQueue") {
    if (!port || !ready || writing.current.has(key) || recovering.current.has(key)) return;
    const { request, ...scope } = port;
    if (action === "takeQueue" ? !queue : !running || !text.trim()) return;
    const take = action === "takeQueue" && queue ? { version: queue.version, nonce: randomId().replace(/-/g, ""),
      text: [...queue.steering, ...queue.followUp].join("\n") } : undefined;
    writing.current.add(key);
    refresh((n) => n + 1);
    setFeedback(undefined);
    try {
      // Capture this render's cursor even if the bridge delivers after another turn starts.
      const reply = await request(scope, take
        ? { action: "takeQueue", version: take.version, nonce: take.nonce }
        : action === "steer" ? { action, text, observedCursor: observedCursor ?? "0" }
        : { action: "followUp", text }).catch(() => null);
      if (scope.serviceInstanceId !== currentHost.current) return;
      if (take && reply?.data?.taken) {
        commit(port.sessionId, "restored", take.text);
        setSnapshot((old) => old?.port === port ? undefined : old);
      } else if (take && !reply?.data?.changed && (!reply?.error || reply.error === "connection_failed")) {
        recovering.current.set(key, take);
      } else if (!take && reply?.accepted) {
        commit(port.sessionId, "sent", text);
      } else {
        setFeedback({ port, message: t(reply?.data?.changed ? "turn.changed" : "turn.failed") });
      }
    } finally {
      writing.current.delete(key);
      refresh((n) => n + 1);
    }
  }

  const populated = queue && (queue.steering.length || queue.followUp.length);
  const take = ready && populated ? () => void write("takeQueue") : undefined;
  return {
    activity: running ? queue : undefined,
    busy,
    onRunningInput: ready && running ? (mode: "steer" | "followUp") => void write(mode) : undefined,
    onTakeQueue: take,
    queue: port && <>
      {populated ? <div className="composer-goal-hint">
        <div className="composer-queue">
          {queue.steering.map((item, i) => <div key={i}>{t("turn.current")} · {item}</div>)}
          {queue.followUp.map((item, i) => <div key={i}>{t("turn.next")} · {item}</div>)}
        </div>
        <button type="button" className="secondary-button" disabled={!take} onClick={take}>{t("turn.take")}</button>
      </div> : null}
      {feedback?.port === port && <p role="status" className="composer-goal-hint">{feedback.message}</p>}
      {snapshot?.port === port && !queue && <div className="composer-goal-hint">{t("turn.unavailable")}{" "}
        <button type="button" className="secondary-button" onClick={() => refresh((n) => n + 1)}>{t("turn.retry")}</button>
      </div>}
    </>,
  };
}

/** Mounted only in the selected session's open execution tab. */
export function SessionJobs({ port, running, enabled }: { port: Port; running: boolean; enabled: boolean }) {
  const { t } = useTranslation("session");
  const [jobs, setJobs] = useState<readonly SessionJob[]>([]);
  const [output, setOutput] = useState<SessionCommandData>();
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [revision, refresh] = useState(0);
  useEffect(() => {
    let active = true;
    let timer: number | undefined;
    const { request, ...scope } = port;
    async function read() {
      const data = await request(scope, { action: "jobs" }).catch(() => null);
      if (!active) return;
      const commands = data?.data?.commands;
      if (commands) setJobs(commands);
      else if (jobs.length) setFailed(true);
      if (running || commands?.some((job) => job.status === "running" || job.status === "stopping")) {
        timer = window.setTimeout(read, 1500);
      }
    }
    void read();
    return () => { active = false; window.clearTimeout(timer); };
  }, [port, running, revision]);

  async function control(action: "jobOutput" | "stopJob", id: string) {
    const { request, ...scope } = port;
    setBusy(true);
    setFailed(false);
    const data = (await request(scope, { action, id }).catch(() => null))?.data;
    if (data?.commands?.[0]?.id !== id) setFailed(true);
    else if (action === "jobOutput") setOutput(data);
    setBusy(false);
    refresh((n) => n + 1);
  }

  if (!jobs.length) return null;
  return <section className="execution-section">
    <h2>{t("turn.jobs")}</h2>
    {jobs.map((job) => <details key={job.id} className="execution-detail">
      <summary>{job.origin} · {t(`turn.states.${job.status}`)} · {job.elapsed}s{job.timeout != null && ` / ${job.timeout}s`}</summary>
      <p className="execution-note">{job.id} · {job.quiet == null ? t("turn.noOutput") : t("turn.quiet", { seconds: job.quiet })}
        {job.batch_pending && ` · ${t("turn.waiting")}`}{job.exit_code != null && ` · ${t("turn.exit", { code: job.exit_code })}`}</p>
      <div className="execution-actions">
        <button type="button" className="secondary-button" disabled={busy} onClick={() => void control("jobOutput", job.id)}>{t("turn.output")}</button>
        {job.status === "running" && <button type="button" className="secondary-button" disabled={busy || !enabled}
          onClick={() => void control("stopJob", job.id)}>{t("turn.stop")}</button>}
      </div>
      {output?.commands?.[0]?.id === job.id && <pre className="inspection-diff">{output.gap && t("turn.earlier") + "\n"}{output.tail || t("turn.empty")}</pre>}
    </details>)}
    {failed && <p className="execution-note" role="alert">{t("turn.jobError")}</p>}
  </section>;
}
