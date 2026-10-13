import React from "react";
import { describe, it, expect, beforeEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { AuthProvider, useAuth, PRESET_PERSONAS } from "../AuthContext";

describe("Auth & RBAC Context (TDD Suite 1)", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("should initialize with default Analyst persona and unauthenticated if no stored session", () => {
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => <AuthProvider>{children}</AuthProvider>,
    });

    expect(result.current.user.role).toBe("Analyst");
    expect(result.current.user.name).toBe("Alex Chen");
    expect(result.current.isAuthenticated).toBe(false);
  });

  it("should restore authenticated state if stored session exists", () => {
    localStorage.setItem("querypilot_access_token", "fake_token");
    localStorage.setItem("querypilot_auth_user", JSON.stringify(PRESET_PERSONAS.admin));

    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => <AuthProvider>{children}</AuthProvider>,
    });

    expect(result.current.isAuthenticated).toBe(true);
    expect(result.current.user.role).toBe("Admin");
  });

  it("should switch persona to Admin with adminToken and become authenticated", () => {
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => <AuthProvider>{children}</AuthProvider>,
    });

    act(() => {
      result.current.login("admin");
    });

    expect(result.current.user.role).toBe("Admin");
    expect(result.current.user.name).toContain("Data Lead");
    expect(result.current.user.adminToken).toBeDefined();
    expect(result.current.isAuthenticated).toBe(true);

    // Check localStorage persistence
    const saved = JSON.parse(localStorage.getItem("querypilot_auth_user") || "{}");
    expect(saved.role).toBe("Admin");
  });

  it("should support switching roles directly", () => {
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => <AuthProvider>{children}</AuthProvider>,
    });

    act(() => {
      result.current.switchRole("Business_User");
    });

    expect(result.current.user.role).toBe("Business_User");
  });

  it("should handle logout and restore guest/unauthenticated state", () => {
    const { result } = renderHook(() => useAuth(), {
      wrapper: ({ children }) => <AuthProvider>{children}</AuthProvider>,
    });

    act(() => {
      result.current.login("admin");
    });
    expect(result.current.isAuthenticated).toBe(true);

    act(() => {
      result.current.logout();
    });

    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user.role).toBe("Analyst");
    expect(localStorage.getItem("querypilot_auth_user")).toBeNull();
  });
});
