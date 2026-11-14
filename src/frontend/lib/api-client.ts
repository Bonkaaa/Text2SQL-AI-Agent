import { AskQueryRequest, ApprovalRequest, ApprovalResponse, QueryResponse, UserRole } from "@/types/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const tokenKey = "querypilot_access_token";
const sessionChangedEvent = "querypilot-session-changed";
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
  localStorage.setItem(tokenKey, token);
  bindAuthToken(token);
}

export function bindAuthToken(token: string): void {
  activeToken = token;
  sessionVersion += 1;
}

export function clearAuthToken(): void {
  activeToken = null;
  sessionVersion += 1;
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(tokenKey);
  } catch {
    // Browser storage may be unavailable.
  }
  clearLegacyAuth();
}

export function onSessionChanged(listener: () => void): () => void {
  function storageChanged(event: StorageEvent) {
    if (event.key === tokenKey || event.key === null) {
      activeToken = null;
      sessionVersion += 1;
      listener();
    }
  }
  window.addEventListener(sessionChangedEvent, listener);
  window.addEventListener("storage", storageChanged);
  return () => {
    window.removeEventListener(sessionChangedEvent, listener);
    window.removeEventListener("storage", storageChanged);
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
// 4. SAVED QUERIES & DASHBOARD APIs
// ============================================================================

export interface SavedQueryPayload {
  title: string;
  question: string;
  sql: string;
  tag?: string;
}

export async function fetchSavedQueries(): Promise<any[]> {
  const url = `${API_BASE_URL}/api/v1/saved-queries`;
  const response = await protectedFetch(url, {
    method: "GET",
  });
  return handleResponse<any[]>(response, "Failed to load saved queries");
}

export async function createSavedQuery(payload: SavedQueryPayload): Promise<any> {
  const url = `${API_BASE_URL}/api/v1/saved-queries`;
  const response = await protectedFetch(url, {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return handleResponse(response, "Failed to save query");
}

export async function deleteSavedQuery(
  queryId: string
): Promise<{ status: string; id: string }> {
  const url = `${API_BASE_URL}/api/v1/saved-queries/${queryId}`;
  const response = await protectedFetch(url, {
    method: "DELETE",
  });
  return handleResponse<{ status: string; id: string }>(response, "Failed to delete saved query");
}

export async function fetchDashboardStats(): Promise<any> {
  const url = `${API_BASE_URL}/api/v1/dashboard/stats`;
  const response = await protectedFetch(url, {
    method: "GET",
  });
  return handleResponse(response, "Failed to fetch dashboard stats");
}
