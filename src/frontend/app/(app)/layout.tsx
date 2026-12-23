"use client";

import { usePathname } from "next/navigation";
import React from "react";
import { AppSidebar } from "@/components/layout/AppSidebar";
import { AppHeader } from "@/components/layout/AppHeader";
import { AuthGuard } from "@/components/auth/AuthGuard";

export default function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const isWorkspace = pathname === "/workspace";
  return (
    <AuthGuard>
      <div className="flex h-dvh w-full overflow-hidden bg-canvas">
        {/* Fixed Sticky Sidebar */}
        <AppSidebar />

        {/* Main Content Area */}
        <div className="flex min-h-0 min-w-0 flex-1 flex-col">
          <AppHeader />
          <main className={isWorkspace
            ? "flex min-h-0 flex-1 w-full"
            : "min-h-0 flex-1 w-full overflow-y-auto p-4 sm:p-6 md:p-8 max-w-[1600px] mx-auto"}>
            {children}
          </main>
        </div>
      </div>
    </AuthGuard>
  );
}
