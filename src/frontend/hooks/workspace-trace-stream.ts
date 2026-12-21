import type { TraceEvent } from "@/types/api";

export type TraceStreamResult = "terminal" | "closed" | "unavailable";

export type TraceStream = (
  conversationId: string,
  turnId: string,
  onEvent: (event: TraceEvent) => void,
  signal: AbortSignal,
  afterEventId?: number,
  resume?: boolean,
) => Promise<TraceStreamResult>;

export interface WorkspaceTraceStreamDependencies {
  streamTrace: TraceStream;
  readConversation: (
    conversationId: string,
    resumeActiveTrace?: boolean,
  ) => Promise<boolean>;
  isMounted: () => boolean;
  accountGeneration: () => number;
  isDeleted: (conversationId: string) => boolean;
  isTurnLoading: (conversationId: string, turnId: string) => boolean;
  onEvent: (
    conversationId: string,
    turnId: string,
    event: TraceEvent,
  ) => void;
}

export class WorkspaceTraceStreamLifecycle {
  private readonly controllers = new Map<string, AbortController>();

  constructor(private readonly dependencies: WorkspaceTraceStreamDependencies) {}

  abortAll(): void {
    this.controllers.forEach((controller) => controller.abort());
    this.controllers.clear();
  }

  abortConversation(conversationId: string): void {
    this.controllers.forEach((controller, key) => {
      if (!key.startsWith(`${conversationId}:`)) return;
      controller.abort();
      this.controllers.delete(key);
    });
  }

  start(
    conversationId: string,
    turnId: string,
    afterEventId = 0,
    resume = false,
    reconcileOnError = false,
  ): AbortController {
    const key = `${conversationId}:${turnId}`;
    const epoch = this.dependencies.accountGeneration();
    this.controllers.get(key)?.abort();
    const controller = new AbortController();
    this.controllers.set(key, controller);

    const isCurrent = (): boolean =>
      this.dependencies.isMounted() &&
      !controller.signal.aborted &&
      epoch === this.dependencies.accountGeneration() &&
      !this.dependencies.isDeleted(conversationId);

    const waitBeforeReconnect = (delayMs: number) =>
      new Promise<void>((resolve) => {
        let finished = false;
        const finish = () => {
          if (finished) return;
          finished = true;
          clearTimeout(timer);
          window.removeEventListener("online", finish);
          window.removeEventListener("focus", finish);
          controller.signal.removeEventListener("abort", finish);
          resolve();
        };
        const timer = setTimeout(finish, delayMs);
        window.addEventListener("online", finish, { once: true });
        window.addEventListener("focus", finish, { once: true });
        controller.signal.addEventListener("abort", finish, { once: true });
        if (controller.signal.aborted) finish();
      });

    const reconcileClosedStream = async (
      attempts = 1,
    ): Promise<"finished" | "active" | "aborted"> => {
      for (let attempt = 0; attempt < attempts; attempt += 1) {
        if (!isCurrent()) return "aborted";
        const loaded = await this.dependencies.readConversation(
          conversationId,
          false,
        );
        if (!isCurrent()) return "aborted";
        if (loaded && !this.dependencies.isTurnLoading(conversationId, turnId)) {
          return "finished";
        }
        if (attempt + 1 < attempts) await waitBeforeReconnect((attempt + 1) * 250);
      }
      return "active";
    };

    let lastEventId = afterEventId;
    const runTraceStream = async () => {
      let reconnects = 0;
      while (!controller.signal.aborted && epoch === this.dependencies.accountGeneration()) {
        try {
          const result = await this.dependencies.streamTrace(
            conversationId,
            turnId,
            (event) => {
              lastEventId = Math.max(lastEventId, event.event_id);
              if (isCurrent()) {
                this.dependencies.onEvent(conversationId, turnId, event);
              }
            },
            controller.signal,
            lastEventId,
            resume,
          );

          if (result === "terminal") {
            if (!reconcileOnError) {
              if (epoch === this.dependencies.accountGeneration()) {
                void this.dependencies.readConversation(conversationId, false);
              }
              return;
            }
            const state = await reconcileClosedStream(3);
            if (state !== "active") return;
          } else if (result === "closed" || result === "unavailable") {
            if (!reconcileOnError) {
              if (
                result === "closed" &&
                epoch === this.dependencies.accountGeneration()
              ) {
                void this.dependencies.readConversation(conversationId, false);
              }
              return;
            }
            if ((await reconcileClosedStream()) === "finished") return;
          }
        } catch {
          if (
            !reconcileOnError ||
            controller.signal.aborted ||
            epoch !== this.dependencies.accountGeneration()
          ) {
            return;
          }
          if ((await reconcileClosedStream()) === "finished") return;
        }

        if (
          !reconcileOnError ||
          controller.signal.aborted ||
          epoch !== this.dependencies.accountGeneration()
        ) {
          return;
        }
        reconnects += 1;
        await waitBeforeReconnect(
          Math.min(250 * 2 ** Math.min(reconnects - 1, 6), 15_000),
        );
      }
    };

    void runTraceStream().finally(() => {
      if (this.controllers.get(key) === controller) this.controllers.delete(key);
    });
    return controller;
  }
}
