"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Sparkles,
  Shield,
  ArrowRight,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { useAuth, PersonaType } from "@/context/AuthContext";
import { ApiError, getAuthOptions } from "@/lib/api-client";
import { useLanguage } from "@/context/LanguageContext";

const demoEnabled = process.env.NODE_ENV === "development"
  && process.env.NEXT_PUBLIC_ENABLE_DEMO_AUTH === "true";

const personas = [
  { id: "analyst", label: "login.roleAnalyst" },
  { id: "admin", label: "login.roleAdmin" },
  { id: "business", label: "login.roleBusiness" },
] as const;

export default function LoginPage() {
  const router = useRouter();
  const {
    status,
    logoutRequested,
    completeLogoutRedirect,
    restoreSession,
    login,
    loginWithCredentials,
    register,
  } = useAuth();
  const { t } = useLanguage();
  const [isSignUp, setIsSignUp] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [passwordChanged, setPasswordChanged] = useState(false);
  const [registrationEnabled, setRegistrationEnabled] = useState(false);

  useEffect(() => {
    let active = true;
    void getAuthOptions().then((options) => {
      if (active) setRegistrationEnabled(options.registration_enabled === true);
    }).catch(() => {});
    return () => { active = false; };
  }, []);

  useEffect(() => {
    try {
      if (window.sessionStorage.getItem("querypilot_password_changed") === "1") {
        window.sessionStorage.removeItem("querypilot_password_changed");
        setPasswordChanged(true);
      }
    } catch {
      // Sign-in remains available when session storage is disabled.
    }
  }, []);

  useEffect(() => {
    if (!logoutRequested) return;
    if (window.location.pathname !== "/login") {
      router.replace("/login");
      return;
    }
    if (window.location.search) {
      window.history.replaceState(window.history.state, "", "/login");
    }
    completeLogoutRedirect();
    void restoreSession();
  }, [completeLogoutRedirect, logoutRequested, restoreSession, router]);

  useEffect(() => {
    if (status !== "authenticated") return;
    const from = new URLSearchParams(window.location.search).get("from");
    let destination = "/workspace";
    if (from && /^\/(?![\/\\])/.test(from)) {
      try {
        const target = new URL(from, window.location.origin);
        if (target.origin === window.location.origin && !target.pathname.startsWith("//")
          && target.pathname !== "/" && target.pathname !== "/login") {
          destination = target.pathname + target.search;
        }
      } catch {
        // Keep the default destination for malformed links.
      }
    }
    router.replace(destination);
  }, [status, router]);

  async function submit(persona?: PersonaType) {
    setErrorMessage(null);
    setIsLoading(true);
    try {
      if (persona) await login(persona);
      else if (isSignUp) {
        await register({ email: email.trim(), password, full_name: fullName.trim() });
      } else await loginWithCredentials(email.trim(), password);
    } catch (error) {
      const authMessages: Partial<Record<number, string>> = {
        401: "auth.invalidCredentials",
        403: "auth.locked",
        ...(isSignUp ? { 400: "auth.duplicateEmail" } : {}),
        ...(persona ? { 404: "auth.demoUnavailable" } : {}),
      };
      setErrorMessage(error instanceof ApiError
        ? t(authMessages[error.status] || "", error.message)
        : t("auth.connectionError"));

    } finally {
      setIsLoading(false);
    }
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submit();
  }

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
              {t("login.brandSubtitle")}
            </span>
          </div>
        </div>

        {/* Center Pitch & Trust Badges */}
        <div className="relative z-10 space-y-6 my-auto">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900 border border-slate-800 text-[11px] text-slate-300">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
            <span>{t("login.benchmarkBadge")}</span>
          </div>

          <h1 className="text-3xl font-extrabold leading-tight tracking-tight text-slate-100">
            {t("login.heroTitle")}
          </h1>

          <p className="text-xs text-slate-400 leading-relaxed max-w-md">
            {t("login.heroDesc")}
          </p>

          <div className="grid grid-cols-2 gap-3 pt-4 border-t border-slate-800/80">
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xl font-extrabold text-white font-mono block">
                {t("login.tableCount")}
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {t("login.schemaLabel")}
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-900/60 border border-slate-800">
              <span className="text-xl font-extrabold text-emerald-400 font-mono block">
                DuckDB
              </span>
              <span className="text-[11px] text-slate-400 block mt-0.5">
                {t("login.engineLabel")}
              </span>
            </div>
          </div>
        </div>

        {/* Bottom Quote */}
        <div className="relative z-10 p-3.5 rounded-xl bg-slate-900/40 border border-slate-800 text-xs text-slate-400 flex items-center justify-between">
          <span>{t("login.versionLabel")}</span>
          <span className="font-mono text-[10px] text-slate-400">TPC-H</span>
        </div>
      </div>

      {/* Right Login & Persona Selection Panel (55%) */}
      <div className="flex-1 flex flex-col justify-center items-center p-6 sm:p-12 bg-canvas">
        <div className="w-full max-w-md space-y-6">
          {/* Header */}
          <div className="space-y-1">
            <h2 className="text-2xl font-extrabold tracking-tight text-foreground">
              {t("login.title")}
            </h2>
            <p className="text-xs text-muted leading-relaxed">
              {t("login.subtitle")}
            </p>
          </div>

          {demoEnabled && !isSignUp && (
            <div className="space-y-2">
              <span className="text-xs font-bold text-muted">{t("login.quickDemo")}</span>
              <div className="grid grid-cols-3 gap-2">
                {personas.map(({ id, label }) => (
                  <button
                    key={id}
                    type="button"
                    disabled={isLoading || status === "checking"}
                    onClick={() => void submit(id)}
                    className="rounded-xl border border-line p-2 text-xs hover:bg-surface"
                  >
                    {t(label)}
                  </button>
                ))}
              </div>
            </div>
          )}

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
              {t("login.signInTab")}
            </button>
            {registrationEnabled && <button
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
              {t("login.registerTab")}
            </button>}
          </div>

          {/* Error Alert */}
          {status === "unavailable" && (
            <div className="text-xs">
              <p role="alert">{t("auth.connectionError")}</p>
              <button type="button" onClick={restoreSession} disabled={isLoading} className="text-primary underline">{t("auth.retry")}</button>
            </div>
          )}
          {errorMessage && (
            <div role="alert" className="p-3 rounded-xl bg-rose-soft border border-rose/30 text-rose text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}
          {passwordChanged && (
            <p role="status" className="rounded-xl border border-emerald/30 bg-emerald-soft p-3 text-xs text-emerald">
              {t("login.passwordChanged")}
            </p>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-3.5">
            {isSignUp && (
              <div className="space-y-1">
                <label htmlFor="full-name" className="text-[11px] font-bold text-foreground block">
                  {t("login.fullName")}
                </label>
                <input
                  id="full-name"
                  autoComplete="name"
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                  placeholder={t("login.fullNamePlaceholder")}
                  className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs"
                />
              </div>
            )}

            <div className="space-y-1">
              <label htmlFor="email" className="text-[11px] font-bold text-foreground block">
                {t("login.email")}
              </label>
              <input
                id="email"
                autoComplete="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs"
              />
            </div>

            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <label htmlFor="password" className="text-[11px] font-bold text-foreground">
                  {t("login.password")}
                </label>
              </div>
              <input
                id="password"
                autoComplete={isSignUp ? "new-password" : "current-password"}
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full text-xs px-3.5 py-2 rounded-xl border border-line bg-surface text-foreground focus:outline-none focus:border-primary shadow-xs font-mono"
              />
            </div>

            <button
              type="submit"
              disabled={isLoading || status === "checking"}
              className="w-full py-2.5 rounded-xl bg-primary hover:bg-primary-strong text-white font-bold text-xs flex items-center justify-center gap-2 transition shadow-sm disabled:opacity-60"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>{t("login.processing")}</span>
                </>
              ) : (
                <>
                  <span>{isSignUp ? t("login.createAccount") : t("login.signInBtn")}</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </>
              )}
            </button>
          </form>

          {/* Footnote */}
          <p className="text-[10px] text-center text-muted">
            {t("login.securityNote")}
          </p>
        </div>
      </div>
    </div>
  );
}
