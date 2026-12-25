// Fence decisions and explicit recovery reads to one live controller attachment.
import type { ClientSnapshot, ControlReceipt, PendingApproval } from "./model";
import type { SessionOperationPort } from "./sessionOperations";

type Decision = { status: "submitting" | "processed" | "unavailable" | "dismissed" };
const key = (sessionId: string, interactionId: string) => JSON.stringify([sessionId, interactionId]);

function connectionKey(snapshot: ClientSnapshot | null): string {
  const source = snapshot?.source;
  return source?.kind === "live" ? JSON.stringify([source.serviceInstanceId, source.connectionEpoch]) : "";
}

export class ApprovalResponses {
  private readonly decisions = new Map<string, Decision>();
  private attachment = "";
  private current: ClientSnapshot | null = null;

  constructor(
    private readonly publish: (snapshot: ClientSnapshot) => void,
    private readonly sessionOperation: SessionOperationPort,
  ) {}

  project(value: ClientSnapshot): ClientSnapshot {
    const next = connectionKey(value);
    if (this.attachment !== next) this.decisions.clear();
    this.attachment = next;
    this.current = value;
    const active = new Set<string>();
    const sessions = value.sessions.map((session) => {
      if (!session.pendingApprovals?.length) return session;
      const pendingApprovals = session.pendingApprovals.flatMap((approval): PendingApproval[] => {
        const id = key(session.id, approval.interactionId);
        active.add(id);
        const decision = this.decisions.get(id);
        // A delayed event snapshot must not resurrect a confirmed dismissal.
        if (decision?.status === "dismissed") return [];
        return [decision ? { ...approval, status: decision.status } : approval];
      });
      return { ...session, pendingApprovals };
    });
    for (const id of this.decisions.keys()) {
      if (!active.has(id)) this.decisions.delete(id);
    }
    return { ...value, sessions };
  }

  disconnected() {
    this.current = null;
    // A lost receipt must not turn into a fresh prompt on the next poll.
    // Replace each token so late responses cannot settle a recovered card.
    for (const [id, decision] of this.decisions) {
      this.decisions.set(id, { status: decision.status === "submitting" ? "unavailable" : decision.status });
    }
  }

  /** A failed receipt is ambiguous. Only a fresh controller read can unlock it, never replay it. */
  readonly recheck = async (sessionId: string, interactionId: string): Promise<boolean> => {
    const id = key(sessionId, interactionId);
    const decision = this.decisions.get(id);
    const source = this.current?.source;
    if (source?.kind !== "live" || decision?.status !== "unavailable") return false;
    const { serviceInstanceId, connectionEpoch } = source;
    const reply = await this.sessionOperation(
      { sessionId, serviceInstanceId, connectionEpoch }, { action: "permissions", command: "" },
    ).catch(() => null);
    const pending = reply?.data?.permissions?.pending;
    if (!this.current || this.decisions.get(id) !== decision || decision.status !== "unavailable"
      || !Array.isArray(pending) || pending.some((item) => typeof item?.id !== "string")) return false;
    if (pending.some((item) => item.id === interactionId)) this.decisions.delete(id);
    else decision.status = "dismissed";
    this.publish(this.project(this.current));
    return true;
  };

  async respond(
    sessionId: string,
    interactionId: string,
    send: (connectionEpoch: string) => Promise<ControlReceipt>,
  ): Promise<ControlReceipt> {
    const snapshot = this.current;
    const id = key(sessionId, interactionId);
    const approvals = snapshot?.sessions.find((session) => session.id === sessionId)?.pendingApprovals;
    if (snapshot?.source.kind !== "live" || this.decisions.has(id)
      || !approvals?.some((approval) => approval.interactionId === interactionId)) {
      return { accepted: false, reason: "operation_unavailable" };
    }
    const decision: Decision = { status: "submitting" };
    this.decisions.set(id, decision);
    this.publish(this.project(snapshot));
    const receipt = await send(snapshot.source.connectionEpoch)
      .catch(() => ({ accepted: false, reason: "connection_failed" }));
    if (!this.current || this.attachment !== connectionKey(snapshot)
      || (this.decisions.has(id) && this.decisions.get(id) !== decision)) {
      return { accepted: false, reason: "connection_changed" };
    }
    this.markSettled(id, decision, receipt.accepted);
    return receipt;
  }

  private markSettled(id: string, decision: Decision, accepted: boolean) {
    if (this.current && this.decisions.get(id) === decision) {
      decision.status = accepted ? "processed" : "unavailable";
      this.publish(this.project(this.current));
    }
  }
}
