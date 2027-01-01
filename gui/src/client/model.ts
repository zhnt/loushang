import type { ReadWorkspacePreview } from "./workspacePreview";
import type { ExecutionGoalProgressV1, InteractiveGoalCommandV1, InteractiveGoalRecoveryV1, InteractiveGoalReviewSubmissionV1, InteractiveGoalReviewV1, InteractiveGoalViewV1, UserChoicePromptV1 } from "../../contracts/generated/bridge";

export type ConnectionState =
  | "fixture-offline"
  | "connected"
  | "disconnected"
  | "resync-required";

export type SessionStatus =
  | "idle"
  | "running"
  | "waiting"
  | "interrupted"
  | "failed";

export type MessagePhase =
  | "sent"
  | "streaming"
  | "complete"
  | "interrupted"
  | "failed";

export type RunStatus = "running" | "waiting" | "completed" | "failed" | "interrupted";
export type TaskStatus = "pending" | "running" | "completed" | "failed" | "cancelled";
export type ActivityStatus = "running" | "completed" | "failed" | "waiting";
export type AgentRunStatus = "pending" | "running" | "completed" | "failed" | "interrupted";

export interface VersionControlSummary {
  readonly kind: "git" | "svn";
  readonly label: string;
  readonly revision: string;
}

export interface WorkspaceSummary {
  readonly id: string;
  readonly title: string;
  readonly rootLabel: string;
  readonly vcs: VersionControlSummary | null;
}

export interface ContextIdentity {
  readonly continuityId?: string;
  readonly project: string;
  readonly rootLabel: string;
  readonly scope?: "cwd" | "user_home";
  readonly scopeFingerprint?: string;
  readonly applicationId: string;
  readonly muxId: string;
  readonly memberId: string;
  readonly sessionId: string;
  readonly source: "fixture" | "live";
}

export interface ConversationMessage {
  readonly id: string;
  readonly role: "user" | "assistant" | "status";
  readonly content: string;
  readonly phase: MessagePhase;
  readonly systemNotice?: "resumesRuntime" | "interrupted" | "responseFailed";
  readonly resourceIds?: readonly string[];
  readonly submissionId?: string;
}

export interface ExecutionProjection {
  readonly id: string;
  readonly errorCode?: string;
  readonly status: "accepted" | "running" | "succeeded" | "failed" | "interrupted";
  readonly revision: number;
  readonly interruptRequested: boolean;
  readonly sourceStatus: "running" | "succeeded" | "failed" | "interrupted" | null;
  readonly finalCursor: number | null;
  readonly truncated: boolean;
}

export interface ActivityProjection {
  readonly id: string;
  readonly taskId: string;
  readonly kind: "plan" | "read" | "command" | "tool" | "wait" | "result";
  readonly label: string;
  readonly detail?: string;
  readonly status: ActivityStatus;
  readonly durationLabel?: string;
}

export interface TaskProjection {
  readonly id: string;
  readonly title: string;
  readonly status: TaskStatus;
  readonly activityIds: readonly string[];
  readonly assignedAgentRunIds: readonly string[];
}

export interface AgentRunProjection {
  readonly id: string;
  readonly label: string;
  readonly role: "root" | "subagent";
  readonly status: AgentRunStatus;
  readonly taskIds: readonly string[];
  readonly parentAgentRunId?: string;
  readonly summary?: string;
}

export interface RunProjection {
  readonly id: string;
  readonly title: string;
  readonly status: RunStatus;
  readonly currentTaskId: string | null;
  readonly tasks: readonly TaskProjection[];
  readonly activities: readonly ActivityProjection[];
  readonly agentRuns: readonly AgentRunProjection[];
}

export type DocumentKind = "markdown" | "text" | "diff";

export interface ReadonlyDocument {
  readonly id: string;
  readonly title: string;
  readonly kind: DocumentKind;
  readonly sourceLabel: string;
  readonly revision: string;
  readonly content: string;
}

export interface FileChangeProjection {
  readonly id: string;
  readonly path: string;
  readonly status: "added" | "modified" | "deleted" | "renamed";
  readonly additions: number;
  readonly deletions: number;
  readonly documentId: string;
}

export interface ChangeSetProjection {
  readonly id: string;
  readonly title: string;
  readonly scopeLabel: string;
  readonly revision: string;
  readonly additions: number;
  readonly deletions: number;
  readonly files: readonly FileChangeProjection[];
}

export type ApprovalScopeChoice = "allow_session" | "allow_project" | "allow_user";
export type InteractionOutcome = "approve" | "deny" | "cancel" | ApprovalScopeChoice;

export interface PendingApproval {
  readonly sessionId: string;
  readonly interactionId: string;
  readonly text: string;
  readonly status: "pending" | "submitting" | "processed" | "unavailable";
}

export interface SessionSnapshot {
  readonly id: string;
  readonly workspaceId: string;
  readonly title: string;
  readonly status: SessionStatus;
  readonly cursor: string;
  readonly context: ContextIdentity;
  readonly messages: readonly ConversationMessage[];
  readonly execution?: ExecutionProjection | null;
  readonly latestTerminalExecution?: ExecutionProjection | null;
  readonly supportsGoalProgress?: true;
  readonly supportsGoalStart?: true;
  readonly supportsInteractiveGoal?: true;
  readonly supportsInteractiveGoalCommands?: true;
  readonly supportsInteractiveGoalRecovery?: true;
  readonly pendingApprovals?: readonly PendingApproval[];
  readonly userChoice?: UserChoicePromptV1;
  readonly documents: readonly ReadonlyDocument[];
  readonly run: RunProjection | null;
  readonly changeSet: ChangeSetProjection | null;
}

export interface CapabilitySummary {
  readonly name: "workspace" | "changes" | "artifacts" | "tasks" | "agents";
  readonly version: string | null;
  readonly availability: "fixture" | "live" | "unavailable";
}

export interface InteractiveGoalScope {
  readonly sessionId: string;
  readonly serviceInstanceId: string;
  readonly connectionEpoch: string;
}

export type ClientSource =
  | { readonly kind: "fixture"; readonly label: string }
  | { readonly kind: "disconnected"; readonly label: string }
  | {
      readonly kind: "live";
      readonly connectionId?: string;
      readonly serviceInstanceId: string;
      readonly muxSpaceId: string;
      readonly muxName?: string;
      readonly connectionEpoch: string;
    };

export interface ClientSnapshot {
  readonly generation: string;
  readonly connection: ConnectionState;
  readonly source: ClientSource;
  readonly capabilities: readonly CapabilitySummary[];
  readonly workspaces: readonly WorkspaceSummary[];
  readonly sessions: readonly SessionSnapshot[];
  readonly recentSessionIds: readonly string[];
  readonly selectedSessionId: string;
}

interface EventEnvelope {
  readonly id: string;
  readonly generation: string;
  readonly sessionId: string;
  readonly cursor: string;
}

export type ClientEvent =
  | (EventEnvelope & {
      readonly type: "execution.accepted";
      readonly submissionId: string;
      readonly userMessage: ConversationMessage;
      readonly assistantMessage: ConversationMessage;
      readonly run: RunProjection | null;
    })
  | (EventEnvelope & {
      readonly type: "output.delta";
      readonly messageId: string;
      readonly delta: string;
    })
  | (EventEnvelope & {
      readonly type: "document.available";
      readonly document: ReadonlyDocument;
    })
  | (EventEnvelope & {
      readonly type: "run.activity.appended";
      readonly runId: string;
      readonly activity: ActivityProjection;
    })
  | (EventEnvelope & {
      readonly type: "run.tasks.updated";
      readonly runId: string;
      readonly updates: readonly {
        readonly taskId: string;
        readonly status: TaskStatus;
      }[];
      readonly currentTaskId: string | null;
    })
  | (EventEnvelope & {
      readonly type: "run.agent.updated";
      readonly runId: string;
      readonly agentRunId: string;
      readonly status: AgentRunStatus;
      readonly summary?: string;
    })
  | (EventEnvelope & {
      readonly type: "execution.completed";
      readonly messageId: string;
    })
  | (EventEnvelope & {
      readonly type: "execution.interrupted";
      readonly messageId: string;
      readonly reason: string;
    });

export interface SubmitTextInput {
  readonly resourceRefs?: readonly import("../../contracts/generated/bridge").ResourceRefV1[];
  readonly sessionId: string;
  readonly submissionId: string;
  readonly text: string;
}

export interface SubmitReceipt {
  readonly submissionId: string;
  readonly accepted: boolean;
  readonly executionId?: string;
  readonly reason?: string;
}

export interface ControlReceipt {
  readonly accepted: boolean;
  readonly reason?: string;
}

export interface ModelChoice {
  readonly id: string;
  readonly provider: string;
  readonly endpointId: string;
  readonly modelId: string;
  readonly label: string;
  readonly supportsThinking: boolean;
}

export const thinkingLevels = ["off", "minimal", "low", "medium", "high", "xhigh", "max"] as const;
export type ThinkingLevel = (typeof thinkingLevels)[number];

export interface SessionModels {
  readonly currentId: string | null;
  readonly models: readonly ModelChoice[];
  readonly thinking?: {
    readonly currentLevel: ThinkingLevel | null;
    readonly availableLevels: readonly ThinkingLevel[];
  };
}

export interface CreateSessionInput {
  readonly compositionSet?: string;
  readonly sourceSessionId?: string;
  readonly continuityId?: string;
  readonly title: string;
}

export type CreateSessionReceipt =
  | { readonly sessionId: string }
  | { readonly rejected: true };

export interface DraftBinding {
  readonly client: HarnessClientUiPort;
  readonly sessionId?: string;
  readonly show: (sessionId?: string) => boolean;
  readonly refresh?: () => Promise<void>;
}

export interface PlaybackStep {
  readonly label: string;
  readonly remaining: number;
}

export interface HarnessClientUiPort {
  snapshot(): Promise<ClientSnapshot>;
  subscribe(listener: (event: ClientEvent) => void): () => void;
  subscribeSnapshots?(listener: (snapshot: ClientSnapshot) => void): () => void;
  subscribeConnection?(listener: (connection: "disconnected" | "resync-required") => void): () => void;
  requestResync?(): Promise<void>;
  previewWorkspace?: ReadWorkspacePreview;
  locateWorkspace?: (scope: import("./workspacePreview").WorkspacePreviewScope) => Promise<string>;
  sessionOperation?: import("./sessionOperations").SessionOperationPort;
  sessionResource?(sessionId: string, query: import("../../contracts/generated/bridge").SessionResourceQueryV1):
    Promise<import("../../contracts/generated/bridge").SessionResourceResultV1>;
  pickClientDirectory?: import("./sessionResources").DirectoryPicker;
  referenceClientDirectory?(sessionId: string, grantId: string): Promise<import("../../contracts/generated/bridge").SessionResourceResultV1>;
  revokeClientDirectory?(id: string): Promise<boolean>;
  submitText(input: SubmitTextInput): Promise<SubmitReceipt>;
  findSubmission?(sessionId: string, submissionId: string, serviceInstanceId: string): Promise<SubmitReceipt>;
  interrupt(sessionId: string): Promise<ControlReceipt>;
  recheckApproval?(sessionId: string, interactionId: string): Promise<boolean>;
  respondInteraction?(sessionId: string, interactionId: string, outcome: InteractionOutcome): Promise<ControlReceipt>;
  createSession?(input: CreateSessionInput): Promise<CreateSessionReceipt>;
  startGoal?(input: Omit<SubmitTextInput, "text">, expectedInstanceId?: string): Promise<SubmitReceipt>;
  createInteractiveGoal?(input: InteractiveGoalScope & { readonly goalTarget: string }): Promise<InteractiveGoalViewV1 | null>;
  controlInteractiveGoal?(input: InteractiveGoalScope & InteractiveGoalCommandV1): Promise<InteractiveGoalViewV1 | null>;
  interactiveGoalRecovery?(input: InteractiveGoalScope): Promise<InteractiveGoalRecoveryV1 | null>;
  interactiveGoalReview?(input: InteractiveGoalScope & { readonly goalId: string }): Promise<InteractiveGoalReviewV1 | null>;
  submitInteractiveGoalReview?(input: InteractiveGoalScope & InteractiveGoalReviewSubmissionV1): Promise<InteractiveGoalViewV1 | null>;
  interactiveGoalStatus?(input: InteractiveGoalScope): Promise<InteractiveGoalViewV1 | null>;
  goalProgress?(sessionId: string, executionId: string): Promise<ExecutionGoalProgressV1 | null>;
  sessionModels?(sessionId: string): Promise<SessionModels>;
  selectModel?(sessionId: string, modelId: string, thinkingLevel?: ThinkingLevel): Promise<SessionModels>;
}

export interface FixturePlaybackPort extends HarnessClientUiPort {
  advanceFixture(): Promise<PlaybackStep | null>;
  remainingFixtureSteps(): number;
}
