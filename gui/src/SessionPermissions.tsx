// Session permission controls use the controller-bound command port shared with tool settings.
import { useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import type { PermissionMode, PermissionScope, PermissionState, SessionOperationPort, SessionOperationScope } from "./client/sessionOperations";
import type { PendingApproval } from "./client/model";
import { SettingsSelect } from "./SettingsSelect";

export type PermissionPort = SessionOperationScope & { request: SessionOperationPort };

/** Refresh on disclosure and on execution changes. Ignore late reads after a decision or switch. */
export function SessionPermissions({ port, revision, canEdit, approvals, onReview }: {
  approvals?: readonly PendingApproval[]; onReview: (id: string) => void;
  port: PermissionPort; revision: string; canEdit: boolean;
}) {
  const { t } = useTranslation("session");
  const id = useId();
  const [feedback, setFeedback] = useState("");
  const [state, setState] = useState<PermissionState>();
  const [mode, setMode] = useState<PermissionMode>();
  const [scope, setScope] = useState<PermissionScope>("session");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const generation = useRef(0);
  const { request, sessionId, serviceInstanceId, connectionEpoch } = port;

  async function perform(command: string) {
    const current = ++generation.current;
    setBusy(true);
    setConfirm(false);
    setFailed(false);
    setFeedback("");
    try {
      const reply = await request({ sessionId, serviceInstanceId, connectionEpoch }, { action: "permissions", command });
      if (current !== generation.current) return;
      const result = reply?.data?.permissions;
      if (!result || !Array.isArray(result.pending)) throw new Error("permission_control_unavailable");
      setState(result);
      if (command) setFeedback(command.startsWith("set-profile:")
        ? t("permissions.applied", { scope: t(`permissions.${scope}`), mode: t(`permissions.${result.current}`) })
        : t("permissions.revoked"));
      setMode(result.current);
      setScope("session");
    } catch {
      if (current === generation.current) setFailed(true);
    } finally {
      if (current === generation.current) setBusy(false);
    }
  }

  useEffect(() => {
    void perform("");
    return () => { generation.current++; };
  }, [revision, sessionId, serviceInstanceId, connectionEpoch, request]);

  const locked = busy || !canEdit || failed;
  const pending = state?.pending.flatMap((item) => {
    const card = approvals?.find((entry) => entry.interactionId === item.id);
    if (card?.status === "processed") return [];
    if (!card) return [{ ...item, action: "" }];
    const action = card.text.split("\n", 1)[0];
    return [{ ...item, action: action.length > 120 ? action.slice(0, 120) + "…" : action }];
  }) ?? [];
  const actor = (value: string) => value === "root" ? t("approval.root")
    : value === "policy" ? t("permissions.policy") : value;
  return <section className="execution-section permission-section">
    <details onToggle={(event) => { if (event.currentTarget.open && !busy) void perform(""); }}>
      <summary>{t("permissions.title")}{state && !failed && ` · ${t(`permissions.${state.current}`)}`}</summary>
      {feedback && <p role="status">{feedback}</p>}
      {failed ? <div role="status">{t("permissions.failed")} <button type="button" className="secondary-button"
        onClick={() => void perform("")}>{t("permissions.retry")}</button></div> : null}
      {state && mode && <>
        {pending.length > 0 && !failed && <details open>
          <summary>{t("permissions.pending")} · {pending.length}</summary>
          {pending.map((item) => <div key={item.id} className="permission-rule">
            <span>{item.capability} · {actor(item.actor)}<br />{item.action}</span>
            <button type="button" className="secondary-button" onClick={() => item.action ? onReview(item.id) : void perform("")}>
              {t(item.action ? "permissions.review" : "permissions.retry")}
            </button>
          </div>)}
        </details>}
        <div className="permission-fields">
          <SettingsSelect id={id + "-mode"} label={t("permissions.mode")} value={mode} busy={locked}
            options={state.profiles.filter((item) => item.enabled).map((item) => ({ value: item.id, label: t(`permissions.${item.id}`) }))}
            onChange={(next) => { setMode(next); setConfirm(false); setFeedback(""); }} />
          <SettingsSelect id={id + "-scope"} label={t("permissions.scope")} value={scope} busy={locked}
            options={state.scopes.map((value) => ({ value, label: t(`permissions.${value}`) }))}
            onChange={(next) => { setScope(next); setConfirm(false); setFeedback(""); }} />
        </div>
        <p>{t(`permissions.${mode}Hint`)}</p>
        {state.profiles.filter((item) => !item.enabled).map((item) => <p key={item.id}>{t(`permissions.${item.id}`)} · {item.reason}</p>)}
        {(mode !== state.current || scope !== "session") && <>
          {confirm && <p role="alert">{t("permissions.confirm", { scope: t(`permissions.${scope}`), mode: t(`permissions.${mode}`) })}</p>}
          <div className="execution-actions">
            <button type="button" className="secondary-button" disabled={locked} onClick={() => {
              if (!confirm && (mode === "full_access" || scope !== "session")) setConfirm(true);
              else void perform(`set-profile:${scope}:${mode}`);
            }}>{t(confirm ? "permissions.accept" : "permissions.apply")}</button>
            <button type="button" className="secondary-button" disabled={busy} onClick={() => {
              setMode(state.current); setScope("session"); setConfirm(false);
            }}>{t("permissions.cancel")}</button>
          </div>
        </>}
        {state.scopes.map((group) => {
          const grants = state.grants.filter((grant) => grant.scope === group);
          if (!grants.length) return null;
          return <details key={group}>
            <summary>{t(`permissions.${group}Grants`)} · {grants.length}</summary>
            {grants.map((grant) => <div key={grant.id} className="permission-rule">
              <span>{grant.capability} · {actor(grant.actor)}<br />{grant.summary}</span>
              <button className="secondary-button" type="button" disabled={locked}
                onClick={() => void perform((group === "session" ? "revoke:" : "revoke-policy:") + grant.id)}>
                {t("permissions.revoke")}
              </button>
            </div>)}
          </details>;
        })}
        {!pending.length && !state.grants.length && <p>{t("permissions.empty")}</p>}
      </>}
      {busy && <p role="status">{t("permissions.busy")}</p>}
    </details>
  </section>;
}
