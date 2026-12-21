import { useEffect, useState } from "react";
import { act, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import LoginPage from "@/app/(auth)/login/page";
import { AuthGuard } from "@/components/auth/AuthGuard";
import { broadcastLogout, setAuthToken } from "@/lib/api-client";
import { AuthProvider, useAuth } from "../AuthContext";

const router = vi.hoisted(() => ({ replace: vi.fn() }));

vi.mock("next/navigation", () => ({
  usePathname: () => window.location.pathname,
  useRouter: () => router,
}));
vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({ t: (key: string) => key }),
}));

const tokenKey = "querypilot_access_token";
const logoutEventKey = "querypilot_logout_event";

function AuthState() {
  const { status, user, logoutRequested } = useAuth();
  return <output data-testid="auth-state">{`${status}:${user.id}:${logoutRequested}`}</output>;
}

function TestRoute() {
  const [pathname, setPathname] = useState(window.location.pathname);

  useEffect(() => {
    const onRouteChange = () => setPathname(window.location.pathname);
    window.addEventListener("test:route-change", onRouteChange);
    return () => window.removeEventListener("test:route-change", onRouteChange);
  }, []);

  return pathname === "/login"
    ? <LoginPage />
    : <AuthGuard><div>Workspace</div></AuthGuard>;
}

describe("cross-tab authentication changes", () => {
  beforeEach(() => {
    localStorage.clear();
    localStorage.setItem(tokenKey, "u1-token");
    window.history.replaceState(null, "", "/workspace?conversation=u1-chat");
    router.replace.mockReset();
    router.replace.mockImplementation((url: string) => {
      window.history.replaceState(null, "", url);
      window.dispatchEvent(new Event("test:route-change"));
    });
    vi.stubGlobal("fetch", vi.fn(async (_url: string, init?: RequestInit) => {
      const authorization = (init?.headers as Record<string, string>)?.Authorization;
      const id = authorization === "Bearer u2-token" ? "u2" : "u1";
      return new Response(JSON.stringify({
        id,
        email: `${id}@example.com`,
        full_name: id.toUpperCase(),
        role: "Analyst",
      }), { status: 200 });
    }));
  });

  it("clears stale routes after another tab signs out and preserves links after later expiry", async () => {
    render(
      <AuthProvider>
        <TestRoute />
        <AuthState />
      </AuthProvider>,
    );

    await waitFor(() => expect(screen.getByTestId("auth-state")).toHaveTextContent("authenticated:u1:false"));

    let logoutEvent: string | null = null;
    localStorage.removeItem(tokenKey);
    broadcastLogout();
    logoutEvent = localStorage.getItem(logoutEventKey);
    setAuthToken("u2-token");
    act(() => {
      window.dispatchEvent(new StorageEvent("storage", {
        key: logoutEventKey,
        newValue: logoutEvent,
      }));
      window.dispatchEvent(new StorageEvent("storage", {
        key: tokenKey,
        oldValue: "u1-token",
        newValue: null,
      }));
      window.dispatchEvent(new StorageEvent("storage", {
        key: logoutEventKey,
        oldValue: logoutEvent,
        newValue: null,
      }));
      window.dispatchEvent(new StorageEvent("storage", {
        key: tokenKey,
        oldValue: null,
        newValue: "u2-token",
      }));
    });

    await waitFor(() => expect(screen.getByTestId("auth-state")).toHaveTextContent("authenticated:u2:false"));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/login"));
    expect(window.location.pathname).toBe("/workspace");
    expect(window.location.search).toBe("");

    act(() => {
      window.history.replaceState(null, "", "/workspace?conversation=u2-chat");
      window.dispatchEvent(new Event("test:route-change"));
    });
    act(() => {
      localStorage.removeItem(tokenKey);
      window.dispatchEvent(new StorageEvent("storage", {
        key: tokenKey,
        oldValue: "u2-token",
        newValue: null,
      }));
    });

    await waitFor(() => expect(screen.getByTestId("auth-state")).toHaveTextContent("anonymous::false"));
    await waitFor(() => expect(router.replace).toHaveBeenLastCalledWith(
      "/login?from=%2Fworkspace%3Fconversation%3Du2-chat",
    ));
  });

  it("restores the next account after the logout redirect has been cleaned", async () => {
    render(
      <AuthProvider>
        <TestRoute />
        <AuthState />
      </AuthProvider>,
    );

    await waitFor(() => expect(screen.getByTestId("auth-state")).toHaveTextContent("authenticated:u1:false"));

    localStorage.removeItem(tokenKey);
    broadcastLogout();
    const logoutEvent = localStorage.getItem(logoutEventKey);
    act(() => {
      window.dispatchEvent(new StorageEvent("storage", {
        key: logoutEventKey,
        newValue: logoutEvent,
      }));
      window.dispatchEvent(new StorageEvent("storage", {
        key: tokenKey,
        oldValue: "u1-token",
        newValue: null,
      }));
    });

    await waitFor(() => expect(screen.getByTestId("auth-state")).toHaveTextContent("anonymous::false"));
    expect(window.location.pathname).toBe("/login");
    expect(window.location.search).toBe("");

    localStorage.removeItem(logoutEventKey);
    localStorage.setItem(tokenKey, "u2-token");
    act(() => {
      window.dispatchEvent(new StorageEvent("storage", {
        key: logoutEventKey,
        oldValue: logoutEvent,
        newValue: null,
      }));
      window.dispatchEvent(new StorageEvent("storage", {
        key: tokenKey,
        oldValue: null,
        newValue: "u2-token",
      }));
    });

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent("authenticated:u2:false");
      expect(window.location.pathname).toBe("/workspace");
      expect(window.location.search).toBe("");
    });
  });
});
