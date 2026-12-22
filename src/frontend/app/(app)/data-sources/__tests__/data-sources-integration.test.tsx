import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import DataSourcesPage from "../page";
import { TPCH_TABLES } from "@/data/tpchCatalog";
import { LanguageProvider } from "@/context/LanguageContext";

const mocks = vi.hoisted(() => ({
  push: vi.fn(),
  fetchSchema: vi.fn(),
}));

const mockPush = mocks.push;
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
  }),
}));

vi.mock("@/lib/api-client", () => ({
  fetchDataDictionary: mocks.fetchSchema,
}));

describe("Data Sources Full Integration Flow (TDD Suite 5)", () => {
  beforeEach(() => {
    mockPush.mockClear();
    mocks.fetchSchema.mockReset().mockResolvedValue(
      Object.fromEntries(TPCH_TABLES.map((table) => [
        table.name,
        table.columns.map((column) => ({
          name: column.name,
          type: column.type,
          nullable: column.nullable,
          restricted: false,
        })),
      ])),
    );
  });

  it("renders the live TPC-H schema and opens a reviewable chat draft", async () => {
    render(
      <LanguageProvider initialLocale="en">
        <DataSourcesPage />
      </LanguageProvider>,
    );

    expect(await screen.findByText(/Data sources & Schema/i)).toBeInTheDocument();
    expect(screen.getByText(/DuckDB TPC-H warehouse/i)).toBeInTheDocument();
    expect(await screen.findByText(/Connected|Đã kết nối/i)).toBeInTheDocument();

    expect(screen.getAllByText("orders").length).toBeGreaterThan(0);
    expect(screen.getByText("lineitem")).toBeInTheDocument();
    expect(screen.getByText(/o_totalprice/i)).toBeInTheDocument();
    expect(screen.getAllByText(/PK/i).length).toBeGreaterThan(0);

    const askBtn = screen.getByRole("button", { name: /Hỏi về bảng này/i });
    fireEvent.click(askBtn);

    await waitFor(() =>
      expect(mockPush).toHaveBeenCalledWith(expect.stringContaining("/workspace?draft=")),
    );
  });
});
