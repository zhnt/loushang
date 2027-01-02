import { useEffect, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { useTranslation } from "react-i18next";

interface Settings { bind: string; port: number; ensure: boolean }
interface WebState { state: string; managed: boolean; url?: string }

export function WebSettings({ onApplied }: { onApplied: () => void }) {
  const { t } = useTranslation("shell");
  const [settings, setSettings] = useState<Settings>();
  const [port, setPort] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ key: "saved" | "manual" | "failed" | "unavailable" | "busy"; url?: string }>();

  useEffect(() => {
    let active = true;
    invoke<Settings>("web_settings").then(value => {
      if (active) { setSettings(value); setPort(String(value.port)); }
    }).catch(() => { if (active) setMessage({ key: "unavailable" }); });
    return () => { active = false; };
  }, []);

  async function apply() {
    if (!settings || busy) return;
    setBusy(true);
    setMessage(undefined);
    try {
      const result = await invoke<WebState>("web_settings", { settings: {
        ...settings, bind: settings.bind.trim(), port: Number(port),
      } });
      setMessage({ key: result.state === "running" && !result.managed ? "manual" : "saved", url: result.url });
      onApplied();
    } catch (error) {
      setMessage({ key: error === "service_busy" ? "busy" : "failed" });
    } finally { setBusy(false); }
  }

  return <>
    <h3>{t("webSettings.title")}</h3>
    {settings && <form onSubmit={event => { event.preventDefault(); void apply(); }}>
      <div className="settings-preferences">
        <div className="settings-preference">
          <div><label htmlFor="web-bind">{t("webSettings.bind")}</label><p>{t("webSettings.bindHint")}</p></div>
          <input id="web-bind" value={settings.bind} required disabled={busy}
            onChange={event => setSettings({ ...settings, bind: event.target.value })} />
        </div>
        <div className="settings-preference">
          <div><label htmlFor="web-port">{t("webSettings.port")}</label><p>{t("webSettings.portHint")}</p></div>
          <input id="web-port" type="number" min={0} max={65535} step={1} required value={port} disabled={busy}
            onChange={event => setPort(event.target.value)} />
        </div>
        <div className="settings-preference">
          <label htmlFor="web-ensure">{t("webSettings.ensure")}</label>
          <input id="web-ensure" type="checkbox" checked={settings.ensure} disabled={busy}
            onChange={event => setSettings({ ...settings, ensure: event.target.checked })} />
        </div>
      </div>
      <p className="web-settings-hint" id="web-apply-impact">{t("webSettings.warning")}</p>
      <p className="web-settings-hint" id="web-network-impact">{t("webSettings.networkWarning")}</p>
      <button type="submit" className="primary-button" disabled={busy} aria-describedby="web-apply-impact web-network-impact">
        {t(busy ? "webSettings.applying" : "webSettings.apply")}
      </button>
    </form>}
    {message && <p className="web-settings-hint" role={message.key === "failed" || message.key === "unavailable" || message.key === "busy" ? "alert" : "status"}>
      {t(`webSettings.${message.key}`)} {message.url && <code>{message.url}</code>}
    </p>}
  </>;
}
