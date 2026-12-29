// The controller supplies approval options. Shortcuts are confined to the focused card.
import { useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent } from "react";
import { flushSync } from "react-dom";
import { useTranslation } from "react-i18next";
import type { InteractionOutcome, PendingApproval } from "./client/model";
import { inspectPermission, type ApprovalDetail } from "./client/sessionOperations";
import type { PermissionPort } from "./SessionPermissions";
import { UiIcon } from "./UiIcon";
import english from "./i18n/locales/en-US/session.json";

// Match complete built-in reasons only. Custom warnings and tool arguments
// must retain their original text, even if they contain a known phrase.
type Risk = keyof typeof english.approval.risk;
const riskKeys = new Map(Object.entries(english.approval.risk).map(([key, reason]) => [reason, key as Risk]));

/** The Host serializes sorted JSON. Drop only a complete, identical command.
 * Keep every other byte (including large integer arguments) in the review. */
function reviewArguments(action: string, args: string) {
  const command = '"command": ' + JSON.stringify(action);
  if (args === "{" + command + "}") return "";
  if (args.startsWith("{" + command + ", ")) return "{" + args.slice(command.length + 3);
  return args;
}

const scopes = ["allow_session", "allow_project", "allow_user"] as const;

export function ToolApproval({ approval, enabled, scope, onRespond, anchorId, remaining, port, onRecheck }: {
  onRecheck?: (sessionId: string, interactionId: string) => Promise<boolean>;
  anchorId?: string;
  approval: PendingApproval;
  enabled: boolean;
  scope?: string;
  remaining: number;
  port?: PermissionPort;
  onRespond: (outcome: InteractionOutcome) => void;
}) {
  const { t } = useTranslation("session");
  const [expanded, setExpanded] = useState(false);
  const [check, setCheck] = useState<"idle" | "busy" | "failed">("idle");
  const [detail, setDetail] = useState<ApprovalDetail | null>();
  const [attempt, setAttempt] = useState(0);
  const card = useRef<HTMLElement>(null);
  const [presented, setPresented] = useState(false);
  const unavailable = !enabled || approval.status === "unavailable";
  const disabled = unavailable || approval.status !== "pending";
  const canAllow = !disabled && Boolean(detail) && presented;
  const showOptions = expanded && canAllow;
  const canRecheck = enabled && approval.status === "unavailable" && onRecheck;
  const status = check === "failed" ? "permissions.failed"
    : canRecheck ? "approval.unconfirmed" : "approval.unavailable";
  const { request, sessionId, serviceInstanceId, connectionEpoch } = port ?? {};
  // Keep the details in place while submitting, but require fresh inspection
  // before re-enabling a request after an uncertain decision.
  useLayoutEffect(() => {
    if (!disabled) {
      setDetail(undefined);
      setExpanded(false);
    }
  }, [disabled]);
  useEffect(() => {
    if (disabled || !request || !sessionId || !serviceInstanceId || !connectionEpoch) return;
    let active = true;
    void inspectPermission(request, { sessionId, serviceInstanceId, connectionEpoch },
      approval.interactionId, () => active).then((data) => {
      if (!active) return;
      const approvalDetail = data?.approval;
      setDetail(approvalDetail ?? null);
      // An event can arrive after its dismissal. Refresh the authoritative
      // list before offering to retry a missing presentation.
      if (!approvalDetail) void request({ sessionId, serviceInstanceId, connectionEpoch },
        { action: "permissions", command: "" }).catch(() => {});
    }).catch(() => { if (active) setDetail(null); });
    return () => { active = false; };
  }, [request, sessionId, serviceInstanceId, connectionEpoch, approval.interactionId, attempt, disabled]);

  // Like the TUI pager, count only contiguous portions of this presentation.
  // The parent remounts the card on controller, request or content changes.
  useLayoutEffect(() => {
    setPresented(false);
    if (!detail || disabled || !card.current) return;
    const blocks = Array.from(card.current.querySelectorAll("pre"));
    const viewport = card.current.closest(".transcript");
    const seen = blocks.map(() => 0);
    function measure() {
      const clip = viewport?.getBoundingClientRect();
      blocks.forEach((block, index) => {
        const rect = block.getBoundingClientRect();
        const top = block.scrollTop + Math.max(0, (clip?.top ?? rect.top) - rect.top);
        const bottom = block.scrollTop + block.clientHeight - Math.max(0, rect.bottom - (clip?.bottom ?? rect.bottom));
        if (top <= seen[index] + 1) seen[index] = Math.max(seen[index], bottom);
      });
      if (blocks.every((block, index) => seen[index] + 1 >= block.scrollHeight)) setPresented(true);
    }
    measure();
    const targets = viewport ? [...blocks, viewport] : blocks;
    const resize = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(measure);
    for (const target of targets) {
      target.addEventListener("scroll", measure);
      resize?.observe(target);
    }
    return () => {
      resize?.disconnect();
      for (const target of targets) target.removeEventListener("scroll", measure);
    };
  }, [detail, disabled]);
  const choices = scopes.filter((key) => detail?.choices[key]);
  const requester = detail?.actor === "root" ? t("approval.root") : detail?.actor;
  const environment = detail?.environment === "local" ? t("approval.host") : detail?.environment;
  const context = [requester, environment, detail?.tool].filter(Boolean).join(" · ");
  // Only strip the repeated summary when the complete prefix matches the hosted event.
  const riskKey = detail?.risk && riskKeys.get(detail.risk);
  const prefix = `${detail?.action}\n${detail?.risk}\n`;
  const args = approval.text.startsWith(prefix) ? approval.text.slice(prefix.length) : approval.text;
  const parameters = detail?.action ? reviewArguments(detail.action, args) : args;

  // Keep the TUI choice order. Hidden persistent choices cannot be activated by typing.
  function handleKey(event: KeyboardEvent<HTMLElement>) {
    if (disabled || event.repeat || event.nativeEvent.isComposing || event.altKey
      || event.ctrlKey || event.metaKey || event.shiftKey || (event.target as HTMLElement).tagName === "SUMMARY") return;
    const key = event.key.toLowerCase();
    const order: InteractionOutcome[] = ["approve", ...choices, "deny"];
    const shortcuts: Record<string, InteractionOutcome> = {
      y: "approve", s: "allow_session", p: "allow_project", u: "allow_user", n: "deny", escape: "cancel",
    };
    const outcome = shortcuts[key] ?? (detail ? order[Number(key) - 1] : undefined);
    if (outcome && (outcome === "deny" || outcome === "cancel" || (canAllow && outcome === "approve")
      || (showOptions && outcome !== "approve" && choices.includes(outcome)))) {
      event.preventDefault();
      onRespond(outcome);
      return;
    }
    if (event.key === "Enter" && event.target === event.currentTarget && canAllow) {
      event.preventDefault();
      onRespond("approve");
      return;
    }
    if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)
      || (event.target as HTMLElement).tagName === "PRE") return;
    if (canAllow && choices.length && !expanded) flushSync(() => setExpanded(true));
    const buttons = order.flatMap((id) => {
      const button = event.currentTarget.querySelector<HTMLButtonElement>(`[data-outcome="${id}"]:not(:disabled)`);
      return button ? [button] : [];
    });
    const index = Math.max(0, buttons.indexOf(event.target as HTMLButtonElement));
    const next = event.key === "Home" ? 0 : event.key === "End" ? buttons.length - 1
      : event.key === "ArrowUp" ? (index <= 0 ? buttons.length - 1 : index - 1) : (index + 1) % buttons.length;
    event.preventDefault();
    buttons[next]?.focus();
  }
  return (
    <section ref={card} className="tool-approval" onKeyDown={handleKey} id={anchorId} tabIndex={anchorId ? -1 : undefined} aria-label={t("approval.title")} aria-busy={approval.status === "submitting"}>
      <strong>{t("approval.title")}</strong>
      {remaining > 1 && <span className="approval-count">{t("approval.remaining", { total: remaining })}</span>}
      {scope ? <p className="approval-scope">{t("approval.scope", { scope })}</p> : null}
      {context && <p className="approval-scope">{context}</p>}
      {detail?.action ? <>
        {detail.risk && detail.risk.length <= 2048 &&
          <p className="approval-scope">{riskKey ? t(`approval.risk.${riskKey}`) : detail.risk}</p>}
        <pre tabIndex={0} aria-label={t("approval.details")}><span>{detail.action}</span>
          {detail.risk && detail.risk.length > 2048 && <span>{"\n"}{detail.risk}</span>}
          {parameters && <>{"\n"}<span>{parameters}</span></>}
        </pre>
      </> : <pre>{approval.text}</pre>}
      {detail?.cwd && <p className="approval-scope">{t("approval.directory", { path: detail.cwd })}</p>}
      <div className="approval-actions">
        <button type="button" data-outcome="approve" aria-keyshortcuts="Y" disabled={!canAllow} onClick={() => onRespond("approve")}>{t("approval.approve")}</button>
        {choices.length > 0 && <button type="button" className="approval-more" disabled={!canAllow}
          aria-label={t("approval.more")} aria-expanded={showOptions} onClick={() => setExpanded(!expanded)}>
          <UiIcon name={showOptions ? "chevron-up" : "chevron-down"} />
        </button>}
        <button type="button" data-outcome="deny" aria-keyshortcuts="N" disabled={disabled} onClick={() => onRespond("deny")}>{t("approval.deny")}</button>
        {approval.status === "processed" ? <span role="status">{t("approval.processed")}</span>
          : approval.status === "submitting" ? <span role="status">{t("approval.submitting")}</span>
          : unavailable ? <span role="status">{t(status)}</span> : null}
        {!disabled && detail && !presented && <span role="status">{t("approval.reviewAll")}</span>}
        {!disabled && detail === null && <>
          <span role="status">{t("approval.inspectFailed")}</span>
          <button type="button" onClick={() => { setDetail(undefined); setAttempt(attempt + 1); }}>
            {t("permissions.retry")}
          </button>
        </>}
        {canRecheck && (
          <button type="button" disabled={check === "busy"} onClick={async () => {
            setExpanded(false);
            setCheck("busy");
            const ok = await onRecheck(approval.sessionId, approval.interactionId);
            setCheck(ok ? "idle" : "failed");
          }}>{t("approval.recheck")}</button>
        )}
      </div>
      {showOptions && <div className="approval-options">
        {choices.map((key) => <button key={key} type="button" data-outcome={key} onClick={() => onRespond(key)}>
          {t(`approval.${key}`)}<span>{detail?.choices[key]}</span>
        </button>)}
      </div>}
    </section>
  );
}
