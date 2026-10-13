import { AskQueryRequest, ApprovalRequest, ApprovalResponse, QueryResponse } from "@/types/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

let memoryToken: string | null = null;

export function setAuthCookie(token: string): void {
  if (typeof document !== "undefined") {
    const maxAge = 7 * 24 * 60 * 60; // 7 days in seconds
    document.cookie = `querypilot_token=${encodeURIComponent(token)}; path=/; max-age=${maxAge}; SameSite=Lax`;
  }
}

export function clearAuthCookie(): void {
  if (typeof document !== "undefined") {
    document.cookie = "querypilot_token=; path=/; max-age=0; SameSite=Lax";
  }
}

export function getAuthCookie(): string | null {
  if (typeof document !== "undefined") {
    const match = document.cookie.match(/(?:^|;\s*)querypilot_token=([^;]+)/);
    if (match) {
      return decodeURIComponent(match[1]);
    }
  }
  return null;
}

export function getAuthToken(): string | null {
  if (memoryToken) return memoryToken;
  if (typeof window !== "undefined") {
    try {
      const stored = localStorage.getItem("querypilot_access_token");
      if (stored) return stored;
      const cookie = getAuthCookie();
      if (cookie) return cookie;
    } catch {
      // Ignore storage error
    }
  }
  return null;
}

export function setAuthToken(token: string): void {
  memoryToken = token;
  if (typeof window !== "undefined") {
    try {
      localStorage.setItem("querypilot_access_token", token);
      setAuthCookie(token);
    } catch {
      // Ignore storage error
    }
  }
}

export function clearAuthToken(): void {
  memoryToken = null;
  if (typeof window !== "undefined") {
    try {
      localStorage.removeItem("querypilot_access_token");
      localStorage.removeItem("querypilot_auth_user");
      clearAuthCookie();
    } catch {
      // Ignore storage error
    }
  }
}

function getStoredAuth() {
  if (typeof window !== "undefined") {
    try {
      const stored = localStorage.getItem("querypilot_auth_user");
      if (stored) return JSON.parse(stored);
    } catch {
      // Ignore storage errors
    }
  }
  return null;
}

function getAuthHeaders(additionalHeaders: Record<string, string> = {}): Record<string, string> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...additionalHeaders,
  };
  const token = getAuthToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

async function handleResponse<T>(response: Response, defaultErrorMsg: string): Promise<T> {
  if (!response.ok) {
    let errorDetail = defaultErrorMsg;
    try {
      const errJson = await response.json();
      errorDetail = errJson.detail || errJson.error || errorDetail;
    } catch {
      // fallback
    }
    throw new Error(errorDetail);
  }
  return (await response.json()) as T;
}

// ============================================================================
// 1. QUERY & HITL APIs
// ============================================================================

export async function askQuery(
  request: AskQueryRequest,
  sessionToken?: string
): Promise<QueryResponse> {
  const auth = getStoredAuth();
  const url = `${API_BASE_URL}/api/v1/query/ask`;
  const token = getAuthToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-User-Id": request.user_id || auth?.id || "analyst_alex",
    "X-User-Role": request.role || auth?.role || "Analyst",
    "X-Session-Id": request.session_id || "default_session",
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const sToken = sessionToken || request.session_token;
  if (sToken) {
    headers["X-Session-Token"] = sToken;
  }

  const response = await fetch(url, {
    method: "POST",
    headers,
    body: JSON.stringify(request),
  });

  return handleResponse<QueryResponse>(response, "Failed to communicate with QueryPilot backend");
}

export async function approveQuery(
  request: ApprovalRequest,
  adminToken?: string
): Promise<ApprovalResponse> {
  const auth = getStoredAuth();
  const url = `${API_BASE_URL}/api/v1/query/approve`;
  const token = getAuthToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    "X-User-Role": auth?.role || "Admin",
    "X-Session-Id": request.session_id,
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const effectiveAdminToken =
    adminToken || auth?.adminToken || (auth?.role === "Admin" ? "admin_secret_token_2026" : undefined);
  if (effectiveAdminToken) {
    headers["X-Admin-Token"] = effectiveAdminToken;
  }
  if (request.session_token) {
    headers["X-Session-Token"] = request.session_token;
  }

  const response = await fetch(url, {
    method: "POST",
    headers,
    body: JSON.stringify(request),
  });

  return handleResponse<ApprovalResponse>(response, "Failed to process HITL approval");
}

// ============================================================================
// 2. AUTHENTICATION APIs
// ============================================================================

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: {
    id: string;
    email: string;
    full_name: string;
    role: string;
    is_active?: boolean;
    created_at?: string;
  };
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
  const data = await handleResponse<AuthResponse>(response, "Failed to quick login");
  if (data.access_token) {
    setAuthToken(data.access_token);
  }
  return data;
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
  const data = await handleResponse<AuthResponse>(response, "Failed to login");
  if (data.access_token) {
    setAuthToken(data.access_token);
  }
  return data;
}

export async function registerUser(payload: {
  email: string;
  password: string;
  full_name: string;
  role?: string;
}): Promise<AuthResponse> {
  const url = `${API_BASE_URL}/api/v1/auth/register`;
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await handleResponse<AuthResponse>(response, "Failed to register account");
  if (data.access_token) {
    setAuthToken(data.access_token);
  }
  return data;
}

export async function getCurrentUser(): Promise<any> {
  const url = `${API_BASE_URL}/api/v1/auth/me`;
  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });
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
  title: string;
  created_at: string;
  updated_at: string;
  messages: Array<{
    id: string;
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
  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  return handleResponse<ConversationItem[]>(response, "Failed to load conversations");
}

export async function createConversation(title?: string): Promise<ConversationItem> {
  const url = `${API_BASE_URL}/api/v1/conversations`;
  const response = await fetch(url, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify({ title }),
  });
  return handleResponse<ConversationItem>(response, "Failed to create conversation");
}

export async function fetchConversationDetail(
  conversationId: string
): Promise<ConversationDetail> {
  const url = `${API_BASE_URL}/api/v1/conversations/${conversationId}`;
  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  return handleResponse<ConversationDetail>(response, "Failed to load conversation details");
}

export async function updateConversationTitle(
  conversationId: string,
  title: string
): Promise<ConversationItem> {
  const url = `${API_BASE_URL}/api/v1/conversations/${conversationId}`;
  const response = await fetch(url, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify({ title }),
  });
  return handleResponse<ConversationItem>(response, "Failed to update conversation title");
}

export async function deleteConversation(
  conversationId: string
): Promise<{ status: string; id: string }> {
  const url = `${API_BASE_URL}/api/v1/conversations/${conversationId}`;
  const response = await fetch(url, {
    method: "DELETE",
    headers: getAuthHeaders(),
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
  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  return handleResponse<any[]>(response, "Failed to load saved queries");
}

export async function createSavedQuery(payload: SavedQueryPayload): Promise<any> {
  const url = `${API_BASE_URL}/api/v1/saved-queries`;
  const response = await fetch(url, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(payload),
  });
  return handleResponse(response, "Failed to save query");
}

export async function deleteSavedQuery(
  queryId: string
): Promise<{ status: string; id: string }> {
  const url = `${API_BASE_URL}/api/v1/saved-queries/${queryId}`;
  const response = await fetch(url, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  return handleResponse<{ status: string; id: string }>(response, "Failed to delete saved query");
}

export async function fetchDashboardStats(): Promise<any> {
  const url = `${API_BASE_URL}/api/v1/dashboard/stats`;
  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });
  return handleResponse(response, "Failed to fetch dashboard stats");
}
