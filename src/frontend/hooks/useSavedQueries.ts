"use client";

import { useState, useEffect, useCallback } from "react";
import {
  SavedQueryItem,
  getSavedQueries,
  saveQueryItem,
  deleteSavedQuery as deleteStorageQuery,
  isQuerySaved,
} from "@/lib/storage";
import {
  fetchSavedQueries,
  createSavedQuery as apiCreateSavedQuery,
  deleteSavedQuery as apiDeleteSavedQuery,
} from "@/lib/api-client";

export function useSavedQueries() {
  const [savedQueries, setSavedQueries] = useState<SavedQueryItem[]>(() => {
    return getSavedQueries();
  });

  const refresh = useCallback(() => {
    const local = getSavedQueries();
    setSavedQueries(local);

    // Đồng bộ từ backend nếu người dùng đã đăng nhập
    try {
      const promise = fetchSavedQueries();
      if (promise && typeof promise.then === "function") {
        promise
          .then((serverItems) => {
            if (Array.isArray(serverItems)) {
              const mapped: SavedQueryItem[] = serverItems.map((s) => ({
                id: s.id,
                title: s.title,
                question: s.question,
                sql: s.sql,
                tag: s.tag,
                createdAt: s.created_at ? s.created_at.replace("T", " ").substring(0, 16) : "",
              }));
              // Máy chủ là nguồn chân lý khi kết nối thành công
              setSavedQueries(mapped);
            }
          })
          .catch(() => {
            // Fallback local
          });
      }
    } catch {
      // Fallback local
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const saveQuery = useCallback(
    (item: { title: string; question: string; sql?: string; tag?: string }) => {
      const saved = saveQueryItem(item);
      refresh();

      // Đồng bộ lên database
      try {
        const promise = apiCreateSavedQuery({
          title: item.title,
          question: item.question,
          sql: item.sql || "SELECT 1;",
          tag: item.tag,
        });
        if (promise && typeof promise.catch === "function") {
          promise.catch(() => {});
        }
      } catch {
        // Fallback
      }

      return saved;
    },
    [refresh]
  );

  const removeQuery = useCallback(
    (id: string) => {
      deleteStorageQuery(id);
      refresh();

      // Đồng bộ xóa trên database
      try {
        const promise = apiDeleteSavedQuery(id);
        if (promise && typeof promise.catch === "function") {
          promise.catch(() => {});
        }
      } catch {
        // Fallback
      }
    },
    [refresh]
  );

  const isSaved = useCallback(
    (question: string) => {
      return isQuerySaved(question);
    },
    []
  );

  return {
    savedQueries,
    saveQuery,
    removeQuery,
    isSaved,
    refresh,
  };
}
