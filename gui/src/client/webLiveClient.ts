import { signedIn } from "../access/session";
import { randomId } from "./randomId";
import { invoke, isTauri } from "@tauri-apps/api/core";
import { platform } from "@tauri-apps/plugin-os";
import { validateGoalProgress } from "../../contracts/goalProgress";
import type { ClientSnapshot, ControlReceipt, HarnessClientUiPort, SubmitReceipt } from "./model";
import { projectNativeInitialSnapshot, validateSessionModels } from "./nativeLiveClient";
import type { SessionOperationPort } from "./sessionOperations";
import { ApprovalResponses } from "./approvalResponses";
import { validateInteractiveGoalRecovery } from "../../contracts/interactiveGoalRecovery";
import { validateInteractiveGoal, validateInteractiveGoalReview } from "../../contracts/interactiveGoal";
import { goalStartReceipt, unknownGoalStart } from "./goalStartReceipt";
import { resourceResult, type ClientDirectoryDraft, type DirectoryPicker } from "./sessionResources";
import { webRequest } from "./hostApi";
import type { WorkspacePreview, WorkspacePreviewRequest, WorkspacePreviewScope } from "./workspacePreview";

/** Same projection/contracts as desktop; authoritative snapshots arrive from AppHost. */
export interface WebLiveClient extends HarnessClientUiPort {
  activityTarget?(): { workspace: string; epoch: string; viewId: string } | undefined;
  retireControl?(): void;
  dispose(): void;
  suspend(): Promise<() => void>;
}

export function clientDirectoryControls(connectionId?: string) {
  if (!isTauri() || !connectionId
    || !["linux", "windows", "macos"].includes(platform())) return undefined;

  const pickClientDirectory: DirectoryPicker = async (labels) => {
    const value = await invoke<{ id: string; name: string } | null>("pick_client_directory", { connectionId, ...labels });
    if (value && (!/^[a-f0-9]{32}$/.test(value.id) || !value.name)) throw new Error("resource_unavailable");
    return value ? { grantId: value.id, name: value.name } satisfies ClientDirectoryDraft : null;
  };
  return {
    pickClientDirectory,
    async revokeClientDirectory(id: string) {
      const value = await webRequest<{ removed: boolean }>({ operation: "revoke-client-directory", id }, connectionId);
      return value.removed;
    },
  };
}

export function createWebLiveClient(workspace: string, connectionId?: string, receivedId?: string): WebLiveClient {
  const listeners = new Set<(snapshot: ClientSnapshot) => void>();
  const connections = new Set<(state: "disconnected" | "resync-required") => void>();
  let current: ClientSnapshot | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let generation = 0;
  let running: Promise<ClientSnapshot> | null = null;
  let viewId = receivedId;
  let retired = false;
  let suspended = false;
  let hasActiveTurn = false;
  let submissions = 0;
  let missedPolls = 0;
  let closing: Promise<unknown> | undefined;
  const call = <T,>(action: string, input = {}): Promise<T> =>
    viewId && !retired ? webRequest<T>({ operation: "live", workspace, viewId, action, input }, connectionId)
      : Promise.reject(new Error("connection_failed"));
  const publish = (snapshot: ClientSnapshot) => {
    for (const listener of listeners) listener(snapshot);
  };
  const sessionOperation: SessionOperationPort = (scope, operation) =>
    call("session-operation", { ...scope, operation });
  const approvals = new ApprovalResponses(publish, sessionOperation);

  function invalidate(notify = true) {
    current = null;
    approvals.disconnected();
    if (notify) for (const listener of connections) listener("disconnected");
  }

  function close(notify = true) {
    const released = viewId;
    viewId = undefined;
    hasActiveTurn = false;
    invalidate(notify);
    if (!released) return closing;
    // Close after an in-flight snapshot so it cannot open an orphaned view.
    closing = Promise.allSettled([closing, running]).then(() =>
      webRequest({ operation: "live", workspace, viewId: released, action: "close", input: {} }, connectionId),
    ).catch(() => {});
    return closing;
  }
  const refresh = (): Promise<ClientSnapshot> => {
    if (retired || (receivedId && !viewId) || suspended) return Promise.reject(new Error("connection_suspended"));
    const serial = generation;
    const id = viewId ??= randomId();
    running ??= Promise.resolve(closing).then(() => {
      if (viewId !== id) throw new Error("connection_changed");
      return call<unknown>("snapshot");
    }).then((value) => {
      const projected = projectNativeInitialSnapshot(value);
      if (serial !== generation || viewId !== id || suspended) throw new Error("connection_changed");
      hasActiveTurn = projected.sessions.some((session) =>
        session.status === "running" || Boolean(session.pendingApprovals?.length));
      current = projected.source.kind === "live"
        ? { ...projected, source: { ...projected.source, connectionId } } : projected;
      return approvals.project(current);
    }).finally(() => { running = null; });
    return running;
  };
  function stopPolling() {
    generation++;
    clearTimeout(timer);
    timer = undefined;
    window.removeEventListener("pagehide", pageHidden);
  }

  // Leaving a workspace is navigation, not a controller detach. The Host
  // denies outstanding approvals on detach, so renew the view until idle.
  function releaseIfIdle() {
    if (listeners.size || submissions || (!receivedId && hasActiveTurn && missedPolls < 3)) return;
    stopPolling();
    void close();
  }

  const poll = async (serial: number) => {
    try {
      if (!suspended) {
        const snapshot = await refresh();
        if (serial === generation) {
          missedPolls = 0;
          publish(snapshot);
        }
      }
    } catch {
      if (serial === generation && !suspended) {
        // A failed poll invalidates the presentation, not the controller.
        // Only a fresh snapshot on the leased view can restore interaction.
        missedPolls++;
        if (hasActiveTurn) invalidate();
        else void close();
      }
    } finally {
      if (serial === generation) releaseIfIdle();
      if (serial === generation) timer = setTimeout(() => void poll(serial), listeners.size ? 500 : 1500);
    }
  };
  function previewScope(input: WorkspacePreviewScope) {
    const source = current?.source;
    if (receivedId || !viewId || source?.kind !== "live" || source.serviceInstanceId !== input.serviceInstanceId
      || source.connectionEpoch !== input.connectionEpoch) throw new Error("instance_changed");
    const fingerprint = current?.sessions.find((session) => session.id === input.sessionId)?.context.scopeFingerprint;
    if (!fingerprint) throw new Error("permission_denied");
    return fingerprint;
  }

  async function previewWorkspace(input: WorkspacePreviewRequest) {
    const id = viewId;
    const fingerprint = previewScope(input);
    const result = await webRequest<WorkspacePreview>({
      operation: "workspace", action: "preview", path: workspace, fingerprint,
      serviceInstanceId: input.serviceInstanceId, reference: input.reference, base: input.base,
    }, connectionId);
    if (id !== viewId || previewScope(input) !== fingerprint) throw new Error("instance_changed");
    return result;
  }

  const clientDirectories = receivedId ? undefined : clientDirectoryControls(connectionId);
  const pageHidden = () => {
    stopPolling();
    // A native WebView reload can rejoin the same Rust worker within its
    // existing lease. Never retain the old renderer’s decision capability.
    if (!receivedId && isTauri() && hasActiveTurn) {
      viewId = undefined;
      invalidate();
    } else void close();
  };
  return {
    retireControl() {
      retired = suspended = true;
      stopPolling();
      invalidate();
    },
    activityTarget() {
      const source = current?.source;
      if (retired || suspended || !viewId || source?.kind !== "live" || (connectionId !== "local" && !(connectionId === undefined && signedIn()))) return;
      return { workspace, epoch: source.connectionEpoch, viewId };
    },
    dispose() {
      stopPolling();
      void close(false);
    },
    snapshot: refresh,
    previewWorkspace,
    async locateWorkspace(input) {
      const id = viewId;
      const fingerprint = previewScope(input);
      const result = await webRequest<{ path: string }>({
        operation: "workspace", action: "locate", fingerprint, serviceInstanceId: input.serviceInstanceId,
      }, connectionId);
      if (id !== viewId || previewScope(input) !== fingerprint) throw new Error("instance_changed");
      return result.path;
    },
    subscribe: () => () => {},
    subscribeSnapshots(listener) {
      listeners.add(listener);
      if (!retired && timer === undefined) {
        missedPolls = 0;
        const serial = ++generation;
        timer = setTimeout(() => void poll(serial), 500);
        window.addEventListener("pagehide", pageHidden);
      }
      return () => {
        listeners.delete(listener);
        releaseIfIdle();
      };
    },
    subscribeConnection(listener) { connections.add(listener); return () => { connections.delete(listener); }; },
    async suspend() {
      suspended = true;
      // Releasing the controller for session creation does not disconnect the Host.
      await close(false);
      return () => { suspended = false; };
    },
    async requestResync() {
      if (receivedId || hasActiveTurn) invalidate(false);
      else await close(false);
      publish(await refresh());
    },
    respondInteraction(sessionId, interactionId, outcome) {
      return approvals.respond(sessionId, interactionId, (connectionEpoch) =>
        call<ControlReceipt>("respond-interaction", { sessionId, interactionId, outcome, connectionEpoch }),
      );
    },
    async createInteractiveGoal(input) {
      const source = current?.source.kind === "live" ? current.source : null;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await call<unknown>("interactive-goal-create", input);
      return result === null ? null : validateInteractiveGoal(result);
    },
    async controlInteractiveGoal(input) {
      const source = current?.source.kind === "live" ? current.source : null;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await call<unknown>("interactive-goal-command", input);
      return result === null ? null : validateInteractiveGoal(result);
    },
    async interactiveGoalRecovery(input) {
      const source = current?.source.kind === "live" ? current.source : null;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await call<unknown>("interactive-goal-recovery", input);
      return result === null ? null : validateInteractiveGoalRecovery(result);
    },
    async interactiveGoalReview(input) {
      const source = current?.source.kind === "live" ? current.source : null;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await call<unknown>("interactive-goal-review", input);
      return result === null ? null : validateInteractiveGoalReview(result);
    },
    async submitInteractiveGoalReview(input) {
      const source = current?.source.kind === "live" ? current.source : null;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await call<unknown>("interactive-goal-review-submit", input);
      return result === null ? null : validateInteractiveGoal(result);
    },
    async interactiveGoalStatus(input) {
      const source = current?.source.kind === "live" ? current.source : null;
      if (source?.serviceInstanceId !== input.serviceInstanceId || source.connectionEpoch !== input.connectionEpoch) return null;
      const result = await call<unknown>("interactive-goal-status", input);
      return result === null ? null : validateInteractiveGoal(result);
    },
    async goalProgress(sessionId, executionId) {
      const serviceInstanceId = current?.source.kind === "live" ? current.source.serviceInstanceId : undefined;
      if (!serviceInstanceId) return null;
      const result = await call<unknown>("goal-progress", { sessionId, executionId, serviceInstanceId });
      return result === null ? null : validateGoalProgress(result, executionId);
    },
    async startGoal(input, expectedInstanceId) {
      const serviceInstanceId = current?.source.kind === "live" ? current.source.serviceInstanceId : undefined;
      const unknown = unknownGoalStart(input.submissionId);
      if (!serviceInstanceId || (expectedInstanceId && expectedInstanceId !== serviceInstanceId)) return unknown;
      const address = { ...input, serviceInstanceId };
      try {
        return goalStartReceipt(await call("goal-start", address), input.submissionId);
      } catch {
        try {
          const recovered = goalStartReceipt(await call("find-submission", address), input.submissionId);
          if (recovered.accepted) return recovered;
        } catch {
          // The original Host may not be reachable.
        }
        return unknown;
      }
    },
    ...(clientDirectories ? {
      ...clientDirectories,
      async referenceClientDirectory(sessionId: string, grantId: string) {
        return resourceResult(await call("client-directory-reference", { sessionId, grantId }));
      },
    } : {}),
    sessionOperation,
    recheckApproval: approvals.recheck,
    async sessionResource(sessionId, query) {
      return resourceResult(await call("resource", { sessionId, query }));
    },
    async findSubmission(sessionId, submissionId, serviceInstanceId) {
      if (current?.source.kind !== "live" || current.source.serviceInstanceId !== serviceInstanceId) {
        return { accepted: false, submissionId, reason: "submission_outcome_unknown" };
      }
      return call("find-submission", { sessionId, submissionId, serviceInstanceId });
    },
    async submitText(input) {
      const serviceInstanceId = current?.source.kind === "live" ? current.source.serviceInstanceId : undefined;
      const id = viewId;
      submissions++;
      try {
        return await call("submit", { ...input, serviceInstanceId });
      } catch {
        if (serviceInstanceId) {
          try {
            return await call<SubmitReceipt>("find-submission", {
              sessionId: input.sessionId, submissionId: input.submissionId, serviceInstanceId,
            });
          } catch {
            // The original AppHost may no longer be reachable.
          }
        }
        return { submissionId: input.submissionId, accepted: false, reason: "submission_outcome_unknown" };
      } finally {
        submissions--;
        // A submission can finish before the first running snapshot.
        if (serviceInstanceId && id === viewId) hasActiveTurn = true;
      }
    },
    interrupt(sessionId) {
      const executionId = current?.sessions.find((session) => session.id === sessionId)?.execution?.id;
      return executionId ? call("interrupt", { sessionId, executionId }) : Promise.resolve({ accepted: false });
    },
    createSession: (input) => call(input.compositionSet === undefined ? "create" : "create-composed", input),
    async sessionModels(sessionId) { return validateSessionModels(await call("models", { sessionId })); },
    async selectModel(sessionId, modelId, thinkingLevel) {
      return validateSessionModels(await call("select-model", { sessionId, modelId, thinkingLevel }));
    },
  };
}
