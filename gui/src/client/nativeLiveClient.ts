import { invoke, isTauri } from "@tauri-apps/api/core";
import { validateGoalProgress } from "../../contracts/goalProgress";
import { validateUserChoice } from "../../contracts/userChoice";
import { resourceResult } from "./sessionResources";
import type { SessionOperationPort } from "./sessionOperations";
import { ApprovalResponses } from "./approvalResponses";
import { validateInteractiveGoalRecovery } from "../../contracts/interactiveGoalRecovery";
import { validateInteractiveGoal, validateInteractiveGoalReview } from "../../contracts/interactiveGoal";
import { goalStartReceipt, unknownGoalStart } from "./goalStartReceipt";
import { thinkingLevels, type ThinkingLevel } from "./model";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import type {
  ExecutionObservationV1,
  ExecutionSessionSnapshotV1,
  ExecutionStateV1,
  ExecutionStatusV1,
  MuxSpaceV1,
  SessionIdentityV1,
} from "../../contracts/generated/bridge";
import type {
  ClientEvent,
  ClientSnapshot,
  ConversationMessage,
  ControlReceipt,
  PendingApproval,
  ExecutionProjection,
  HarnessClientUiPort,
  SessionSnapshot,
  SessionModels,
} from "./model";

interface NativeInitialSnapshot {
  readonly connectionEpoch: string;
  readonly serviceInstanceId: string;
  readonly muxSpace: MuxSpaceV1;
  readonly sessions: readonly NativeSessionSnapshot[];
}

interface NativeSessionSnapshot extends ExecutionSessionSnapshotV1 {
  readonly pendingApprovals?: readonly PendingApproval[];
}

interface NativeMemberEvents {
  readonly memberId: string;
  readonly sessionId: string;
  readonly events: readonly unknown[];
}

interface NativeConnectionState {
  readonly state: "connecting" | "disconnected";
  readonly connectionEpoch: string;
}

const EVENT_KINDS = new Set([
  "turn_started", "user_message", "assistant_delta", "assistant_message", "status", "error",
  "turn_completed", "turn_interrupted", "interaction_requested", "interaction_dismissed",
]);
const EXECUTION_STATUSES = new Set<ExecutionStatusV1>([
  "accepted", "running", "succeeded", "failed", "interrupted",
]);
const TERMINAL_EXECUTION_STATUSES = new Set<ExecutionStatusV1>([
  "succeeded", "failed", "interrupted",
]);
const APP_ERROR_CODES = new Set([
  "invalid_request", "not_found", "already_exists", "already_attached", "product_mismatch",
  "revision_conflict", "snapshot_required", "stale_attachment", "attachment_lagged",
  "resource_unavailable", "image_input_unsupported", "resource_input_committed",
  "session_unavailable", "operation_unavailable", "permission_denied", "workspace_preview_binary", "workspace_preview_too_large", "workspace_registration_failed", "cleanup_incomplete", "service_closed",
]);

export async function nativeLiveAvailable(): Promise<boolean> {
  return isTauri() && await invoke<boolean>("live_connection_available");
}

export function createNativeLiveClient(): HarnessClientUiPort {
  let current: NativeInitialSnapshot | null = null;
  let sequence = "0";
  let contentCursors = new Map<string, string>();
  let executionRevisions = new Map<string, number>();
  let started: Promise<void> | null = null;
  let deliveredInitial = false;
  let resolveInitial!: (snapshot: NativeInitialSnapshot) => void;
  let rejectInitial!: (error: Error) => void;
  const initial = new Promise<NativeInitialSnapshot>((resolve, reject) => {
    resolveInitial = resolve;
    rejectInitial = reject;
  });
  const snapshotListeners = new Set<(snapshot: ClientSnapshot) => void>();
  const connectionListeners = new Set<(state: "disconnected" | "resync-required") => void>();

  const publish = (value: ClientSnapshot) => {
    for (const listener of snapshotListeners) listener(value);
  };
  const sessionOperation: SessionOperationPort = (scope, operation) =>
    invoke("live_session_operation", { input: { ...scope, operation } });
  const approvals = new ApprovalResponses(publish, sessionOperation);

  const notifyConnection = (state: "disconnected" | "resync-required") => {
    approvals.disconnected();
    current = null;
    for (const listener of connectionListeners) listener(state);
  };

  const acceptInitial = (value: unknown) => {
    const next = validateInitialSnapshot(value);
    current = next;
    sequence = "0";
    contentCursors = new Map(next.sessions.map((session) => [
      session.source.source.identity.sessionId,
      session.source.source.cursor,
    ]));
    executionRevisions = new Map(next.sessions.map((session) => [
      session.source.source.identity.sessionId,
      session.executions.revision,
    ]));
    if (deliveredInitial) {
      publish(approvals.project(projectSnapshot(next)));
    } else {
      resolveInitial(next);
    }
  };

  const acceptRound = (value: unknown) => {
    if (!current) {
      notifyConnection("resync-required");
      return;
    }
    try {
      const next = validateEventRound(
        value,
        current,
        sequence,
        contentCursors,
        executionRevisions,
      );
      current = next.snapshot;
      sequence = next.sequence;
      contentCursors = next.contentCursors;
      executionRevisions = next.executionRevisions;
      if (deliveredInitial) publish(approvals.project(projectSnapshot(next.snapshot)));
    } catch {
      notifyConnection("resync-required");
    }
  };

  async function start(): Promise<void> {
    const unlisteners: UnlistenFn[] = [];
    try {
      unlisteners.push(await listen<unknown>("gui://live-initial-snapshot", (event) => {
        try {
          acceptInitial(event.payload);
        } catch {
          notifyConnection("resync-required");
        }
      }));
      unlisteners.push(await listen<unknown>("gui://live-event-round", (event) => {
        acceptRound(event.payload);
      }));
      unlisteners.push(await listen<unknown>("gui://live-connection-state", (event) => {
        try {
          const state = validateConnectionState(event.payload);
          if (state.state === "disconnected"
            && (!current || state.connectionEpoch === current.connectionEpoch)) {
            notifyConnection("disconnected");
          }
        } catch {
          notifyConnection("resync-required");
        }
      }));
      unlisteners.push(await listen("gui://live-connection-failed", () => {
        rejectInitial(new Error("The native live connection failed."));
        notifyConnection("resync-required");
      }));
      await invoke("start_live_connection");
    } catch (error) {
      for (const unlisten of unlisteners) unlisten();
      rejectInitial(error instanceof Error ? error : new Error("Unable to start native live connection."));
      throw error;
    }
  }

  const ensureStarted = () => {
    started ??= start();
    return started;
  };

  return {
    async snapshot() {
      await ensureStarted();
      if (current) {
        deliveredInitial = true;
        return approvals.project(projectSnapshot(current));
      }
      let timer = 0;
      const timeout = new Promise<never>((_resolve, reject) => {
        timer = window.setTimeout(
          () => reject(new Error("The native initial snapshot timed out.")),
          15_000,
        );
      });
      try {
        await Promise.race([initial, timeout]);
        deliveredInitial = true;
        // A round or reconnect can arrive between resolving the first snapshot
        // and this continuation. Never overwrite that newer accepted state.
        if (!current) throw new Error("The native live connection changed.");
        return approvals.project(projectSnapshot(current));
      } finally {
        window.clearTimeout(timer);
      }
    },
    subscribe(_listener: (event: ClientEvent) => void) {
      return () => undefined;
    },
    subscribeSnapshots(listener) {
      snapshotListeners.add(listener);
      return () => snapshotListeners.delete(listener);
    },
    subscribeConnection(listener) {
      connectionListeners.add(listener);
      return () => connectionListeners.delete(listener);
    },
    async requestResync() {
      await ensureStarted();
      approvals.disconnected();
      current = null;
      await invoke("resync_live_connection");
    },
    async createInteractiveGoal(input) {
      const source = current;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await invoke<unknown>("live_interactive_goal_create", { input });
      return result === null ? null : validateInteractiveGoal(result);
    },
    async controlInteractiveGoal(input) {
      const source = current;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await invoke<unknown>("live_interactive_goal_command", { input });
      return result === null ? null : validateInteractiveGoal(result);
    },
    async interactiveGoalRecovery(input) {
      const source = current;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await invoke<unknown>("live_interactive_goal_recovery", { input });
      return result === null ? null : validateInteractiveGoalRecovery(result);
    },
    async interactiveGoalReview(input) {
      const source = current;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await invoke<unknown>("live_interactive_goal_review", { input });
      return result === null ? null : validateInteractiveGoalReview(result);
    },
    async submitInteractiveGoalReview(input) {
      const source = current;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await invoke<unknown>("live_interactive_goal_review_submit", { input });
      return result === null ? null : validateInteractiveGoal(result);
    },
    async interactiveGoalStatus(input) {
      const source = current;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await invoke<unknown>("live_interactive_goal_status", { input });
      return result === null ? null : validateInteractiveGoal(result);
    },
    async goalProgress(sessionId, executionId) {
      const serviceInstanceId = current?.serviceInstanceId;
      if (!serviceInstanceId) return null;
      const result = await invoke<unknown>("live_goal_progress", { input: { sessionId, executionId, serviceInstanceId } });
      return result === null ? null : validateGoalProgress(result, executionId);
    },
    async startGoal(input, expectedInstanceId) {
      const serviceInstanceId = current?.serviceInstanceId;
      const unknown = unknownGoalStart(input.submissionId);
      if (!serviceInstanceId || (expectedInstanceId && expectedInstanceId !== serviceInstanceId)) return unknown;
      try {
        const result = await invoke("live_goal_start", { input: { ...input, serviceInstanceId } });
        return goalStartReceipt(result, input.submissionId);
      } catch {
        return unknown;
      }
    },
    sessionOperation,
    recheckApproval: approvals.recheck,
    async sessionResource(sessionId, query) {
      return resourceResult(await invoke("live_session_resource", { sessionId, query }));
    },
    async findSubmission(sessionId, submissionId, serviceInstanceId) {
      const result = await invoke<{ accepted: boolean; reason?: string; executionId?: string }>(
        "live_find_submission", { sessionId, submissionId, serviceInstanceId },
      );
      return { ...result, submissionId };
    },
    async submitText(input) {
      const receipt = await invoke<{ accepted: boolean; reason?: string | null; executionId?: string | null }>("live_submit_text", { input });
      return {
        submissionId: input.submissionId,
        accepted: receipt.accepted,
        executionId: receipt.executionId ?? undefined,
        reason: receipt.reason ?? undefined,
      };
    },
    respondInteraction(sessionId, interactionId, outcome) {
      return approvals.respond(sessionId, interactionId, (connectionEpoch) =>
        invoke<ControlReceipt>("live_respond_interaction", {
          input: { sessionId, interactionId, outcome, connectionEpoch },
        }),
      );
    },
    async interrupt(sessionId) {
      const executionId = current
        ? projectSnapshot(current).sessions.find((session) => session.id === sessionId)?.execution?.id
        : null;
      if (!executionId) return { accepted: false, reason: "No active execution is available." };
      const receipt = await invoke<{ accepted: boolean; reason?: string | null }>("live_interrupt", {
        input: { sessionId, executionId },
      });
      return { accepted: receipt.accepted, reason: receipt.reason ?? undefined };
    },
    async createSession(input) {
      const value = object(await invoke(input.compositionSet === undefined ? "live_create_session" : "live_create_composed_session", { input }));
      if (value.rejected === true) return { rejected: true };
      return { sessionId: identifier(value.sessionId) };
    },
    async sessionModels(sessionId) {
      return validateSessionModels(await invoke("live_session_models", { input: { sessionId } }));
    },
    async selectModel(sessionId, modelId, thinkingLevel) {
      return validateSessionModels(await invoke("live_select_model", { input: { sessionId, modelId, thinkingLevel } }));
    },
  };
}

export function validateSessionModels(value: unknown): SessionModels {
  const root = object(value);
  if (!Array.isArray(root.models) || (root.currentId !== null && typeof root.currentId !== "string")) {
    throw new Error("session models");
  }
  const models = root.models.map((raw) => {
    const item = object(raw);
    if (typeof item.id !== "string" || typeof item.provider !== "string"
      || typeof item.endpointId !== "string" || typeof item.modelId !== "string"
      || typeof item.label !== "string" || typeof item.supportsThinking !== "boolean") {
      throw new Error("session model");
    }
    return item as unknown as SessionModels["models"][number];
  });
  if (root.currentId !== null && !models.some((model) => model.id === root.currentId)) {
    throw new Error("current session model");
  }
  if (root.thinking === undefined) return { currentId: root.currentId, models };
  const { currentLevel, availableLevels } = object(root.thinking);
  const validLevel = (level: unknown): level is ThinkingLevel => thinkingLevels.some((known) => known === level);
  if (root.currentId === null || (currentLevel !== null && !validLevel(currentLevel))
    || !Array.isArray(availableLevels) || availableLevels.length === 0
    || availableLevels.length > thinkingLevels.length || !availableLevels.every(validLevel)
    || new Set(availableLevels).size !== availableLevels.length
    || (currentLevel !== null && !availableLevels.includes(currentLevel))) {
    throw new Error("session thinking settings");
  }
  return { currentId: root.currentId, models, thinking: { currentLevel, availableLevels } };
}

function validateInitialSnapshot(value: unknown): NativeInitialSnapshot {
  const root = object(value);
  const connectionEpoch = positiveDecimal(root.connectionEpoch);
  const serviceInstanceId = identifier(root.serviceInstanceId);
  const mux = object(root.muxSpace);
  const muxSpaceId = identifier(mux.muxSpaceId);
  const name = text(mux.name, 256);
  const revision = positiveDecimal(mux.revision);
  if (!Array.isArray(mux.members) || !Array.isArray(root.sessions)) throw new Error("arrays");
  if (mux.members.length !== root.sessions.length || mux.members.length > 128) throw new Error("membership");
  const members = mux.members.map((raw, index) => {
    const member = object(raw);
    const session = identity(member.session);
    if (positiveDecimal(member.position) !== String(index + 1)) throw new Error("position");
    return {
      memberId: identifier(member.memberId),
      session,
      title: text(member.title, 256),
      position: String(index + 1),
    };
  });
  const sessions = root.sessions.map((raw, index) => {
    const session = object(raw);
    if (identifier(session.serviceInstanceId) !== serviceInstanceId) throw new Error("instance");
    for (const key of ["supportsGoalProgress", "supportsGoalStart", "supportsInteractiveGoal", "supportsInteractiveGoalCommands", "supportsInteractiveGoalRecovery"]) {
      if (key in session && session[key] !== true) throw new Error("Goal capability");
    }
    if (session.supportsInteractiveGoalCommands && !session.supportsInteractiveGoal) throw new Error("interactive Goal capability");
    const source = object(session.source);
    const sourceSnapshot = object(source.source);
    if ("submissionMode" in sourceSnapshot && sourceSnapshot.submissionMode !== "execution") {
      throw new Error("submission mode");
    }
    if ("userChoice" in sourceSnapshot) validateUserChoice(sourceSnapshot.userChoice);
    const sourceIdentity = identity(sourceSnapshot.identity);
    if (sourceIdentity.sessionId !== members[index].session.sessionId) throw new Error("identity");
    const cursor = decimal(sourceSnapshot.cursor);
    decimal(sourceSnapshot.revision);
    text(sourceSnapshot.title, 256);
    if (typeof sourceSnapshot.running !== "boolean" || !Array.isArray(sourceSnapshot.records)
      || sourceSnapshot.records.length > 4096) throw new Error("source");
    let transcriptLength = 0;
    for (const rawRecord of sourceSnapshot.records) {
      const record = object(rawRecord);
      if (!["user", "assistant", "status", "error"].includes(String(record.kind))) throw new Error("record kind");
      if (record.recordId !== undefined) {
        const id = boundedString(record.recordId, 512, false);
        if (Array.from(id).some((char) => {
          const code = char.charCodeAt(0);
          return code < 32 || (code >= 127 && code <= 159);
        })) throw new Error("record identifier");
      }
      if (record.submissionId !== undefined) {
        if (!record.recordId || record.kind !== "user") throw new Error("record submission");
        identifier(record.submissionId);
      }
      if (record.resourceIds !== undefined && (record.kind !== "user" || !record.recordId
        || !Array.isArray(record.resourceIds) || record.resourceIds.length > 16
        || record.resourceIds.some((id) => typeof id !== "string" || !/^[a-f0-9]{64}$/.test(id)))) {
        throw new Error("record resources");
      }
      transcriptLength += [...boundedString(record.text, 262_144, true)].length;
    }
    if (transcriptLength > 65_536) throw new Error("transcript budget");
    const observation = validateObservation(source.observation);
    const draft = boundedString(source.draft, 16_384, true);
    if (typeof source.truncated !== "boolean" || (draft && observation.status !== "running")) throw new Error("source projection");
    if (observation.finalCursor !== null && compareDecimal(cursor, String(observation.finalCursor)) < 0) throw new Error("final cursor");
    const executions = object(session.executions);
    safeCounter(executions.revision);
    if (!sameIdentity(identity(executions.identity), sourceIdentity)) throw new Error("execution identity");
    const quiescent = validateObservation(executions.quiescent);
    if (quiescent.status === "running") throw new Error("quiescent observation");
    const active = executions.active === null ? null : validateExecutionState(executions.active);
    const latestTerminal = executions.latestTerminal === null ? null : validateExecutionState(executions.latestTerminal);
    if (active && TERMINAL_EXECUTION_STATUSES.has(active.status)) throw new Error("active execution");
    if (latestTerminal && !TERMINAL_EXECUTION_STATUSES.has(latestTerminal.status)) throw new Error("terminal execution");
    return {
      ...raw as ExecutionSessionSnapshotV1,
      pendingApprovals: validatePendingApprovals(session.pendingApprovals, sourceIdentity.sessionId),
    };
  });
  return {
    connectionEpoch,
    serviceInstanceId,
    muxSpace: { muxSpaceId, name, revision, members },
    sessions,
  };
}

function validateEventRound(
  value: unknown,
  current: NativeInitialSnapshot,
  previousSequence: string,
  priorContentCursors: ReadonlyMap<string, string>,
  priorExecutionRevisions: ReadonlyMap<string, number>,
): {
  readonly snapshot: NativeInitialSnapshot;
  readonly sequence: string;
  readonly contentCursors: Map<string, string>;
  readonly executionRevisions: Map<string, number>;
} {
  const root = object(value);
  if (positiveDecimal(root.connectionEpoch) !== current.connectionEpoch
    || identifier(root.serviceInstanceId) !== current.serviceInstanceId
    || identifier(root.muxSpaceId) !== current.muxSpace.muxSpaceId) throw new Error("round identity");
  const sequence = positiveDecimal(root.sequence);
  if (sequence !== successor(previousSequence)) throw new Error("round sequence");
  if (!Array.isArray(root.members) || root.members.length !== current.muxSpace.members.length
    || !Array.isArray(root.sessions)) throw new Error("round arrays");
  const contentCursors = new Map(priorContentCursors);
  const executionRevisions = new Map(priorExecutionRevisions);
  const members = root.members.map((raw, index): NativeMemberEvents => {
    const item = object(raw);
    const expected = current.muxSpace.members[index];
    const memberId = identifier(item.memberId);
    const sessionId = identifier(item.sessionId);
    if (memberId !== expected.memberId || sessionId !== expected.session.sessionId
      || !Array.isArray(item.events)) throw new Error("round member");
    for (const rawEvent of item.events) {
      const event = object(rawEvent);
      if ("source" in event) {
        const source = object(event.source);
        const kind = String(source.kind);
        if (identifier(source.sessionId) !== sessionId || !EVENT_KINDS.has(kind)) {
          throw new Error("content event");
        }
        if (source.text !== null) boundedString(source.text, 262_144, true);
        const interactionId = source.interactionId === null ? null : identifier(source.interactionId);
        const interactionKind = kind === "interaction_requested" || kind === "interaction_dismissed";
        if (interactionKind !== (interactionId !== null)) throw new Error("interaction event");
        if (event.executionId !== null) identifier(event.executionId);
        const cursor = positiveDecimal(source.cursor);
        if (cursor !== successor(contentCursors.get(sessionId) ?? "0")) throw new Error("content cursor");
        contentCursors.set(sessionId, cursor);
      } else {
        const revision = safeCounter(event.revision);
        if (revision !== (executionRevisions.get(sessionId) ?? 0) + 1) throw new Error("execution revision");
        validateExecutionState(event.execution);
        executionRevisions.set(sessionId, revision);
      }
    }
    return { memberId, sessionId, events: item.events };
  });
  const snapshot = validateInitialSnapshot({
    connectionEpoch: current.connectionEpoch,
    serviceInstanceId: current.serviceInstanceId,
    muxSpace: current.muxSpace,
    sessions: root.sessions,
  });
  snapshot.sessions.forEach((session, index) => {
    const sessionId = members[index].sessionId;
    const cursor = session.source.source.cursor;
    const before = current.sessions[index].source.source.cursor;
    if (compareDecimal(cursor, before) < 0
      || compareDecimal(cursor, contentCursors.get(sessionId) ?? "0") < 0
      || session.executions.revision < (executionRevisions.get(sessionId) ?? 0)) {
      throw new Error("snapshot watermark");
    }
    contentCursors.set(sessionId, cursor);
    executionRevisions.set(sessionId, session.executions.revision);
  });
  return { snapshot, sequence, contentCursors, executionRevisions };
}

function validatePendingApprovals(value: unknown, sessionId: string): PendingApproval[] | undefined {
  if (value === undefined) return undefined;
  if (!Array.isArray(value) || value.length > 16) throw new Error("pending approvals");
  const ids = new Set<string>();
  return value.map((raw) => {
    const item = object(raw);
    const interactionId = identifier(item.interactionId);
    if (ids.has(interactionId)) throw new Error("duplicate approval");
    ids.add(interactionId);
    return { sessionId, interactionId, text: text(item.text, 262_144), status: "pending" };
  });
}

function validateConnectionState(value: unknown): NativeConnectionState {
  const root = object(value);
  const state = root.state;
  if (state !== "connecting" && state !== "disconnected") throw new Error("connection state");
  return { state, connectionEpoch: positiveDecimal(root.connectionEpoch) };
}

function projectSnapshot(initial: NativeInitialSnapshot): ClientSnapshot {
  const sessions = initial.sessions.map((snapshot, index) =>
    projectSession(initial, snapshot, initial.muxSpace.members[index].memberId, index),
  );
  return {
    generation: initial.muxSpace.revision,
    connection: "connected",
    source: {
      kind: "live",
      serviceInstanceId: initial.serviceInstanceId,
      muxSpaceId: initial.muxSpace.muxSpaceId,
      muxName: initial.muxSpace.name,
      connectionEpoch: initial.connectionEpoch,
    },
    capabilities: ["workspace", "changes", "artifacts", "tasks", "agents"].map((name) => ({
      name: name as ClientSnapshot["capabilities"][number]["name"],
      version: null,
      availability: "unavailable" as const,
    })),
    workspaces: [],
    sessions,
    recentSessionIds: sessions.map((session) => session.id),
    selectedSessionId: sessions[0]?.id ?? "",
  };
}

export function projectNativeInitialSnapshot(value: unknown): ClientSnapshot {
  return projectSnapshot(validateInitialSnapshot(value));
}

export function projectNativeEventRound(initial: unknown, round: unknown): ClientSnapshot {
  const snapshot = validateInitialSnapshot(initial);
  const cursors = new Map(snapshot.sessions.map((session) => [
    session.source.source.identity.sessionId,
    session.source.source.cursor,
  ]));
  const revisions = new Map(snapshot.sessions.map((session) => [
    session.source.source.identity.sessionId,
    session.executions.revision,
  ]));
  return projectSnapshot(validateEventRound(round, snapshot, "0", cursors, revisions).snapshot);
}

function projectSession(
  initial: NativeInitialSnapshot,
  snapshot: NativeSessionSnapshot,
  memberId: string,
  memberIndex: number,
): SessionSnapshot {
  const source = snapshot.source.source;
  const messages = source.records.map((record, index): ConversationMessage => {
    // Interpret only Host notices. Identical text in a normal reply is still a reply.
    const systemNotice = record.kind === "status" && record.text === "Sending a message resumes the session runtime."
      ? "resumesRuntime"
      : record.kind === "status" && record.text === "Turn interrupted." ? "interrupted"
      : record.kind === "error" && record.text === "Assistant response failed." ? "responseFailed" : undefined;
    return {
      id: record.recordId ?? `live-${source.identity.sessionId}-${index}`,
      resourceIds: record.resourceIds,
      submissionId: record.submissionId,
      role: record.kind === "error" ? "status" : record.kind,
      content: record.text,
      systemNotice,
      phase: record.kind === "error" ? "failed" : systemNotice === "interrupted" ? "interrupted" : "complete",
    };
  });
  if (snapshot.source.draft) {
    messages.push({
      id: `live-${source.identity.sessionId}-draft`,
      role: "assistant",
      content: snapshot.source.draft,
      phase: "streaming",
    });
  }
  const terminal = snapshot.executions.latestTerminal?.status;
  const observed = snapshot.source.observation.status;
  const status = source.running || snapshot.executions.active || observed === "running"
    ? "running"
    : observed === "failed" || terminal === "failed"
      ? "failed"
      : observed === "interrupted" || terminal === "interrupted"
        ? "interrupted"
        : "idle";
  return {
    id: source.identity.sessionId,
    workspaceId: `live-mux-${initial.muxSpace.muxSpaceId}`,
    title: source.title || initial.muxSpace.members[memberIndex].title,
    status,
    cursor: source.cursor,
    context: {
      project: source.identity.productId,
      rootLabel: `${source.identity.scope}:${source.identity.scopeFingerprint.slice(0, 12)}`,
      scope: source.identity.scope,
      scopeFingerprint: source.identity.scopeFingerprint,
      applicationId: initial.serviceInstanceId,
      muxId: initial.muxSpace.muxSpaceId,
      memberId,
      continuityId: source.identity.continuityId,
      sessionId: source.identity.sessionId,
      source: "live",
    },
    messages,
    execution: projectExecution(snapshot),
    latestTerminalExecution: snapshot.executions.latestTerminal
      ? projectExecution(snapshot, snapshot.executions.latestTerminal) : null,
    supportsGoalProgress: snapshot.supportsGoalProgress,
    supportsGoalStart: snapshot.supportsGoalStart,
    supportsInteractiveGoal: snapshot.supportsInteractiveGoal,
    supportsInteractiveGoalCommands: snapshot.supportsInteractiveGoalCommands,
    supportsInteractiveGoalRecovery: snapshot.supportsInteractiveGoalRecovery,
    pendingApprovals: snapshot.pendingApprovals ?? [],
    userChoice: source.userChoice,
    documents: [],
    run: null,
    changeSet: null,
  };
}

function projectExecution(
  snapshot: ExecutionSessionSnapshotV1,
  state = snapshot.executions.active ?? snapshot.executions.latestTerminal,
): ExecutionProjection | null {
  const observation = snapshot.source.observation;
  const id = state?.executionId ?? observation.executionId;
  const status = state?.status ?? observation.status;
  if (!id || !status) return null;
  const matchingObservation = [observation, snapshot.executions.quiescent]
    .find((entry) => entry.executionId === id);
  return {
    id,
    status,
    errorCode: state?.outcome?.errorCode ?? undefined,
    revision: state?.revision ?? 0,
    interruptRequested: state?.interruptRequested ?? false,
    sourceStatus: matchingObservation?.status === "accepted" ? null : matchingObservation?.status ?? null,
    finalCursor: matchingObservation?.finalCursor ?? null,
    truncated: snapshot.source.truncated,
  };
}

function object(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== "object" || Array.isArray(value)) throw new Error("object");
  return value as Record<string, unknown>;
}
function identifier(value: unknown): string {
  if (typeof value !== "string" || !/^[A-Za-z0-9][A-Za-z0-9._~-]{0,511}$/.test(value)) throw new Error("identifier");
  return value;
}
function decimal(value: unknown): string {
  if (typeof value !== "string" || !/^(0|[1-9][0-9]*)$/.test(value)) throw new Error("decimal");
  return value;
}
function positiveDecimal(value: unknown): string {
  const result = decimal(value);
  if (result === "0") throw new Error("positive decimal");
  return result;
}
function safeCounter(value: unknown): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0) throw new Error("counter");
  return value;
}
function executionStatus(value: unknown): ExecutionStatusV1 {
  if (typeof value !== "string" || !EXECUTION_STATUSES.has(value as ExecutionStatusV1)) throw new Error("execution status");
  return value as ExecutionStatusV1;
}
function validateObservation(value: unknown): ExecutionObservationV1 {
  const item = object(value);
  if (item.executionId === null) {
    if (item.status !== null || item.finalCursor !== null) throw new Error("idle observation");
    return item as unknown as ExecutionObservationV1;
  }
  identifier(item.executionId);
  const status = executionStatus(item.status);
  if (status === "accepted") throw new Error("observation status");
  if (TERMINAL_EXECUTION_STATUSES.has(status)) safeCounter(item.finalCursor);
  else if (item.finalCursor !== null) throw new Error("active final cursor");
  return item as unknown as ExecutionObservationV1;
}
function validateExecutionState(value: unknown): ExecutionStateV1 {
  const item = object(value);
  identifier(item.executionId);
  const status = executionStatus(item.status);
  safeCounter(item.revision);
  if (typeof item.interruptRequested !== "boolean") throw new Error("interrupt state");
  if (TERMINAL_EXECUTION_STATUSES.has(status)) {
    const outcome = object(item.outcome);
    if (executionStatus(outcome.status) !== status) throw new Error("outcome status");
    if ((status === "failed") !== (outcome.errorCode !== null)) throw new Error("outcome error");
    if (outcome.errorCode !== null) identifier(outcome.errorCode);
    const legacy = object(outcome.legacyResult);
    if (Object.keys(legacy).length !== 0) {
      if (Object.keys(legacy).length !== 1 || !APP_ERROR_CODES.has(String(legacy.code))) throw new Error("legacy result");
    }
  } else if (item.outcome !== null) {
    throw new Error("active outcome");
  }
  return item as unknown as ExecutionStateV1;
}
function successor(value: string): string {
  const digits = [...decimal(value)];
  for (let index = digits.length - 1; index >= 0; index -= 1) {
    if (digits[index] !== "9") {
      digits[index] = String(Number(digits[index]) + 1);
      return digits.join("");
    }
    digits[index] = "0";
  }
  return `1${digits.join("")}`;
}
function compareDecimal(left: string, right: string): number {
  const a = decimal(left); const b = decimal(right);
  if (a.length !== b.length) return a.length - b.length;
  return a < b ? -1 : a > b ? 1 : 0;
}
function text(value: unknown, maximum: number): string {
  if (typeof value !== "string" || !value.trim() || [...value].length > maximum) throw new Error("text");
  return value;
}
function boundedString(value: unknown, maximum: number, empty: boolean): string {
  if (typeof value !== "string" || (!empty && !value.trim()) || [...value].length > maximum) throw new Error("bounded string");
  return value;
}
function sameIdentity(left: SessionIdentityV1, right: SessionIdentityV1): boolean {
  return left.productId === right.productId
    && left.continuityId === right.continuityId
    && left.sessionId === right.sessionId
    && left.scope === right.scope
    && left.scopeFingerprint === right.scopeFingerprint;
}
function identity(value: unknown): SessionIdentityV1 {
  const item = object(value);
  return {
    productId: identifier(item.productId),
    continuityId: identifier(item.continuityId),
    sessionId: identifier(item.sessionId),
    scope: item.scope === "cwd" || item.scope === "user_home" ? item.scope : (() => { throw new Error("scope"); })(),
    scopeFingerprint: typeof item.scopeFingerprint === "string" && /^[0-9a-f]{64}$/.test(item.scopeFingerprint)
      ? item.scopeFingerprint : (() => { throw new Error("fingerprint"); })(),
  };
}
