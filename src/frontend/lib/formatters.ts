export function formatCurrency(value: number | string): string {
  if (typeof value === "string" && /^-?\d+(?:\.\d+)?$/.test(value.trim())) {
    return `$${formatNumber(value)}`;
  }
  const num = typeof value === "string" ? parseFloat(value) : value;
  if (isNaN(num)) return String(value);

  if (Math.abs(num) >= 1_000_000) {
    return `$${(num / 1_000_000).toFixed(1)}M`;
  }
  if (Math.abs(num) >= 1_000) {
    return `$${(num / 1_000).toFixed(1)}K`;
  }
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(num);
}

export function formatNumber(value: number | string, locale: "vi" | "en" = "en"): string {
  if (typeof value === "string") {
    const match = value.trim().match(/^(-?)(\d+)(?:\.(\d+))?$/);
    if (!match) return value;
    const [, sign, integer, fraction] = match;
    const grouped = integer.replace(/\B(?=(\d{3})+(?!\d))/g, locale === "vi" ? "." : ",");
    return `${sign}${grouped}${fraction ? `${locale === "vi" ? "," : "."}${fraction}` : ""}`;
  }
  if (!Number.isFinite(value)) return String(value);
  return new Intl.NumberFormat(locale === "vi" ? "vi-VN" : "en-US").format(value);
}

/** Localize the English-formatted numeric display emitted by the verification ledger. */
export function formatVerifiedDisplay(value: string, locale: "vi" | "en"): string {
  const match = value.match(/^([+-]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(%?)$/);
  if (!match) return value;
  return match[1] + formatNumber(match[2].replaceAll(",", "") + (match[3] ?? ""), locale) + match[4];
}

export function compareDecimalStrings(left: string, right: string): number | null {
  const parse = (value: string) => {
    const match = value.trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
    if (!match) return null;
    const [, rawSign, rawInteger, rawFraction = ""] = match;
    const integer = rawInteger.replace(/^0+(?=\d)/, "");
    const fraction = rawFraction.replace(/0+$/, "");
    const zero = /^0+$/.test(integer) && fraction.length === 0;
    return { sign: zero ? 1 : rawSign === "-" ? -1 : 1, integer, fraction };
  };
  const a = parse(left);
  const b = parse(right);
  if (!a || !b) return null;
  if (a.sign !== b.sign) return a.sign < b.sign ? -1 : 1;
  const direction = a.sign;
  let compared = a.integer.length === b.integer.length
    ? a.integer.localeCompare(b.integer)
    : a.integer.length < b.integer.length ? -1 : 1;
  if (compared === 0) {
    const width = Math.max(a.fraction.length, b.fraction.length);
    compared = a.fraction.padEnd(width, "0").localeCompare(b.fraction.padEnd(width, "0"));
  }
  return compared * direction;
}

export function formatDuration(ms?: number): string {
  if (!ms || ms <= 0) return "0ms";
  if (ms >= 1000) {
    return `${(ms / 1000).toFixed(2)}s`;
  }
  return `${Math.round(ms)}ms`;
}
