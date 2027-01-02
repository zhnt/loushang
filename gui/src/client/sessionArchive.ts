/** Local selection and verified, bounded transfer through the current Session controller. */
import { invoke, isTauri } from "@tauri-apps/api/core";
import { sha256 } from "@noble/hashes/sha2.js";
import type { SessionCommandData, SessionOperationPort, SessionOperationScope } from "./sessionOperations";

const limit = 81 * 1024 * 1024;
const hex = (bytes: Uint8Array) => Array.from(bytes, (value) => value.toString(16).padStart(2, "0")).join("");

export function archivePort(scope: SessionOperationScope, request: SessionOperationPort) {
  async function exchange(args: string) {
    const reply = await request(scope, { action: "command", name: "archive", args });
    if (!reply?.data) throw Error("transfer_failed");
    return reply.data;
  }
  return {
    async upload(file: File) {
      const format = file.name.split(".").pop()?.toLowerCase();
      if (!format || !["zip", "jsonl"].includes(format) || !file.size || file.size > limit) throw Error("invalid_file");
      const { token } = await exchange("begin " + format);
      if (!token) throw Error("invalid_token");
      const hash = sha256.create();
      for (let offset = 0; offset < file.size; offset += 6000) {
        const bytes = new Uint8Array(await file.slice(offset, offset + 6000).arrayBuffer());
        const part = btoa(String.fromCharCode(...bytes));
        hash.update(bytes);
        if ((await exchange("put " + token + " " + offset + " " + part)).offset !== offset + bytes.length) throw Error("invalid_offset");
      }
      return token + " " + hex(hash.digest());
    },
    async save(data: SessionCommandData, chinese: boolean) {
      const { size, token, format } = data;
      if (!token || !format || !["zip", "html", "jsonl"].includes(format)
        || !size || !Number.isSafeInteger(size) || size < 1 || size > limit) throw Error("invalid_export");
      const bytes = new Uint8Array(size);
      for (let offset = 0; offset < size;) {
        const { chunk } = await exchange("get " + token + " " + offset);
        if (!chunk) throw Error("missing_part");
        const part = Uint8Array.from(atob(chunk), (ch) => ch.charCodeAt(0));
        if (!part.length) throw Error("missing_part");
        bytes.set(part, offset);
        offset += part.length;
      }
      if (hex(sha256(bytes)) !== data.sha256) throw Error("corrupt_download");
      if (isTauri()) {
        const saved = await invoke<boolean>("save_session_archive", bytes, {
          headers: { "x-format": format, "x-language": chinese ? "zh" : "en" },
        });
        if (!saved) return false;
      } else {
        const link = document.createElement("a");
        link.download = "session." + format;
        link.href = URL.createObjectURL(new Blob([bytes]));
        link.click();
        window.setTimeout(() => URL.revokeObjectURL(link.href), 10000);
      }
      await exchange("end " + token).catch(() => {});
      return true;
    },
  };
}

/** Re-read the immutable source under the original Session before opening a sibling. */
export async function readHistoryDraft(data: SessionCommandData, scope: SessionOperationScope,
  request: SessionOperationPort, active: () => boolean) {
  const ref = data.draftRef;
  if (!ref) return data.draft;
  if (ref.version !== 1 || !ref.source || (data.selected && ref.source !== data.selected)
    || !Number.isSafeInteger(ref.size) || ref.size <= 0 || ref.size > 1024 * 1024
    || !/^[a-f0-9]{64}$/.test(ref.sha256)) throw Error("invalid_draft");
  const bytes = new Uint8Array(ref.size);
  for (let offset = 0; offset < ref.size; offset += 8192) {
    if (!active()) throw Error("session_changed");
    const page = (await request(scope, { action: "command", name: "tree",
      args: `draft-v1:${offset}:${ref.sha256}:${ref.source}` }))?.data;
    if (page?.offset !== offset || !page.chunk) throw Error("invalid_page");
    const chunk = atob(page.chunk);
    if (chunk.length !== Math.min(8192, ref.size - offset)) throw Error("invalid_page");
    bytes.set(Uint8Array.from(chunk, (ch) => ch.charCodeAt(0)), offset);
  }
  if (hex(sha256(bytes)) !== ref.sha256) throw Error("invalid_draft");
  const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes);
  // Host and Rust limit Unicode code points, not UTF-16 code units.
  if (text.length > 262144 && [...text].length > 262144) throw Error("draft_limit");
  return text;
}
