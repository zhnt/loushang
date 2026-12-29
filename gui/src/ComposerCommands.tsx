/** Composer-local navigation. Session commands are discovered and admitted by the current Host. */
import { useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent } from "react";
import { useTranslation } from "react-i18next";
import type { ConversationMessage } from "./client/model";
import type { SessionCommandData, SessionOperationPort, SessionOperationScope } from "./client/sessionOperations";
import { sessionLabels, type SessionPanel } from "./SessionControls";

export interface CommandActions {
  port: SessionOperationScope & { request: SessionOperationPort };
  open: (panel: SessionPanel) => void;
}

type Shortcut = { label: string; run: () => void };
type Choice = { value: string; label: string; run?: () => void };

/** The catalog controls availability. Known commands can opt into richer presentation. */
export function useComposerCommands(text: string, change: (value: string) => void,
  history: ReturnType<typeof useInputHistory>, actions?: CommandActions, permissions?: Shortcut, goal?: Shortcut, fixture?: boolean) {
  const { t } = useTranslation("session");
  const port = actions?.port;
  const [index, select] = useState(0);
  const [closed, close] = useState(false);
  const [result, setResult] = useState<{ port: typeof port; prefix: string; data?: SessionCommandData }>();
  const shell = !fixture && /^(!{1,2})([\s\S]*)$/.exec(text.trimStart());
  const match = !fixture && /^\/([\w:-]*)(?:\s+([\s\S]*))?$/.exec(text.trimStart());
  const name = shell ? (shell[1] === "!!" ? "shell-context" : "shell") : match ? match[1] : "";
  const args = shell ? shell[2].trim() : match ? match[2]?.trim() ?? "" : "";
  // Follow the Hosted TUI completion budget. Keep free-form drafts and
  // client-only shortcuts local until the user explicitly submits them.
  const input = text.trimStart();
  const hasArgs = !!match && match[2] !== undefined;
  const queryArguments = hasArgs && !["rename", "compact", "permissions", "goal", "btw", "shell", "shell-context", "import", "export"].includes(name)
    && !/[\r\n]/.test(input) && input.length <= 512 && new TextEncoder().encode(input).length <= 512;
  const prefix = shell ? "/" : !match ? "" : queryArguments ? input.replace(/^(\S+)\s/, "$1 ") : "/";
  const waitingForEnter = useRef(false);
  useLayoutEffect(() => { waitingForEnter.current = false; }, [port, text]);
  // Updating a tool argument must not disable Enter while suggestions are in flight.
  const data = result?.port === port ? result?.data : undefined;
  useEffect(() => { select(0); close(false); }, [port, text]);
  useEffect(() => {
    if (!prefix || !port) {
      setResult(undefined);
      return;
    }
    const { request, ...scope } = port;
    let active = true;
    const timer = window.setTimeout(() => {
      void request(scope, { action: "catalog", prefix }).catch(() => null).then((reply) => {
        if (active) setResult({ port, prefix, data: reply?.data });
      });
    }, prefix === "/" ? 0 : 100);
    return () => { active = false; clearTimeout(timer); };
  }, [port, prefix]);

  const choices: Choice[] = [];
  const panels = new Map<string, SessionPanel>([
    ["session", { page: "info" }], ["tools", { page: "tools", args }],
    ["compact", { page: "info", command: "compact", args }],
    ["rename", { page: "info", command: "rename", args }],
    ["extensions", { page: "extensions", args }], ["lsp", { page: "lsp", args }],
  ]);
  for (const item of data?.catalog ?? []) {
    if (!actions || item.unavailableReason != null || !Array.isArray(item.aliases)) continue;
    const panel: SessionPanel = (item.source === "builtin" ? panels.get(item.name) : undefined)
      ?? { page: "command", name: item.name, args };
    const builtIn = panel.command ?? panel.page;
    const label = item.name === "restore" ? t("history.restore") : item.name === "recovery" ? t("history.recovery")
      : builtIn === "command" ? item.description ?? "" : t(sessionLabels[builtIn]);
    for (const key of [item.name, ...item.aliases]) {
      if (key === "permissions" || key === "goal") continue;
      choices.push({ value: "/" + key, label, run: () => actions.open(panel) });
    }
  }
  if (permissions) choices.push({ value: "/permissions", ...permissions });
  if (goal) choices.push({ value: "/goal", ...goal });
  const exact = choices.find((item) => item.value === "/" + name);
  const valid = shell || ["shell", "shell-context", "btw"].includes(name) ? !!args : !args || (name === "lsp" ? args === "status" || args.startsWith("stop ")
    : !["permissions", "goal", "session", "restore", "recovery"].includes(name));
  // The root catalog returns command names. Only a matching argument query
  // may populate the argument list, otherwise Tab could turn /lsp into /lsp /rename.
  const matches: Choice[] = hasArgs ? (prefix !== "/" && result?.prefix === prefix && exact ? data?.completions ?? [] : [])
    .filter((value) => value !== args).map((value) => ({ value: "/" + name + " " + value, label: "" }))
    : choices.filter((item) => item.value.startsWith(text.trimStart()));
  const selected = matches[index] ?? matches[0];
  const listOpen = !!match && !history.browsing && !closed && !!selected;
  // A missing or late catalog must never turn a slash command into a model prompt.
  const reserved = !!match || !!shell;
  const loading = !!port && (result?.port !== port || result.prefix !== prefix);
  function run(item = exact) {
    if (!item?.run && loading && name && valid) waitingForEnter.current = true;
    if (!item?.run || !valid) return;
    waitingForEnter.current = false;
    history.record(shell ? text : item.value + (args ? " " + args : ""));
    change("");
    item.run();
  }
  // Consume one Enter only for the exact command, never a partial match.
  // Changing the draft or connection, Escape and blur cancel the intent.
  useEffect(() => {
    if (!waitingForEnter.current || loading) return;
    waitingForEnter.current = false;
    if (exact) run(exact);
  });
  function dismiss() {
    waitingForEnter.current = false;
    close(true);
  }
  function complete(item: Choice) {
    change(item.value.trimEnd() + " ");
    select(0);
  }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Escape" && waitingForEnter.current) {
      dismiss();
      return true;
    }
    if (!listOpen || event.altKey || event.shiftKey || event.ctrlKey || event.metaKey) return false;
    switch (event.key) {
      case "Escape": dismiss(); break;
      case "ArrowUp": case "ArrowDown":
        select((index + (event.key === "ArrowDown" ? 1 : -1) + matches.length) % matches.length);
        break;
      case "Tab": complete(selected); break;
      case "Enter":
        if (event.repeat) break;
        // Like Hosted TUI, Enter preserves a typed command even when
        // further arguments are suggested. Only Tab inserts a suggestion.
        if (exact) run(exact);
        else complete(selected);
        break;
      default: return false;
    }
    return true;
  }
  const active = useRef<HTMLButtonElement>(null);
  useEffect(() => { active.current?.scrollIntoView?.({ block: "nearest" }); }, [index, text]);
  const hint = name === "permissions" && !permissions ? t("permissions.noSession") : !port ? t("sessionControls.noSession")
    : loading ? t("sessionControls.loading")
    : !data ? t("sessionControls.commandUnavailable")
    : data.catalog?.some((item) => item.name === name && item.unavailableReason === "requires_live_session")
      ? t("history.detached") : t("sessionControls.noCommands");
  return { reserved, run, canRun: !!exact && valid, keyDown, dismiss, focus: () => close(false),
    menu: listOpen ? <div className="app-context-menu composer-commands" role="listbox" aria-label={t("sessionControls.commands")}
      onMouseDown={(event) => event.preventDefault()}>
      {matches.map((item) => <button type="button" role="option" tabIndex={-1} key={item.value}
        ref={item === selected ? active : undefined} aria-selected={item === selected}
        onClick={() => item.run ? run(item) : complete(item)}>
        {item.value} <span>{item.label}</span>
      </button>)}
    </div> : reserved && !closed && (!exact || !valid) && <p role="status" className="composer-goal-hint">{hint}</p>,
  };
}

/** Native textareas have no caret rectangle API. Let the browser lay out the
 * first paragraph at the same width, including word wrap and full-width text. */
function onFirstRow(editor: HTMLTextAreaElement) {
  const offset = editor.selectionStart;
  if (!offset) return true;
  if (editor.value.slice(0, offset).includes("\n")) return false;
  if (!editor.clientWidth) return true;
  const style = getComputedStyle(editor);
  const mirror = document.createElement("div");
  Object.assign(mirror.style, {
    position: "fixed", visibility: "hidden", pointerEvents: "none", whiteSpace: "pre-wrap",
    overflowWrap: "break-word", font: style.font, letterSpacing: style.letterSpacing,
    wordBreak: style.wordBreak, tabSize: style.tabSize, lineHeight: style.lineHeight,
    boxSizing: "content-box",
    width: (editor.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight)) + "px",
  });
  const line = document.createTextNode(editor.value.split("\n", 1)[0]);
  mirror.append(line);
  editor.ownerDocument.body.append(mirror);
  try {
    const range = document.createRange();
    range.setStart(line, 0);
    range.setEnd(line, offset);
    const rects = range.getClientRects();
    return !rects.length || rects[rects.length - 1].top < rects[0].top + parseFloat(style.lineHeight) / 2;
  } finally {
    mirror.remove();
  }
}

/** Seed from restored messages once. Later inputs include local commands
 * that never enter the transcript. Never persist drafts or attachment data. */
export function useInputHistory(scope: string | undefined, messages: readonly ConversationMessage[] | undefined,
  change: (value: string) => void) {
  const sessions = useRef(new Map<string, string[]>());
  const history = useRef<{ entries: string[]; index: number; draft: string } | null>(null);
  const reset = () => { history.current = null; };
  useEffect(() => reset(), [scope]);
  function entriesForSession() {
    const saved = scope && sessions.current.get(scope);
    if (saved) return saved;
    return (messages ?? []).filter((m) => m.role === "user" && m.content.trim()).map((m) => m.content.trim())
      .reverse().filter((value, i, all) => value !== all[i - 1]).slice(0, 100);
  }
  function record(text: string) {
    reset();
    const value = text.trim();
    if (!scope || !value) return;
    const entries = entriesForSession();
    if (entries[0] !== value) sessions.current.set(scope, [value, ...entries.slice(0, 99)]);
  }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (!messages || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey
      || (event.key !== "ArrowUp" && event.key !== "ArrowDown")) return false;
    const editor = event.currentTarget;
    const up = event.key === "ArrowUp";
    if (editor.selectionStart !== editor.selectionEnd) return false;
    if (!history.current) {
      if (!up || !onFirstRow(editor)) return false;
      const entries = entriesForSession();
      if (!entries.length) return false;
      history.current = { entries, index: -1, draft: editor.value };
    }
    const current = history.current;
    current.index = Math.min(current.index + (up ? 1 : -1), current.entries.length - 1);
    change(current.entries[current.index] ?? current.draft);
    if (current.index < 0) reset();
    return true;
  }
  return { keyDown, reset, record, browsing: history.current !== null };
}
