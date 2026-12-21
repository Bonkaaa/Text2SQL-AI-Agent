import { describe, expect, it, vi } from "vitest";
import SavedQueriesRedirect from "../page";

const mocks = vi.hoisted(() => ({ redirect: vi.fn() }));

vi.mock("next/navigation", () => ({ redirect: mocks.redirect }));

describe("Legacy saved queries route", () => {
  it("redirects to the workspace", () => {
    SavedQueriesRedirect();

    expect(mocks.redirect).toHaveBeenCalledWith("/workspace");
  });
});
