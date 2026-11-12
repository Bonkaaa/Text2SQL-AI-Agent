"use client";

import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { UserRole } from "@/types/api";
import {
  AccountProfile,
  ApiError,
  AuthResponse,
  bindAuthToken,
  clearAuthToken,
  clearLegacyAuth,
  getAuthToken,
  getCurrentUser,
  loginUser,
  onSessionChanged,
  quickLoginUser,
  registerUser,
  setAuthToken,
} from "@/lib/api-client";

interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: UserRole;
}

export type PersonaType = "analyst" | "admin" | "business";
type AuthStatus = "checking" | "authenticated" | "anonymous" | "unavailable";
type Registration = Parameters<typeof registerUser>[0];

const guest: UserProfile = { id: "", name: "", email: "", role: "Analyst" };

interface AuthContextType {
  user: UserProfile;
  status: AuthStatus;
  isAuthenticated: boolean;
  restoreSession: () => Promise<void>;
  login: (persona: PersonaType) => Promise<void>;
  loginWithCredentials: (email: string, password: string) => Promise<void>;
  register: (payload: Registration) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function asUser(profile: AccountProfile): UserProfile {
  if (!profile.id || !["Analyst", "Admin", "BusinessUser"].includes(profile.role)) {
    throw new Error("Invalid account profile");
  }
  return { id: profile.id, name: profile.full_name, email: profile.email, role: profile.role };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState(guest);
  const [status, setStatus] = useState<AuthStatus>("checking");
  const restoreAttempt = useRef(0);
  const signInAttempt = useRef(0);

  const resetSession = useCallback(() => {
    restoreAttempt.current += 1;
    setUser(guest);
    setStatus("anonymous");
  }, []);

  const restoreSession = useCallback(async () => {
    const attempt = ++restoreAttempt.current;
    const token = getAuthToken();
    if (!token) {
      setStatus("anonymous");
      return;
    }

    setStatus("checking");
    try {
      const profile = await getCurrentUser(token);
      if (attempt !== restoreAttempt.current || token !== getAuthToken()) return;
      const restoredUser = asUser(profile);
      bindAuthToken(token);
      setUser(restoredUser);
      setStatus("authenticated");
    } catch (error) {
      if (attempt !== restoreAttempt.current) return;
      setStatus(error instanceof ApiError && error.status === 401 ? "anonymous" : "unavailable");
    }
  }, []);

  useEffect(() => {
    clearLegacyAuth();
    const unsubscribe = onSessionChanged(() => {
      resetSession();
      void restoreSession();
    });
    void restoreSession();
    return () => {
      restoreAttempt.current += 1;
      signInAttempt.current += 1;
      unsubscribe();
    };
  }, [resetSession, restoreSession]);

  async function authenticate(request: Promise<AuthResponse>): Promise<void> {
    const attempt = ++signInAttempt.current;
    restoreAttempt.current += 1;
    const response = await request;
    if (attempt !== signInAttempt.current) return;
    restoreAttempt.current += 1;
    const profile = asUser(response.user);
    if (!response.access_token) throw new Error("Missing access token");
    setAuthToken(response.access_token);
    setUser(profile);
    setStatus("authenticated");
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        status,
        isAuthenticated: status === "authenticated",
        restoreSession,
        login: (persona) => authenticate(quickLoginUser(persona)),
        loginWithCredentials: (email, password) => authenticate(loginUser({ email, password })),
        register: (payload) => authenticate(registerUser(payload)),
        logout: () => {
          signInAttempt.current += 1;
          clearAuthToken();
          resetSession();
        },
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within an AuthProvider");
  return context;
}
