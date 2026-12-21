import React from "react";
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { LanguageProvider } from "@/context/LanguageContext";
import { QueryResponse } from "@/types/api";
import { TurnResult } from "../TurnResult";
import { TraceView } from "../views/TraceView";

const response: QueryResponse = {
  session_id: "session", status: "ERROR", question: "Compare revenue",
  tasks: [{ task_id: "t1", status: "FAILED", description:
    "Compare revenue\n=== CANONICAL BACKEND ANALYSIS SCOPE (AUTHORITATIVE) ===\nInternal instructions" }],
};

describe("task descriptions in result views", () => {
  it.each([TurnResult, TraceView])("shows the public description without internal instructions", (View) => {
    const { container } = render(<LanguageProvider initialLocale="en"><View response={response} /></LanguageProvider>);
    expect(container).toHaveTextContent("Compare revenue");
    expect(container).not.toHaveTextContent("CANONICAL BACKEND ANALYSIS SCOPE");
    expect(container).not.toHaveTextContent("Internal instructions");
  });
});
