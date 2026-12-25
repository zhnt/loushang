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

export type SessionMutation =
  | { readonly action: "rename"; readonly name: string }
  | { readonly action: "setTool"; readonly name: string; readonly active: boolean }
  | { readonly action: "resetTools" }
  | { readonly action: "compact" };

export type SessionOperation =
  | { readonly action: "permissions"; readonly command: string }
  | { readonly action: "info" | "tools" }
  | (SessionMutation & { readonly submissionId: string })
  | { readonly action: "lookup"; readonly submissionId: string }
  | { readonly action: "interrupt"; readonly executionId: string };

interface Tool {
  readonly name: string;
  readonly description?: string;
  readonly allowed?: boolean;
  readonly active: boolean;
}

export interface SessionCommandData {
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

/** Reassemble one controller-bound inspection. Never publish partial or mixed projections. */
export async function inspectPermission(
  request: SessionOperationPort, address: SessionOperationScope, target: string, active: () => boolean,
): Promise<SessionCommandData | undefined> {
  const parts: string[] = [];
  let version: string | undefined;
  for (let page = 0; page < 128 && active(); page++) {
    const command = page ? `inspect:part:${page}:${target}` : "inspect:" + target;
    const data = (await request(address, { action: "permissions", command }))?.data;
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
  readonly action: SessionMutation["action"];
  readonly id: string;
}
