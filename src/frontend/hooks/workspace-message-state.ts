import type { QueryResponse, TraceEvent } from "@/types/api";

export interface WorkspaceMessage {
  id: string;
  turnId?: string;
  serverTurnId?: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  status?: QueryResponse["status"] | "RUNNING";
  queryResponse?: QueryResponse;
  traceEvents?: TraceEvent[];
  isLoading?: boolean;
}

export type WorkspaceNotificationKind = "result" | "clarification" | "approval" | "error";

export interface WorkspaceNotification {
  id: string;
  conversationId: string;
  turnId: string;
  kind: WorkspaceNotificationKind;
  approvalId?: string;
}

export type ResultTabType = "answer" | "table" | "chart" | "sql" | "trace";

export const isWaiting = (status: string | undefined): boolean =>
  status === "PENDING_APPROVAL" || status === "PROCESSING_APPROVAL";

export const responseContent = (response: QueryResponse): string =>
  response.final_answer ||
  response.clarification_question ||
  response.refusal_reason ||
  response.error ||
  "";

export const notificationKind = (
  response: QueryResponse,
): WorkspaceNotificationKind | null => {
  if (response.status === "CLARIFICATION_REQUIRED") return "clarification";
  if (response.status === "PENDING_APPROVAL") {
    return response.approval?.approval_id ? "approval" : null;
  }
  if (["ERROR", "SECURITY_BLOCKED", "EXPIRED"].includes(response.status)) {
    return "error";
  }
  if (["COMPLETED", "SUCCESS", "PARTIAL"].includes(response.status)) {
    return "result";
  }
  if (
    response.status === "CANCELLED" &&
    (response.is_partial ||
      response.artifacts?.some((artifact) => artifact.status === "SUCCESS"))
  ) {
    return "result";
  }
  return null;
};

export const mergeTraceEvents = (
  ...groups: Array<TraceEvent[] | undefined>
): TraceEvent[] => {
  const events = new Map<number, TraceEvent>();
  groups.forEach((group) =>
    group?.forEach((event) => events.set(event.event_id, event)),
  );
  return Array.from(events.values()).sort(
    (left, right) => left.event_id - right.event_id,
  );
};

export const approvalId = (
  response?: QueryResponse,
): string | null | undefined =>
  response?.approval?.approval_id || response?.approval_id;

export const approvalAdvanced = (
  message: WorkspaceMessage | undefined,
  requestedId: string,
): boolean =>
  Boolean(
    message?.queryResponse &&
      ((message.status && !isWaiting(message.status)) ||
        (approvalId(message.queryResponse) &&
          approvalId(message.queryResponse) !== requestedId)),
  );

export const isStaleApproval = (
  existing: WorkspaceMessage,
  incoming: WorkspaceMessage,
  retiredApprovalIds?: ReadonlySet<string>,
): boolean => {
  if (incoming.isLoading) return Boolean(existing.status && !existing.isLoading);
  if (!incoming.status || !isWaiting(incoming.status)) return false;
  const previousId = approvalId(existing.queryResponse);
  const nextId = approvalId(incoming.queryResponse);
  return Boolean(
    (existing.status && !isWaiting(existing.status) && !existing.isLoading) ||
      (nextId && retiredApprovalIds?.has(nextId)) ||
      (existing.status === "PROCESSING_APPROVAL" &&
        incoming.status === "PENDING_APPROVAL" &&
        previousId === nextId),
  );
};

export const mergeExistingMessage = (
  existing: WorkspaceMessage,
  incoming: WorkspaceMessage,
  retiredApprovalIds?: ReadonlySet<string>,
): { message: WorkspaceMessage; accepted: boolean } => {
  if (isStaleApproval(existing, incoming, retiredApprovalIds)) {
    return { message: existing, accepted: false };
  }
  return {
    message: {
      ...incoming,
      traceEvents: mergeTraceEvents(existing.traceEvents, incoming.traceEvents),
    },
    accepted: true,
  };
};
