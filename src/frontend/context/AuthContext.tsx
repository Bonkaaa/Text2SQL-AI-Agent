"use client";

import React, { createContext, useContext, useState, useEffect } from "react";
import { UserRole } from "@/types/api";
import {
  getAuthToken,
  setAuthToken,
  clearAuthToken,
  quickLoginUser,
  loginUser,
  registerUser,
  getCurrentUser,
} from "@/lib/api-client";

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  adminToken?: string;
  avatarUrl?: string;
}

export type PersonaType = "analyst" | "admin" | "business";

export const PRESET_PERSONAS: Record<PersonaType, UserProfile> = {
  analyst: {
    id: "analyst_alex",
    name: "Alex Chen",
    email: "alex.chen@enterprise.ai",
    role: "Analyst",
  },
  admin: {
    id: "admin_lead",
    name: "Sarah Data Lead",
    email: "sarah.lead@enterprise.ai",
    role: "Admin",
    adminToken: "admin_secret_token_2026",
  },
  business: {
    id: "business_marcus",
    name: "Marcus Brody",
    email: "marcus.brody@enterprise.ai",
    role: "Business_User",
  },
};

const STORAGE_KEY = "querypilot_auth_user";
const LOGGED_OUT_KEY = "querypilot_logged_out";

interface AuthContextType {
  user: UserProfile;
  isAuthenticated: boolean;
  login: (persona: PersonaType, customProfile?: Partial<UserProfile>) => Promise<void>;
  loginWithCredentials: (email: string, password: string) => Promise<void>;
  register: (payload: { email: string; password: string; full_name: string; role?: string }) => Promise<void>;
  logout: () => void;
  switchRole: (role: UserRole) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile>(() => {
    if (typeof window !== "undefined") {
      try {
        const stored = localStorage.getItem(STORAGE_KEY);
        if (stored) {
          return JSON.parse(stored);
        }
      } catch {
        // Fallback
      }
    }
    return PRESET_PERSONAS.analyst;
  });

  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(() => {
    if (typeof window !== "undefined") {
      try {
        if (localStorage.getItem(LOGGED_OUT_KEY) === "true") {
          return false;
        }
        const hasToken = getAuthToken() !== null;
        const hasStoredUser = localStorage.getItem(STORAGE_KEY) !== null;
        return Boolean(hasToken && hasStoredUser);
      } catch {
        return false;
      }
    }
    return false;
  });

  // Khôi phục thông tin từ JWT Token khi tải ứng dụng nếu có
  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      try {
        localStorage.removeItem(STORAGE_KEY);
      } catch {
        // Ignore
      }
      setIsAuthenticated(false);
      return;
    }

    getCurrentUser()
        .then((profile) => {
          if (profile && profile.id) {
            const mappedRole =
              profile.role === "Admin"
                ? "Admin"
                : profile.role === "Business_User"
                ? "Business_User"
                : "Analyst";
            const updated: UserProfile = {
              id: profile.id,
              name: profile.full_name || profile.id,
              email: profile.email,
              role: mappedRole as UserRole,
              adminToken: mappedRole === "Admin" ? "admin_secret_token_2026" : undefined,
            };
            setUser(updated);
            setIsAuthenticated(true);
            try {
              localStorage.removeItem(LOGGED_OUT_KEY);
              localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
            } catch {
              // Ignore
            }
          }
        })
        .catch((err) => {
          if (err && String(err.message).includes("401")) {
            clearAuthToken();
            setIsAuthenticated(false);
          }
        });
  }, []);

  const login = async (persona: PersonaType, customProfile?: Partial<UserProfile>): Promise<void> => {
    const base = PRESET_PERSONAS[persona] || PRESET_PERSONAS.analyst;
    const updated: UserProfile = {
      ...base,
      ...customProfile,
    };
    setUser(updated);
    setIsAuthenticated(true);
    if (typeof window !== "undefined") {
      try {
        localStorage.removeItem(LOGGED_OUT_KEY);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
        // Đặt trước demo token để đảm bảo cookie luôn có sẵn ngay lập tức
        setAuthToken(`demo_jwt_${persona}_${Date.now()}`);
      } catch {
        // Ignore storage errors
      }
    }

    // Đợi API backend phản hồi để đảm bảo có JWT token thật trước khi điều hướng
    try {
      const res = await quickLoginUser(persona);
      if (res && res.access_token) {
        setAuthToken(res.access_token);
      }
    } catch {
      // Giữ phiên demo an toàn nếu backend chưa sẵn sàng
    }
  };

  const loginWithCredentials = async (email: string, password: string) => {
    const res = await loginUser({ email, password });
    const mappedRole =
      res.user.role === "Admin"
        ? "Admin"
        : res.user.role === "Business_User"
        ? "Business_User"
        : "Analyst";
    const updated: UserProfile = {
      id: res.user.id,
      name: res.user.full_name || res.user.id,
      email: res.user.email,
      role: mappedRole as UserRole,
      adminToken: mappedRole === "Admin" ? "admin_secret_token_2026" : undefined,
    };
    setUser(updated);
    setIsAuthenticated(true);
    if (typeof window !== "undefined") {
      try {
        localStorage.removeItem(LOGGED_OUT_KEY);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      } catch {
        // Ignore
      }
    }
  };

  const register = async (payload: {
    email: string;
    password: string;
    full_name: string;
    role?: string;
  }) => {
    const res = await registerUser(payload);
    const mappedRole =
      res.user.role === "Admin"
        ? "Admin"
        : res.user.role === "Business_User"
        ? "Business_User"
        : "Analyst";
    const updated: UserProfile = {
      id: res.user.id,
      name: res.user.full_name || res.user.id,
      email: res.user.email,
      role: mappedRole as UserRole,
      adminToken: mappedRole === "Admin" ? "admin_secret_token_2026" : undefined,
    };
    setUser(updated);
    setIsAuthenticated(true);
    if (typeof window !== "undefined") {
      try {
        localStorage.removeItem(LOGGED_OUT_KEY);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      } catch {
        // Ignore
      }
    }
  };

  const switchRole = (role: UserRole) => {
    const updated: UserProfile = {
      ...user,
      role,
      adminToken: role === "Admin" ? "admin_secret_token_2026" : undefined,
    };
    setUser(updated);
    if (typeof window !== "undefined") {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      } catch {
        // Ignore
      }
    }
  };

  const logout = () => {
    setIsAuthenticated(false);
    setUser(PRESET_PERSONAS.analyst);
    clearAuthToken();
    if (typeof window !== "undefined") {
      try {
        localStorage.removeItem(STORAGE_KEY);
        localStorage.setItem(LOGGED_OUT_KEY, "true");
      } catch {
        // Ignore
      }
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated,
        login,
        loginWithCredentials,
        register,
        logout,
        switchRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
