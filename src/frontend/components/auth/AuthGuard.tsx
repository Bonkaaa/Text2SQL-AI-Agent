"use client";

import React, { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import { getAuthToken } from "@/lib/api-client";

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [isMounted, setIsMounted] = useState(false);

  useEffect(() => {
    setIsMounted(true);
    const token = getAuthToken();
    if (!token && !isAuthenticated) {
      const loginTarget = `/login?from=${encodeURIComponent(pathname || "/workspace")}`;
      if (typeof router.replace === "function") {
        router.replace(loginTarget);
      } else if (typeof router.push === "function") {
        router.push(loginTarget);
      }
    }
  }, [isAuthenticated, pathname, router]);

  if (isMounted && !isAuthenticated && !getAuthToken()) {
    return (
      <div className="min-h-screen w-full flex items-center justify-center bg-canvas">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 rounded-full border-2 border-primary border-t-transparent animate-spin" />
          <span className="text-xs text-muted font-mono">Redirecting to login...</span>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
