"use client";

import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { UserRole } from "@/types/api";
import {
  AccountProfile,
  ApiError,
  AuthResponse,
  broadcastLogout,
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
  updateAccountName,
  updateAccountTheme,
} from "@/lib/api-client";

type ThemePreference = "light" | "dark" | "system";

interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  isDemo?: boolean;
  theme: ThemePreference;
}

export type PersonaType = "analyst" | "admin" | "business";
type AuthStatus = "checking" | "authenticated" | "anonymous" | "unavailable";
type Registration = Parameters<typeof registerUser>[0];

const guest: UserProfile = { id: "", name: "", email: "", role: "Analyst", theme: "light" };

function applyTheme(theme: ThemePreference): void {
  if (typeof document === "undefined") return;
  const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
  document.documentElement.classList.toggle("dark", theme === "dark" || (theme === "system" && prefersDark));
}

interface AuthContextType {
  user: UserProfile;
  status: AuthStatus;
  isAuthenticated: boolean;
  logoutRequested: boolean;
  completeLogoutRedirect: () => void;
  restoreSession: () => Promise<void>;
  login: (persona: PersonaType) => Promise<void>;
  loginWithCredentials: (email: string, password: string) => Promise<void>;
  register: (payload: Registration) => Promise<void>;
  updateDisplayName: (name: string) => Promise<void>;
  updateTheme: (theme: ThemePreference) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function asUser(profile: AccountProfile): UserProfile {
  if (!profile.id || !["Analyst", "Admin", "BusinessUser"].includes(profile.role)) {
    throw new Error("Invalid account profile");
  }
  return {
    id: profile.id,
    name: profile.full_name,
    email: profile.email,
    role: profile.role,
    isDemo: profile.is_demo,
    theme: profile.theme || "light",
  };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState(guest);
  const [status, setStatus] = useState<AuthStatus>("checking");
  const [logoutRequested, setLogoutRequested] = useState(false);
  const logoutRequestedRef = useRef(false);
  const restoreAttempt = useRef(0);
  const signInAttempt = useRef(0);
  const themeAttempt = useRef(0);

  const resetSession = useCallback(() => {
    restoreAttempt.current += 1;
    applyTheme("light");
    setUser(guest);
    setStatus("anonymous");
  }, []);

  const completeLogoutRedirect = useCallback(() => {
    logoutRequestedRef.current = false;
    setLogoutRequested(false);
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
      applyTheme(restoredUser.theme);
      logoutRequestedRef.current = false;
      setLogoutRequested(false);
      setUser(restoredUser);
      setStatus("authenticated");
    } catch (error) {
      if (attempt !== restoreAttempt.current) return;
      setStatus(error instanceof ApiError && error.status === 401 ? "anonymous" : "unavailable");
    }
  }, []);

  useEffect(() => {
    clearLegacyAuth();
    const unsubscribe = onSessionChanged((reason) => {
      if (reason === "logout") {
        logoutRequestedRef.current = true;
        setLogoutRequested(true);
      }
      resetSession();
      if (!logoutRequestedRef.current) void restoreSession();
    });
    void restoreSession();
    return () => {
      restoreAttempt.current += 1;
      signInAttempt.current += 1;
      unsubscribe();
    };
  }, [resetSession, restoreSession]);

  useEffect(() => {
    applyTheme(user.theme);
    if (user.theme !== "system" || typeof window === "undefined") return;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => applyTheme("system");
    media.addEventListener?.("change", update);
    return () => media.removeEventListener?.("change", update);
  }, [user.theme]);

  async function authenticate(request: Promise<AuthResponse>): Promise<void> {
    const attempt = ++signInAttempt.current;
    restoreAttempt.current += 1;
    const response = await request;
    if (attempt !== signInAttempt.current) return;
    restoreAttempt.current += 1;
    const profile = asUser(response.user);
    if (!response.access_token) throw new Error("Missing access token");
    logoutRequestedRef.current = false;
    setLogoutRequested(false);
    setAuthToken(response.access_token);
    applyTheme(profile.theme);
    setUser(profile);
    setStatus("authenticated");
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        status,
        isAuthenticated: status === "authenticated",
        logoutRequested,
        completeLogoutRedirect,
        restoreSession,
        login: (persona) => authenticate(quickLoginUser(persona)),
        loginWithCredentials: (email, password) => authenticate(loginUser({ email, password })),
        register: (payload) => authenticate(registerUser(payload)),
        updateDisplayName: async (name) => {
          const token = getAuthToken();
          const updated = asUser(await updateAccountName(name));
          if (token === getAuthToken()) setUser((current) => ({ ...current, name: updated.name }));
        },
        updateTheme: async (theme) => {
          const token = getAuthToken();
          const previousTheme = user.theme;
          const attempt = ++themeAttempt.current;
          applyTheme(theme);
          setUser((current) => ({ ...current, theme }));
          try {
            const updated = asUser(await updateAccountTheme(theme));
            if (token === getAuthToken() && attempt === themeAttempt.current) {
              applyTheme(updated.theme);
              setUser((current) => ({ ...current, theme: updated.theme }));
            }
          } catch (error) {
            if (token === getAuthToken() && attempt === themeAttempt.current) {
              applyTheme(previousTheme);
              setUser((current) => ({ ...current, theme: previousTheme }));
            }
            throw error;
          }
        },
        logout: () => {
          signInAttempt.current += 1;
          logoutRequestedRef.current = true;
          setLogoutRequested(true);
          broadcastLogout();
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
