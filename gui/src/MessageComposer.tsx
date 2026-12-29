import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { useComposerCommands, useInputHistory, type CommandActions } from "./ComposerCommands";
import type { ConversationMessage } from "./client/model";
import { useContextMenu } from "./ContextMenu";
import { AttachmentImage, AttachmentLabel, AttachmentText } from "./SessionResources";
import { UiIcon } from "./UiIcon";
import { attachmentTypes, maxAttachments, supportedAttachment, supportedImage, type AttachmentDraft, type DirectoryPicker } from "./client/sessionResources";

interface ComposerProps {
  readonly attachmentScope?: string;
  readonly pickClientDirectory?: DirectoryPicker;
  readonly revokeClientDirectory?: (id: string) => Promise<boolean>;
  readonly images?: readonly AttachmentDraft[];
  readonly onImagesChange?: (images: readonly AttachmentDraft[]) => void;
  readonly title: string;
  readonly text: string;
  readonly onChange: (text: string) => void;
  readonly onSubmit: () => void;
  readonly onRunningInput?: (mode: "steer" | "followUp") => void;
  readonly onTakeQueue?: () => void;
  readonly queue?: ReactNode;
  readonly onInterrupt?: () => void;
  readonly disabled?: boolean;
  readonly submitLabel?: string;
  readonly buttonDisabled: boolean;
  readonly fixture?: boolean;
  readonly permissionAction?: { label: string; run: () => void };
  readonly goalAction?: { label: string; run: () => void };
  readonly commands?: CommandActions;
  readonly messages?: readonly ConversationMessage[];
  readonly model?: ReactNode;
  readonly notice?: ReactNode;
}

function resizeEditor(input: HTMLTextAreaElement) {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

export function MessageComposer({ title, text, onChange, onSubmit, onInterrupt, disabled, onRunningInput, onTakeQueue, queue,
  buttonDisabled, fixture, goalAction, permissionAction, commands, messages, model, notice, submitLabel, images = [], onImagesChange, attachmentScope, pickClientDirectory, revokeClientDirectory }: ComposerProps) {
  const { t } = useTranslation("session");
  const editor = useRef<HTMLTextAreaElement>(null);
  const composing = useRef(false);
  const menu = useContextMenu();
  const chooser = useRef<HTMLInputElement>(null);
  const [attachmentError, setAttachmentError] = useState(false);
  const canAttach = Boolean(onImagesChange && !disabled);
  const hasActions = canAttach || Boolean(goalAction || permissionAction || commands);
  const history = useInputHistory(attachmentScope, messages, onChange);
  const slash = useComposerCommands(text, onChange, history, commands, permissionAction, goalAction, fixture);
  // Commands must never create a session, upload attachments or enter the running input queue.
  function send() {
    history.reset();
    if (slash.reserved) return slash.run();
    history.record(text);
    onSubmit();
  }
  function sendRunning(mode: "steer" | "followUp") {
    if (!onRunningInput || images.length || !text.trim()) return;
    history.record(text);
    onRunningInput(mode);
  }
  const [clientDirectoryError, setClientDirectoryError] = useState(false);
  const picking = useRef(false);
  const attachmentTarget = useRef({ scope: attachmentScope, images, change: onImagesChange, enabled: canAttach });
  useLayoutEffect(() => {
    attachmentTarget.current = { scope: attachmentScope, images, change: onImagesChange, enabled: canAttach };
  }, [attachmentScope, images, onImagesChange, canAttach]);
  useLayoutEffect(() => {
    setClientDirectoryError(false);
  }, [attachmentScope]);
  useLayoutEffect(() => () => {
    attachmentTarget.current.enabled = false;
  }, []);
  async function attachClientDirectory() {
    if (!pickClientDirectory || picking.current) return;
    const scope = attachmentScope;
    picking.current = true;
    setClientDirectoryError(false);
    try {
      const grant = await pickClientDirectory({
        title: t("attachments.shareDirectory"), accept: t("attachments.shareReadOnly"), cancel: t("attachments.cancel"),
      });
      if (!grant) return;
      const target = attachmentTarget.current;
      const full = target.images.length >= maxAttachments;
      if (target.scope === scope && target.enabled && !full) {
        target.change?.([...target.images, grant]);
      } else {
        void revokeClientDirectory?.(grant.grantId).catch(() => {});
        if (target.scope === scope) setAttachmentError(full);
      }
    } catch {
      if (attachmentTarget.current.scope === scope) setClientDirectoryError(true);
    } finally {
      picking.current = false;
    }
  }
  function addImages(files: readonly File[]) {
    if (!canAttach || !files.length) return;
    const valid = files.filter(supportedAttachment);
    const next = [...images, ...valid];
    setAttachmentError(valid.length !== files.length || next.length > maxAttachments);
    onImagesChange?.(next.slice(0, maxAttachments));
  }
  useLayoutEffect(() => {
    const input = editor.current;
    if (input) resizeEditor(input);
  }, [text]);
  useLayoutEffect(() => {
    const input = editor.current;
    const composer = input?.parentElement;
    if (!input || !composer || typeof ResizeObserver === "undefined") return;
    let width: number | undefined;
    let frame: number | undefined;
    const observer = new ResizeObserver(([entry]) => {
      const nextWidth = entry?.contentRect.width;
      // The editor changes the composer's height. Only width can rewrap the draft.
      if (nextWidth === undefined || nextWidth === width) return;
      width = nextWidth;
      if (frame !== undefined) return;
      // Set height outside observer delivery so reflow cannot feed back in this frame.
      frame = requestAnimationFrame(() => {
        frame = undefined;
        resizeEditor(input);
      });
    });
    observer.observe(composer);
    return () => {
      observer.disconnect();
      if (frame !== undefined) cancelAnimationFrame(frame);
    };
  }, []);
  return <form className="composer" onSubmit={(event) => { event.preventDefault(); send(); }}
      onDragOver={(event) => {
        if (canAttach && event.dataTransfer.types.includes("Files")) event.preventDefault();
      }}
      onDrop={(event) => {
        if (!canAttach || !event.dataTransfer.files.length) return;
        event.preventDefault();
        addImages([...event.dataTransfer.files]);
      }}>
      {slash.menu}
      {queue}
      {images.length ? <div className="attachment-list">
        {images.map((file, index) => {
          const image = !("grantId" in file) && supportedImage(file);
          const name = file.name || t(image ? "attachments.image" : "attachments.file");
          const key = "grantId" in file ? file.grantId : file.name;
          return <div className="composer-attachment" key={JSON.stringify([key, index])}>
            {"grantId" in file ? <AttachmentLabel label={name} folder />
              : image ? <AttachmentImage blob={file} label={name} />
              : <AttachmentText blob={file} label={name}><UiIcon name="file" /><span>{name}</span></AttachmentText>}
            <button type="button" className="icon-close attachment-remove" disabled={!canAttach}
              aria-label={t("attachments.remove", { name })}
              onClick={() => {
                setAttachmentError(false);
                if ("grantId" in file) void revokeClientDirectory?.(file.grantId).catch(() => {});
                onImagesChange?.(images.filter((_, i) => i !== index));
              }}>
              <UiIcon name="close" />
            </button>
          </div>;
        })}
      </div> : null}
      {attachmentError && onImagesChange ? <p role="alert">{t("attachments.invalid")}</p> : null}
      {clientDirectoryError ? <p role="alert">{t("attachments.unavailable")}</p> : null}
      <label className="visually-hidden" htmlFor="message-input">{t("composer.messageFor", { title })}</label>
      <textarea ref={editor} id="message-input" disabled={disabled} aria-describedby="message-keyboard-hint" rows={2}
        value={text} placeholder={t(fixture ? "composer.fixturePlaceholder" : "composer.livePlaceholder")}
        onChange={(event) => { history.reset(); onChange(event.currentTarget.value); }}
        onPaste={(event) => {
          const files = [...event.clipboardData.files];
          if (!canAttach || !files.length) return;
          event.preventDefault();
          addImages(files);
        }}
        onCompositionStart={() => { composing.current = true; }}
        onCompositionEnd={() => { composing.current = false; }}
        onFocus={slash.focus}
        onBlur={() => { composing.current = false; slash.dismiss(); }}
        onKeyDown={(event) => {
          if (composing.current || event.nativeEvent.isComposing || event.keyCode === 229) return;
          if (slash.keyDown(event) || history.keyDown(event)) {
            event.preventDefault();
            return;
          }
          if (event.altKey && event.key === "ArrowUp" && onTakeQueue && !event.shiftKey && !event.ctrlKey && !event.metaKey) {
            event.preventDefault();
            if (!event.repeat) onTakeQueue();
            return;
          }
          if (event.key !== "Enter") return;
          history.reset();
          if (event.ctrlKey && !event.altKey && !event.metaKey) {
            event.preventDefault();
            const input = event.currentTarget;
            input.setRangeText("\n", input.selectionStart, input.selectionEnd, "end");
            onChange(input.value);
          } else if (onInterrupt && !slash.reserved && !event.shiftKey && !event.metaKey && !event.ctrlKey) {
            event.preventDefault();
            if (!event.repeat) sendRunning(event.altKey ? "followUp" : "steer");
          } else if (!event.shiftKey && !event.altKey && !event.metaKey) {
            event.preventDefault();
            if (!event.repeat && (slash.reserved || (!buttonDisabled && !onInterrupt))) send();
          }
        }} />
      <span id="message-keyboard-hint" className="visually-hidden">{t("composer.keyboardHint")}</span>
      {onRunningInput && !slash.reserved && (images.length
        ? <p className="composer-goal-hint">{t("turn.textOnly")}</p>
        : text.trim() && <div className="execution-actions composer-goal-hint">
          <button type="button" className="secondary-button" onClick={() => sendRunning("steer")}>{t("turn.steer")}</button>
          <button type="button" className="secondary-button" onClick={() => sendRunning("followUp")}>{t("turn.followUp")}</button>
        </div>)}
      <div className="composer-actions">
        <div className="composer-permissions">
          {onImagesChange ? <input hidden ref={chooser} type="file" accept={attachmentTypes.join(",")} multiple
            onChange={(event) => {
              addImages([...(event.currentTarget.files ?? [])]);
              event.currentTarget.value = "";
            }} /> : null}
          <button type="button" className="icon-button" aria-label={t(hasActions ? "attachments.actions" : "composer.attachUnavailable")}
            data-tooltip={t(hasActions ? "attachments.actions" : "composer.attachHint")} aria-haspopup="menu" disabled={!hasActions}
            onClick={(event) => menu(event, [
              ...(canAttach ? [{ label: t("attachments.addGroup"), items: [
                { label: t("attachments.addFile"), icon: "paperclip" as const, run: () => chooser.current?.click() },
                ...(pickClientDirectory ? [{ label: t("attachments.addFolder"), icon: "folder-closed" as const, run: attachClientDirectory }] : []),
              ] }] : []),
              ...(commands ? [{ label: t("sessionControls.group"), items: [
                { label: t("sessionControls.tools"), icon: "plugins" as const, run: () => commands.open({ page: "tools" }) },
                { label: t("sessionControls.info"), icon: "conversation" as const, run: () => commands.open({ page: "info" }) },
                { label: t("sessionControls.extensions"), icon: "plugins" as const, run: () => commands.open({ page: "extensions" }) },
                { label: t("sessionControls.lsp"), icon: "settings" as const, run: () => commands.open({ page: "lsp" }) },
              ] }] : []),
              ...(goalAction || permissionAction ? [{ label: t("attachments.modeGroup"), items: [
                ...(goalAction ? [{ ...goalAction, icon: "goal" as const }] : []),
                ...(permissionAction ? [{ ...permissionAction, icon: "settings" as const }] : []),
              ] }] : []),
            ], true)}><UiIcon name="plus" /></button>
          {fixture ? <span className="permission-label">◉ {t("composer.fixtureAccess")}</span> : null}
        </div>
        {notice}
        {model ?? <span />}
        <button className="composer-submit" type={onInterrupt ? "button" : "submit"}
          aria-label={submitLabel ?? t(onInterrupt ? "composer.interrupt" : "composer.send")}
          data-tooltip={submitLabel ?? t(onInterrupt ? "composer.stopHint" : "composer.sendHint")}
          disabled={slash.reserved && !onInterrupt ? !slash.canRun : buttonDisabled} onClick={onInterrupt}>
          {onInterrupt ? <svg aria-hidden="true" viewBox="0 0 24 24"><rect x="7" y="7" width="10" height="10" rx="1" fill="currentColor" /></svg>
            : <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 18V6m-5 5 5-5 5 5" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" /></svg>}
        </button>
      </div>
    </form>;
}
