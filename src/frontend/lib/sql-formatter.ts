/**
 * Zero-dependency SQL Formatter & Syntax Tokenizer (/ponytail minimal approach).
 * Provides clean indentation, uppercase keywords, and tokenization for dark IDE view.
 */

export interface SqlToken {
  type: "keyword" | "function" | "string" | "number" | "comment" | "operator" | "punctuation" | "identifier" | "whitespace";
  value: string;
}

const SQL_KEYWORDS = new Set([
  "SELECT", "FROM", "WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "CROSS", "FULL",
  "ON", "GROUP", "BY", "ORDER", "HAVING", "LIMIT", "OFFSET", "AND", "OR", "NOT", "IN",
  "IS", "NULL", "AS", "WITH", "UNION", "ALL", "DISTINCT", "BETWEEN", "LIKE", "ILIKE",
  "EXISTS", "CASE", "WHEN", "THEN", "ELSE", "END", "ASC", "DESC", "OVER", "PARTITION"
]);

const SQL_FUNCTIONS = new Set([
  "COUNT", "SUM", "AVG", "MIN", "MAX", "ROUND", "COALESCE", "NULLIF", "CAST",
  "RANK", "DENSE_RANK", "NTILE", "ROW_NUMBER", "DATE_TRUNC", "CONCAT", "SUBSTR",
  "EXTRACT", "NOW", "CURRENT_DATE", "UPPER", "LOWER", "TRIM", "ABS", "FLOOR", "CEIL"
]);

/**
 * Format a raw SQL string into structured, readable multi-line SQL.
 */
export function formatSql(sql: string): string {
  if (!sql || !sql.trim()) return "";

  // Keep literals, quoted identifiers and comments opaque while formatting.
  const protectedParts: string[] = [];
  let marker = "__SQL_PROTECTED_";
  while (sql.includes(marker)) marker += "_";
  const protectedSql = sql.replace(
    /[eE]'(?:''|\\[\s\S]|[^'\\])*'|'(?:''|[^'])*'|"(?:""|[^"])*"|(\$(?:[A-Za-z_][A-Za-z_0-9]*)?\$)[\s\S]*?\1|--[^\r\n]*(?:\r?\n|$)|\/\*[\s\S]*?\*\//g,
    (part) => {
      const index = protectedParts.push(part) - 1;
      return marker + index + "__";
    }
  );
  let cleaned = protectedSql.trim().replace(/\s+/g, " ");

  // 2. Normalize and uppercase known multi-word & single-word clauses
  const majorClauses = [
    "UNION ALL", "UNION", "GROUP BY", "ORDER BY", "LEFT JOIN", "RIGHT JOIN",
    "INNER JOIN", "FULL JOIN", "CROSS JOIN", "JOIN", "SELECT", "FROM",
    "WHERE", "HAVING", "LIMIT", "OFFSET", "WITH"
  ];

  for (const clause of majorClauses) {
    const regex = new RegExp(`\\b${clause}\\b`, "gi");
    cleaned = cleaned.replace(regex, (match) => `\n${match.toUpperCase()}`);
  }

  // 3. Sub-clauses that should start on new indented lines (ON, AND, OR)
  cleaned = cleaned.replace(/\b(ON)\b/gi, "\n  ON");
  cleaned = cleaned.replace(/\b(AND)\b/gi, "\n  AND");
  cleaned = cleaned.replace(/\b(OR)\b/gi, "\n  OR");

  // 4. Clean consecutive newlines and indent clauses
  const lines = cleaned.split("\n").map((l) => l.trim()).filter(Boolean);
  const formattedLines: string[] = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const upper = line.toUpperCase();

    // Uppercase leading keywords in the line
    let formattedLine = line.replace(/\b([a-zA-Z_]+)\b/g, (word) => {
      const wUpper = word.toUpperCase();
      if (SQL_KEYWORDS.has(wUpper) || SQL_FUNCTIONS.has(wUpper)) {
        return wUpper;
      }
      return word;
    });

    if (
      upper.startsWith("SELECT") ||
      upper.startsWith("FROM") ||
      upper.startsWith("WHERE") ||
      upper.startsWith("GROUP BY") ||
      upper.startsWith("ORDER BY") ||
      upper.startsWith("HAVING") ||
      upper.startsWith("LIMIT") ||
      upper.startsWith("WITH") ||
      upper.startsWith("UNION")
    ) {
      formattedLines.push(formattedLine);
    } else if (
      upper.startsWith("JOIN") ||
      upper.startsWith("LEFT JOIN") ||
      upper.startsWith("INNER JOIN") ||
      upper.startsWith("RIGHT JOIN") ||
      upper.startsWith("CROSS JOIN")
    ) {
      formattedLines.push(`  ${formattedLine}`);
    } else if (upper.startsWith("ON") || upper.startsWith("AND") || upper.startsWith("OR")) {
      formattedLines.push(`    ${formattedLine}`);
    } else {
      formattedLines.push(`  ${formattedLine}`);
    }
  }

  return formattedLines.join("\n").replace(
    new RegExp(marker + "(\\d+)__", "g"),
    (_, index: string) => protectedParts[Number(index)]
  );
}

/**
 * Tokenize a line of SQL for syntax highlighting in IDE display.
 */
export function tokenizeSqlLine(line: string): SqlToken[] {
  const tokens: SqlToken[] = [];
  const regex = /(\s+)|(--[^\n]*|\/\*[\s\S]*?\*\/)|([eE]'(?:''|\\[\s\S]|[^'\\])*'|'(?:''|[^'])*'|"(?:""|[^"])*")|(\d+(?:\.\d+)?)|([a-zA-Z_][a-zA-Z0-9_$]*)|(::|[=<>!+*\/%|:-]+|[\s\S])/g;

  let match: RegExpExecArray | null;
  while ((match = regex.exec(line)) !== null) {
    const [full, whitespace, comment, str, num, word, punct] = match;

    if (whitespace) {
      tokens.push({ type: "whitespace", value: whitespace });
    } else if (comment) {
      tokens.push({ type: "comment", value: comment });
    } else if (str) {
      tokens.push({ type: "string", value: str });
    } else if (num) {
      tokens.push({ type: "number", value: num });
    } else if (word) {
      const upper = word.toUpperCase();
      if (SQL_KEYWORDS.has(upper)) {
        tokens.push({ type: "keyword", value: word });
      } else if (SQL_FUNCTIONS.has(upper)) {
        tokens.push({ type: "function", value: word });
      } else {
        tokens.push({ type: "identifier", value: word });
      }
    } else if (punct) {
      if (["=", "<", ">", "<=", ">=", "!=", "+", "-", "*", "/"].includes(punct)) {
        tokens.push({ type: "operator", value: punct });
      } else {
        tokens.push({ type: "punctuation", value: punct });
      }
    }
  }

  return tokens;
}
