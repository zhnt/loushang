// Session permission controls use the controller-bound command port shared with tool settings.
import { useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent, type RefObject } from "react";
import { useTranslation } from "react-i18next";
import { randomId } from "./client/randomId";
import { inspectPermission } from "./client/sessionOperations";
import type { PermissionGrant, PermissionGrantPage, PermissionMode, PermissionScope, PermissionState, SessionOperationPort, SessionOperationScope } from "./client/sessionOperations";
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

/** Read only a shortened row on demand, using the same identity as revocation. */
function GrantDetails({ grant, port, actor }: {
  grant: PermissionGrant; port: PermissionPort; actor: (value: string) => string;
}) {
  const { t } = useTranslation("session");
  const [open, setOpen] = useState(false);
  const [full, setFull] = useState<PermissionGrant | null>();
  const { request, sessionId, serviceInstanceId, connectionEpoch } = port;
  useEffect(() => {
    if (!open) return;
    let active = true;
    setFull(undefined);
    void inspectPermission(request, { sessionId, serviceInstanceId, connectionEpoch },
      `grant:${grant.scope}:${grant.id}`, () => active).then((data) => {
      const row = data?.grant;
      if (active) setFull(row && row.scope === grant.scope && row.id === grant.id && !row.truncated ? row : null);
    }).catch(() => { if (active) setFull(null); });
    return () => { active = false; };
  }, [open, request, sessionId, serviceInstanceId, connectionEpoch, grant.scope, grant.id]);
  return <details onToggle={(event) => setOpen(event.currentTarget.open)}>
    <summary>{t("permissions.fullGrant")}</summary>
    {full ? <><p>{full.capability} · {actor(full.actor)}</p><p>{full.summary}</p></>
      : <p role="status">{t(full === null ? "permissions.grantsFailed" : "permissions.busy")}</p>}
  </details>;
}

/** Focus the row after opening its existing scope disclosure. */
function focusRow(row: HTMLButtonElement | undefined) {
  const group = row?.closest("details");
  if (group) group.open = true;
  row?.focus();
}

const rowSelector = ".permission-rule button:not(:disabled)";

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
  const focusAfterLoad = useRef<{ page: number; row: number } | null>(null);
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
  // Keep the heading focused while page rows are replaced. A user who
  // moved elsewhere in the meantime must not lose focus to a late reply.
  useLayoutEffect(() => {
    const panel = panelRef.current;
    const target = focusAfterLoad.current;
    if (!open || grants.failed || locked) focusAfterLoad.current = null;
    else if (target && page && panel && page.page === target.page) {
      focusAfterLoad.current = null;
      if (document.activeElement !== panel.querySelector("summary")) return;
      const rows = panel.querySelectorAll<HTMLButtonElement>(rowSelector);
      focusRow(rows[Math.min(target.row, rows.length - 1)]);
    }
  }, [page, open, locked, grants.failed, panelRef]);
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
    const rows = Array.from(panel.querySelectorAll<HTMLButtonElement>(rowSelector));
    const index = rows.findIndex((button) => button === target);
    if (key === "escape") {
      if (confirm) setConfirm(false);
      else { panel.open = false; reset(); }
      summary.focus();
    } else if ((key === "tab" && target === summary && rows.length)
      || (index >= 0 && ["home", "end", "arrowup", "arrowdown", "pageup", "pagedown"].includes(key))) {
      // Pending requests stay local during a turn. Editable grants form a
      // single logical list, just like the TUI's ten-row selection window.
      const size = 10;
      const paged = !pending.length && !locked && page;
      const currentPage = paged ? paged.page : 0;
      const total = paged ? paged.total : rows.length;
      const position = currentPage * size + index;
      const step = key === "pageup" ? -size : key === "pagedown" ? size : key === "arrowup" ? -1 : 1;
      const next = key === "home" || key === "tab" ? 0 : key === "end" ? total - 1
        : (position + step % total + total) % total;
      const destination = Math.floor(next / size);
      if (!paged) focusRow(rows[next]);
      else if (destination === currentPage) focusRow(rows[next % size]);
      else {
        focusAfterLoad.current = { page: destination, row: next % size };
        summary.focus({ preventScroll: true });
        grants.setIndex(destination);
      }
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
            {grants.map((grant) => <div key={grant.id}>
              <div className="permission-rule">
                <span>{grant.capability} · {actor(grant.actor)}<br />{grant.summary}</span>
                <button className="secondary-button" type="button" disabled={locked}
                  onClick={() => {
                    // The focused row will disappear on revocation.
                    panelRef.current?.querySelector("summary")?.focus({ preventScroll: true });
                    void perform((group === "session" ? "revoke:" : "revoke-policy:") + grant.id, group);
                  }}>
                  {t("permissions.revoke")}
                </button>
              </div>
              {grant.truncated && control.port && <GrantDetails grant={grant} port={control.port} actor={actor} />}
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
