import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { InlineAnswer } from "../InlineAnswer";
import { displayTableCell } from "@/lib/table-display";

describe("answer presentation", () => {
  it("renders lists and emphasis while excluding HTML and external images", () => {
    const { container } = render(<InlineAnswer text={"**Kết luận**\n\n- Ý một\n- Ý hai\n\n<img src=x onerror=alert(1)>\n\n![ảnh](https://example.com/a.png)\n\n[x](javascript:alert(1))"} />);
    expect(screen.getByText("Kết luận").tagName).toBe("STRONG");
    expect(container.querySelectorAll("li")).toHaveLength(2);
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector("[onerror]")).toBeNull();
    expect(screen.getByText("x").getAttribute("href")).not.toMatch(/^javascript:/i);
  });

  it("localizes display values without translating unrelated columns", () => {
    expect(displayTableCell("customer_region", "AFRICA", "vi")).toBe("Châu Phi");
    expect(displayTableCell("customer_region", "AFRICA", "en")).toBe("AFRICA");
    expect(displayTableCell("customer_name", "AFRICA", "vi")).toBe("AFRICA");
    expect(displayTableCell("order_count", 4686, "vi")).toBe("4.686");
    expect(displayTableCell("amount", "4.686", "vi", true)).toBe("4,686");
    expect(displayTableCell("customer_region", "UNKNOWN", "vi")).toBe("UNKNOWN");
  });
});
