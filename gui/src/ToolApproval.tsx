// Only the current pending interaction may offer policy-defined grant scopes.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import type { InteractionOutcome, PendingApproval } from "./client/model";
import type { ApprovalDetail } from "./client/sessionOperations";
import type { PermissionPort } from "./SessionPermissions";
import { UiIcon } from "./UiIcon";

const scopes = ["allow_session", "allow_project", "allow_user"] as const;

export function ToolApproval({ approval, enabled, scope, onRespond, anchorId, remaining, port }: {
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
  const [detail, setDetail] = useState<ApprovalDetail>();
  const unavailable = !enabled || approval.status === "unavailable";
  const disabled = unavailable || approval.status !== "pending";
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
  return (
    <section className="tool-approval" id={anchorId} tabIndex={anchorId ? -1 : undefined} aria-label={t("approval.title")} aria-busy={approval.status === "submitting"}>
      <strong>{t("approval.title")}</strong>
      {remaining > 1 && <span className="approval-count">{t("approval.remaining", { total: remaining })}</span>}
      {scope ? <p className="approval-scope">{t("approval.scope", { scope })}</p> : null}
      {detail?.action ? <>
        <pre>{detail.action}</pre>
        {detail.risk && <p className="approval-scope">{detail.risk}</p>}
        <details><summary>{t("approval.details")}</summary><pre>{approval.text}</pre></details>
      </> : <pre>{approval.text}</pre>}
      {detail?.cwd && <p className="approval-scope">{t("approval.directory", { path: detail.cwd })}</p>}
      <div className="approval-actions">
        <button type="button" disabled={disabled} onClick={() => onRespond("approve")}>{t("approval.approve")}</button>
        {choices.length > 0 && <button type="button" className="approval-more" disabled={disabled}
          aria-label={t("approval.more")} aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>
          <UiIcon name={expanded ? "chevron-up" : "chevron-down"} />
        </button>}
        <button type="button" disabled={disabled} onClick={() => onRespond("deny")}>{t("approval.deny")}</button>
        {approval.status === "processed" ? <span role="status">{t("approval.processed")}</span>
          : approval.status === "submitting" ? <span role="status">{t("approval.submitting")}</span>
          : unavailable ? <span role="status">{t("approval.unavailable")}</span> : null}
      </div>
      {expanded && !disabled && <div className="approval-options">
        {choices.map((key) => <button key={key} type="button" onClick={() => onRespond(key)}>
          {t(`approval.${key}`)}<span>{detail?.choices[key]}</span>
        </button>)}
      </div>}
    </section>
  );
}
