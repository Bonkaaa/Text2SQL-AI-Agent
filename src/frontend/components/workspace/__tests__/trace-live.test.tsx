import React from "react";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { LanguageProvider } from "@/context/LanguageContext";
import { QueryResponse, TraceEvent } from "@/types/api";
import { MessageItem } from "../MessageItem";
import { TurnResult } from "../TurnResult";
import { TraceView } from "../views/TraceView";

const event: TraceEvent = {
  event_id: 3,
  stage: "sql_attempt",
  status: "retrying",
  message: "Agent is preparing another attempt.",
  task_id: "task_1",
  task_description: "Compare annual revenue",
  attempt: 2,
  max_attempts: 4,
  created_at: "2026-11-18T00:00:00Z",
};

describe("turn trace", () => {
  it("shows the pipeline retry count in the live timeline", () => {
    render(
      <LanguageProvider initialLocale="en">
        <TraceView events={[event]} isLive />
      </LanguageProvider>,
    );

    expect(screen.getByText("SQL attempt")).toBeInTheDocument();
    expect(screen.getAllByText("Retrying")).toHaveLength(2);
    expect(screen.getByText("2/4")).toBeInTheDocument();
    expect(screen.getByText("Compare annual revenue")).toBeInTheDocument();
  });

  it("places the saved trace beside table, chart, and SQL details", async () => {
    const response: QueryResponse = {
      session_id: "conversation-1",
      turn_id: "turn-1",
      status: "COMPLETED",
      question: "Compare annual revenue",
      trace_events: [event],
    };
    render(
      <LanguageProvider initialLocale="en">
        <TurnResult response={response} />
      </LanguageProvider>,
    );

    fireEvent.click(screen.getByText("View details"));
    fireEvent.click(await screen.findByRole("tab", { name: "Trace" }));
    expect(screen.getByText("2/4")).toBeInTheDocument();
  });

  it("keeps a trace available on clarification responses without tasks", async () => {
    const response: QueryResponse = {
      session_id: "conversation-1",
      turn_id: "turn-1",
      status: "CLARIFICATION_REQUIRED",
      question: "Compare annual revenue",
      clarification_question: "Which years should I compare?",
      trace_events: [event],
    };
    render(
      <LanguageProvider initialLocale="en">
        <MessageItem
          message={{
            id: "assistant-turn-1",
            turnId: "turn-1",
            role: "assistant",
            content: "Which years should I compare?",
            timestamp: "",
            status: "CLARIFICATION_REQUIRED",
            queryResponse: response,
          }}
        />
      </LanguageProvider>,
    );

    fireEvent.click(screen.getByText("View details"));
    expect(await screen.findByRole("tab", { name: "Trace" })).toBeInTheDocument();
  });

  it("shows approval execution as running on the live task", () => {
    const approvalEvent: TraceEvent = {
      ...event,
      event_id: 4,
      stage: "approval_execution",
      status: "running",
      message: "Executing the approved query.",
    };
    const response: QueryResponse = {
      session_id: "conversation-1",
      turn_id: "turn-1",
      status: "PROCESSING_APPROVAL",
      question: "Compare annual revenue",
      tasks: [{ task_id: "task_1", description: "Compare annual revenue", status: "BLOCKED_HITL" }],
    };
    render(
      <LanguageProvider initialLocale="en">
        <TraceView response={response} events={[event, approvalEvent]} isLive />
      </LanguageProvider>,
    );

    const taskSummary = screen.getByText("Compare annual revenue").closest("summary");
    expect(taskSummary).not.toBeNull();
    expect(within(taskSummary as HTMLElement).getByText("Running")).toBeInTheDocument();
  });

  it("summarizes successful retries and keeps their attempt details collapsed", () => {
    const retriedEvents: TraceEvent[] = [
      { ...event, event_id: 1, status: "failed", stage: "sql_attempt", attempt: 1, message: "First attempt failed." },
      { ...event, event_id: 2, status: "completed", stage: "sql_attempt", attempt: 2, message: "Second attempt succeeded." },
    ];
    const response: QueryResponse = {
      session_id: "conversation-1",
      turn_id: "turn-1",
      status: "COMPLETED",
      question: "Compare annual revenue",
      tasks: [{ task_id: "task_1", description: "Compare annual revenue", status: "COMPLETED" }],
    };
    render(
      <LanguageProvider initialLocale="en">
        <TraceView response={response} events={retriedEvents} />
      </LanguageProvider>,
    );

    const taskSummary = screen.getByText("Compare annual revenue").closest("summary");
    expect(taskSummary).not.toBeNull();
    expect(taskSummary?.parentElement).not.toHaveAttribute("open");
    expect(screen.getByText("Self-corrected ×1")).toBeInTheDocument();
    expect(screen.getByText("1/4")).toBeInTheDocument();
    expect(screen.getByText("2/4")).toBeInTheDocument();
  });
});
