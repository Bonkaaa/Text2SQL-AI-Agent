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

  it("preserves alias dots and arithmetic punctuation when rebuilding tokenized SQL", () => {
    const line = "r.r_name + 1.25 - l_discount * 2";
    const tokens = tokenizeSqlLine(line);

    expect(tokens.map((token) => token.value).join("")).toBe(line);
    expect(tokens).toContainEqual({ type: "punctuation", value: "." });
    expect(tokens).toContainEqual({ type: "operator", value: "-" });
    expect(tokens).toContainEqual({ type: "number", value: "1.25" });
  });

  it.each([
    "SELECT 'north  and south' AS label FROM region",
    'SELECT o_orderdate::DATE AS "Ngày" FROM orders',
    "SELECT 'a' || 'b' AS joined FROM region",
    "SELECT 'it''s and stays' AS label -- from here\nFROM region",
    'SELECT "order by" FROM region /* where and */',
  ])("preserves SQL literals, quoted names and operators in %s", (sql) => {
    const formatted = formatSql(sql);
    const originalProtected = sql.match(/'(?:(?:'')|[^'])*'|"(?:""|[^"])*"|--[^\n]*|\/\*[\s\S]*?\*\//g) ?? [];
    for (const value of originalProtected) expect(formatted).toContain(value);
    for (const line of formatted.split("\n")) {
      expect(tokenizeSqlLine(line).map((token) => token.value).join("")).toBe(line);
    }
    if (sql.includes("::")) expect(formatted).toContain("::DATE");
    if (sql.includes("||")) expect(formatted).toContain("||");
  });

  it("should handle empty or whitespace sql gracefully", () => {
    expect(formatSql("")).toBe("");
    expect(formatSql("   ")).toBe("");
  });
});
