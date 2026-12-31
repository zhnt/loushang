/** Session bookmarks over the shared Hosted `bookmark` v=1 command. */
import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { randomId } from "./client/randomId";
import {
  readBookmark,
  writeBookmark,
  type BookmarkEntry,
  type BookmarkNeighbor,
  type SessionOperationPort,
  type SessionOperationScope,
} from "./client/sessionOperations";

export interface BookmarkTarget {
  readonly recordId: string;
  readonly role: string;
  readonly text: string;
}

interface Props {
  readonly request: SessionOperationPort;
  readonly scope: SessionOperationScope;
  readonly enabled: boolean;
  readonly target?: BookmarkTarget | null;
  readonly onClearTarget?: () => void;
  readonly onChanged?: () => void;
  readonly onOpenMessage?: (recordId: string) => void;
}

interface ListState {
  readonly bookmarks: readonly BookmarkEntry[];
  readonly revision: number;
  readonly complete: boolean;
  readonly next?: string;
  readonly detached: boolean;
}

interface ShowState {
  readonly recordId: string;
  readonly name: string;
  readonly role: string;
  readonly text: string;
  readonly previous?: BookmarkNeighbor | null;
  readonly next?: BookmarkNeighbor | null;
  readonly complete: boolean;
  readonly nextText?: string;
  readonly detached: boolean;
}

export function BookmarkPanel({ request, scope, enabled, target, onClearTarget, onChanged, onOpenMessage }: Props) {
  const { t } = useTranslation("session");
  const [query, setQuery] = useState("");
  const [list, setList] = useState<ListState>();
  const [show, setShow] = useState<ShowState>();
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [editing, setEditing] = useState<{ recordId: string; name: string }>();
  const [draft, setDraft] = useState<{
    target: BookmarkTarget; name: string; marked: boolean; revision: number; detached: boolean;
  }>();
  const mounted = useRef(true);
  // A slower earlier search must never replace the latest results.
  const listRequest = useRef(0);
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);
  const scopeKey = JSON.stringify([scope.sessionId, scope.serviceInstanceId, scope.connectionEpoch]);

  const loadList = useCallback(async (search: string, cursor?: string) => {
    const requestId = ++listRequest.current;
    const payload = { op: "list" as const, ...(search ? { query: search } : {}), ...(cursor ? { cursor } : {}) };
    const data = await readBookmark(request, scope, payload);
    if (data.error || data.status === "error") throw Error(data.error ?? "command_failed");
    const page: ListState = {
      bookmarks: data.bookmarks ?? [],
      revision: data.revision ?? 0,
      complete: data.complete !== false,
      next: typeof data.next === "string" ? data.next : undefined,
      detached: Boolean(data.detached),
    };
    if (requestId !== listRequest.current) return page;
    if (cursor) setList((current) => current ? { ...page, bookmarks: [...current.bookmarks, ...page.bookmarks] } : page);
    else setList(page);
    return page;
  }, [request, scopeKey]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(undefined);
    setShow(undefined);
    setEditing(undefined);
    void loadList(query).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : "command_failed");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [loadList, query]);

  async function currentRevision(): Promise<number> {
    if (list) return list.revision;
    const fresh = await loadList(query);
    return fresh.revision;
  }

  async function write(payload: Parameters<typeof writeBookmark>[2]) {
    if (!enabled || busy) return;
    setBusy(true);
    setError(undefined);
    try {
      const data = await writeBookmark(request, scope, payload, randomId());
      if (data.error === "bookmark_conflict" || data.status === "error") {
        setError(data.error ?? "command_failed");
        await loadList(query);
        return;
      }
      await loadList(query);
      if (show) await openShow(show.recordId);
      onChanged?.();
    } catch (reason) {
      if (mounted.current) setError(reason instanceof Error ? reason.message : "command_failed");
      await loadList(query).catch(() => {});
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  async function openShow(recordId: string, cursor?: string) {
    setError(undefined);
    try {
      const data = await readBookmark(request, scope, { op: "show", recordId, ...(cursor ? { cursor } : {}) });
      if (data.error || data.status === "error") throw Error(data.error ?? "command_failed");
      const record = data.record;
      if (!record) throw Error("command_failed");
      const neighbor = (value: unknown): BookmarkNeighbor | null | undefined =>
        value && typeof value === "object" && "recordId" in value ? value as BookmarkNeighbor : null;
      const chunk = {
        recordId,
        name: data.bookmark?.name ?? "",
        role: record.role,
        text: record.text,
        previous: neighbor(data.previous),
        next: neighbor(data.next),
        complete: data.textComplete !== false,
        nextText: typeof data.nextText === "string" ? data.nextText : undefined,
        detached: Boolean(data.detached),
      } satisfies ShowState;
      setShow((current) => cursor && current && current.recordId === recordId
        ? { ...chunk, text: current.text + chunk.text, previous: current.previous, next: current.next }
        : chunk);
    } catch (reason) {
      if (mounted.current) setError(reason instanceof Error ? reason.message : "command_failed");
    }
  }

  async function submitRename() {
    if (!editing) return;
    const name = editing.name.trim();
    if ([...name].length > 80) {
      setError("bookmark_name_too_long");
      return;
    }
    const revision = await currentRevision();
    await write({ op: "set", recordId: editing.recordId, name, expectedRevision: revision });
    setEditing(undefined);
  }

  async function remove(recordId: string, expectedRevision?: number) {
    const revision = expectedRevision ?? await currentRevision();
    await write({ op: "remove", recordId, expectedRevision: revision });
    if (show?.recordId === recordId) setShow(undefined);
    if (target?.recordId === recordId) onClearTarget?.();
  }

  // A filtered or paginated list can omit the pin. Read its name and revision
  // together, then keep the draft independent of subsequent search results.
  useEffect(() => {
    setDraft(undefined);
    if (!target) return;
    let active = true;
    setError(undefined);
    void readBookmark(request, scope, { op: "show", recordId: target.recordId }).then((data) => {
      if (!active) return;
      if (data.error || data.status === "error" || data.record?.recordId !== target.recordId || data.revision == null) {
        throw Error(data.error ?? "command_failed");
      }
      setDraft({ target, name: data.bookmark?.name ?? "", marked: !!data.bookmark,
        revision: data.revision, detached: !!data.detached });
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : "command_failed");
    });
    return () => { active = false; };
  }, [target, request, scopeKey]);

  async function saveTarget() {
    if (!target || !draft || draft.target !== target) return;
    const name = draft.name.trim();
    if ([...name].length > 80) {
      setError("bookmark_name_too_long");
      return;
    }
    await write({ op: "set", recordId: target.recordId, name, expectedRevision: draft.revision });
    onClearTarget?.();
  }

  const detached = list?.detached || show?.detached || draft?.detached;
  const writable = enabled && !detached && !busy;

  return <section className="panel-stack" aria-label={t("bookmarks.title")}>
    {target && draft?.target === target && <form className="session-name" onSubmit={(event) => { event.preventDefault(); void saveTarget(); }}>
      <div>
        <strong>{draft.marked ? t("bookmarks.marked") : t("bookmarks.mark")}</strong>
        <p className="session-tool-description">{target.recordId} · {target.role} · {target.text.slice(0, 120)}</p>
      </div>
      <input autoFocus aria-label={t("bookmarks.name")} placeholder={t("bookmarks.unnamed")}
        value={draft.name} disabled={!writable} onChange={(event) => setDraft({ ...draft, name: event.target.value })} />
      <button type="submit" className="secondary-button" disabled={!writable}>{t("bookmarks.save")}</button>
      {draft.marked && <button type="button" className="secondary-button" disabled={!writable}
        onClick={() => void remove(target.recordId, draft.revision)}>{t("bookmarks.remove")}</button>}
      <button type="button" className="secondary-button" onClick={() => onClearTarget?.()}>{t("bookmarks.cancel")}</button>
    </form>}
    <form className="session-name" onSubmit={(event) => { event.preventDefault(); }}>
      <input type="search" aria-label={t("bookmarks.search")} placeholder={t("bookmarks.searchHint")}
        value={query} onChange={(event) => setQuery(event.target.value)} />
    </form>
    {detached && <p className="session-controls-hint">{t("history.detached")}</p>}
    {show ? <div>
      <div className="session-name">
        <button type="button" className="secondary-button" onClick={() => { setShow(undefined); setEditing(undefined); }}>
          {t("bookmarks.back")}
        </button>
        <strong>{show.name || t("bookmarks.unnamed")}</strong>
      </div>
      <p className="session-controls-hint">{show.recordId} · {show.role}</p>
      <pre style={{ whiteSpace: "pre-wrap" }}>{show.text}</pre>
      {!show.complete && show.nextText && <button type="button" className="secondary-button"
        onClick={() => void openShow(show.recordId, show.nextText)}>{t("bookmarks.moreText")}</button>}
      {show.previous && <div className="session-tool-description">
        <button type="button" className="project-chat" onClick={() => void openShow(show.previous!.recordId)}>
          {t("bookmarks.previous")} · {show.previous.recordId}
        </button>
        <span>{show.previous.text}</span>
      </div>}
      {show.next && <div className="session-tool-description">
        <button type="button" className="project-chat" onClick={() => void openShow(show.next!.recordId)}>
          {t("bookmarks.next")} · {show.next.recordId}
        </button>
        <span>{show.next.text}</span>
      </div>}
      {editing?.recordId === show.recordId ? <form className="session-name" onSubmit={(event) => { event.preventDefault(); void submitRename(); }}>
        <input autoFocus aria-label={t("bookmarks.name")} value={editing.name}
          onChange={(event) => setEditing({ recordId: show.recordId, name: event.target.value })} />
        <button type="submit" className="secondary-button" disabled={!writable}>{t("bookmarks.save")}</button>
        <button type="button" className="secondary-button" onClick={() => setEditing(undefined)}>{t("bookmarks.cancel")}</button>
      </form> : <div className="session-name">
        <button type="button" className="secondary-button" disabled={!writable}
          onClick={() => setEditing({ recordId: show.recordId, name: show.name })}>{t("bookmarks.rename")}</button>
        <button type="button" className="secondary-button" disabled={!writable}
          onClick={() => void remove(show.recordId)}>{t("bookmarks.remove")}</button>
        {onOpenMessage && <button type="button" className="secondary-button"
          onClick={() => onOpenMessage(show.recordId)}>{t("bookmarks.openMessage")}</button>}
      </div>}
    </div> : <>
      {loading && !list ? <p role="status">{t("sessionControls.loading")}</p> : null}
      {list && list.bookmarks.length === 0 && !loading ? <p className="session-controls-hint">{t("bookmarks.none")}</p> : null}
      {list && list.bookmarks.length > 0 && <ul className="session-tool-list">
        {list.bookmarks.map((item) => <li key={item.recordId}>
          <button type="button" className="project-chat" onClick={() => void openShow(item.recordId)}>
            {item.name || t("bookmarks.unnamed")}
          </button>
          <div className="session-tool-description">{item.recordId} · {item.role} · {item.text}</div>
          <div className="session-name">
            {editing?.recordId === item.recordId ? <>
              <input autoFocus aria-label={t("bookmarks.name")} value={editing.name}
                onChange={(event) => setEditing({ recordId: item.recordId, name: event.target.value })} />
              <button type="button" className="secondary-button" disabled={!writable}
                onClick={() => void submitRename()}>{t("bookmarks.save")}</button>
              <button type="button" className="secondary-button" onClick={() => setEditing(undefined)}>{t("bookmarks.cancel")}</button>
            </> : <>
              <button type="button" className="secondary-button" disabled={!writable}
                onClick={() => setEditing({ recordId: item.recordId, name: item.name })}>{t("bookmarks.rename")}</button>
              <button type="button" className="secondary-button" disabled={!writable}
                onClick={() => void remove(item.recordId)}>{t("bookmarks.remove")}</button>
            </>}
          </div>
        </li>)}
      </ul>}
      {list && !list.complete && list.next && <button type="button" className="secondary-button" disabled={loading}
        onClick={() => { setLoading(true); void loadList(query, list.next).catch((reason: unknown) => {
          setError(reason instanceof Error ? reason.message : "command_failed");
        }).finally(() => setLoading(false)); }}>{t("bookmarks.more")}</button>}
    </>}
    {error && <p role="alert">{t("bookmarks.error", { reason: error })}</p>}
  </section>;
}
