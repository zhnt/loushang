import { useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

interface Props {
  states: Readonly<Record<string, string>>;
  enabled: boolean;
  select: (key: string) => void;
}

export function SessionPlugins({ states, enabled, select }: Props) {
  const { t } = useTranslation("session");
  const rows = useRef<Array<HTMLButtonElement | null>>([]);
  const [expanded, setExpanded] = useState("");
  const keys = ["arch", "lsp"] as const;
  useLayoutEffect(() => { rows.current[0]?.focus(); }, []);
  return <>
    <p className="session-controls-hint">{t("plugins.help")}</p>
    <ul className="session-tool-list">{keys.map((key, i) => {
      const state = states[key];
      const available = enabled && state === "available";
      const label = state === "active" ? t("plugins.active") : state === "available" ? t("plugins.available")
        : state === "excluded" ? t("plugins.excluded") : t("plugins.unavailable");
      return <li key={key}>
        <button type="button" className="project-chat" ref={el => { rows.current[i] = el; }}
          aria-expanded={expanded === key} onClick={() => setExpanded(expanded === key ? "" : key)}
          onKeyDown={event => {
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
              event.preventDefault();
              rows.current[1 - i]?.focus();
            } else if (event.key === " ") {
              event.preventDefault();
              if (available && !event.repeat) select(key);
            }
          }}>{key === "arch" ? "Arch" : "LSP"} · {label}</button>
        {available && <button type="button" className="secondary-button" onClick={() => select(key)}>
          {t("plugins.activate")}</button>}
        {expanded === key && <p>{key === "arch" ? t("plugins.arch") : t("plugins.lsp")}</p>}
        {key === "arch" && state === "excluded" && <small>{t("plugins.archRequirement")}</small>}
      </li>;
    })}</ul>
  </>;
}
