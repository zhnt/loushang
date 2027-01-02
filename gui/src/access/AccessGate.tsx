import { useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { ended, onEnd, signIn, signedIn } from "./session";
import "./access.css";

export function AccessGate({ children }: { children: ReactNode }) {
  const { t } = useTranslation("shell");
  const [ready, setReady] = useState(signedIn);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const field = useRef<HTMLInputElement>(null);
  const closed = useSyncExternalStore(onEnd, ended);
  if (ready && !closed) return children;
  async function submit() {
    if (!field.current || busy || closed) return;
    const code = field.current.value.trim();
    field.current.value = "";
    setBusy(true);
    const accepted = await signIn(code).catch(() => false);
    setError(!accepted);
    setReady(accepted);
    setBusy(false);
  }
  return <main className="web-access">
    <section>
      <h1>{t("access.title")}</h1>
      {closed ? <p role="status">{t("access.ended")}</p> : <form autoComplete="off" onSubmit={e => {
        e.preventDefault();
        void submit();
      }}>
        <p>{t("access.hint")}</p>
        <label>{t("access.code")}
          <input required ref={field} autoComplete="off" maxLength={32} spellCheck={false}
            type="text" autoCapitalize="off" disabled={busy} />
        </label>
        {error && <p role="alert">{t("access.failed")}</p>}
        <button type="submit" className="primary-button" disabled={busy}>{t("access.open")}</button>
      </form>}
    </section>
  </main>;
}
