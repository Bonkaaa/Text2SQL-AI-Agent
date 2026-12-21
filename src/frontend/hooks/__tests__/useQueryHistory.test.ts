import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as apiClient from "@/lib/api-client";
import { QueryHistoryItem, QueryHistoryResponse } from "@/types/api";
import { useQueryHistory } from "../useQueryHistory";

function historyItem(id: string): QueryHistoryItem {
  return {
    id,
    source: "chat",
    question: id,
    status: "SUCCESS",
    timestamp: "2025-02-03T10:30:00Z",
  };
}

function response(items: QueryHistoryItem[], total: number): QueryHistoryResponse {
  return {
    items,
    total,
    offset: 0,
    limit: 100,
    counts: { SUCCESS: total, PARTIAL: 0, BLOCKED: 0, ERROR: 0, PENDING: 0 },
  };
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((complete) => {
    resolve = complete;
  });
  return { promise, resolve };
}

describe("useQueryHistory account isolation", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("aborts prior-account pagination and ignores its late response after switching accounts", async () => {
    const oldPage = deferred<QueryHistoryResponse>();
    const newAccount = deferred<QueryHistoryResponse>();
    const fetch = vi
      .spyOn(apiClient, "fetchQueryHistory")
      .mockResolvedValueOnce(response([historyItem("account-1-first")], 2))
      .mockReturnValueOnce(oldPage.promise)
      .mockReturnValueOnce(newAccount.promise);

    const { result, rerender } = renderHook(
      ({ accountId }: { accountId: string }) =>
        useQueryHistory("", "ALL", { sessionKey: accountId }),
      { initialProps: { accountId: "account-1" } }
    );

    await waitFor(() =>
      expect(result.current.historyItems.map((item) => item.id)).toEqual([
        "account-1-first",
      ])
    );
    act(() => {
      void result.current.loadMore();
    });
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
    const oldPageSignal = fetch.mock.calls[1][1];

    rerender({ accountId: "account-2" });
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3));
    expect(oldPageSignal?.aborted).toBe(true);
    expect(result.current.historyItems).toEqual([]);

    await act(async () => {
      oldPage.resolve(response([historyItem("account-1-second")], 2));
      await oldPage.promise;
    });
    expect(result.current.historyItems).toEqual([]);

    await act(async () => {
      newAccount.resolve(response([historyItem("account-2-only")], 1));
      await newAccount.promise;
    });
    await waitFor(() =>
      expect(result.current.historyItems.map((item) => item.id)).toEqual([
        "account-2-only",
      ])
    );
  });
});
