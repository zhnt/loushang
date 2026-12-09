import { invoke } from "@tauri-apps/api/core";
import { useEffect, useId, useState } from "react";
import { useTranslation } from "react-i18next";

export function LocalAppHostSettings() {
  const { t } = useTranslation("workspace");
  const id = useId();
  const [enabled, setEnabled] = useState<boolean>();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<"load" | "save">();

  useEffect(() => {
    let active = true;
    invoke<boolean>("local_apphost_settings").then(value => {
      if (active) setEnabled(value);
    }).catch(() => { if (active) setError("load"); });
    return () => { active = false; };
  }, []);

  async function save(followDesktop: boolean) {
    setSaving(true);
    setError(undefined);
    try {
      setEnabled(await invoke<boolean>("local_apphost_settings", { followDesktop }));
    } catch {
      setError("save");
    } finally {
      setSaving(false);
    }
  }

  return <div className="settings-preferences">
    <div className="settings-preference local-apphost-preference">
      <div>
        <label htmlFor={id}>{t("localHost.followDesktop")}</label>
        <p id={`${id}-hint`}>{t("localHost.followDesktopHint")}</p>
      </div>
      <input id={id} type="checkbox" aria-describedby={`${id}-hint`}
        checked={enabled ?? false} disabled={enabled === undefined || saving}
        onChange={event => void save(event.target.checked)} />
      {error && <p role="alert">{t(error === "load" ? "localHost.followDesktopUnavailable" : "localHost.followDesktopSaveFailed")}</p>}
    </div>
  </div>;
}
