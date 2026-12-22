import { formatNumber } from "./formatters";

const regionNames: Record<string, string> = {
  AFRICA: "Châu Phi",
  AMERICA: "Châu Mỹ",
  ASIA: "Châu Á",
  EUROPE: "Châu Âu",
  "MIDDLE EAST": "Trung Đông",
};

const regionColumns = new Set([
  "region", "region_name", "r_name", "customer_region", "supplier_region",
  "customers_region", "suppliers_region",
]);

/** Format a cell for display without changing the stored row or its keys. */
export function displayTableCell(
  column: string,
  value: unknown,
  locale: "vi" | "en",
  numeric = false,
): string {
  if (value === null || value === undefined) return "";
  if ((numeric || typeof value === "number") &&
      (typeof value === "string" || typeof value === "number")) {
    return formatNumber(value, locale);
  }
  const text = String(value);
  if (locale === "vi" && regionColumns.has(column.toLowerCase())) {
    return regionNames[text.toUpperCase()] ?? text;
  }
  return text;
}
