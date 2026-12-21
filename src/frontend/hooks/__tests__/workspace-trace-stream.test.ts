import { afterEach, describe, expect, it, vi } from "vitest";
import type { TraceEvent } from "@/types/api";
import {
  WorkspaceTraceStreamLifecycle,
  type TraceStream,
} from "../workspace-trace-stream";

afterEach(() => {
  vi.restoreAllMocks();
});

const traceEvent: TraceEvent = {
  event_id: 9,
  stage: "query",
  status: "completed",
  message: "finished",
  created_at: "2030-01-01T00:00:00Z",
};

describe("workspace trace stream lifecycle", () => {
  it("replaces duplicate turn streams and aborts only the requested conversation", () => {
    const signals: AbortSignal[] = [];
    const lifecycle = new WorkspaceTraceStreamLifecycle({
      streamTrace: ((
        _conversationId,
        _turnId,
        _onEvent,
        signal,
      ) => new Promise((resolve) => {
        signals.push(signal);
        signal.addEventListener("abort", () => resolve("unavailable"), {
          once: true,
        });
      })) as TraceStream,
      readConversation: async () => false,
      isMounted: () => true,
      accountGeneration: () => 0,
      isDeleted: () => false,
      isTurnLoading: () => true,
      onEvent: () => undefined,
    });

    const first = lifecycle.start("conversation-a", "turn-1");
    const replacement = lifecycle.start("conversation-a", "turn-1");
    const otherConversation = lifecycle.start("conversation-b", "turn-1");

    expect(first.signal.aborted).toBe(true);
    expect(replacement.signal.aborted).toBe(false);
    expect(otherConversation.signal.aborted).toBe(false);

    lifecycle.abortConversation("conversation-a");
    expect(replacement.signal.aborted).toBe(true);
    expect(otherConversation.signal.aborted).toBe(false);

    lifecycle.abortAll();
    expect(otherConversation.signal.aborted).toBe(true);
    expect(signals).toHaveLength(3);
  });

  it.each([
    ["terminal", 1],
    ["closed", 1],
    ["unavailable", 0],
    ["error", 0],
  ] as const)(
    "keeps the %s result on the non-reconciling path",
    async (outcome, expectedReads) => {
      let streamCalls = 0;
      let reads = 0;
      const lifecycle = new WorkspaceTraceStreamLifecycle({
        streamTrace: async () => {
          streamCalls += 1;
          if (outcome === "error") throw new Error("stream failed");
          return outcome;
        },
        readConversation: async () => {
          reads += 1;
          return false;
        },
        isMounted: () => true,
        accountGeneration: () => 0,
        isDeleted: () => false,
        isTurnLoading: () => true,
        onEvent: () => undefined,
      });

      lifecycle.start("conversation", "turn");
      await vi.waitFor(() => expect(streamCalls).toBe(1));
      await Promise.resolve();
      await Promise.resolve();

      expect(reads).toBe(expectedReads);
      expect(streamCalls).toBe(1);
    },
  );

  it.each(["online", "focus"] as const)(
    "resumes from the last event id after a %s wake-up",
    async (wakeEvent) => {
      const streamCalls: Array<{
        afterEventId: number;
        resume: boolean;
      }> = [];
      let reads = 0;
      const streamTrace: TraceStream = async (
        _conversationId,
        _turnId,
        onEvent,
        _signal,
        afterEventId = 0,
        resume = false,
      ) => {
        streamCalls.push({ afterEventId, resume });
        if (streamCalls.length === 1) {
          onEvent(traceEvent);
          return "closed";
        }
        return "terminal";
      };
      const addEventListener = vi.spyOn(window, "addEventListener");
      const lifecycle = new WorkspaceTraceStreamLifecycle({
        streamTrace,
        readConversation: async () => ++reads > 1,
        isMounted: () => true,
        accountGeneration: () => 0,
        isDeleted: () => false,
        isTurnLoading: () => false,
        onEvent: vi.fn(),
      });

      lifecycle.start("conversation", "turn", 4, true, true);
      await vi.waitFor(() => expect(reads).toBe(1));
      await vi.waitFor(() =>
        expect(
          addEventListener.mock.calls.some(([name]) => name === wakeEvent),
        ).toBe(true),
      );

      window.dispatchEvent(new Event(wakeEvent));
      await vi.waitFor(() => expect(streamCalls).toHaveLength(2));
      await vi.waitFor(() => expect(reads).toBe(2));

      expect(streamCalls).toEqual([
        { afterEventId: 4, resume: true },
        { afterEventId: 9, resume: true },
      ]);
    },
  );

  it("drops late events from an obsolete account generation", () => {
    let generation = 0;
    let deliver: ((event: TraceEvent) => void) | undefined;
    let finish: ((result: "unavailable") => void) | undefined;
    const onEvent = vi.fn();
    const lifecycle = new WorkspaceTraceStreamLifecycle({
      streamTrace: (
        _conversationId,
        _turnId,
        onTraceEvent,
        signal,
      ) => new Promise((resolve) => {
        deliver = onTraceEvent;
        finish = resolve;
        signal.addEventListener("abort", () => resolve("unavailable"), {
          once: true,
        });
      }),
      readConversation: async () => false,
      isMounted: () => true,
      accountGeneration: () => generation,
      isDeleted: () => false,
      isTurnLoading: () => false,
      onEvent,
    });

    const controller = lifecycle.start("conversation", "turn");
    generation += 1;
    deliver?.(traceEvent);

    expect(onEvent).not.toHaveBeenCalled();
    controller.abort();
    finish?.("unavailable");
  });

  it("removes wake listeners when an active reconnect wait is aborted", async () => {
    let streamCalls = 0;
    const addEventListener = vi.spyOn(window, "addEventListener");
    const removeEventListener = vi.spyOn(window, "removeEventListener");
    const lifecycle = new WorkspaceTraceStreamLifecycle({
      streamTrace: async () => {
        streamCalls += 1;
        return "closed";
      },
      readConversation: async () => false,
      isMounted: () => true,
      accountGeneration: () => 0,
      isDeleted: () => false,
      isTurnLoading: () => true,
      onEvent: () => undefined,
    });

    const controller = lifecycle.start("conversation", "turn", 0, false, true);
    await vi.waitFor(() => {
      expect(
        addEventListener.mock.calls.some(([name]) => name === "online"),
      ).toBe(true);
      expect(
        addEventListener.mock.calls.some(([name]) => name === "focus"),
      ).toBe(true);
    });
    const onlineListener = addEventListener.mock.calls.find(
      ([name]) => name === "online",
    )?.[1];
    const focusListener = addEventListener.mock.calls.find(
      ([name]) => name === "focus",
    )?.[1];

    lifecycle.abortAll();
    await vi.waitFor(() => {
      expect(
        removeEventListener.mock.calls.some(
          ([name, listener]) => name === "online" && listener === onlineListener,
        ),
      ).toBe(true);
      expect(
        removeEventListener.mock.calls.some(
          ([name, listener]) => name === "focus" && listener === focusListener,
        ),
      ).toBe(true);
    });

    expect(controller.signal.aborted).toBe(true);
    expect(streamCalls).toBe(1);
  });
});
