"use client";

import { useEffect, useState } from "react";
import { flushSync } from "react-dom";

function commitPrintMode(setter: (value: boolean) => void, next: boolean) {
  try {
    flushSync(() => setter(next));
  } catch {
    setter(next);
  }
}

export function usePrintMode(disabled = false) {
  const [isPrintMode, setPrintMode] = useState(false);

  useEffect(() => {
    if (disabled || typeof window === "undefined") {
      setPrintMode(false);
      return;
    }

    const mediaQuery =
      typeof window.matchMedia === "function" ? window.matchMedia("print") : null;
    if (mediaQuery?.matches) {
      setPrintMode(true);
    }

    const handleBeforePrint = () => commitPrintMode(setPrintMode, true);
    const handleAfterPrint = () => commitPrintMode(setPrintMode, false);
    const handleMediaChange = (event: MediaQueryListEvent) => {
      commitPrintMode(setPrintMode, event.matches);
    };

    window.addEventListener("beforeprint", handleBeforePrint);
    window.addEventListener("afterprint", handleAfterPrint);
    mediaQuery?.addEventListener?.("change", handleMediaChange);

    return () => {
      window.removeEventListener("beforeprint", handleBeforePrint);
      window.removeEventListener("afterprint", handleAfterPrint);
      mediaQuery?.removeEventListener?.("change", handleMediaChange);
    };
  }, [disabled]);

  return { isPrintMode, setPrintMode };
}
