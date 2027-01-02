import { randomId } from "./client/randomId";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { SessionCommandView } from "./SessionCommandView";
import { UiIcon } from "./UiIcon";
import type {
  PendingSessionMutation, SessionCommandData, SessionMutation, SessionOperationPort,
  SessionOperationReply, SessionOperationScope, SideQuestion,
} from "./client/sessionOperations";

export type SessionControlsPage = "info" | "tools" | "extensions" | "lsp" | "command";
export type SessionPanel = { page: SessionControlsPage; name?: string; command?: "compact" | "rename"; args?: string };

/** Generic Host commands use their own names and descriptions. */
export const sessionLabels = {
  info: "sessionControls.info",
  tools: "sessionControls.tools",
  extensions: "sessionControls.extensions",
  lsp: "sessionControls.lsp",
  rename: "sessionControls.rename",
  compact: "sessionControls.compact",
} as const;

/** The Host parses arguments with shlex. Preserve quotes, spaces and Windows separators. */
function quoteArgument(value: string) {
  return "'" + value.replace(/'/g, "'\"'\"'") + "'";
}
type ExecutionState = NonNullable<NonNullable<SessionOperationReply>["state"]>;
type Feedback = { kind: "succeeded" | "interrupted" | "failed" | "notFound"; reason?: string; result?: SessionCommandData };

/** Each history command has its own unconsumed result in the originating Host and Session. */
function historyKey(scope: string, name?: string) {
  return name && ["tree", "branch", "clone", "fork", "import"].includes(name)
    ? JSON.stringify([scope, name]) : undefined;
}

function completeHistory(data?: SessionCommandData) {
  return data && !data.truncated && (data.selected || data.createdSessionId);
}

interface Props extends SessionPanel {
  scope: SessionOperationScope;
  side?: SideQuestion;
  historyReceipts?: Map<string, string>;
  request: SessionOperationPort;
  pending: Map<string, PendingSessionMutation>;
  pendingKey: string;
  executionKey?: string;
  canMutate: boolean;
  onClose: () => void;
  approvalPending?: boolean;
  onHistoryChange?: (id: string | undefined, draft: string | undefined, continuityId: string | undefined, acknowledge: () => void) => Promise<void>;
}

export function SessionControls({
  page, name: commandName = "", command, args: originalArgs = "", scope, side, request, historyReceipts, pending, pendingKey, executionKey: revisionKey, canMutate, onClose, approvalPending, onHistoryChange,
}: Props) {
  const { t, i18n } = useTranslation("session");
  // A foreground turn can finish while a side question is still answering.
  const executionKey = commandName === "btw" ? undefined : revisionKey;
  const dialog = useRef<HTMLDialogElement>(null);
  const mounted = useRef(false);
  const { sessionId, serviceInstanceId, connectionEpoch } = scope;
  const [revision, setRevision] = useState(0);
  const [read, setRead] = useState<{ revision: number; executionKey?: string; data?: SessionCommandData; error?: string }>();
  const [draftName, setDraftName] = useState<string | undefined>(command === "rename" ? originalArgs : undefined);
  const [instructions, setInstructions] = useState(command === "compact" ? originalArgs : "");
  const [pluginRequest, setPluginRequest] = useState<string>();
  const args = page === "command" && commandName === "plugins" ? pluginRequest ?? originalArgs : originalArgs;
  const confirmArgs = (page === "lsp" && args.startsWith("stop ")) || (page === "tools" && !!args);
  const query = page === "extensions" || page === "command" ? args : "";
  const [checking, setChecking] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [interrupting, setInterrupting] = useState(false);
  const [execution, setExecution] = useState<ExecutionState>();
  const [feedback, setFeedback] = useState<Feedback>();
  const panelKey = JSON.stringify([page, commandName, command, args]);
  const operation = pending.get(pendingKey);
  const receiptKey = historyKey(pendingKey, commandName);
  const receipt = !operation && receiptKey ? historyReceipts?.get(receiptKey) : undefined;
  function acknowledge() {
    if (receiptKey && receipt && historyReceipts?.get(receiptKey) === receipt) historyReceipts.delete(receiptKey);
  }
  const refresh = () => setRevision((value) => value + 1);

  useLayoutEffect(() => {
    const node = dialog.current;
    mounted.current = true;
    if (node && !node.open && !approvalPending) node.showModal();
    return () => { mounted.current = false; };
  }, []);

  useLayoutEffect(() => {
    const node = dialog.current;
    if (approvalPending) node?.close();
    else if (node && !node.open) node.showModal();
  }, [approvalPending]);

  useEffect(() => {
    let active = true;
    const address = { sessionId, serviceInstanceId, connectionEpoch };
    async function readPanel(): Promise<SessionOperationReply> {
      if (receipt) {
        if (feedback?.result) return { data: feedback.result };
        const prior = await request(address, { action: "lookup", submissionId: receipt });
        if (prior?.state?.status === "succeeded" && completeHistory(prior.data)) return prior;
        return { error: "incomplete_receipt" };
      }
      if (commandName === "btw") return side?.receipt ?? { error: "operation_unavailable" };
      if (page === "extensions") return request(address, { action: "command", name: page, args: query });
      if (page !== "command") return request(address, { action: page });
      // Like Hosted TUI, resolve access for the full invocation. A command
      // may be read-only without arguments but require a guarded submission with them.
      const catalog = await request(address, { action: "catalog", prefix: `/${commandName} ${query}` });
      const entry = catalog?.data?.catalog?.find((item) => item.name === commandName);
      if (!active || !entry || (commandName === "plugins" && entry.source !== "builtin") || entry.unavailableReason != null || typeof entry.readOnly !== "boolean") {
        return { error: catalog?.error ?? "operation_unavailable" };
      }
      if (entry.readOnly) return request(address, { action: "command", name: commandName, args: query });
      // The catalog is sufficient to offer confirmation. Only a submit
      // receipt can supply the result of a mutating command.
      return catalog;
    }
    void readPanel().then((result) => {
      if (!active) return;
      const data = result?.data;
      const session = data?.session;
      const tools = data?.available_tools;
      if (page === "command" && data) {
        setRead({ revision, executionKey, data });
        return;
      }
      const valid = data?.status === "ok" && (page === "info"
        ? session?.session_id === sessionId
          && (session.session_name == null || typeof session.session_name === "string")
          && Number.isSafeInteger(session.active_tool_count)
        : page === "extensions" ? (query ? typeof data.extension?.id === "string"
          : Array.isArray(data.extensions) && data.extensions.every((item) => typeof item?.id === "string"))
        : page === "lsp" ? typeof data.enabled === "boolean" && Array.isArray(data.servers)
          && data.servers.every((item) => typeof item?.definition_id === "string" && typeof item.workspace_root === "string"
            && ["starting", "ready", "stopped", "failed"].includes(item.state))
        : Array.isArray(tools) && tools.every((tool) => tool && typeof tool.name === "string"
          && typeof tool.active === "boolean"
          && (tool.description == null || typeof tool.description === "string")));
      setRead(valid ? { revision, executionKey, data } : {
        revision, executionKey, error: result?.error ?? data?.message ?? (data?.truncated ? "truncated" : "operation_unavailable"),
      });
    }).catch(() => {
      if (active) setRead({ revision, executionKey, error: "connection_failed" });
    });
    return () => { active = false; };
  }, [request, side, receipt, feedback?.result, page, commandName, query, sessionId, serviceInstanceId, connectionEpoch, revision, executionKey]);

  useEffect(() => {
    if (!operation || submitting) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const lookup = async () => {
      setChecking(true);
      try {
        const reply = await request({ sessionId, serviceInstanceId, connectionEpoch }, {
          action: "lookup", submissionId: operation.id,
        });
        if (!active || pending.get(pendingKey) !== operation) return;
        const state = reply?.state;
        setExecution(state);
        if (reply?.notFound) {
          // The first request could still arrive. Release the session lock but
          // retain its identity for an explicit retry of this exact input.
          pending.delete(pendingKey);
          pending.set(operation.retryKey, operation);
          if (operation.panelKey === panelKey) setFeedback({ kind: "notFound" });
          return;
        }
        if (!state) return;
        if (state.status === "running" || state.status === "accepted") {
          timer = setTimeout(() => void lookup(), 800);
          return;
        }
        const key = historyKey(pendingKey, operation.commandName);
        if (key && state.status === "succeeded" && historyReceipts) {
          // A terminal state releases the Session lock. A missing result only retries the read.
          historyReceipts.delete(key);
          const oldest = historyReceipts.keys().next().value;
          if (historyReceipts.size >= 64 && oldest) historyReceipts.delete(oldest);
          historyReceipts.set(key, operation.id);
          if (!completeHistory(reply?.data)) {
            pending.delete(pendingKey);
            setExecution(undefined);
            refresh();
            return;
          }
        }
        pending.delete(pendingKey);
        if (operation.panelKey !== panelKey) {
          setExecution(undefined);
          return;
        }
        const reason = state.status === "failed"
          ? reply?.data?.message ?? state.outcome?.errorCode ?? "operation_unavailable"
          : undefined;
        if (state.status === "succeeded" && reply?.data?.command === "restore" && page === "command") {
          onClose();
          return;
        }
        if (operation.action === "rename" && state.status === "succeeded") setDraftName(undefined);
        if (operation.action === "compact" && state.status === "succeeded") setInstructions("");
        setFeedback({ kind: state.status, reason, result: operation.action === "command" ? reply?.data : undefined });
        setRevision((value) => value + 1);
      } catch {
        if (active) setExecution(undefined);
      } finally {
        if (active) setChecking(false);
      }
    };
    void lookup();
    return () => { active = false; clearTimeout(timer); };
  }, [operation, pending, pendingKey, panelKey, request, sessionId, serviceInstanceId, connectionEpoch, submitting, revision]);

  async function mutate(mutation: SessionMutation) {
    if (!canMutate || pending.has(pendingKey)) return;
    const retryKey = JSON.stringify([pendingKey, mutation]);
    const id = pending.get(retryKey)?.id ?? randomId();
    pending.delete(retryKey);
    const receipt = { action: mutation.action, id, retryKey, panelKey,
      commandName: mutation.action === "command" ? mutation.name : undefined };
    pending.set(pendingKey, receipt);
    setSubmitting(true);
    setExecution(undefined);
    setFeedback(undefined);
    try {
      const response = await request(scope, { ...mutation, submissionId: id });
      if (response?.error) {
        if (pending.get(pendingKey) === receipt) pending.delete(pendingKey);
        if (mounted.current) {
          setFeedback({ kind: "failed", reason: response.error });
          refresh();
        }
      }
    } catch {
      // The command could have been accepted. Recovery uses the original ID.
    } finally {
      if (mounted.current) setSubmitting(false);
    }
  }

  async function interrupt(executionId: string) {
    setInterrupting(true);
    try {
      const response = await request(scope, { action: "interrupt", executionId });
      if (mounted.current && response?.error) setFeedback({ kind: "failed", reason: response.error });
    } catch {
      // The next lookup will show whether the interrupt took effect.
    } finally {
      if (mounted.current) {
        setInterrupting(false);
        refresh();
      }
    }
  }

  const currentRead = read?.revision === revision && read.executionKey === executionKey ? read : undefined;
  const { data, error } = currentRead ?? {};
  const info = data?.session;
  const context = info?.context;
  const compaction = info?.compaction;
  const format = new Intl.NumberFormat(i18n.resolvedLanguage);
  const formattedTokens = (tokens: number) => format.format(tokens);
  const estimate = context?.accuracy === "estimated" || context?.accuracy === "projected"
    || ["logical_mismatch", "unavailable"].includes(context?.structural_envelope_status ?? "");
  const toolsPending = data?.toolsPending === true;
  const canApply = canMutate && !operation && Boolean(data) && !toolsPending;
  const confirmation = !["export", "import"].includes(commandName) && (confirmArgs || (page === "command" && data?.catalog))
    && !operation && (!feedback || feedback.kind === "notFound");
  const commandResult = feedback?.result ?? (!data?.catalog ? data : undefined);
  const commandTitles: Record<string, string> = {
    restore: t("history.restore"), recovery: t("history.recovery"),
    tree: t("history.treeTitle"), branch: t("history.branchTitle"),
    fork: t("history.fork"), clone: t("history.fork"),
    import: t("history.import"), export: t("history.export"),
    btw: t("history.btw"), shell: t("history.shell"), "shell-context": t("history.context"),
  };
  const title = page === "command" ? commandTitles[commandName] ?? "/" + commandName : t(sessionLabels[page]);
  const pendingLabel = operation?.action === "command" ? t("sessionControls.commands") : operation?.action === "compact"
    ? t("sessionControls.compact") : operation?.action === "stopLsp" ? t("sessionControls.stopServer") : operation?.action === "rename" ? t("sessionControls.rename") : t("sessionControls.tools");
  const name = draftName?.trim() ?? "";
  const canRename = canApply && name !== "" && name !== info?.session_name && [...name].length <= 256;

  return <dialog ref={dialog} className="frame-dialog session-controls" aria-label={title}
    onClose={() => { if (!approvalPending && !dialog.current?.open) onClose(); }} onCancel={(event) => { event.preventDefault(); onClose(); }}>
    <header>
      <h2>{title}</h2>
      <button className="icon-close" type="button" aria-label={t("sessionControls.close")} onClick={onClose}>
        <UiIcon name="close" />
      </button>
    </header>
    {error ? <p role="alert">{receipt ? t("history.incompleteReceipt") : t("sessionControls.readFailed", { reason: error })}</p> : null}
    {!data && !error ? <p role="status">{t("sessionControls.loading")}</p> : null}
    {confirmation && data && <div className="session-name">
      <code>{commandName === "shell" ? "!" : commandName === "shell-context" ? "!!"
        : "/" + (page === "command" ? commandName : page) + " "}{args}</code>
      <button className="secondary-button" type="button" disabled={!canApply}
        onClick={() => void mutate(page === "lsp" ? { action: "stopLsp", args }
          : { action: "command", name: page === "command" ? commandName : page, args })}>
        {t("sessionControls.apply")}
      </button>
    </div>}
    {receipt && (data || error) && <button className="secondary-button" onClick={() => {
      acknowledge();
      setFeedback(undefined);
      refresh();
    }}>{commandName === "tree" ? t("history.treeTitle") : t("sessionControls.cancel")}</button>}
    {page === "command" && !operation && data && <SessionCommandView name={commandResult?.command ?? commandName}
      data={commandResult} side={side} args={args} request={request} scope={scope} enabled={canApply}
      submit={(value) => void mutate({ action: "command", name: commandName, args: value })}
      selectPlugin={commandName === "plugins" ? (key) => {
        if (!canApply || approvalPending) return;
        setFeedback(undefined);
        setPluginRequest("activate " + key);
        refresh();
      } : undefined}
      open={async (...values) => {
        if (onHistoryChange) await onHistoryChange(values[0], values[1], values[2], acknowledge);
        else onClose();
      }} />}
    {page === "extensions" && data && <ul className="session-tool-list">
      {(data.extension ? [data.extension] : data.extensions)?.map((item) => <li key={item.id}>
        <strong>{item.name || item.id}</strong>
        <small>{item.version} {item.enabled == null ? null : t(item.enabled ? "sessionControls.enabled" : "sessionControls.disabled")}</small>
        <div className="session-tool-description">{[...new Set([item.id, item.runtimeName])].filter(Boolean).join(" · ")}
          {item.permissionLevel && <> · {t("sessionControls.level")} · {item.permissionLevel}</>}</div>
        {!!item.diagnostics?.length && <div>{t("sessionControls.diagnostics")} · {item.diagnostics.map((d) => d.code).join(", ")}</div>}
      </li>)}
      {!data.extension && !data.extensions?.length && <li>{t("sessionControls.noExtensions")}</li>}
    </ul>}
    {page === "lsp" && data && <ul className="session-tool-list">
      {data.servers?.map((server) => <li key={JSON.stringify([server.definition_id, server.workspace_root])}>
        <strong>{server.definition_id}</strong><small>{t(`sessionControls.states.${server.state}`)}</small>
        <div>{server.workspace_root}</div>
        <p className="session-tool-description">{t("sessionControls.serverStats", {
          docs: server.open_document_count, requests: server.request_count, timeouts: server.timeout_count,
          replacements: server.replacement_count, discarded: server.discarded_diagnostic_publications,
        })}</p>
        {(server.state === "ready" || server.state === "starting") && !confirmation && <button type="button" className="secondary-button" disabled={!canApply}
          onClick={() => void mutate({ action: "stopLsp",
            args: `stop ${quoteArgument(server.definition_id)} ${quoteArgument(server.workspace_root)}` })}>
          {t("sessionControls.stopServer")}
        </button>}
      </li>)}
      {!data.servers?.length && <li>{t(data.enabled ? "sessionControls.noServers" : "sessionControls.lspDisabled")}</li>}
    </ul>}
    {(page === "lsp" || page === "extensions") && data &&
      <button type="button" className="secondary-button" disabled={!!operation} onClick={refresh}>{t("sessionControls.refresh")}</button>}
    {page === "tools" && data ? <>
      <p className="session-controls-hint">
        {toolsPending ? t("sessionControls.toolsPending") : t("sessionControls.toolsHint")}
      </p>
      {toolsPending && <button className="secondary-button" type="button" disabled={!!operation}
        onClick={refresh}>{t("sessionControls.refresh")}</button>}
      <ul className="session-tool-list">
        {data.available_tools?.map((tool) => <li key={tool.name}>
          <label>
            <input type="checkbox" checked={tool.active} disabled={!canApply || tool.allowed !== true}
              onChange={(event) => void mutate({ action: "setTool", name: tool.name, active: event.target.checked })} />
            <span><strong>{tool.name}</strong><small>
              {t(tool.allowed === true ? "sessionControls.allowed" : tool.allowed === false
                ? "sessionControls.denied" : "sessionControls.unknownPermission")}
            </small>{tool.description ? <span className="session-tool-description">{tool.description}</span> : null}</span>
          </label>
        </li>)}
      </ul>
      {!data.available_tools?.length ? <p>{t("sessionControls.noTools")}</p> : null}
      <button className="secondary-button" type="button" disabled={!canApply}
        onClick={() => void mutate({ action: "resetTools" })}>{t("sessionControls.reset")}</button>
    </> : null}
    {page === "info" && info ? <>
      <dl>
        <dt>{t("sessionControls.name")}</dt>
        <dd>{draftName === undefined ? <div className="session-name">
          <span>{info.session_name}</span>
          {!data?.detached && <button type="button" className="secondary-button" disabled={!canApply}
            onClick={() => setDraftName(info.session_name ?? "")}>{t("sessionControls.rename")}</button>}
        </div> : <form className="session-name" onSubmit={(event) => {
          event.preventDefault();
          if (canRename) void mutate({ action: "rename", name });
        }}>
          <input autoFocus aria-label={t("sessionControls.name")} value={draftName} disabled={!canApply}
            onChange={(event) => setDraftName(event.target.value)} />
          <button type="submit" className="secondary-button" disabled={!canRename}>{t("sessionControls.save")}</button>
          <button type="button" className="secondary-button" disabled={Boolean(operation)}
            onClick={() => setDraftName(undefined)}>{t("sessionControls.cancel")}</button>
        </form>}</dd>
        <dt>{t("sessionControls.identity")}</dt><dd><code>{info.session_id}</code></dd>
        {typeof context?.tokens === "number" ? <>
          <dt>{t("sessionControls.context")}</dt>
          <dd>{estimate ? "≈" : ""}{formattedTokens(context.tokens)}
            {typeof context.context_window === "number" ? ` / ${formattedTokens(context.context_window)}` : ""}</dd>
        </> : null}
        <dt>{t("sessionControls.activeTools")}</dt><dd>{info.active_tool_count}</dd>
        {info.is_compacting ? <><dt>{t("sessionControls.compaction")}</dt><dd>{t("sessionControls.running")}</dd></> : null}
        {typeof compaction?.last_tokens_before === "number" && typeof compaction.last_tokens_after === "number"
          ? <><dt>{t("sessionControls.lastCompaction")}</dt>
            <dd>{formattedTokens(compaction.last_tokens_before)} → {formattedTokens(compaction.last_tokens_after)}</dd></> : null}
      </dl>
      {data?.detached ? <div className="session-name">
        <span className="session-controls-hint">{t("history.detached")}</span>
        <button type="button" className="secondary-button" disabled={!canApply}
          onClick={() => void mutate({ action: "command", name: "restore", args: "" })}>{t("history.restore")}</button>
      </div>
        : <form className="session-name" onSubmit={(event) => {
        event.preventDefault();
        if (canApply) void mutate({ action: "compact", instructions: instructions.trim() });
      }}>
        <input aria-label={t("sessionControls.compactHint")} placeholder={t("sessionControls.compactHint")}
          value={instructions} disabled={!canApply} onChange={(event) => setInstructions(event.target.value)} />
        <button className="secondary-button" type="submit" disabled={!canApply}>{t("sessionControls.compact")}</button>
      </form>}
    </> : null}
    {operation ? <div className="session-controls-progress">
      <p role="status">{t(submitting ? "sessionControls.submitting" : execution
        ? "sessionControls.pending" : checking ? "sessionControls.checking" : "sessionControls.unknown",
      { operation: pendingLabel })}</p>
      {!submitting && !checking && !execution
        ? <button className="secondary-button" type="button" onClick={refresh}>{t("sessionControls.check")}</button> : null}
      {(operation.action === "compact" || operation.action === "command") && execution
        ? <button className="secondary-button" type="button" disabled={interrupting || execution.interruptRequested}
          onClick={() => void interrupt(execution.executionId)}>{t(operation.action === "compact" ? "sessionControls.stop" : "turn.stop")}</button> : null}
    </div> : null}
    {feedback?.kind === "failed" && feedback.reason === "operation_unavailable" ? <p role="alert">{t("history.failed")}{commandName === "import" && " " + t("history.archive")}</p> : feedback ? <p role={feedback.kind === "failed" ? "alert" : "status"}>{t(`sessionControls.${feedback.kind}`,
    { reason: feedback.reason === "nothing_to_compact" ? t("sessionControls.tooShort") : feedback.reason ?? "operation_unavailable" })}</p> : null}
    {error && !operation ? <button className="secondary-button" type="button" onClick={refresh}>{t(receipt ? "sessionControls.check" : "sessionControls.refresh")}</button> : null}
  </dialog>;
}
