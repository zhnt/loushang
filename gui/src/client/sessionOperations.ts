import type { ApprovalScopeChoice } from "./model";

export type PermissionScope = "session" | "project" | "user";
export type PermissionMode = "standard" | "cautious" | "full_access";

interface PermissionEntry {
  readonly id: string;
  readonly actor: string;
  readonly capability: string;
}

export interface PermissionState {
  readonly current: PermissionMode;
  readonly changeId?: string;
  readonly revoked?: boolean;
  readonly scopes: readonly PermissionScope[];
  readonly profiles: readonly { id: PermissionMode; enabled: boolean; reason?: string }[];
  readonly pending: readonly PermissionEntry[];
}

export interface PermissionGrant extends PermissionEntry {
  readonly scope: PermissionScope;
  readonly summary: string;
  readonly truncated?: boolean;
}

export interface PermissionGrantPage {
  readonly page: number;
  readonly pages: number;
  readonly total: number;
  readonly items: readonly PermissionGrant[];
}

export interface ApprovalDetail {
  readonly actor?: string;
  readonly environment?: string;
  readonly tool?: string;
  readonly action?: string;
  readonly risk?: string;
  readonly cwd?: string;
  readonly choices: Partial<Record<ApprovalScopeChoice, string>>;
}

export interface SessionOperationScope {
  readonly sessionId: string;
  readonly serviceInstanceId: string;
  readonly connectionEpoch: string;
}

interface CatalogCommand {
  readonly action: "command";
  readonly name: string;
  readonly args: string;
}

export type SessionMutation =
  | CatalogCommand
  | { readonly action: "rename"; readonly name: string }
  | { readonly action: "setTool"; readonly name: string; readonly active: boolean }
  | { readonly action: "resetTools" }
  | { readonly action: "compact"; readonly instructions?: string }
  | { readonly action: "stopLsp"; readonly args: string };

export type SessionOperation =
  | CatalogCommand
  | { readonly action: "steer"; readonly text: string; readonly observedCursor: string }
  | { readonly action: "followUp"; readonly text: string }
  | { readonly action: "queue"; readonly page: number }
  | { readonly action: "takeQueue" | "queueReceipt"; readonly version: string; readonly nonce: string }
  | { readonly action: "jobs" }
  | { readonly action: "jobOutput" | "stopJob"; readonly id: string }
  | { readonly action: "permissions"; readonly command: string }
  | { readonly action: "catalog"; readonly prefix: string }
  | { readonly action: "info" | "tools" | "lsp" }
  | (SessionMutation & { readonly submissionId: string })
  | { readonly action: "lookup"; readonly submissionId: string }
  | { readonly action: "interrupt"; readonly executionId: string };

interface Tool {
  readonly name: string;
  readonly description?: string;
  readonly allowed?: boolean;
  readonly active: boolean;
}

export interface SessionJob {
  readonly id: string;
  readonly origin: string;
  readonly status: "running" | "stopping" | "succeeded" | "failed" | "timed_out" | "cancelled" | "lost";
  readonly quiet: number | null;
  readonly elapsed: number;
  readonly timeout: number | null;
  readonly exit_code: number | null;
  readonly batch_pending: boolean;
}

interface SessionExtension {
  readonly id: string;
  readonly name?: string;
  readonly runtimeName?: string;
  readonly version?: string;
  readonly enabled?: boolean;
  readonly permissionLevel?: string;
  readonly diagnostics?: readonly { code: string }[];
}

interface LanguageServer {
  readonly definition_id: string;
  readonly workspace_root: string;
  readonly state: "starting" | "ready" | "failed" | "stopped";
  readonly open_document_count: number;
  readonly request_count: number;
  readonly timeout_count: number;
  readonly replacement_count: number;
  readonly discarded_diagnostic_publications: number;
}

export interface BookmarkEntry {
  readonly recordId: string;
  readonly name: string;
  readonly role: "user" | "assistant";
  readonly text: string;
  readonly textTruncated?: boolean;
}

export interface BookmarkNeighbor {
  readonly recordId: string;
  readonly text: string;
}

export type BookmarkRequest =
  | { readonly op: "list"; readonly query?: string; readonly cursor?: string }
  | { readonly op: "show"; readonly recordId: string; readonly cursor?: string }
  | { readonly op: "set"; readonly recordId: string; readonly name: string; readonly expectedRevision: number }
  | { readonly op: "remove"; readonly recordId: string; readonly expectedRevision: number };

export interface SessionCommandChoice {
  readonly name: string;
  readonly description?: string;
  readonly readOnly?: boolean;
  readonly aliases: readonly string[];
  readonly unavailableReason: string | null;
  readonly source: string;
}

export interface SessionCommandData {
  readonly executionId?: string;
  readonly canContinue?: boolean;
  readonly results?: { completed: number; skipped: number; errors: number };
  readonly detached?: boolean;
  readonly nodes?: readonly { id: string; parent?: string; text: string; active: boolean }[];
  readonly next?: number | string | BookmarkNeighbor | null;
  readonly complete?: boolean;
  readonly nextText?: string;
  readonly textOffset?: number;
  readonly textComplete?: boolean;
  readonly v?: number;
  readonly op?: string;
  readonly revision?: number;
  readonly error?: string;
  readonly bookmarks?: readonly BookmarkEntry[];
  readonly bookmark?: { readonly recordId: string; readonly name: string } | null;
  readonly record?: { readonly recordId: string; readonly role: string; readonly text: string };
  readonly previous?: BookmarkNeighbor | null;
  readonly createdSessionId?: string;
  readonly createdContinuityId?: string;
  readonly selected?: string;
  readonly draft?: string;
  readonly draftRef?: { version: number; source: string; size: number; sha256: string };
  readonly output?: string;
  readonly exitCode?: number;
  readonly command?: string;
  readonly questionId?: string;
  readonly pending?: boolean;
  readonly answer?: string;
  readonly token?: string;
  readonly offset?: number;
  readonly chunk?: string;
  readonly size?: number;
  readonly format?: string;
  readonly sha256?: string;
  readonly catalog?: readonly SessionCommandChoice[];
  readonly completions?: readonly string[];
  readonly extensions?: readonly SessionExtension[];
  readonly extension?: SessionExtension;
  readonly servers?: readonly LanguageServer[];
  readonly enabled?: boolean;
  readonly activity?: string;
  readonly activity_id?: string;
  readonly execution_elapsed?: number;
  readonly steering?: readonly string[];
  readonly followUp?: readonly string[];
  readonly taken?: boolean;
  readonly changed?: boolean;
  readonly commands?: readonly SessionJob[];
  readonly gap?: boolean;
  readonly tail?: string;
  readonly permissions?: PermissionState;
  readonly grantPage?: PermissionGrantPage;
  readonly grant?: PermissionGrant;
  readonly part?: string;
  readonly version?: string;
  readonly more?: boolean;
  readonly approval?: ApprovalDetail;
  readonly status?: string;
  readonly message?: string;
  readonly truncated?: boolean;
  readonly available_tools?: readonly Tool[];
  readonly session?: {
    readonly session_name?: string;
    readonly session_id: string;
    readonly active_tool_count: number;
    readonly is_compacting: boolean;
    readonly context?: {
      readonly tokens?: number;
      readonly context_window?: number;
      readonly accuracy?: string;
      readonly structural_envelope_status?: string;
    };
    readonly compaction?: {
      readonly last_tokens_before?: number;
      readonly last_tokens_after?: number;
    };
  };
}

export type SessionOperationReply = {
  readonly notFound?: boolean;
  readonly error?: string;
  readonly data?: SessionCommandData;
  readonly executionId?: string;
  readonly accepted?: boolean;
  readonly state?: {
    readonly executionId: string;
    readonly status: "accepted" | "running" | "succeeded" | "failed" | "interrupted";
    readonly interruptRequested: boolean;
    readonly outcome: { readonly errorCode: string | null } | null;
  };
} | null;

export type SessionOperationPort = (
  scope: SessionOperationScope, operation: SessionOperation,
) => Promise<SessionOperationReply>;

/** Submit a mutating Session command and reconcile its result through lookup. */
export async function submitCommand(
  request: SessionOperationPort,
  scope: SessionOperationScope,
  name: string,
  args: string,
  submissionId: string,
): Promise<SessionCommandData> {
  const reply = await request(scope, { action: "command", name, args, submissionId });
  if (reply?.error) throw Error(reply.error);
  let state = reply?.state;
  let data = reply?.data;
  if (!reply?.executionId && !state) throw Error("command_unconfirmed");
  for (let attempt = 0; attempt < 150; attempt++) {
    if (!state || state.status === "accepted" || state.status === "running") {
      await new Promise((resolve) => setTimeout(resolve, 200));
      const lookup = await request(scope, { action: "lookup", submissionId });
      if (lookup?.error) throw Error(lookup.error);
      if (lookup?.notFound) throw Error("command_unconfirmed");
      state = lookup?.state;
      data = lookup?.data;
    }
    if (state?.status === "succeeded") {
      if (!data) {
        const lookup = await request(scope, { action: "lookup", submissionId });
        data = lookup?.data;
      }
      if (!data) throw Error("command_unconfirmed");
      return data;
    }
    if (state?.status === "failed" || state?.status === "interrupted") {
      if (data) return data;
      throw Error(state.outcome?.errorCode ?? "command_failed");
    }
  }
  throw Error("command_unconfirmed");
}

export async function readCommand(
  request: SessionOperationPort,
  scope: SessionOperationScope,
  name: string,
  args: string,
): Promise<SessionCommandData> {
  const reply = await request(scope, { action: "command", name, args });
  if (reply?.error) throw Error(reply.error);
  if (!reply?.data) throw Error("command_unavailable");
  return reply.data;
}

function bookmarkArgs(payload: BookmarkRequest): string {
  return JSON.stringify({ v: 1, ...payload });
}

export function readBookmark(
  request: SessionOperationPort,
  scope: SessionOperationScope,
  payload: BookmarkRequest,
): Promise<SessionCommandData> {
  return readCommand(request, scope, "bookmark", bookmarkArgs(payload));
}

export function writeBookmark(
  request: SessionOperationPort,
  scope: SessionOperationScope,
  payload: BookmarkRequest,
  submissionId: string,
): Promise<SessionCommandData> {
  return submitCommand(request, scope, "bookmark", bookmarkArgs(payload), submissionId);
}

/** Reassemble one controller-bound inspection. Never publish partial or mixed projections. */
export function inspectPermission(
  request: SessionOperationPort, address: SessionOperationScope, target: string, active: () => boolean,
): Promise<SessionCommandData | undefined> {
  return inspectPages(request, address, active, (page) => ({
    action: "permissions", command: page ? `inspect:part:${page}:${target}` : "inspect:" + target,
  }), 128);
}

export function inspectQueue(request: SessionOperationPort, address: SessionOperationScope, active: () => boolean) {
  return inspectPages(request, address, active, (page) => ({ action: "queue", page }), 1024);
}

async function inspectPages(
  request: SessionOperationPort, address: SessionOperationScope, active: () => boolean,
  operation: (page: number) => SessionOperation, limit: number,
): Promise<SessionCommandData | undefined> {
  const parts: string[] = [];
  let version: string | undefined;
  for (let page = 0; page < limit && active(); page++) {
    const data = (await request(address, operation(page)))?.data;
    if (!active()) return;
    if (!page && data?.part === undefined) return data;
    if (!data?.version || (page && version !== data.version) || typeof data.part !== "string"
      || !data.part || data.part.length > 4096 || typeof data.more !== "boolean") return;
    version = data.version;
    parts.push(data.part);
    if (!data.more) return JSON.parse(parts.join(""));
  }
}

export interface PendingSessionMutation {
  /** Host, member and exact command arguments for an explicit retry after a negative lookup. */
  readonly retryKey: string;
  /** A pending receipt locks its Session, but only its originating panel may show the result. */
  readonly panelKey: string;
  readonly action: SessionMutation["action"];
  /** Retained even when the Host confirms execution before returning the result. */
  readonly commandName?: string;
  readonly id: string;
}

/** One explicit panel opening owns one question across temporary React unmounts. */
export function askSideQuestion(scope: SessionOperationScope, request: SessionOperationPort, args: string) {
  let closed = false;
  let finished = false;
  let questionId: string | undefined;
  let answer: SessionOperationReply | undefined;
  let polling: Promise<SessionOperationReply> | undefined;
  const control = (verb: string) => request(scope, { action: "command", name: "aside", args: verb + " " + questionId });
  function cancelIfPending() {
    if (!closed || !questionId || finished) return;
    finished = true;
    void control("cancel").catch(() => {});
  }
  async function start(): Promise<SessionOperationReply> {
    const catalog = await request(scope, { action: "catalog", prefix: "/btw " + args });
    const entry = catalog?.data?.catalog?.find((item) => item.name === "btw");
    if (closed || !entry?.readOnly || entry.unavailableReason != null) {
      return { error: catalog?.error ?? "operation_unavailable" };
    }
    const reply = await request(scope, { action: "command", name: "btw", args });
    questionId = reply?.data?.questionId;
    cancelIfPending();
    return reply;
  }
  return {
    receipt: start().catch(() => ({ error: "connection_failed" })),
    async poll() {
      if (closed || !questionId) throw Error("question_closed");
      if (finished) return answer;
      polling ??= control("get").finally(() => { polling = undefined; });
      const reply = await polling;
      if (reply?.data && !reply.data.pending) {
        finished = true;
        answer = reply;
      }
      return reply;
    },
    close() { closed = true; cancelIfPending(); },
  };
}

export type SideQuestion = ReturnType<typeof askSideQuestion>;
