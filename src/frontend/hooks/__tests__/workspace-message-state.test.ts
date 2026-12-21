import { describe, expect, it } from "vitest";
import type { QueryResponse, TraceEvent } from "@/types/api";
import type { WorkspaceMessage } from "../workspace-message-state";
import {
  approvalAdvanced,
  isStaleApproval,
  mergeExistingMessage,
  mergeTraceEvents,
  notificationKind,
  responseContent,
} from "../workspace-message-state";

const response = (
  status: QueryResponse["status"],
  overrides: Partial<QueryResponse> = {},
): QueryResponse => ({
  session_id: "conversation",
  turn_id: "turn",
  status,
  question: "question",
  ...overrides,
});

const message = (overrides: Partial<WorkspaceMessage> = {}): WorkspaceMessage => ({
  id: "assistant-turn",
  turnId: "turn",
  role: "assistant",
  content: "answer",
  timestamp: "12:00",
  ...overrides,
});

const traceEvent = (event_id: number, messageText: string): TraceEvent => ({
  event_id,
  stage: "query",
  status: "completed",
  message: messageText,
  created_at: "2030-01-01T00:00:00Z",
});

describe("workspace message state", () => {
  it.each([
    ["CLARIFICATION_REQUIRED", "clarification"],
    ["ERROR", "error"],
    ["SECURITY_BLOCKED", "error"],
    ["EXPIRED", "error"],
    ["COMPLETED", "result"],
    ["SUCCESS", "result"],
    ["PARTIAL", "result"],
  ] as const)("classifies %s responses", (status, expected) => {
    expect(notificationKind(response(status))).toBe(expected);
  });

  it("requires an approval id and only reports cancelled turns with partial output", () => {
    expect(notificationKind(response("PENDING_APPROVAL"))).toBeNull();
    expect(
      notificationKind(
        response("PENDING_APPROVAL", {
          approval: {
            session_id: "conversation",
            turn_id: "turn",
            approval_id: "approval",
            task_id: "task",
            sql_preview: "SELECT 1",
            expires_at: "2030-01-01T00:00:00Z",
          },
        }),
      ),
    ).toBe("approval");
    expect(notificationKind(response("CANCELLED"))).toBeNull();
    expect(notificationKind(response("CANCELLED", { is_partial: true }))).toBe(
      "result",
    );
  });

  it("selects the first available response text and preserves empty fallback", () => {
    expect(
      responseContent(
        response("ERROR", {
          final_answer: "",
          clarification_question: "clarify",
          refusal_reason: "refused",
          error: "failed",
        }),
      ),
    ).toBe("clarify");
    expect(responseContent(response("ERROR"))).toBe("");
  });

  it("deduplicates trace ids with the latest event winning and sorts by id", () => {
    const merged = mergeTraceEvents(
      [traceEvent(4, "old four"), traceEvent(2, "two")],
      undefined,
      [traceEvent(4, "new four"), traceEvent(1, "one")],
    );

    expect(merged.map(({ event_id }) => event_id)).toEqual([1, 2, 4]);
    expect(merged.find(({ event_id }) => event_id === 4)?.message).toBe("new four");
  });

  it("keeps terminal messages and retired approvals when stale waiting snapshots arrive", () => {
    const terminal = message({
      status: "COMPLETED",
      queryResponse: response("COMPLETED"),
    });
    const staleWaiting = message({
      status: "PENDING_APPROVAL",
      queryResponse: response("PENDING_APPROVAL", { approval_id: "retired" }),
    });

    expect(isStaleApproval(terminal, staleWaiting)).toBe(true);
    expect(isStaleApproval(message(), staleWaiting, new Set(["retired"]))).toBe(
      true,
    );
    expect(mergeExistingMessage(terminal, staleWaiting).message).toBe(terminal);
  });

  it("accepts a new approval after processing while rejecting the same stale approval", () => {
    const processing = message({
      status: "PROCESSING_APPROVAL",
      queryResponse: response("PROCESSING_APPROVAL", { approval_id: "approval-a" }),
    });
    const sameApproval = message({
      status: "PENDING_APPROVAL",
      queryResponse: response("PENDING_APPROVAL", { approval_id: "approval-a" }),
    });
    const nextApproval = message({
      status: "PENDING_APPROVAL",
      queryResponse: response("PENDING_APPROVAL", { approval_id: "approval-b" }),
    });

    expect(isStaleApproval(processing, sameApproval)).toBe(true);
    expect(isStaleApproval(processing, nextApproval)).toBe(false);
    expect(
      approvalAdvanced(
        message({
          status: "PROCESSING_APPROVAL",
          queryResponse: response("PROCESSING_APPROVAL", {
            approval_id: "approval-b",
          }),
        }),
        "approval-a",
      ),
    ).toBe(true);
  });

  it("merges accepted message traces without losing incoming message data", () => {
    const existing = message({ traceEvents: [traceEvent(2, "old two")] });
    const incoming = message({
      content: "refreshed",
      traceEvents: [traceEvent(1, "one"), traceEvent(2, "new two")],
    });

    expect(mergeExistingMessage(existing, incoming)).toEqual({
      accepted: true,
      message: {
        ...incoming,
        traceEvents: [traceEvent(1, "one"), traceEvent(2, "new two")],
      },
    });
  });
});
