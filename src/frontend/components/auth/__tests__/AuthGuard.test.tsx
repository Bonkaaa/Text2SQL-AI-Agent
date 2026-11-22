import { render, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthGuard } from "../AuthGuard";

const mocks = vi.hoisted(() => ({
  logoutRequested: false,
  replace: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  usePathname: () => "/workspace",
  useRouter: () => ({ replace: mocks.replace }),
}));
vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({ status: "anonymous", logoutRequested: mocks.logoutRequested, restoreSession: vi.fn() }),
}));
vi.mock("@/context/LanguageContext", () => ({ useLanguage: () => ({ t: (key: string) => key }) }));

describe("AuthGuard redirects", () => {
  beforeEach(() => {
    window.history.replaceState(window.history.state, "", "/workspace?conversation=previous-user");
    mocks.logoutRequested = false;
    mocks.replace.mockReset();
  });

  it("does not forward private route state after an explicit sign out", async () => {
    mocks.logoutRequested = true;

    render(<AuthGuard><div>Workspace</div></AuthGuard>);

    await waitFor(() => expect(mocks.replace).toHaveBeenCalledWith("/login"));
  });

  it("preserves a deep link when a session expires", async () => {
    render(<AuthGuard><div>Workspace</div></AuthGuard>);

    await waitFor(() => expect(mocks.replace).toHaveBeenCalledWith(
      "/login?from=%2Fworkspace%3Fconversation%3Dprevious-user",
    ));
  });
});
