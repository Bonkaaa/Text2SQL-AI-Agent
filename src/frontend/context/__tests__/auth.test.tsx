import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "../AuthContext";
import { clearAuthToken, getAuthToken, setAuthToken, fetchConversations } from "@/lib/api-client";

const profile = { id: "user", email: "user@example.com", full_name: "User", role: "Analyst" };
const response = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });

describe("Authentication", () => {
  const fetchMock = vi.fn();
  beforeEach(() => {
    localStorage.clear();
    clearAuthToken();
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });
  afterEach(() => { vi.unstubAllGlobals(); });

  it("waits for the server profile when restoring a session", async () => {
    setAuthToken("existing");
    localStorage.setItem("querypilot_auth_user", JSON.stringify({ role: "Admin" }));
    fetchMock.mockResolvedValueOnce(response(200, profile));
    const { result } = renderHook(useAuth, { wrapper: AuthProvider });
    expect(result.current.isAuthenticated).toBe(false);
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true));
    expect(result.current.user.role).toBe("Analyst");
  });

  it("retains the token when restoring offline", async () => {
    setAuthToken("existing");
    fetchMock.mockRejectedValueOnce(new TypeError("offline"));
    const { result } = renderHook(useAuth, { wrapper: AuthProvider });
    await waitFor(() => expect(result.current.status).toBe("unavailable"));
    expect(result.current.isAuthenticated).toBe(false);
    expect(getAuthToken()).toBe("existing");
  });

  it("revalidates when another tab changes the stored account", async () => {
    setAuthToken("first");
    fetchMock.mockResolvedValueOnce(response(200, profile));
    const { result } = renderHook(useAuth, { wrapper: AuthProvider });
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true));

    fetchMock.mockResolvedValueOnce(response(200, { ...profile, id: "other", role: "Admin" }));
    await act(async () => {
      localStorage.setItem("querypilot_access_token", "second");
      window.dispatchEvent(new StorageEvent("storage", { key: "querypilot_access_token" }));
    });
    expect(result.current.user.id).toBe("other");
    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe("Bearer second");

    await act(async () => {
      localStorage.removeItem("querypilot_access_token");
      window.dispatchEvent(new StorageEvent("storage", { key: "querypilot_access_token" }));
    });
    expect(result.current.isAuthenticated).toBe(false);
  });

  it("accepts a sign-in that completes after the previous session expires", async () => {
    setAuthToken("old");
    fetchMock.mockResolvedValueOnce(response(200, profile));
    const { result } = renderHook(useAuth, { wrapper: AuthProvider });
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true));
    let resolveOld!: (value: Response) => void;
    let resolveLogin!: (value: Response) => void;
    fetchMock
      .mockReturnValueOnce(new Promise<Response>((resolve) => { resolveOld = resolve; }))
      .mockReturnValueOnce(new Promise<Response>((resolve) => { resolveLogin = resolve; }));
    const oldRequest = fetchConversations().catch((error) => error);
    const signIn = result.current.loginWithCredentials(profile.email, "password");
    await act(async () => {
      resolveOld(response(401, { detail: "expired" }));
      await oldRequest;
    });
    await act(async () => {
      resolveLogin(response(200, { access_token: "new", user: profile }));
      await signIn;
    });
    expect(result.current.isAuthenticated).toBe(true);
    expect(getAuthToken()).toBe("new");
  });

  it("uses HTTP status to clear only the current unauthorized session", async () => {
    setAuthToken("old");
    fetchMock.mockResolvedValueOnce(response(200, profile));
    const { result } = renderHook(useAuth, { wrapper: AuthProvider });
    await waitFor(() => expect(result.current.isAuthenticated).toBe(true));
    let resolveOld!: (value: Response) => void;
    fetchMock.mockReturnValueOnce(new Promise<Response>((resolve) => { resolveOld = resolve; }));
    const oldRequest = fetchConversations().catch((error) => error);
    fetchMock.mockResolvedValueOnce(response(200, { access_token: "new", user: profile }));
    await act(async () => result.current.loginWithCredentials(profile.email, "password"));
    resolveOld(response(401, { detail: "expired" }));
    expect(await oldRequest).toMatchObject({ status: 401 });
    expect(getAuthToken()).toBe("new");
    fetchMock.mockResolvedValueOnce(response(403, { detail: "denied" }));
    await expect(fetchConversations()).rejects.toMatchObject({ status: 403 });
    expect(getAuthToken()).toBe("new");
    fetchMock.mockResolvedValueOnce(response(401, { detail: "expired" }));
    await act(async () => {
      await expect(fetchConversations()).rejects.toMatchObject({ status: 401 });
    });
    expect(getAuthToken()).toBeNull();
    expect(result.current.isAuthenticated).toBe(false);
  });
});
