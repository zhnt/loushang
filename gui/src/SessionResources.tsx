import { invoke, isTauri } from "@tauri-apps/api/core";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { UiIcon } from "./UiIcon";
import type { HarnessClientUiPort } from "./client/model";
import { listResources, readResource } from "./client/sessionResources";

export function AttachmentImage({ blob, label, showLabel }: { blob: Blob; label: string; showLabel?: boolean }) {
  const { t } = useTranslation("session");
  const dialog = useRef<HTMLDialogElement>(null);
  const [url, setUrl] = useState("");
  useEffect(() => {
    const next = URL.createObjectURL(blob);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [blob]);

  if (!url) return null;
  return <>
    <button type="button" className="attachment-thumb" aria-label={t("attachments.preview", { name: label })} data-tooltip={label}
      onClick={() => dialog.current?.showModal()}>
      <img src={url} alt={label} width={64} height={64} />
      {showLabel ? <span>{label}</span> : null}
    </button>
    <dialog ref={dialog} className="frame-dialog" aria-label={label}>
      <div className="settings-header">
        <h2>{label}</h2>
        <button type="button" className="icon-close" aria-label={t("attachments.close")}
          onClick={() => dialog.current?.close()}><UiIcon name="close" /></button>
      </div>
      <img className="attachment-preview" src={url} alt={label} />
    </dialog>
  </>;
}

export function AttachmentLabel({ label, folder }: { label: string; folder?: boolean }) {
  return <span className="attachment-label" data-tooltip={label}>
    {folder ? <UiIcon name="folder" /> : null}
    <span>{label}</span>
  </span>;
}

type AttachmentTextProps = { blob: Blob; label: string; children?: ReactNode };

export function AttachmentText({ blob, label, children = <span>{label}</span> }: AttachmentTextProps) {
  const props = { blob, label, children };
  return isTauri() ? <DesktopTextAttachment {...props} /> : <WebTextAttachment {...props} />;
}

function DesktopTextAttachment({ blob, label, children }: AttachmentTextProps) {
  const { t } = useTranslation("session");
  const [failed, setFailed] = useState(false);
  const [opening, setOpening] = useState(false);
  async function open() {
    setFailed(false);
    setOpening(true);
    try {
      const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(await blob.arrayBuffer());
      await invoke("open_text_attachment", { name: label, text });
    } catch {
      setFailed(true);
    } finally {
      setOpening(false);
    }
  }
  return <>
    <button type="button" className="attachment-label" data-tooltip={label}
      aria-label={t("attachments.open", { name: label })} disabled={opening}
      onClick={() => { void open(); }}>{children}</button>
    {failed ? <span role="status">{t("attachments.openFailed")}</span> : null}
  </>;
}

function WebTextAttachment({ blob, label, children }: AttachmentTextProps) {
  const { t } = useTranslation("session");
  const dialog = useRef<HTMLDialogElement>(null);
  const [preview, setPreview] = useState("");
  useEffect(() => {
    let active = true;
    void blob.slice(0, 64 * 1024).text().then((text) => {
      if (active) setPreview(text);
    });
    return () => { active = false; };
  }, [blob]);
  return <>
    <button type="button" className="attachment-label" data-tooltip={label}
      aria-label={t("attachments.preview", { name: label })} onClick={() => dialog.current?.showModal()}>{children}</button>
    <dialog ref={dialog} className="frame-dialog" aria-label={label}>
      <div className="settings-header">
        <h2>{label}</h2>
        <button type="button" className="icon-close" aria-label={t("attachments.close")}
          onClick={() => dialog.current?.close()}><UiIcon name="close" /></button>
      </div>
      <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>{preview}</pre>
    </dialog>
  </>;
}

type StoredProps = {
  client: HarnessClientUiPort; sessionId: string; id: string;
  sharingStopped?: boolean; onSharingStopped?: () => void;
};
export function StoredResource({ client, sessionId, id, sharingStopped, onSharingStopped }: StoredProps) {
  const { t } = useTranslation("session");
  const [result, setResult] = useState<Awaited<ReturnType<typeof readResource>> | "unavailable" | null>(null);
  useEffect(() => {
    const cancellation = new AbortController();
    setResult(null);
    void readResource(client, sessionId, id, cancellation.signal).then(
      (value) => { if (!cancellation.signal.aborted) setResult(value); },
      () => { if (!cancellation.signal.aborted) setResult("unavailable"); },
    );
    return () => cancellation.abort();
  }, [client, sessionId, id]);
  if (result === "unavailable") return <span role="status">{t("attachments.unavailable")}</span>;
  if (!result) return null;
  if (!result.blob) return <span className="attachment-item">
    <AttachmentLabel label={result.resource.name ?? t("attachments.file")} folder={result.resource.kind === "directory"} />
    {onSharingStopped && result.resource.source === "client_reference" && !sharingStopped ? <small>{t("attachments.readOnly")}</small> : null}
    {onSharingStopped && result.resource.source === "client_reference" && client.revokeClientDirectory && !sharingStopped ? <button
      type="button" className="icon-button" data-tooltip={t("attachments.stopSharing")} aria-label={t("attachments.stopSharing")}
      onClick={() => { void client.revokeClientDirectory?.(id).then((removed) => { if (removed) onSharingStopped(); }).catch(() => {}); }}>
      <UiIcon name="close" />
    </button> : null}
    {sharingStopped ? <span role="status">{t("attachments.sharingStopped")}</span> : null}
  </span>;
  const image = result.resource.mediaType !== "text/plain";
  const label = result.resource.name ?? t(image ? "attachments.image" : "attachments.file");
  return image
    ? <AttachmentImage blob={result.blob} label={label} showLabel={Boolean(onSharingStopped)} />
    : <AttachmentText blob={result.blob} label={label}>
        {onSharingStopped ? <UiIcon name="file" /> : null}<span>{label}</span>
      </AttachmentText>;
}

export function useSessionResources(client: HarnessClientUiPort | undefined, sessionId: string, version: string) {
  const [ids, setIds] = useState<readonly string[]>([]);
  const [failed, setFailed] = useState(false);
  const [stoppedIds, setStoppedIds] = useState<ReadonlySet<string>>(new Set());
  useEffect(() => {
    if (!client) return;
    let active = true;
    setFailed(false);
    void listResources(client, sessionId).then(
      (resources) => {
        if (active) setIds(resources.map((item) => item.id));
      },
      () => { if (active) setFailed(true); },
    );
    return () => { active = false; };
  }, [client, sessionId, version]);
  return {
    ids, failed, stoppedIds,
    markSharingStopped: (id: string) => setStoppedIds((current) => new Set([...current, id])),
  };
}

export function SessionResources({ client, sessionId, resources }: {
  client: HarnessClientUiPort; sessionId: string; resources: ReturnType<typeof useSessionResources>;
}) {
  const { t } = useTranslation("session");
  return <section className="dock-attachments" aria-label={t("attachments.sessionResources")}>
    {resources.failed ? <p role="status">{t("attachments.unavailable")}</p> : null}
    <ul>{resources.ids.map((id) => <li key={id}>
      <StoredResource client={client} sessionId={sessionId} id={id}
        sharingStopped={resources.stoppedIds.has(id)} onSharingStopped={() => resources.markSharingStopped(id)} />
    </li>)}</ul>
  </section>;
}
