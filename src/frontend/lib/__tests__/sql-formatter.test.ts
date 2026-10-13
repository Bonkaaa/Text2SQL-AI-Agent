import { describe, it, expect } from "vitest";
import { formatSql, tokenizeSqlLine } from "../sql-formatter";

describe("SQL Formatter & Highlighter (TDD)", () => {
  it("should format single-line SQL into multi-line indented SQL", () => {
    const rawSql =
      "select i_item_id, sum(ss_net_paid) as revenue from store_sales join date_dim on ss_sold_date_sk = d_date_sk where d_year = 2001 group by i_item_id order by revenue desc limit 10;";
    const formatted = formatSql(rawSql);

    expect(formatted).toContain("SELECT");
    expect(formatted).toContain("FROM store_sales");
    expect(formatted).toContain("JOIN date_dim");
    expect(formatted).toContain("ON ss_sold_date_sk = d_date_sk");
    expect(formatted).toContain("WHERE d_year = 2001");
    expect(formatted).toContain("GROUP BY i_item_id");
    expect(formatted).toContain("ORDER BY revenue DESC");
    expect(formatted).toContain("LIMIT 10;");
    // Ensure multiple lines
    expect(formatted.split("\n").length).toBeGreaterThan(5);
  });

  it("should uppercase SQL keywords", () => {
    const rawSql = "select count(*) from item where i_category = 'Electronics';";
    const formatted = formatSql(rawSql);
    expect(formatted).toContain("SELECT");
    expect(formatted).toContain("FROM");
    expect(formatted).toContain("WHERE");
    expect(formatted).toContain("'Electronics'");
  });

  it("should tokenize SQL tokens into keywords, functions, strings, numbers, and identifiers", () => {
    const line = "  SELECT SUM(ss_net_paid) AS total_paid, 100 AS limit_val, 'Store' AS channel";
    const tokens = tokenizeSqlLine(line);

    const types = tokens.map((t) => t.type);
    expect(types).toContain("keyword"); // SELECT, AS
    expect(types).toContain("function"); // SUM
    expect(types).toContain("number"); // 100
    expect(types).toContain("string"); // 'Store'
    expect(types).toContain("identifier"); // ss_net_paid, total_paid
  });

  it("should handle empty or whitespace sql gracefully", () => {
    expect(formatSql("")).toBe("");
    expect(formatSql("   ")).toBe("");
  });
});
