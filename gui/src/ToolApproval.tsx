// The controller supplies approval options. Shortcuts are confined to the focused card.
import { useEffect, useState, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import type { InteractionOutcome, PendingApproval } from "./client/model";
import type { ApprovalDetail } from "./client/sessionOperations";
import type { PermissionPort } from "./SessionPermissions";
import { UiIcon } from "./UiIcon";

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
  const [detail, setDetail] = useState<ApprovalDetail>();
  const unavailable = !enabled || approval.status === "unavailable";
  const disabled = unavailable || approval.status !== "pending";
  const showOptions = expanded && !disabled;
  const canRecheck = enabled && approval.status === "unavailable" && onRecheck;
  const status = check === "failed" ? "permissions.failed"
    : canRecheck ? "approval.unconfirmed" : "approval.unavailable";
  const { request, sessionId, serviceInstanceId, connectionEpoch } = port ?? {};
  useEffect(() => {
    if (!request || !sessionId || !serviceInstanceId || !connectionEpoch) return;
    let active = true;
    void request({ sessionId, serviceInstanceId, connectionEpoch }, {
      action: "permissions", command: "inspect:" + approval.interactionId,
    }).then((reply) => { if (active) setDetail(reply?.data?.approval); }).catch(() => {
      // The original event still supports one-shot approval and denial.
    });
    return () => { active = false; };
  }, [request, sessionId, serviceInstanceId, connectionEpoch, approval.interactionId]);
  const choices = scopes.filter((key) => detail?.choices[key]);
  const requester = detail?.actor === "root" ? t("approval.root") : detail?.actor;
  const environment = detail?.environment === "local" ? t("approval.host") : detail?.environment;
  const context = [requester, environment, detail?.tool].filter(Boolean).join(" · ");
  // Only strip the repeated summary when the complete prefix matches the hosted event.
  const prefix = `${detail?.action}\n${detail?.risk}\n`;
  const args = approval.text.startsWith(prefix) ? approval.text.slice(prefix.length) : approval.text;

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
    if (outcome && (outcome === "approve" || outcome === "deny" || outcome === "cancel"
      || (showOptions && choices.includes(outcome)))) {
      event.preventDefault();
      onRespond(outcome);
      return;
    }
    if (!["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) return;
    const buttons = Array.from(event.currentTarget.querySelectorAll<HTMLButtonElement>("button:not(:disabled)"));
    const index = buttons.indexOf(event.target as HTMLButtonElement);
    const next = event.key === "Home" ? 0 : event.key === "End" ? buttons.length - 1
      : event.key === "ArrowUp" ? (index <= 0 ? buttons.length - 1 : index - 1) : (index + 1) % buttons.length;
    event.preventDefault();
    buttons[next]?.focus();
  }
  return (
    <section className="tool-approval" onKeyDown={handleKey} id={anchorId} tabIndex={anchorId ? -1 : undefined} aria-label={t("approval.title")} aria-busy={approval.status === "submitting"}>
      <strong>{t("approval.title")}</strong>
      {remaining > 1 && <span className="approval-count">{t("approval.remaining", { total: remaining })}</span>}
      {scope ? <p className="approval-scope">{t("approval.scope", { scope })}</p> : null}
      {context && <p className="approval-scope">{context}</p>}
      {detail?.action ? <>
        <pre>{detail.action}</pre>
        {detail.risk && <p className="approval-scope">{detail.risk}</p>}
        <details open={detail.tool !== "read" || detail.action.length >= 2048}>
          <summary>{t(detail.action.length >= 2048 ? "approval.longAction" : "approval.details")}</summary>
          <pre>{args}</pre>
        </details>
      </> : <pre>{approval.text}</pre>}
      {detail?.cwd && <p className="approval-scope">{t("approval.directory", { path: detail.cwd })}</p>}
      <div className="approval-actions">
        <button type="button" disabled={disabled} onClick={() => onRespond("approve")}>{t("approval.approve")}</button>
        {choices.length > 0 && <button type="button" className="approval-more" disabled={disabled}
          aria-label={t("approval.more")} aria-expanded={showOptions} onClick={() => setExpanded(!expanded)}>
          <UiIcon name={showOptions ? "chevron-up" : "chevron-down"} />
        </button>}
        <button type="button" disabled={disabled} onClick={() => onRespond("deny")}>{t("approval.deny")}</button>
        {approval.status === "processed" ? <span role="status">{t("approval.processed")}</span>
          : approval.status === "submitting" ? <span role="status">{t("approval.submitting")}</span>
          : unavailable ? <span role="status">{t(status)}</span> : null}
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
        {choices.map((key) => <button key={key} type="button" onClick={() => onRespond(key)}>
          {t(`approval.${key}`)}<span>{detail?.choices[key]}</span>
        </button>)}
      </div>}
    </section>
  );
}
