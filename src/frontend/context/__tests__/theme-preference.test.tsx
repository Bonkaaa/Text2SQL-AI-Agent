import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "../AuthContext";
import { clearAuthToken, setAuthToken } from "@/lib/api-client";

describe("account theme preference", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.classList.remove("dark");
  });

  it("applies a saved choice immediately and persists it to the account profile", async () => {
    const profile = {
      id: "user-1",
      email: "user@example.com",
      full_name: "User",
      role: "Analyst",
      theme: "light" as "light" | "dark" | "system",
    };
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) => {
      if (init?.method === "PATCH") {
        profile.theme = JSON.parse(String(init.body)).theme;
      }
      return new Response(JSON.stringify(profile), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    setAuthToken("user-token");

    function Preferences() {
      const { user, updateTheme } = useAuth();
      return (
        <>
          <output>{user.theme}</output>
          <button type="button" onClick={() => void updateTheme("dark")}>Set dark</button>
        </>
      );
    }

    try {
      render(<AuthProvider><Preferences /></AuthProvider>);
      await waitFor(() => expect(screen.getByText("light")).toBeInTheDocument());
      fireEvent.click(screen.getByRole("button", { name: "Set dark" }));
      await waitFor(() => expect(screen.getByText("dark")).toBeInTheDocument());
      expect(document.documentElement).toHaveClass("dark");
      expect(fetchMock).toHaveBeenLastCalledWith(
        expect.stringContaining("/api/v1/auth/me"),
        expect.objectContaining({ method: "PATCH", body: JSON.stringify({ theme: "dark" }) }),
      );
    } finally {
      clearAuthToken();
      vi.unstubAllGlobals();
    }
  });

  it("merges overlapping name and theme updates into the current profile", async () => {
    const profile = {
      id: "user-1",
      email: "user@example.com",
      full_name: "User",
      role: "Analyst",
      theme: "light" as "light" | "dark" | "system",
    };
    const pending: Array<{ body: Record<string, string>; resolve: (response: Response) => void }> = [];
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) => {
      if (init?.method === "PATCH") {
        const body = JSON.parse(String(init.body)) as Record<string, string>;
        return await new Promise<Response>((resolve) => pending.push({ body, resolve }));
      }
      return new Response(JSON.stringify(profile), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    setAuthToken("user-token");

    function Preferences() {
      const { user, updateDisplayName, updateTheme } = useAuth();
      return (
        <>
          <output>{user.name}</output>
          <output>{user.theme}</output>
          <button type="button" onClick={() => void updateDisplayName("Renamed")}>Rename</button>
          <button type="button" onClick={() => void updateTheme("dark")}>Set dark</button>
        </>
      );
    }

    try {
      render(<AuthProvider><Preferences /></AuthProvider>);
      await waitFor(() => expect(screen.getByText("User")).toBeInTheDocument());
      fireEvent.click(screen.getByRole("button", { name: "Rename" }));
      fireEvent.click(screen.getByRole("button", { name: "Set dark" }));
      await waitFor(() => expect(pending).toHaveLength(2));

      pending[0].resolve(new Response(JSON.stringify({ ...profile, full_name: "Renamed" }), { status: 200 }));
      pending[1].resolve(new Response(JSON.stringify({ ...profile, theme: "dark" }), { status: 200 }));
      await waitFor(() => {
        expect(screen.getByText("Renamed")).toBeInTheDocument();
        expect(screen.getByText("dark")).toBeInTheDocument();
      });
    } finally {
      clearAuthToken();
      vi.unstubAllGlobals();
    }
  });
});
