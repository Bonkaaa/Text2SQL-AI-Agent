/**
 * Compatibility types for older saved-query screens and tests. Query history is
 * fetched from the authenticated API and is never read from browser storage.
 */

export interface SavedQueryItem {
  id: string;
  title: string;
  question: string;
  sql?: string;
  tag?: string;
  createdAt: string;
  owner?: string;
}

export interface HistoryItem {
  id: string;
  question: string;
  sql?: string;
  status: "SUCCESS" | "BLOCKED" | "ERROR" | "PENDING";
  rowCount?: number;
  executionTimeMs?: number;
  timestamp: string;
  userRole?: string;
}

const SAVED_QUERIES_KEY = "querypilot_saved_queries";

export const PRESET_SAVED_QUERIES: SavedQueryItem[] = [];
export const PRESET_HISTORY_ITEMS: HistoryItem[] = [];

export function getSavedQueries(): SavedQueryItem[] {
  if (typeof window === "undefined") return [];
  try {
    const value: unknown = JSON.parse(localStorage.getItem(SAVED_QUERIES_KEY) || "[]");
    return Array.isArray(value) ? value as SavedQueryItem[] : [];
  } catch {
    return [];
  }
}

export function saveQueryItem(
  item: Omit<SavedQueryItem, "id" | "createdAt">
): SavedQueryItem {
  const current = getSavedQueries();
  const existing = current.find((query) => query.question.trim().toLowerCase() === item.question.trim().toLowerCase());
  if (existing) return existing;
  const next = { ...item, id: `sq_${Date.now()}`, createdAt: new Date().toISOString() };
  try {
    localStorage.setItem(SAVED_QUERIES_KEY, JSON.stringify([next, ...current]));
  } catch {
    // Local storage is optional.
  }
  return next;
}

export function deleteSavedQuery(id: string): void {
  try {
    localStorage.setItem(SAVED_QUERIES_KEY, JSON.stringify(getSavedQueries().filter((query) => query.id !== id)));
  } catch {
    // Local storage is optional.
  }
}

export function isQuerySaved(question: string): boolean {
  return getSavedQueries().some((query) => query.question.trim().toLowerCase() === question.trim().toLowerCase());
}

/** Legacy compatibility only. User history is loaded from GET /query-history. */
export function getHistoryItems(): HistoryItem[] {
  return [];
}

export function addHistoryItem(item: Omit<HistoryItem, "id">): HistoryItem {
  return { ...item, id: `hist_${Date.now()}` };
}

export function clearHistory(): void {
  // History belongs to the signed-in account on the backend.
}
