import {
  AskQueryRequest,
  ApprovalRequest,
  ApprovalResponse,
  AdminQueryHistoryResponse,
  QueryHistoryResponse,
  QueryHistoryStatus,
  QueryResponse,
  SavedAnalysis,
  SavedAnalysisCreateRequest,
  SavedAnalysisListResponse,
  SavedAnalysisUpdateRequest,
  SQLRunResponse,
  TraceEvent,
  UserRole,
} from "@/types/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const tokenKey = "querypilot_access_token";
const sessionChangedEvent = "querypilot-session-changed";
const accountTokenChangedEvent = "querypilot-account-token-changed";
const logoutEventKey = "querypilot_logout_event";
let sessionVersion = 0;
let activeToken: string | null = null;

export function clearLegacyAuth(): void {
  document.cookie = "querypilot_token=; path=/; max-age=0; SameSite=Lax";
  try {
    localStorage.removeItem("querypilot_auth_user");
    localStorage.removeItem("querypilot_logged_out");
  } catch {
    // Browser storage may be unavailable.
  }
}

export function getAuthToken(): string | null {
  try {
    return typeof window === "undefined" ? null : localStorage.getItem(tokenKey);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string): void {
  const prev = getAuthToken();
  try {
    localStorage.removeItem(logoutEventKey);
  } catch {
    // Browser storage may be unavailable.
  }
  localStorage.setItem(tokenKey, token);
  bindAuthToken(token);
  if (typeof window !== "undefined" && prev !== token) {
    window.dispatchEvent(new Event(accountTokenChangedEvent));
  }
}

export function broadcastLogout(): void {
  try {
    localStorage.setItem(logoutEventKey, `${Date.now()}-${Math.random()}`);
  } catch {
    // Browser storage may be unavailable.
  }
}

export function bindAuthToken(token: string): void {
  activeToken = token;
  sessionVersion += 1;
}

export function clearAuthToken(): void {
  const hadToken = activeToken !== null || getAuthToken() !== null;
  activeToken = null;
  sessionVersion += 1;
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(tokenKey);
  } catch {
    // Browser storage may be unavailable.
  }
  clearLegacyAuth();
  if (hadToken) {
    window.dispatchEvent(new Event(accountTokenChangedEvent));
  }
}

export function onSessionChanged(listener: (reason: "changed" | "logout") => void): () => void {
  function sessionChanged() {
    listener("changed");
  }

  function storageChanged(event: StorageEvent) {
    if (event.key === logoutEventKey) {
      if (event.newValue !== null) listener("logout");
      return;
    }
    if (event.key === tokenKey || event.key === null) {
      activeToken = null;
      sessionVersion += 1;
      listener("changed");
    }
  }
  window.addEventListener(sessionChangedEvent, sessionChanged);
  window.addEventListener("storage", storageChanged);
  return () => {
    window.removeEventListener(sessionChangedEvent, sessionChanged);
    window.removeEventListener("storage", storageChanged);
  };
}

export function onAccountTokenChanged(listener: () => void): () => void {
  if (typeof window === "undefined") return () => {};
  window.addEventListener(accountTokenChangedEvent, listener);
  return () => {
    window.removeEventListener(accountTokenChangedEvent, listener);
  };
}

async function protectedFetch(
  url: string,
  options: RequestInit,
  token = activeToken
): Promise<Response> {
  if (token !== getAuthToken()) {
    window.dispatchEvent(new Event(sessionChangedEvent));
    throw new ApiError(401, "Authentication session changed");
  }
  const version = sessionVersion;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch(url, { ...options, headers });
  if (version !== sessionVersion || token !== getAuthToken()) {
    throw new ApiError(401, "Authentication session changed");
  }
  if (response.status === 401 && token && version === sessionVersion && token === getAuthToken()) {
    clearAuthToken();
    window.dispatchEvent(new Event(sessionChangedEvent));
  }
  return response;
}

export class ApiError extends Error {
  constructor(readonly status: number, message: string, readonly code?: string) {
    super(message);
  }
}

async function handleResponse<T>(response: Response, defaultErrorMsg: string): Promise<T> {
  if (!response.ok) {
    let errorDetail = defaultErrorMsg;
    let code: string | undefined;
    try {
      const { detail, error } = await response.json();
      if (typeof detail === "string") errorDetail = detail;
      else if (Array.isArray(detail)) {
        errorDetail = detail.map((item) => item.msg).filter(Boolean).join(" ") || errorDetail;
      } else if (detail && typeof detail.message === "string") {
        errorDetail = detail.message;
        code = detail.code;
      } else if (typeof error === "string") errorDetail = error;
    } catch {
      // Use the request-specific message for a response without JSON.
    }
    throw new ApiError(response.status, errorDetail, code);
  }
  return (await response.json()) as T;
}

// ============================================================================
// 1. QUERY & HITL APIs
// ============================================================================

export async function askQuery(
  request: AskQueryRequest
): Promise<QueryResponse> {
  const response = await protectedFetch(API_BASE_URL + "/api/v1/query/ask", {
    method: "POST",
    body: JSON.stringify(request),
  });

  return handleResponse<QueryResponse>(response, "Failed to communicate with QueryPilot backend");
}

export async function streamTurnTrace(
  conversationId: string,
  turnId: string,
  onEvent: (event: TraceEvent) => void,
  signal: AbortSignal,
  afterEventId: number = 0,
  resume = false,
): Promise<"terminal" | "closed" | "unavailable"> {
  const url = `${API_BASE_URL}/api/v1/conversations/${encodeURIComponent(conversationId)}/turns/${encodeURIComponent(turnId)}/trace${resume ? "?resume=true" : ""}`;
  let response: Response | undefined;
  for (let attempt = 0; attempt < 40 && !signal.aborted; attempt += 1) {
    response = await protectedFetch(url, {
      method: "GET",
      headers: {
        Accept: "text/event-stream",
        ...(afterEventId > 0 ? { "Last-Event-ID": String(afterEventId) } : {}),
      },
      signal,
    });
    if (response.status !== 404) break;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  if (!response || signal.aborted) return "unavailable";
  if (!response.ok) {
    await handleResponse(response, "Could not load turn trace");
    return "unavailable";
  }
  if (!response.body) return "unavailable";

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (!signal.aborted) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.split(/\r?\n\r?\n/);
      buffer = frames.pop() || "";
      for (const frame of frames) {
        const data = frame.split(/\r?\n/).find((line) => line.startsWith("data:"))?.slice(5).trim();
        if (!data) continue;
        const event = JSON.parse(data) as TraceEvent;
        onEvent(event);
        if (event.terminal) return "terminal";
      }
    }
  } finally {
    if (signal.aborted) await reader.cancel().catch(() => undefined);
    reader.releaseLock();
  }
  return signal.aborted ? "unavailable" : "closed";
}

export async function approveQuery(
  request: ApprovalRequest
): Promise<ApprovalResponse> {
  const response = await protectedFetch(API_BASE_URL + "/api/v1/query/approve", {
    method: "POST",
    body: JSON.stringify(request),
  });

  return handleResponse<ApprovalResponse>(response, "Failed to process HITL approval");
}

// ============================================================================
// 2. AUTHENTICATION APIs
// ============================================================================

export interface AccountProfile {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_demo?: boolean;
  theme?: "light" | "dark" | "system";
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: AccountProfile;
}

export async function quickLoginUser(
  persona: "admin" | "analyst" | "business"
): Promise<AuthResponse> {
  const url = `${API_BASE_URL}/api/v1/auth/quick-login`;
  const personaMap: Record<string, string> = {
    analyst: "analyst_alex",
    admin: "admin_lead",
    business: "business_marcus",
  };
  const persona_id = personaMap[persona] || persona;
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ persona_id }),
  });
  return handleResponse<AuthResponse>(response, "Failed to quick login");
}

export async function getAuthOptions(): Promise<{ registration_enabled: boolean }> {
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/options`, { cache: "no-store" });
  if (!response.ok) throw new Error("Unable to load authentication options");
  return response.json();
}

export async function loginUser(credentials: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  const url = `${API_BASE_URL}/api/v1/auth/login`;
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(credentials),
  });
  return handleResponse<AuthResponse>(response, "Failed to login");
}

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
}): Promise<AuthResponse> {
  const url = `${API_BASE_URL}/api/v1/auth/register`;
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse<AuthResponse>(response, "Failed to register account");
}

export async function getCurrentUser(token: string): Promise<AccountProfile> {
  const url = `${API_BASE_URL}/api/v1/auth/me`;
  const response = await protectedFetch(url, {
    method: "GET",
  }, token);
  return handleResponse(response, "Failed to fetch user profile");
}

export async function updateAccountName(full_name: string): Promise<AccountProfile> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/auth/me`, {
    method: "PATCH",
    body: JSON.stringify({ full_name }),
  });
  return handleResponse(response, "Could not update display name");
}

export async function updateAccountTheme(theme: AccountProfile["theme"]): Promise<AccountProfile> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/auth/me`, {
    method: "PATCH",
    body: JSON.stringify({ theme }),
  });
  return handleResponse(response, "Could not update theme preference");
}

export async function changeAccountPassword(current_password: string, new_password: string): Promise<void> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/auth/me/password`, {
    method: "POST",
    body: JSON.stringify({ current_password, new_password }),
  });
  if (!response.ok) await handleResponse(response, "Could not change password");
}

// ============================================================================
// 3. CONVERSATION MANAGEMENT APIs
// ============================================================================

export interface ConversationItem {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationDetail {
  id: string;
  active_turn_id?: string | null;
  title: string;
  created_at: string;
  updated_at: string;
  messages: Array<{
    id: string;
    turn_id?: string | null;
    sender: "user" | "assistant";
    content: string;
    status: string;
    metadata_json?: any;
    created_at: string;
  }>;
}

export async function fetchConversations(
  limit = 50,
  offset = 0
): Promise<ConversationItem[]> {
  const url = `${API_BASE_URL}/api/v1/conversations?limit=${limit}&offset=${offset}`;
  const response = await protectedFetch(url, {
    method: "GET",
  });
  return handleResponse<ConversationItem[]>(response, "Failed to load conversations");
}

export async function createConversation(title?: string): Promise<ConversationItem> {
  const url = `${API_BASE_URL}/api/v1/conversations`;
  const response = await protectedFetch(url, {
    method: "POST",
    body: JSON.stringify({ title }),
  });
  return handleResponse<ConversationItem>(response, "Failed to create conversation");
}

export async function fetchConversationDetail(
  conversationId: string
): Promise<ConversationDetail> {
  const url = `${API_BASE_URL}/api/v1/conversations/${encodeURIComponent(conversationId)}`;
  const response = await protectedFetch(url, {
    method: "GET",
  });
  return handleResponse<ConversationDetail>(response, "Failed to load conversation details");
}

export interface WarehouseStatus {
  status: "connected" | "disconnected";
  checked_at: string;
  message: string | null;
}

export async function fetchWarehouseStatus(): Promise<WarehouseStatus> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/warehouse/status`, {
    method: "GET",
  });
  return handleResponse(response, "Could not check DuckDB connection");
}

export async function reconnectWarehouse(): Promise<WarehouseStatus> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/warehouse/reconnect`, {
    method: "POST",
  });
  return handleResponse(response, "Could not reconnect DuckDB");
}

export async function updateConversationTitle(
  conversationId: string,
  title: string
): Promise<ConversationItem> {
  const url = `${API_BASE_URL}/api/v1/conversations/${encodeURIComponent(conversationId)}`;
  const response = await protectedFetch(url, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });
  return handleResponse<ConversationItem>(response, "Failed to update conversation title");
}

export async function deleteConversation(
  conversationId: string
): Promise<{ status: string; id: string }> {
  const url = `${API_BASE_URL}/api/v1/conversations/${encodeURIComponent(conversationId)}`;
  const response = await protectedFetch(url, {
    method: "DELETE",
  });
  return handleResponse<{ status: string; id: string }>(response, "Failed to delete conversation");
}

// ============================================================================
// Query history and manual SQL APIs
// ============================================================================

export async function fetchQueryHistory(
  params: {
    q?: string;
    status?: QueryHistoryStatus | "ALL";
    offset?: number;
    limit?: number;
  } = {},
  signal?: AbortSignal
): Promise<QueryHistoryResponse> {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.status) search.set("status", params.status);
  search.set("offset", String(params.offset ?? 0));
  search.set("limit", String(params.limit ?? 100));
  const response = await protectedFetch(
    `${API_BASE_URL}/api/v1/query-history?${search.toString()}`,
    { method: "GET", signal }
  );
  return handleResponse<QueryHistoryResponse>(response, "Failed to load query history");
}

export async function fetchAdminQueryHistory(
  params: {
    actor?: string;
    q?: string;
    source?: "ALL" | "chat" | "sql";
    status?: QueryHistoryStatus | "ALL";
    from_ts?: string;
    to_ts?: string;
    offset?: number;
    limit?: number;
  } = {},
  signal?: AbortSignal
): Promise<AdminQueryHistoryResponse> {
  const search = new URLSearchParams();
  for (const key of ["actor", "q", "source", "status", "from_ts", "to_ts"] as const) {
    const value = params[key];
    if (value) search.set(key, value);
  }
  search.set("offset", String(params.offset ?? 0));
  search.set("limit", String(params.limit ?? 50));
  const response = await protectedFetch(
    `${API_BASE_URL}/api/v1/admin/query-history?${search.toString()}`,
    { method: "GET", signal }
  );
  return handleResponse<AdminQueryHistoryResponse>(response, "Failed to load admin query history");
}

export async function createSQLRun(sql: string, requestId: string): Promise<SQLRunResponse> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/sql/runs`, {
    method: "POST",
    body: JSON.stringify({ sql, request_id: requestId }),
  });
  return handleResponse<SQLRunResponse>(response, "Could not execute SQL");
}

export async function fetchSQLRun(
  runId: string,
  signal?: AbortSignal
): Promise<SQLRunResponse> {
  const response = await protectedFetch(
    `${API_BASE_URL}/api/v1/sql/runs/${encodeURIComponent(runId)}`,
    { method: "GET", signal }
  );
  return handleResponse<SQLRunResponse>(response, "Could not load SQL run");
}

export async function decideSQLRun(
  runId: string,
  approved: boolean
): Promise<SQLRunResponse> {
  const response = await protectedFetch(
    `${API_BASE_URL}/api/v1/sql/runs/${encodeURIComponent(runId)}/decision`,
    { method: "POST", body: JSON.stringify({ approved }) }
  );
  return handleResponse<SQLRunResponse>(response, "Could not process SQL confirmation");
}

export interface SavedQueryPayload {
  title: string;
  question: string;
  sql: string;
  tag?: string;
}

// Kept for compatibility with data already stored by older app versions; no UI exposes it.
export async function fetchSavedQueries(): Promise<any[]> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/saved-queries`, { method: "GET" });
  return handleResponse(response, "Failed to load saved queries");
}

export async function createSavedQuery(payload: SavedQueryPayload): Promise<any> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/saved-queries`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return handleResponse(response, "Failed to save query");
}

export async function deleteSavedQuery(queryId: string): Promise<{ status: string; id: string }> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/saved-queries/${encodeURIComponent(queryId)}`, {
    method: "DELETE",
  });
  return handleResponse(response, "Failed to delete saved query");
}

export async function createSavedAnalysis(
  payload: SavedAnalysisCreateRequest,
): Promise<SavedAnalysis> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/analyses`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return handleResponse<SavedAnalysis>(response, "Failed to save analysis");
}

export async function fetchSavedAnalyses(params: {
  offset?: number;
  limit?: number;
  pinned?: boolean;
} = {}, signal?: AbortSignal): Promise<SavedAnalysisListResponse> {
  const search = new URLSearchParams();
  search.set("offset", String(params.offset ?? 0));
  search.set("limit", String(params.limit ?? 50));
  if (params.pinned !== undefined) search.set("pinned", String(params.pinned));
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/analyses?${search.toString()}`, {
    method: "GET",
    signal,
  });
  return handleResponse<SavedAnalysisListResponse>(response, "Failed to load analyses");
}

export async function fetchSavedAnalysis(id: string, signal?: AbortSignal): Promise<SavedAnalysis> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/analyses/${encodeURIComponent(id)}`, {
    method: "GET",
    signal,
  });
  return handleResponse<SavedAnalysis>(response, "Failed to load analysis");
}

export async function downloadSavedAnalysisExport(
  id: string,
  format: "csv" | "html",
  artifactKey?: string,
  signal?: AbortSignal,
  locale?: "vi" | "en",
): Promise<void> {
  const search = new URLSearchParams({ format });
  if (locale) search.set("locale", locale);
  if (artifactKey) search.set("artifact_key", artifactKey);
  const response = await protectedFetch(
    `${API_BASE_URL}/api/v1/analyses/${encodeURIComponent(id)}/export?${search.toString()}`,
    { method: "GET", headers: { Accept: format === "csv" ? "text/csv" : "text/html" }, signal },
  );
  if (signal?.aborted) return;
  if (!response.ok) {
    await handleResponse<never>(response, "Failed to export analysis");
    return;
  }
  const blob = await response.blob();
  if (signal?.aborted) return;
  const rawFilename = response.headers.get("Content-Disposition")?.match(/filename\*?=(?:UTF-8''|\")?([^\";]+)/i)?.[1];
  const filename = rawFilename && /^[\w.-]+$/.test(rawFilename)
    ? rawFilename
    : format === "csv" ? "analysis.csv" : "analysis.html";
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.hidden = true;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function updateSavedAnalysis(
  id: string,
  payload: SavedAnalysisUpdateRequest,
): Promise<SavedAnalysis> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/analyses/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
  return handleResponse<SavedAnalysis>(response, "Failed to update analysis");
}

export async function deleteSavedAnalysis(id: string): Promise<void> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/analyses/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (response.status === 204) return;
  await handleResponse(response, "Failed to delete analysis");
}

export interface DailyActivity {
  date: string;
  count: number;
  success: number;
}

export interface DashboardStats {
  total_queries: number;
  success_rate: number | null;
  bytes_scanned: number;
  avg_execution_time_ms: number | null;
  pending_approvals: number;
  total_accounts: number;
  total_conversations: number;
  activity: DailyActivity[];
  statuses: Record<string, number>;
}

export async function fetchDashboardStats(signal?: AbortSignal): Promise<DashboardStats> {
  const url = `${API_BASE_URL}/api/v1/dashboard/stats`;
  const response = await protectedFetch(url, {
    method: "GET",
    signal,
  });
  return handleResponse(response, "Failed to fetch dashboard stats");
}

export interface ActivityItem {
  id: number;
  kind: string;
  conversation_id: string | null;
  read: boolean;
  created_at: string;
}

export interface NotificationInbox {
  items: ActivityItem[];
  unread: number;
}

export async function fetchNotifications(signal?: AbortSignal): Promise<NotificationInbox> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/notifications`, { method: "GET", signal });
  return handleResponse(response, "Could not load notifications");
}

export async function markNotificationsRead(through_id: number): Promise<void> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/notifications/read`, {
    method: "PATCH",
    body: JSON.stringify({ through_id }),
  });
  if (!response.ok) await handleResponse(response, "Could not mark notifications as read");
}

export interface WarehouseColumn {
  name: string;
  type: string;
  nullable: boolean;
  restricted: boolean;
}

export async function fetchDataDictionary(signal?: AbortSignal): Promise<Record<string, WarehouseColumn[]>> {
  const response = await protectedFetch(`${API_BASE_URL}/api/v1/data-dictionary`, { method: "GET", signal });
  return handleResponse(response, "Could not load the DuckDB schema");
}
