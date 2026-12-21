"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchAdminQueryHistory,
  fetchQueryHistory,
  onSessionChanged,
} from "@/lib/api-client";
import { QueryHistoryItem, QueryHistoryStatus } from "@/types/api";

const emptyCounts: Record<QueryHistoryStatus, number> = {
  SUCCESS: 0,
  PARTIAL: 0,
  BLOCKED: 0,
  ERROR: 0,
  PENDING: 0,
};

interface AdminHistoryFilters {
  actor?: string;
  source?: "ALL" | "chat" | "sql";
  from_ts?: string;
  to_ts?: string;
}

interface QueryHistoryOptions extends AdminHistoryFilters {
  enabled?: boolean;
  admin?: boolean;
  sessionKey?: string;
}

interface HistoryRequest {
  q: string;
  status: QueryHistoryStatus | "ALL";
  actor?: string;
  source?: "ALL" | "chat" | "sql";
  from_ts?: string;
  to_ts?: string;
}

export function useQueryHistory(
  q: string,
  status: QueryHistoryStatus | "ALL",
  options: QueryHistoryOptions = {}
) {
  const {
    enabled = true,
    admin = false,
    actor,
    source,
    from_ts,
    to_ts,
    sessionKey = "",
  } = options;
  const [historyItems, setHistoryItems] = useState<QueryHistoryItem[]>([]);
  const [counts, setCounts] = useState(emptyCounts);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(false);
  const [sessionVersion, setSessionVersion] = useState(0);
  const [refreshVersion, setRefreshVersion] = useState(0);
  const request = useRef<AbortController | null>(null);
  const sessionVersionRef = useRef(0);
  const queryKeyRef = useRef("");
  const requestParams: HistoryRequest = admin
    ? { q, status, actor, source, from_ts, to_ts }
    : { q, status };
  const requestParamsRef = useRef(requestParams);
  requestParamsRef.current = requestParams;
  const queryKey = JSON.stringify({ admin, sessionKey, ...requestParams });

  const fetchHistory = useCallback(
    (params: HistoryRequest, signal: AbortSignal, offset: number) =>
      admin
        ? fetchAdminQueryHistory({ ...params, offset, limit: 50 }, signal)
        : fetchQueryHistory({ ...params, offset, limit: 100 }, signal),
    [admin]
  );

  useEffect(() => onSessionChanged(() => {
    sessionVersionRef.current += 1;
    request.current?.abort();
    setHistoryItems([]);
    setCounts(emptyCounts);
    setTotal(0);
    setSessionVersion((version) => version + 1);
  }), []);

  useEffect(() => {
    request.current?.abort();
    if (!enabled) {
      setHistoryItems([]);
      setCounts(emptyCounts);
      setTotal(0);
      setLoading(false);
      setLoadingMore(false);
      setError(false);
      queryKeyRef.current = "";
      return;
    }
    const controller = new AbortController();
    request.current = controller;
    queryKeyRef.current = queryKey;
    setHistoryItems([]);
    setCounts(emptyCounts);
    setTotal(0);
    setLoading(true);
    setError(false);
    void fetchHistory(requestParamsRef.current, controller.signal, 0)
      .then((result) => {
        if (controller.signal.aborted) return;
        setHistoryItems(result.items);
        setCounts(result.counts);
        setTotal(result.total);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => {
      controller.abort();
      request.current?.abort();
    };
  }, [enabled, fetchHistory, queryKey, sessionVersion, refreshVersion]);

  const loadMore = useCallback(async () => {
    if (!enabled || loading || loadingMore || historyItems.length >= total) return;
    setLoadingMore(true);
    const controller = new AbortController();
    request.current = controller;
    const version = sessionVersionRef.current;
    const key = queryKeyRef.current;
    try {
      const result = await fetchHistory(requestParamsRef.current, controller.signal, historyItems.length);
      if (controller.signal.aborted || version !== sessionVersionRef.current || key !== queryKeyRef.current) return;
      setHistoryItems((items) => [...items, ...result.items]);
      setTotal(result.total);
    } catch {
      if (!controller.signal.aborted && version === sessionVersionRef.current && key === queryKeyRef.current) setError(true);
    } finally {
      setLoadingMore(false);
    }
  }, [enabled, fetchHistory, historyItems.length, loading, loadingMore, total]);

  const refresh = useCallback(() => {
    setRefreshVersion((version) => version + 1);
  }, []);

  return {
    historyItems,
    counts,
    total,
    loading,
    loadingMore,
    hasMore: historyItems.length < total,
    error,
    loadMore,
    refresh,
  };
}
