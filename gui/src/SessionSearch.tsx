/** Search the current Host's admitted directory and previews already available to the client. */
import { useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { projectKey, TEMPORARY_WORKSPACE, workspaceName, type ProjectNavigationProps } from "./client/projectDirectory";
import type { SessionSnapshot } from "./client/model";
import { UiIcon } from "./UiIcon";

export function SessionSearch({ navigation, sessions, titles, hidden, select }: {
  navigation?: ProjectNavigationProps;
  sessions: readonly SessionSnapshot[];
  titles: Readonly<Record<string, string>>;
  hidden: ReadonlySet<string>;
  select: (id: string) => void;
}) {
  const { t } = useTranslation("session");
  const dialog = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  useLayoutEffect(() => {
    if (open) {
      dialog.current?.showModal();
      dialog.current?.querySelector("input")?.focus();
    }
  }, [open]);
  const groups = navigation ? [
    ...navigation.directory.projects.map((project) => ({
      workspace: projectKey(project), label: project.name ?? workspaceName(project.path ?? ""), chats: project.sessions,
    })),
    { workspace: TEMPORARY_WORKSPACE, label: t("history.chats"), chats: navigation.directory.temporarySessions },
  ] : [{ workspace: "", label: "", chats: sessions }];
  const previews = new Map(sessions.map((session) => [session.id, session.messages]));
  const hits = open ? groups.flatMap(({ workspace, label, chats }) => chats.flatMap((chat) => {
    if (hidden.has(chat.id)) return [];
    const title = titles[chat.id] || chat.title;
    const needle = query.toLocaleLowerCase().trim();
    const messages = previews.get(chat.id)?.filter((m) => m.role !== "status");
    const match = needle && messages?.find((m) => m.content.toLocaleLowerCase().includes(needle));
    if (!match && !(title + " " + label).toLocaleLowerCase().includes(needle)) return [];
    return [{ workspace, label, id: chat.id, title, preview: (match || messages?.[messages.length - 1])?.content.slice(0, 140) }];
  })) : [];
  function choose(hit: typeof hits[number]) {
    dialog.current?.close();
    if (navigation) navigation.select(hit.workspace, hit.id);
    else select(hit.id);
  }
  return <>
    <button className="brand-search" type="button" aria-label={t("history.search")} data-tooltip={t("history.search")}
      onClick={() => { setQuery(""); setOpen(true); }}><UiIcon name="search" /></button>
    {open && <dialog className="frame-dialog session-controls" ref={dialog} aria-label={t("history.search")} onClose={() => setOpen(false)}>
      <header><h2>{t("history.search")}</h2>
        <button className="icon-close" type="button" aria-label={t("sessionControls.close")} onClick={() => dialog.current?.close()}><UiIcon name="close" /></button>
      </header>
      <form className="session-name" onSubmit={(event) => { event.preventDefault(); if (hits[0]) choose(hits[0]); }}>
        <input type="search" value={query} placeholder={t("history.searchHint")} onChange={(event) => setQuery(event.target.value)} />
      </form>
      <ul className="session-tool-list">{hits.map((hit) => <li key={JSON.stringify([hit.workspace, hit.id])}>
        <button className="project-chat" type="button" onClick={() => choose(hit)}>{hit.title}</button>
        <div className="session-tool-description">{[hit.label, hit.preview].filter(Boolean).join(" · ")}</div>
      </li>)}</ul>
      {!hits.length && <p className="session-controls-hint">{t("history.none")}</p>}
    </dialog>}
  </>;
}
