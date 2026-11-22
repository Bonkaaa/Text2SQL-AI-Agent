"use client";

import React, { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { LockKeyhole, Moon, Monitor, Sun, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import { ApiError, changeAccountPassword } from "@/lib/api-client";

export default function SettingsPage() {
  const router = useRouter();
  const { user, updateDisplayName, updateTheme, logout } = useAuth();
  const { t } = useLanguage();
  const [displayName, setDisplayName] = useState(user.name);
  const [profileBusy, setProfileBusy] = useState(false);
  const [profileError, setProfileError] = useState(false);
  const [profileSaved, setProfileSaved] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordBusy, setPasswordBusy] = useState(false);
  const [themeBusy, setThemeBusy] = useState(false);
  const [themeError, setThemeError] = useState(false);

  useEffect(() => setDisplayName(user.name), [user.name]);

  const handleSaveProfile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setProfileBusy(true);
    setProfileError(false);
    setProfileSaved(false);
    try {
      await updateDisplayName(displayName.trim());
      setProfileSaved(true);
    } catch {
      setProfileError(true);
    } finally {
      setProfileBusy(false);
    }
  };

  const handleChangePassword = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPasswordError(null);
    if (newPassword !== confirmPassword) {
      setPasswordError("settings.passwordMismatch");
      return;
    }
    setPasswordBusy(true);
    try {
      await changeAccountPassword(currentPassword, newPassword);
      try {
        window.sessionStorage.setItem("querypilot_password_changed", "1");
      } catch {
        // The password change still succeeds when session storage is unavailable.
      }
      logout();
      router.replace("/login");
    } catch (error) {
      setPasswordError(
        error instanceof ApiError && error.code === "INCORRECT_PASSWORD"
          ? "settings.passwordWrong"
          : "settings.passwordError"
      );
    } finally {
      setPasswordBusy(false);
    }
  };

  const handleThemeChange = async (theme: "light" | "dark" | "system") => {
    setThemeError(false);
    setThemeBusy(true);
    try {
      await updateTheme(theme);
    } catch {
      setThemeError(true);
    } finally {
      setThemeBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <p className="mb-1.5 text-[10px] font-extrabold uppercase tracking-widest text-primary">
          {t("settings.eyebrow")}
        </p>
        <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl">
          {t("settings.title")}
        </h1>
        <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted md:text-sm">
          {t("settings.description")}
        </p>
      </div>

      <form onSubmit={handleSaveProfile} className="space-y-4 rounded-xl border border-line bg-surface p-4 shadow-panel md:p-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-bold text-foreground">
            <User aria-hidden className="size-4 text-primary" />
            <h2>{t("settings.profileTitle")}</h2>
          </div>
          <span className="rounded-full bg-primary-soft px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-primary">
            {user.role}
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 text-xs sm:grid-cols-2">
          <div>
            <label htmlFor="user-display-name" className="mb-1 block text-[11px] font-bold text-muted">
              {t("settings.displayName")}
            </label>
            <input
              id="user-display-name"
              type="text"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              minLength={2}
              maxLength={255}
              required
              disabled={user.isDemo || profileBusy}
              className="w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-xs font-medium text-foreground outline-none focus:border-primary"
            />
          </div>
          <div>
            <label htmlFor="user-email-address" className="mb-1 block text-[11px] font-bold text-muted">
              {t("settings.emailAddress")}
            </label>
            <input
              id="user-email-address"
              type="email"
              value={user.email}
              readOnly
              className="w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-xs font-medium text-muted"
            />
          </div>
        </div>
        {user.isDemo && <p className="text-xs text-muted">{t("settings.demoNameLocked")}</p>}
        {profileSaved && <p role="status" className="text-xs text-emerald">{t("settings.profileSaved")}</p>}
        {profileError && <p role="alert" className="text-xs text-rose">{t("settings.profileError")}</p>}
        {!user.isDemo && (
          <button
            type="submit"
            disabled={profileBusy || displayName.trim() === user.name || displayName.trim().length < 2}
            className="rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-primary-strong disabled:opacity-50"
          >
            {profileBusy ? t("settings.profileSaving") : t("settings.profileSave")}
          </button>
        )}
      </form>

      <section className="space-y-4 rounded-xl border border-line bg-surface p-4 shadow-panel md:p-5">
        <div>
          <div className="flex items-center gap-2 text-sm font-bold text-foreground">
            <Sun aria-hidden className="size-4 text-primary" />
            <h2>{t("settings.themeTitle")}</h2>
          </div>
          <p className="mt-1 text-xs text-muted">{t("settings.themeDescription")}</p>
        </div>
        <fieldset disabled={themeBusy}>
          <legend className="sr-only">{t("settings.themeTitle")}</legend>
          <div className="grid gap-2 sm:grid-cols-3">
            {([
              ["light", "settings.themeLight", Sun],
              ["dark", "settings.themeDark", Moon],
              ["system", "settings.themeSystem", Monitor],
            ] as const).map(([theme, label, Icon]) => (
              <label
                key={theme}
                className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2.5 text-xs font-semibold transition-colors ${
                  user.theme === theme
                    ? "border-primary bg-primary-soft text-primary"
                    : "border-line bg-surface-2 text-foreground hover:border-line-strong"
                }`}
              >
                <input
                  type="radio"
                  name="theme"
                  value={theme}
                  checked={user.theme === theme}
                  onChange={() => void handleThemeChange(theme)}
                  className="accent-primary"
                />
                <Icon aria-hidden className="size-4" />
                <span>{t(label)}</span>
              </label>
            ))}
          </div>
        </fieldset>
        {themeBusy && <p role="status" className="text-xs text-muted">{t("settings.themeSaving")}</p>}
        {themeError && <p role="alert" className="text-xs text-rose">{t("settings.themeError")}</p>}
      </section>

      {!user.isDemo && (
        <form onSubmit={handleChangePassword} className="space-y-4 rounded-xl border border-line bg-surface p-4 shadow-panel md:p-5">
          <div className="flex items-center gap-2 text-sm font-bold text-foreground">
            <LockKeyhole aria-hidden className="size-4 text-primary" />
            <h2>{t("settings.passwordTitle")}</h2>
          </div>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {([
              ["current-password", "settings.passwordCurrent", currentPassword, setCurrentPassword, 1],
              ["new-password", "settings.passwordNew", newPassword, setNewPassword, 6],
              ["confirm-password", "settings.passwordConfirm", confirmPassword, setConfirmPassword, 6],
            ] as const).map(([id, label, value, setValue, minimum]) => (
              <div key={id}>
                <label htmlFor={id} className="mb-1 block text-[11px] font-bold text-muted">{t(label)}</label>
                <input
                  id={id}
                  type="password"
                  value={value}
                  onChange={(event) => setValue(event.target.value)}
                  autoComplete={id === "current-password" ? "current-password" : "new-password"}
                  minLength={minimum}
                  maxLength={72}
                  required
                  className="w-full rounded-lg border border-line bg-surface-2 px-3 py-2 text-xs font-medium text-foreground outline-none focus:border-primary"
                />
              </div>
            ))}
          </div>
          {passwordError && <p role="alert" className="text-xs text-rose">{t(passwordError)}</p>}
          <button
            type="submit"
            disabled={passwordBusy || newPassword.length < 6 || !currentPassword || !confirmPassword}
            className="rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-primary-strong disabled:opacity-50"
          >
            {passwordBusy ? t("settings.passwordChanging") : t("settings.passwordSave")}
          </button>
        </form>
      )}
    </div>
  );
}
