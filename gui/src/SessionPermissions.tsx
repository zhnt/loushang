// Session permission controls use the controller-bound command port shared with tool settings.
import { useEffect, useId, useRef, useState, type KeyboardEvent, type RefObject } from "react";
import { useTranslation } from "react-i18next";
import { randomId } from "./client/randomId";
import type { PermissionGrantPage, PermissionMode, PermissionScope, PermissionState, SessionOperationPort, SessionOperationScope } from "./client/sessionOperations";
import type { PendingApproval } from "./client/model";
import { SettingsSelect } from "./SettingsSelect";

export type PermissionPort = SessionOperationScope & { request: SessionOperationPort };

/** Share one authoritative snapshot between the menu, dock and approval recovery. */
export function useSessionPermissions(port: PermissionPort | undefined, revision: string) {
  const { t } = useTranslation("session");
  const [feedback, setFeedback] = useState("");
  const [snapshot, setSnapshot] = useState<{ identity: string; state: PermissionState }>();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const generation = useRef(0);
  const identity = JSON.stringify([port?.sessionId, port?.serviceInstanceId, port?.connectionEpoch]);
  const state = snapshot?.identity === identity ? snapshot.state : undefined;

  // Retain unresolved writes across attachment changes, without reusing a
  // previous controller's response or submitting the command again.
  const key = JSON.stringify([port?.serviceInstanceId, port?.sessionId]);
  const changes = useRef(new Map<string, {
    id: string; command: string; scope: PermissionScope; settled: Promise<PermissionState | undefined>;
  }>());

  async function perform(command: string, scope: PermissionScope = "session") {
    if (!port || (command && changes.current.has(key))) return;
    const { request, ...address } = port;
    const current = ++generation.current;
    setBusy(true);
    setFailed(false);
    setFeedback("");
    async function query(value: string) {
      try {
        const reply = await request(address, { action: "permissions", command: value });
        return reply?.data?.permissions;
      } catch {
        return undefined;
      }
    }
    try {
      let result: PermissionState | undefined;
      if (command) {
        const id = randomId();
        const response = query(`change:${id}:${command}`);
        changes.current.set(key, { id, command, scope, settled: response });
        result = await response;
      }
      const change = changes.current.get(key);
      if (!command && change) await change.settled;
      if (current !== generation.current) return;
      // A missing receipt is ambiguous, including when saving an already
      // active mode as a default. Only a matching operation ID confirms it.
      if (!result || result.changeId !== change?.id) result = await query("");
      if (current !== generation.current) return;
      if (!result || !Array.isArray(result.pending)
        || !result.profiles.some((item) => item.id === result.current && item.enabled)) {
        throw new Error("permission_control_unavailable");
      }
      setSnapshot({ identity, state: result });
      if (!change) return;
      changes.current.delete(key);
      const profile = change.command.startsWith("set-profile:");
      const confirmed = result.changeId === change.id && (profile
        ? change.command.endsWith(":" + result.current) : typeof result.revoked === "boolean");
      if (!confirmed) setFeedback(t("permissions.unconfirmed"));
      else if (profile) {
        setFeedback(t("permissions.applied", { scope: t(`permissions.${change.scope}`), mode: t(`permissions.${result.current}`) }));
      } else {
        setFeedback(result.revoked === false ? t("permissions.inactive")
          : t("permissions.revoked", { scope: t(`permissions.${change.scope}Grants`) }));
      }
    } catch {
      if (current === generation.current) {
        setSnapshot(undefined);
        setFailed(true);
      }
    } finally {
      if (current === generation.current) setBusy(false);
    }
  }

  useEffect(() => {
    void perform("");
    return () => { generation.current++; };
  }, [revision, identity, port?.request]);

  return { state, feedback, setFeedback, busy, failed, perform, port, writing: changes.current.has(key) };
}

/** Other sessions may change persistent grants. Refresh only the visible page. */
function useGrantPage(port: PermissionPort | undefined, state: PermissionState | undefined) {
  const [index, setIndex] = useState(0);
  const [page, setPage] = useState<PermissionGrantPage>();
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    setPage(undefined);
    setFailed(false);
    if (!port || !state) return;
    const { request, ...address } = port;
    let active = true;
    let loading = false;
    async function refresh() {
      if (!active || loading || document.hidden) return;
      loading = true;
      try {
        const reply = await request(address, { action: "permissions", command: `inspect:grants:${index}` });
        const data = reply?.data?.grantPage;
        if (!active) return;
        if (!data || !Array.isArray(data.items)) throw new Error("missing_grant_page");
        setIndex(data.page);
        setPage(data);
        setFailed(false);
      } catch {
        if (active) { setPage(undefined); setFailed(true); }
      } finally {
        loading = false;
      }
    }
    void refresh();
    const interval = window.setInterval(refresh, 3000);
    window.addEventListener("focus", refresh);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      active = false;
      window.clearInterval(interval);
      window.removeEventListener("focus", refresh);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [port?.request, port?.sessionId, port?.serviceInstanceId, port?.connectionEpoch, state, index, retry]);
  return { page, setIndex, failed, reload: () => setRetry((n) => n + 1) };
}

/** Keep selections local until the controller confirms the requested change. */
export function SessionPermissions({ control, panelRef, canEdit, approvals, onReview }: {
  approvals?: readonly PendingApproval[]; onReview: (id: string) => void;
  control: ReturnType<typeof useSessionPermissions>; panelRef: RefObject<HTMLDetailsElement | null>; canEdit: boolean;
}) {
  const { t } = useTranslation("session");
  const id = useId();
  const { state, feedback, setFeedback, busy, failed, perform } = control;
  const [open, setOpen] = useState(false);
  const grants = useGrantPage(open && !busy ? control.port : undefined, state);
  const { page } = grants;
  const [selection, setMode] = useState<PermissionMode>();
  const mode = selection ?? state?.current;
  const [scope, setScope] = useState<PermissionScope>("session");
  const [confirm, setConfirm] = useState(false);
  function reset() {
    setMode(undefined);
    setScope("session");
    setConfirm(false);
  }
  // An identical snapshot can arrive after the disclosure opens. Do not
  // discard an in-progress keyboard selection just because it was refreshed.
  useEffect(reset, [state?.current, canEdit]);

  const locked = busy || !canEdit || failed;
  const pending = state?.pending.flatMap((item) => {
    const card = approvals?.find((entry) => entry.interactionId === item.id);
    if (card?.status === "processed") return [];
    if (!card) return [{ ...item, action: "" }];
    const action = card.text.split("\n", 1)[0];
    return [{ ...item, action: action.length > 120 ? action.slice(0, 120) + "…" : action }];
  }) ?? [];
  const changed = state && (mode !== state.current || scope !== "session");
  function apply() {
    if (locked || !changed || !mode || !state?.scopes.includes(scope)
      || !state.profiles.some((item) => item.id === mode && item.enabled)) return;
    if (!confirm && (mode === "full_access" || scope !== "session")) {
      setConfirm(true);
      return;
    }
    setConfirm(false);
    void perform(`set-profile:${scope}:${mode}`, scope);
  }

  // Only the focused disclosure and grant rows own these shortcuts. Keep
  // normal Tab navigation and the existing menus' keys everywhere else.
  function navigate(event: KeyboardEvent<HTMLDetailsElement>) {
    const panel = event.currentTarget;
    const summary = panel.querySelector("summary");
    if (event.repeat && event.key === "Enter") {
      event.preventDefault();
      return;
    }
    if (!panel.open || !summary || !state || event.defaultPrevented
      || event.nativeEvent.isComposing || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const key = event.key.toLowerCase();
    const target = event.target as HTMLElement;
    const rows = Array.from(panel.querySelectorAll<HTMLButtonElement>(".permission-rule button:not(:disabled)"));
    const index = rows.findIndex((button) => button === target);
    if (key === "escape") {
      if (confirm) setConfirm(false);
      else { panel.open = false; reset(); }
      summary.focus();
    } else if ((key === "tab" && target === summary && rows.length)
      || (index >= 0 && ["home", "end", "arrowup", "arrowdown"].includes(key))) {
      const next = key === "home" || key === "tab" ? 0 : key === "end" ? rows.length - 1
        : (index + (key === "arrowup" ? -1 : 1) + rows.length) % rows.length;
      const group = rows[next].closest("details");
      if (group) group.open = true;
      rows[next].focus();
    } else if (locked || target !== summary) return;
    else if (confirm && key === "n") setConfirm(false);
    else if ((key === "enter" && changed) || (confirm && key === "y" && !event.repeat)) apply();
    else {
      const selected = state.scopes.find((value) => value[0] === key);
      const profiles = state.profiles.filter((item) => item.enabled);
      const current = profiles.findIndex((item) => item.id === mode);
      const choice = key === "home" ? profiles[0] : key === "end" ? profiles[profiles.length - 1]
        : key === "arrowup" ? profiles[(current + profiles.length - 1) % profiles.length]
        : key === "arrowdown" ? profiles[(current + 1) % profiles.length]
        : state.profiles[Number(key) - 1];
      if (selected) setScope(selected);
      else if (choice?.enabled) setMode(choice.id);
      else return;
      setConfirm(false);
      setFeedback("");
    }
    event.preventDefault();
    event.stopPropagation();
  }

  const actor = (value: string) => value === "root" ? t("approval.root")
    : value === "policy" ? t("permissions.policy") : value;
  return <section className="execution-section permission-section">
    <details ref={panelRef} onKeyDown={navigate} onToggle={(event) => {
      // React also delivers nested toggles here. Refreshing on grant expansion
      // would disable the freshly focused revoke button and discard focus.
      if (event.target !== event.currentTarget) return;
      setOpen(event.currentTarget.open);
      if (!event.currentTarget.open) reset();
      else if (!busy) void perform("");
    }}>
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
        {canEdit && <p>{t(`permissions.${scope}Hint`)}</p>}
        {!canEdit && <p>{t("permissions.readOnly")}</p>}
        {state.profiles.filter((item) => !item.enabled).map((item) => <p key={item.id}>{t(`permissions.${item.id}`)} · {item.reason}</p>)}
        {changed && <>
          {confirm && <p role="alert">{t("permissions.confirm", { scope: t(`permissions.${scope}`), mode: t(`permissions.${mode}`) })}</p>}
          <div className="execution-actions">
            <button type="button" className="secondary-button" disabled={locked} onClick={apply}>{t(confirm ? "permissions.accept" : "permissions.apply")}</button>
            <button type="button" className="secondary-button" disabled={busy} onClick={reset}>{t("permissions.cancel")}</button>
          </div>
        </>}
        {page && pending.length + page.total > 0 && (
          <p>{t("permissions.counts", { pending: pending.length, retained: page.total })}</p>
        )}
        {state.scopes.map((group) => {
          const grants = page?.items.filter((grant) => grant.scope === group) ?? [];
          if (!grants.length) return null;
          return <details key={group}>
            <summary>{t(`permissions.${group}Grants`)} · {grants.length}</summary>
            {grants.map((grant) => <div key={grant.id} className="permission-rule">
              <span>{grant.capability} · {actor(grant.actor)}<br />{grant.summary}</span>
              <button className="secondary-button" type="button" disabled={locked}
                onClick={() => {
                  // The focused row will disappear on revocation.
                  panelRef.current?.querySelector("summary")?.focus({ preventScroll: true });
                  void perform((group === "session" ? "revoke:" : "revoke-policy:") + grant.id, group);
                }}>
                {t("permissions.revoke")}
              </button>
            </div>)}
          </details>;
        })}
        {page && page.pages > 1 && <div className="execution-actions">
          <button className="secondary-button" type="button" disabled={busy || page.page === 0}
            onClick={() => grants.setIndex(page.page - 1)}>{t("permissions.previous")}</button>
          <span>{page.page + 1} / {page.pages}</span>
          <button className="secondary-button" type="button" disabled={busy || page.page + 1 === page.pages}
            onClick={() => grants.setIndex(page.page + 1)}>{t("permissions.next")}</button>
        </div>}
        {open && !page && !busy && !grants.failed && <p role="status">{t("permissions.busy")}</p>}
        {grants.failed && <div role="status">{t("permissions.grantsFailed")} <button type="button"
          className="secondary-button" onClick={grants.reload}>{t("permissions.retry")}</button></div>}
        {!pending.length && page?.total === 0 && <p>{t("permissions.empty")}</p>}
        {canEdit && <p>{t("permissions.shortcuts")}</p>}
      </>}
      {busy && <p role="status">{t("permissions.busy")}</p>}
    </details>
  </section>;
}
