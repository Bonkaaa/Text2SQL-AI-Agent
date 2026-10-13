"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Sparkles,
  User,
  Shield,
  Briefcase,
  Check,
  ArrowRight,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { useAuth, PersonaType, PRESET_PERSONAS } from "@/context/AuthContext";
import { getAuthToken } from "@/lib/api-client";

export default function LoginPage() {
  const router = useRouter();
  const { isAuthenticated, login, loginWithCredentials, register } = useAuth();
  const [selectedPersona, setSelectedPersona] = useState<PersonaType>("analyst");
  const [isSignUp, setIsSignUp] = useState(false);
  const [fullName, setFullName] = useState("Alex Chen");
  const [email, setEmail] = useState(PRESET_PERSONAS.analyst.email);
  const [password, setPassword] = useState("••••••••••••");
  const [role, setRole] = useState("Analyst");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const getRedirectTarget = (): string => {
    if (typeof window !== "undefined") {
      try {
        const params = new URLSearchParams(window.location.search);
        const from = params.get("from");
        if (from && from.startsWith("/")) {
          return from;
        }
      } catch {
        // ignore
      }
    }
    return "/workspace";
  };

  React.useEffect(() => {
    // Chỉ tự động chuyển hướng khi vừa nạp trang nếu đã có token đăng nhập từ trước
    const existingToken = getAuthToken();
    if (existingToken) {
      const target = getRedirectTarget();
      if (typeof router.replace === "function") {
        router.replace(target);
      } else if (typeof router.push === "function") {
        router.push(target);
      }
    }
  }, [router]);

  const handleSelectPersona = (persona: PersonaType) => {
    setSelectedPersona(persona);
    setEmail(PRESET_PERSONAS[persona].email);
    setFullName(PRESET_PERSONAS[persona].name);
    setPassword("••••••••••••");
    setErrorMessage(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    const target = getRedirectTarget();

    if (isSignUp) {
      setIsLoading(true);
      register({
        email: email.trim(),
        password,
        full_name: fullName.trim(),
        role,
      })
        .then(() => router.push(target))
        .catch((err: any) => setErrorMessage(err.message || "Đăng ký thất bại."))
        .finally(() => setIsLoading(false));
      return;
    }

    if (password !== "••••••••••••") {
      setIsLoading(true);
      loginWithCredentials(email.trim(), password)
        .then(() => router.push(target))
        .catch((err: any) => setErrorMessage(err.message || "Đăng nhập thất bại."))
        .finally(() => setIsLoading(false));
      return;
    }

    // 1-Click demo persona: điều hướng đồng bộ ngay lập tức
    login(selectedPersona);
    router.push(target);
  };

  return (
    <div className="min-h-screen flex items-stretch">
      {/* Left Artwork & Slogan Panel (45%) */}
      <div className="hidden lg:flex lg:w-5/12 bg-slate-950 text-white flex-col justify-between p-10 border-r border-slate-800 relative overflow-hidden">
        <div className="absolute -top-32 -left-32 w-96 h-96 bg-primary/20 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-32 -right-32 w-96 h-96 bg-emerald/10 rounded-full blur-3xl pointer-events-none" />

        {/* Brand Top */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-primary text-white grid place-items-center shadow-lg font-bold">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <span className="font-extrabold text-base tracking-tight block">
              QueryPilot
            </span>
            <span className="text-[10px] text-slate-400 uppercase tracking-widest block font-mono">
              AI Data Workspace
            </span>
          </div>
        </div>

        {/* Center Pitch & Trust Badges */}
        <div className="relative z-10 space-y-6 my-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900 border border-slate-800 text-[11px] text-slate-300">
            <span className="w-2 h-2 rounded-full bg-emerald animate-pulse" />
            <span>TPC-H Benchmark (8 Tables)</span>
          </div>

          <h1 className="text-3xl font-extrabold leading-tight tracking-tight text-slate-100">
            Turn business questions into verified SQL & visualizations.
          </h1>

          <p className="text-xs text-slate-400 leading-relaxed max-w-md">
            QueryPilot provides self-service enterprise analytics across Supply Chain & Commercial Distribution — protected by deterministic AST sanitization and RBAC cost guards.
          </p>

          <div className="grid grid-cols-2 gap-3 pt-4 border-t border-slate-800/80">
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xl font-extrabold text-white font-mono block">
                8 Tables
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                Relational OLAP schema
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xl font-extrabold text-emerald font-mono block">
                100% Verified
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                sqlglot AST checks
              </span>
            </div>
          </div>
        </div>

        {/* Bottom Quote */}
        <div className="relative z-10 p-3.5 rounded-xl bg-slate-900/40 border border-slate-800 text-xs text-slate-400 flex items-center justify-between">
          <span>Version 4.0 · DuckDB In-Memory OLAP</span>
          <span className="font-mono text-[10px] text-slate-500">TPC-H Benchmark</span>
        </div>
      </div>

      {/* Right Login & Persona Selection Panel (55%) */}
      <div className="flex-1 flex flex-col justify-center items-center p-6 sm:p-12 bg-canvas">
        <div className="w-full max-w-md space-y-6">
          {/* Header */}
          <div className="space-y-1">
            <h2 className="text-2xl font-extrabold tracking-tight text-foreground">
              Welcome to QueryPilot
            </h2>
            <p className="text-xs text-muted leading-relaxed">
              Sign in to access self-service analytics workspace or select a demo role below.
            </p>
          </div>

          {/* Quick Demo Personas */}
          <div className="space-y-2">
            <span className="text-[10px] font-bold uppercase tracking-wider text-muted block">
              1-Click Demo Persona
            </span>
            <div className="grid grid-cols-3 gap-2">
              {/* Analyst */}
              <button
                type="button"
                onClick={() => handleSelectPersona("analyst")}
                className={`p-2.5 rounded-xl text-left border transition-all ${
                  selectedPersona === "analyst"
                    ? "bg-surface border-primary ring-2 ring-primary/20 shadow-sm"
                    : "bg-surface-2 border-line hover:bg-surface text-muted"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <div className="p-1 rounded-md bg-primary-soft text-primary">
                    <User className="w-3 h-3" />
                  </div>
                  {selectedPersona === "analyst" && (
                    <Check className="w-3 h-3 text-primary" />
                  )}
                </div>
                <strong className="text-[11px] font-bold text-foreground block truncate">
                  Alex Chen
                </strong>
                <span className="text-[9px] text-muted block truncate">
                  Analyst
                </span>
              </button>

              {/* Admin */}
              <button
                type="button"
                onClick={() => handleSelectPersona("admin")}
                className={`p-2.5 rounded-xl text-left border transition-all ${
                  selectedPersona === "admin"
                    ? "bg-surface border-primary ring-2 ring-primary/20 shadow-sm"
                    : "bg-surface-2 border-line hover:bg-surface text-muted"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <div className="p-1 rounded-md bg-emerald-soft text-emerald">
                    <Shield className="w-3 h-3" />
                  </div>
                  {selectedPersona === "admin" && (
                    <Check className="w-3 h-3 text-emerald" />
                  )}
                </div>
                <strong className="text-[11px] font-bold text-foreground block truncate">
                  Sarah Data Lead
                </strong>
                <span className="text-[9px] text-muted block truncate">
                  Admin
                </span>
              </button>

              {/* Business User */}
              <button
                type="button"
                onClick={() => handleSelectPersona("business")}
                className={`p-2.5 rounded-xl text-left border transition-all ${
                  selectedPersona === "business"
                    ? "bg-surface border-primary ring-2 ring-primary/20 shadow-sm"
                    : "bg-surface-2 border-line hover:bg-surface text-muted"
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <div className="p-1 rounded-md bg-amber-soft text-amber">
                    <Briefcase className="w-3 h-3" />
                  </div>
                  {selectedPersona === "business" && (
                    <Check className="w-3 h-3 text-amber" />
                  )}
                </div>
                <strong className="text-[11px] font-bold text-foreground block truncate">
                  Marcus Brody
                </strong>
                <span className="text-[9px] text-muted block truncate">
                  Business
                </span>
              </button>
            </div>
          </div>

          {/* Mode Tabs: Sign In / Register */}
          <div className="flex border-b border-line text-xs font-bold">
            <button
              type="button"
              onClick={() => {
                setIsSignUp(false);
                setErrorMessage(null);
              }}
              className={`pb-2 mr-4 transition-colors ${
                !isSignUp
                  ? "border-b-2 border-primary text-primary"
                  : "text-muted hover:text-foreground"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setIsSignUp(true);
                setErrorMessage(null);
              }}
              className={`pb-2 transition-colors ${
                isSignUp
                  ? "border-b-2 border-primary text-primary"
                  : "text-muted hover:text-foreground"
              }`}
            >
              Register Account
            </button>
          </div>

          {/* Error Alert */}
          {errorMessage && (
            <div className="p-3 rounded-xl bg-rose-soft border border-rose/30 text-rose text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-3.5">
            {isSignUp && (
              <div className="space-y-1">
                <label className="text-[11px] font-bold text-foreground block">
                  Full Name
                </label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  placeholder="e.g. John Doe"
                  className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs"
                />
              </div>
            )}

            <div className="space-y-1">
              <label className="text-[11px] font-bold text-foreground block">
                Work Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs"
              />
            </div>

            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <label className="text-[11px] font-bold text-foreground">
                  Password
                </label>
                {!isSignUp && (
                  <span className="text-[10px] text-muted">Demo mode (bypassed)</span>
                )}
              </div>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs font-mono"
              />
            </div>

            {isSignUp && (
              <div className="space-y-1">
                <label className="text-[11px] font-bold text-foreground block">
                  Assigned Role
                </label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs"
                >
                  <option value="Analyst">Analyst (Data Analysis & SQL)</option>
                  <option value="Business_User">Business User (High-level insights)</option>
                  <option value="Admin">Admin (Full Warehouse & HITL)</option>
                </select>
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-2.5 rounded-xl bg-primary hover:bg-primary-strong text-white font-bold text-xs flex items-center justify-center gap-2 transition shadow-sm disabled:opacity-60"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Processing...</span>
                </>
              ) : (
                <>
                  <span>{isSignUp ? "Create Account & Sign In" : "Sign in to Workspace"}</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </>
              )}
            </button>
          </form>

          {/* Footnote */}
          <p className="text-[10px] text-center text-muted">
            Authenticated via enterprise JWT Bearer tokens and RBAC guards.
          </p>
        </div>
      </div>
    </div>
  );
}
