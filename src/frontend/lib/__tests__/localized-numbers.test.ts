import { describe, expect, it } from "vitest";
import { formatNumber } from "../formatters";

describe("localized numeric display", () => {
  it("preserves decimal precision and sign in Vietnamese", () => {
    expect(formatNumber("-650271694.3800", "vi")).toBe("-650.271.694,3800");
    expect(formatNumber("650271694.3800", "en")).toBe("650,271,694.3800");
  });
  it("leaves nonnumeric values unchanged", () => {
    expect(formatNumber("part-001", "vi")).toBe("part-001");
  });
});
