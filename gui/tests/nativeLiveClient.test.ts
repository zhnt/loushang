import { invoke } from "@tauri-apps/api/core";
import { describe, expect, it, vi } from "vitest";
import { createNativeLiveClient, projectNativeEventRound, projectNativeInitialSnapshot } from "../src/client/nativeLiveClient";

const nativeEvents = vi.hoisted(() => new Map<string, (event: { payload: unknown }) => void>());
vi.mock("@tauri-apps/api/core", () => ({
  invoke: vi.fn().mockResolvedValue(undefined),
  isTauri: vi.fn().mockReturnValue(true),
}));
vi.mock("@tauri-apps/api/event", () => ({
  listen: vi.fn(async (name: string, listener: (event: { payload: unknown }) => void) => {
    nativeEvents.set(name, listener);
    return () => nativeEvents.delete(name);
  }),
}));

const identity = () => ({
  productId: "coding",
  continuityId: "continuity-1",
  sessionId: "session-1",
  scope: "cwd",
  scopeFingerprint: "a".repeat(64),
});

function nativeSnapshot(): any {
  return {
    connectionEpoch: "1",
    serviceInstanceId: "service-1",
    muxSpace: {
      muxSpaceId: "mux-1",
      name: "GUI work",
      revision: "9007199254740993",
      members: [{ memberId: "member-1", session: identity(), title: "Session", position: "1" }],
    },
    sessions: [{
      serviceInstanceId: "service-1",
      source: {
        source: {
          identity: identity(),
          title: "Live session",
          cursor: "9007199254741000",
          revision: "7",
          running: false,
          records: [
            { kind: "user", text: "Read the current state" },
            { kind: "assistant", text: "The state is stable." },
          ],
        },
        observation: { executionId: null, status: null, finalCursor: null },
        draft: "",
        truncated: false,
      },
      executions: {
        identity: identity(),
        revision: 0,
        quiescent: { executionId: null, status: null, finalCursor: null },
        active: null,
        latestTerminal: null,
      },
    }],
  };
}

describe("native live initial snapshot", () => {
  it("keeps runtime notices distinct from assistant messages", () => {
    const snapshot = nativeSnapshot();
    snapshot.sessions[0].source.source.records.push({ kind: "status", text: "Sending a message resumes the session runtime." });
    const messages = projectNativeInitialSnapshot(snapshot).sessions[0].messages;
    expect(messages.map(({ role }) => role)).toEqual(["user", "assistant", "status"]);
    expect(messages[2].systemNotice).toBe("resumesRuntime");
    expect(messages[2].content).toBe("Sending a message resumes the session runtime.");
  });
  it("restores terminal notices separately from ordinary replies", () => {
    const snapshot = nativeSnapshot();
    snapshot.sessions[0].source.source.records.push(
      { kind: "assistant", text: "Turn interrupted." },
      { kind: "status", text: "Turn interrupted." },
      { kind: "error", text: "Assistant response failed." },
    );
    expect(projectNativeInitialSnapshot(snapshot).sessions[0].messages.slice(-3)).toMatchObject([
      { role: "assistant", phase: "complete" },
      { role: "status", phase: "interrupted", systemNotice: "interrupted" },
      { role: "status", phase: "failed", systemNotice: "responseFailed" },
    ]);
  });
  it("projects the latest terminal execution separately from a newer active execution", () => {
    const snapshot = nativeSnapshot();
    const { executions, source } = snapshot.sessions[0];
    source.observation = { executionId: "new", status: "running", finalCursor: null };
    executions.active = { executionId: "new", status: "running", revision: 2, interruptRequested: false, outcome: null };
    executions.latestTerminal = {
      executionId: "previous", status: "interrupted", revision: 3, interruptRequested: true,
      outcome: { status: "interrupted", errorCode: null, legacyResult: {} },
    };
    executions.quiescent = { executionId: "previous", status: "interrupted", finalCursor: 42 };

    const [session] = projectNativeInitialSnapshot(snapshot).sessions;
    expect(session.execution).toMatchObject({ id: "new", status: "running", finalCursor: null });
    expect(session.latestTerminalExecution).toMatchObject({
      id: "previous", status: "interrupted", sourceStatus: "interrupted", finalCursor: 42,
    });
  });
  it("accepts restored execution submission mode and rejects noncanonical values", () => {
    const snapshot = nativeSnapshot();
    expect(() => projectNativeInitialSnapshot(snapshot)).not.toThrow();
    snapshot.sessions[0].source.source.submissionMode = "execution";
    expect(() => projectNativeInitialSnapshot(snapshot)).not.toThrow();
    for (const invalid of [null, "legacy", "unknown", 1, {}]) {
      snapshot.sessions[0].source.source.submissionMode = invalid;
      expect(() => projectNativeInitialSnapshot(snapshot)).toThrow("submission mode");
    }
  });
  it("uses an accepted snapshot watermark for the next event round", async () => {
    nativeEvents.clear();
    const client = createNativeLiveClient();
    const resync: string[] = [];
    const acceptedCursors: string[] = [];
    client.subscribeConnection!((state) => resync.push(state));
    client.subscribeSnapshots!((snapshot) => acceptedCursors.push(snapshot.sessions[0].cursor));
    const initial = nativeSnapshot();
    const pending = client.snapshot();
    await vi.waitFor(() => expect(nativeEvents.has("gui://live-initial-snapshot")).toBe(true));
    nativeEvents.get("gui://live-initial-snapshot")!({ payload: initial });
    await pending;

    const first = structuredClone(initial);
    first.sessions[0].source.source.cursor = "9007199254741001";
    first.sessions[0].executions.revision = 1;
    first.sessions[0].executions.active = {
      executionId: "execution-1", status: "accepted", revision: 1,
      interruptRequested: false, outcome: null,
    };
    nativeEvents.get("gui://live-event-round")!({ payload: {
      connectionEpoch: "1", sequence: "1", serviceInstanceId: "service-1", muxSpaceId: "mux-1",
      members: [{ memberId: "member-1", sessionId: "session-1", events: [{
        revision: 1, execution: first.sessions[0].executions.active,
      }] }],
      sessions: first.sessions,
    } });

    const second = structuredClone(first);
    second.sessions[0].source.source.cursor = "9007199254741002";
    second.sessions[0].source.source.records.push({ kind: "assistant", text: "Completed." });
    nativeEvents.get("gui://live-event-round")!({ payload: {
      connectionEpoch: "1", sequence: "2", serviceInstanceId: "service-1", muxSpaceId: "mux-1",
      members: [{ memberId: "member-1", sessionId: "session-1", events: [{
        source: { sessionId: "session-1", cursor: "9007199254741002",
          kind: "assistant_message", text: "Completed.", interactionId: null },
        executionId: "execution-1",
      }] }],
      sessions: second.sessions,
    } });
    expect(acceptedCursors).toEqual(["9007199254741001", "9007199254741002"]);
    expect(resync).toEqual([]);
  });

  it("projects a lossless read-only snapshot without fixture or repository facts", () => {
    const snapshot = projectNativeInitialSnapshot(nativeSnapshot());
    expect(snapshot.generation).toBe("9007199254740993");
    expect(snapshot.source).toEqual({
      kind: "live",
      serviceInstanceId: "service-1",
      muxSpaceId: "mux-1",
      muxName: "GUI work",
      connectionEpoch: "1",
    });
    expect(snapshot.workspaces).toEqual([]);
    expect(snapshot.sessions[0].context).toMatchObject({
      project: "coding",
      scope: "cwd",
      scopeFingerprint: "a".repeat(64),
      muxId: "mux-1",
      sessionId: "session-1",
    });
    expect(snapshot.sessions[0].messages.map((message) => message.content)).toEqual([
      "Read the current state",
      "The state is stable.",
    ]);
    expect(snapshot.capabilities.every((capability) => capability.availability === "unavailable")).toBe(true);
  });

  it("installs a complete validated event round from its authoritative snapshots", () => {
    const initial = nativeSnapshot();
    const next = nativeSnapshot();
    next.sessions[0].source.source.cursor = "9007199254741001";
    next.sessions[0].source.source.records.push({ kind: "assistant", text: "A later event." });
    const projected = projectNativeEventRound(initial, {
      connectionEpoch: "1",
      sequence: "1",
      serviceInstanceId: "service-1",
      muxSpaceId: "mux-1",
      members: [{
        memberId: "member-1",
        sessionId: "session-1",
        events: [{
          source: {
            sessionId: "session-1",
            cursor: "9007199254741001",
            kind: "assistant_message",
            text: "A later event.",
            interactionId: null,
          },
          executionId: "execution-1",
        }],
      }],
      sessions: next.sessions,
    });
    expect(projected.sessions[0].cursor).toBe("9007199254741001");
    expect(projected.sessions[0].messages[2]?.content).toBe("A later event.");
  });

  it("projects streaming draft and terminal execution facts without inventing Tasks", () => {
    const streaming = nativeSnapshot();
    streaming.sessions[0].source.source.running = true;
    streaming.sessions[0].source.observation = {
      executionId: "execution-1", status: "running", finalCursor: null,
    };
    streaming.sessions[0].source.draft = "A partial answer";
    streaming.sessions[0].executions.revision = 1;
    streaming.sessions[0].executions.active = {
      executionId: "execution-1",
      status: "running",
      revision: 1,
      interruptRequested: false,
      outcome: null,
    };
    const active = projectNativeInitialSnapshot(streaming);
    expect(active.sessions[0].status).toBe("running");
    expect(active.sessions[0].messages[active.sessions[0].messages.length - 1]).toMatchObject({
      content: "A partial answer", phase: "streaming",
    });
    expect(active.sessions[0].execution).toMatchObject({
      id: "execution-1", status: "running", revision: 1,
    });
    expect(active.sessions[0].run).toBeNull();
    expect(active.capabilities.find((item) => item.name === "tasks")?.availability).toBe("unavailable");

    const completed = structuredClone(streaming);
    completed.sessions[0].source.source.running = false;
    completed.sessions[0].source.source.cursor = "9007199254741001";
    completed.sessions[0].source.source.records.push({ kind: "assistant", text: "A final answer" });
    completed.sessions[0].source.observation = {
      executionId: "execution-1", status: "succeeded", finalCursor: 42,
    };
    completed.sessions[0].source.draft = "";
    completed.sessions[0].executions.revision = 2;
    completed.sessions[0].executions.active = null;
    completed.sessions[0].executions.latestTerminal = {
      executionId: "execution-1",
      status: "succeeded",
      revision: 2,
      interruptRequested: false,
      outcome: { status: "succeeded", errorCode: null, legacyResult: {} },
    };
    const final = projectNativeEventRound(streaming, {
      connectionEpoch: "1",
      sequence: "1",
      serviceInstanceId: "service-1",
      muxSpaceId: "mux-1",
      members: [{
        memberId: "member-1",
        sessionId: "session-1",
        events: [{
          source: {
            sessionId: "session-1",
            cursor: "9007199254741001",
            kind: "assistant_message",
            text: "A final answer",
            interactionId: null,
          },
          executionId: "execution-1",
        }, {
          revision: 2,
          execution: completed.sessions[0].executions.latestTerminal,
        }],
      }],
      sessions: completed.sessions,
    });
    expect(final.sessions[0].status).toBe("idle");
    expect(final.sessions[0].messages[final.sessions[0].messages.length - 1]).toMatchObject({
      content: "A final answer", phase: "complete",
    });
    expect(final.sessions[0].messages.some((message) => message.phase === "streaming")).toBe(false);
    expect(final.sessions[0].execution).toMatchObject({ status: "succeeded", revision: 2 });
  });

  it("rejects a round gap before publishing its replacement snapshot", () => {
    const initial = nativeSnapshot();
    expect(() => projectNativeEventRound(initial, {
      connectionEpoch: "1",
      sequence: "2",
      serviceInstanceId: "service-1",
      muxSpaceId: "mux-1",
      members: [{ memberId: "member-1", sessionId: "session-1", events: [] }],
      sessions: initial.sessions,
    })).toThrow();
  });

  it("rejects membership and service-instance mismatches", () => {
    const wrongMember = nativeSnapshot();
    wrongMember.muxSpace.members[0].session.sessionId = "other";
    expect(() => projectNativeInitialSnapshot(wrongMember)).toThrow();
    const wrongInstance = nativeSnapshot();
    wrongInstance.sessions[0].serviceInstanceId = "service-2";
    expect(() => projectNativeInitialSnapshot(wrongInstance)).toThrow();
  });

  it("updates one member of a two-Session round without changing the other", () => {
    const initial = nativeSnapshot();
    const secondIdentity = {
      ...identity(), continuityId: "continuity-2", sessionId: "session-2",
    };
    const second = structuredClone(initial.sessions[0]);
    second.source.source.identity = secondIdentity;
    second.source.source.title = "Second live session";
    second.source.source.cursor = "11";
    second.source.source.records = [{ kind: "user", text: "Second prompt" }];
    second.executions.identity = secondIdentity;
    initial.muxSpace.members.push({
      memberId: "member-2", session: secondIdentity, title: "Second", position: "2",
    });
    initial.sessions.push(second);
    const next = structuredClone(initial);
    next.sessions[1].source.source.cursor = "12";
    next.sessions[1].source.source.records.push({ kind: "assistant", text: "Second answer" });
    const projected = projectNativeEventRound(initial, {
      connectionEpoch: "1",
      sequence: "1",
      serviceInstanceId: "service-1",
      muxSpaceId: "mux-1",
      members: [{ memberId: "member-1", sessionId: "session-1", events: [] }, {
        memberId: "member-2",
        sessionId: "session-2",
        events: [{
          source: {
            sessionId: "session-2", cursor: "12", kind: "assistant_message",
            text: "Second answer", interactionId: null,
          },
          executionId: null,
        }],
      }],
      sessions: next.sessions,
    });
    expect(projected.sessions).toHaveLength(2);
    expect(projected.sessions[0].messages).toHaveLength(2);
    expect(projected.sessions[1].messages[projected.sessions[1].messages.length - 1].content).toBe("Second answer");
  });

  it("rejects malformed transcript and execution projections", () => {
    const malformedRecord = nativeSnapshot();
    malformedRecord.sessions[0].source.source.records[0] = { kind: "unknown", text: "bad" };
    expect(() => projectNativeInitialSnapshot(malformedRecord)).toThrow();
    const malformedExecution = nativeSnapshot();
    malformedExecution.sessions[0].executions.active = {
      executionId: "execution-1",
      status: "succeeded",
      revision: 1,
      interruptRequested: false,
      outcome: null,
    };
    expect(() => projectNativeInitialSnapshot(malformedExecution)).toThrow();
  });
});

it("projects the pending approvals for the current attachment", () => {
  const snapshot = nativeSnapshot();
  snapshot.sessions[0].pendingApprovals = [{ interactionId: "approval-1", text: "Preview\nreview\n{}" }];
  expect(projectNativeInitialSnapshot(snapshot).sessions[0].pendingApprovals).toEqual([
    { sessionId: "session-1", interactionId: "approval-1", text: "Preview\nreview\n{}", status: "pending" },
  ]);
  snapshot.sessions[0].pendingApprovals.push(snapshot.sessions[0].pendingApprovals[0]);
  expect(() => projectNativeInitialSnapshot(snapshot)).toThrow("duplicate approval");
});

it("sends one explicit decision and fences it when the attachment goes away", async () => {
  nativeEvents.clear();
  vi.mocked(invoke).mockClear();
  const client = createNativeLiveClient();
  const changes = vi.fn();
  client.subscribeSnapshots!(changes);
  const initial = nativeSnapshot();
  initial.sessions[0].pendingApprovals = [{ interactionId: "approval-1", text: "Preview" }];
  const snapshot = client.snapshot();
  await vi.waitFor(() => expect(nativeEvents.has("gui://live-connection-failed")).toBe(true));
  nativeEvents.get("gui://live-initial-snapshot")!({ payload: initial });
  await snapshot;

  let finish!: (receipt: { accepted: boolean }) => void;
  vi.mocked(invoke).mockImplementationOnce(() => new Promise((resolve) => { finish = resolve; }));
  expect(await client.respondInteraction!("other-session", "approval-1", "approve")).toMatchObject({ accepted: false });
  expect(await client.respondInteraction!("session-1", "other-approval", "approve")).toMatchObject({ accepted: false });
  const response = client.respondInteraction!("session-1", "approval-1", "approve");
  expect(changes.mock.lastCall?.[0].sessions[0].pendingApprovals[0].status).toBe("submitting");
  expect(await client.respondInteraction!("session-1", "approval-1", "deny")).toMatchObject({ accepted: false });
  expect(vi.mocked(invoke).mock.calls.filter(([name]) => name === "live_respond_interaction")).toEqual([
    ["live_respond_interaction", { input: {
      sessionId: "session-1", interactionId: "approval-1", outcome: "approve", connectionEpoch: "1",
    } }],
  ]);

  nativeEvents.get("gui://live-connection-state")!({ payload: { state: "disconnected", connectionEpoch: "1" } });
  expect(await client.respondInteraction!("session-1", "approval-1", "cancel")).toMatchObject({ accepted: false });
  const replacement = { ...initial, connectionEpoch: "2", sessions: [{ ...initial.sessions[0], pendingApprovals: [] }] };
  nativeEvents.get("gui://live-initial-snapshot")!({ payload: replacement });
  const publications = changes.mock.calls.length;
  finish({ accepted: false });
  await response;
  expect(changes).toHaveBeenCalledTimes(publications);
  expect(changes.mock.lastCall?.[0].sessions[0].pendingApprovals).toEqual([]);

  const next = { ...initial, connectionEpoch: "3" };
  nativeEvents.get("gui://live-initial-snapshot")!({ payload: next });
  vi.mocked(invoke).mockRejectedValueOnce(new Error("stale attachment"));
  expect(await client.respondInteraction!("session-1", "approval-1", "cancel")).toMatchObject({ accepted: false });
  const pending = () => changes.mock.lastCall?.[0].sessions[0].pendingApprovals;
  expect(pending()[0].status).toBe("unavailable");
  expect(await client.respondInteraction!("session-1", "approval-1", "approve")).toMatchObject({ accepted: false });
  vi.mocked(invoke).mockResolvedValueOnce(null);
  await client.recheckApproval!("session-1", "approval-1");
  expect(pending()[0].status).toBe("unavailable");
  vi.mocked(invoke).mockResolvedValueOnce({ data: { permissions: { pending: [{ id: "approval-1" }] } } });
  await client.recheckApproval!("session-1", "approval-1");
  expect(pending()[0].status).toBe("pending");
  expect(vi.mocked(invoke).mock.calls.filter(([name]) => name === "live_respond_interaction")).toHaveLength(2);
  vi.mocked(invoke).mockResolvedValueOnce({ accepted: false });
  await client.respondInteraction!("session-1", "approval-1", "deny");
  vi.mocked(invoke).mockResolvedValueOnce({ data: { permissions: { pending: [] } } });
  await client.recheckApproval!("session-1", "approval-1");
  expect(pending()).toEqual([]);
  nativeEvents.get("gui://live-initial-snapshot")!({ payload: next });
  expect(pending()).toEqual([]);
});
