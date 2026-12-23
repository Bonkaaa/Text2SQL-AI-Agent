"use client";

import React, { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const { user, status, logoutRequested, restoreSession } = useAuth();
  const { t } = useLanguage();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous") {
      if (logoutRequested) {
        router.replace("/login");
        return;
      }
      router.replace("/login?from=" + encodeURIComponent((pathname || "/workspace") + window.location.search));
    }
  }, [status, pathname, router, logoutRequested]);

  if (status === "authenticated") return <React.Fragment key={user.id}>{children}</React.Fragment>;

  return (
    <div className="min-h-screen w-full flex flex-col gap-3 items-center justify-center bg-canvas">
      {status === "unavailable" ? (
        <>
          <p role="alert">{t("auth.connectionError")}</p>
          <button type="button" onClick={restoreSession} className="text-primary underline">
            {t("auth.retry")}
          </button>
        </>
      ) : (
        <p role="status">{t("auth.checking")}</p>
      )}
    </div>
  );
}
