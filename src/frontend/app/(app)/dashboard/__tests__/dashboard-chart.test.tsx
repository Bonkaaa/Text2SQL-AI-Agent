import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { ActivityChart } from "@/components/dashboard/ActivityChart";

describe("Dashboard activity chart", () => {
  it("renders the seven days supplied by the server", async () => {
    render(
      <ActivityChart
        locale="en"
        activity={Array.from({ length: 7 }, (_, index) => ({
          date: `2026-11-${String(index + 11).padStart(2, "0")}`,
          count: index,
          success: Math.max(index - 1, 0),
        }))}
      />,
    );

    expect(await screen.findByTestId("activity-chart-container")).toBeInTheDocument();
  });
});
