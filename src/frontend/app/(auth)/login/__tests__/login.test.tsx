import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import LoginPage from "../page";
import { AuthProvider } from "@/context/AuthContext";
import { clearAuthToken, getAuthToken } from "@/lib/api-client";

const navigate = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace: navigate }) }));

describe("Login and registration", () => {
  const fetchMock = vi.fn();

  beforeEach(() => {
    window.history.replaceState(null, "", "/login");
    navigate.mockClear();
    fetchMock.mockReset();
    clearAuthToken();
    vi.stubGlobal("fetch", (input: RequestInfo | URL, init?: RequestInit) => {
      if (String(input).endsWith("/api/v1/auth/options")) {
        return Promise.resolve(new Response(JSON.stringify({ registration_enabled: true })));
      }
      return fetchMock(input, init);
    });
  });
  afterEach(() => { vi.unstubAllGlobals(); });

  function submit() {
    fireEvent.change(screen.getByLabelText("Địa chỉ Email"), { target: { value: "user@example.com" } });
    fireEvent.change(screen.getByLabelText("Mật khẩu"), { target: { value: "test password" } });
    fireEvent.click(screen.getByRole("button", { name: /đăng nhập vào không gian làm việc|tạo tài khoản và đăng nhập/i }));
  }

  it.each([
    ["/login", "/workspace"],
    ["/login?from=%2Fhistory%3Fq%3Dorders", "/history?q=orders"],
    ["/login?from=%2F%09%2F%5B", "/workspace"],
  ])("registers without a role and redirects safely from %s", async (url, destination) => {
    window.history.replaceState(null, "", url);
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({
      access_token: "server-token",
      user: { id: "user", role: "Analyst", full_name: "Example User", email: "user@example.com" },
    }), { status: 201 }));
    render(<AuthProvider><LoginPage /></AuthProvider>);
    expect(screen.getByRole("heading", { name: "Đăng nhập vào QueryPilot" })).toBeInTheDocument();
    expect(screen.queryByText(/tài khoản trải nghiệm nhanh/i)).not.toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Tạo tài khoản" }));
    fireEvent.change(screen.getByLabelText("Họ và tên"), { target: { value: "Example User" } });
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
    submit();
    await waitFor(() => expect(navigate).toHaveBeenCalledWith(destination));
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({
      email: "user@example.com", password: "test password", full_name: "Example User",
    });
    expect(getAuthToken()).toBe("server-token");
  });

  it.each([false, null])("keeps registration hidden when options are unavailable or disabled (%s)", async (enabled) => {
    const options = vi.fn().mockImplementation(() => enabled === null
      ? Promise.reject(new TypeError("offline"))
      : Promise.resolve(new Response(JSON.stringify({ registration_enabled: enabled }))));
    vi.stubGlobal("fetch", options);
    render(<AuthProvider><LoginPage /></AuthProvider>);
    await waitFor(() => expect(options).toHaveBeenCalled());
    expect(screen.queryByRole("button", { name: "Tạo tài khoản" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /đăng nhập vào không gian làm việc/i })).toBeInTheDocument();
  });

  it.each([401, null])("keeps the form open on login failure (%s)", async (status) => {
    if (status) {
      fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({ detail: "Invalid login" }), { status }));
    } else {
      fetchMock.mockRejectedValueOnce(new TypeError("offline"));
    }
    render(<AuthProvider><LoginPage /></AuthProvider>);
    submit();
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(navigate).not.toHaveBeenCalled();
    expect(getAuthToken()).toBeNull();
  });

  it("uses high-contrast tokens on the dark login showcase panel while keeping form controls intact", async () => {
    render(<AuthProvider><LoginPage /></AuthProvider>);
    await screen.findByRole("button", { name: "Tạo tài khoản" });

    const duckdbLabel = screen.getByText("DuckDB");
    expect(duckdbLabel).toHaveClass("text-emerald-400");
    expect(duckdbLabel).not.toHaveClass("text-emerald");

    const tpchLabel = screen.getByText("TPC-H");
    expect(tpchLabel).toHaveClass("text-slate-400");
    expect(tpchLabel).not.toHaveClass("text-slate-500");

    expect(screen.getByLabelText("Địa chỉ Email")).toBeRequired();
    expect(screen.getByLabelText("Mật khẩu")).toBeRequired();
    expect(screen.getByRole("button", { name: /đăng nhập vào không gian làm việc/i })).toBeInTheDocument();
  });
});
