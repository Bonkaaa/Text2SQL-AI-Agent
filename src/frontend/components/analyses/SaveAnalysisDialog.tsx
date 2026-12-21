"use client";

import React, { useEffect, useId, useState } from "react";
import Link from "next/link";
import { BookmarkCheck, CheckCircle2, ExternalLink, Loader2 } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { ApiError, createSavedAnalysis } from "@/lib/api-client";
import { SavedAnalysis, SavedAnalysisCreateRequest } from "@/types/api";
import { ModalDialog } from "./ModalDialog";

export interface SaveAnalysisDialogProps {
  open: boolean;
  conversationId: string;
  turnId: string;
  defaultTitle?: string;
  onClose: () => void;
  onSave?: (payload: SavedAnalysisCreateRequest) => Promise<SavedAnalysis>;
  onSaved?: (analysis: SavedAnalysis) => void;
}

export function SaveAnalysisDialog({
  open,
  conversationId,
  turnId,
  defaultTitle = "",
  onClose,
  onSave,
  onSaved,
}: SaveAnalysisDialogProps) {
  const { t } = useLanguage();
  const titleId = useId();
  const descriptionId = useId();
  const inputId = useId();
  const errorId = useId();

  const [title, setTitle] = useState(defaultTitle);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [savedResult, setSavedResult] = useState<SavedAnalysis | null>(null);

  useEffect(() => {
    if (!open) return;
    setTitle(defaultTitle);
    setValidationError(null);
    setSubmitError(null);
    setSubmitting(false);
    setSavedResult(null);
  }, [open, defaultTitle, conversationId, turnId]);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) {
      setValidationError(t("saveAnalysis.emptyError"));
      return;
    }
    if (trimmed.length > 200) {
      setValidationError(t("saveAnalysis.maxLengthError"));
      return;
    }

    setValidationError(null);
    setSubmitError(null);
    setSubmitting(true);

    try {
      const saveFn = onSave ?? createSavedAnalysis;
      const saved = await saveFn({
        conversation_id: conversationId,
        turn_id: turnId,
        title: trimmed,
      });
      setSavedResult(saved);
      onSaved?.(saved);
    } catch (err) {
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("saveAnalysis.errorFallback");
      setSubmitError(message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <ModalDialog
      open={open}
      title={t("saveAnalysis.title")}
      titleId={titleId}
      description={t("saveAnalysis.description")}
      descriptionId={descriptionId}
      closeLabel={t("saveAnalysis.close")}
      onClose={onClose}
      preventClose={submitting}
    >
      {savedResult ? (
        <div className="space-y-4">
          <div
            role="status"
            aria-atomic="true"
            className="flex items-start gap-2.5 rounded-xl border border-emerald/30 bg-emerald-soft p-3.5 text-xs text-emerald"
          >
            <CheckCircle2 className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <div className="min-w-0 space-y-1">
              <p className="font-bold">{t("saveAnalysis.successTitle")}</p>
              <p className="break-words text-foreground">{savedResult.title}</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="min-h-[36px] rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
            >
              {t("saveAnalysis.close")}
            </button>
            <Link
              href={`/analyses/${encodeURIComponent(savedResult.id)}`}
              onClick={onClose}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white transition hover:bg-primary-strong focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
            >
              <span>{t("saveAnalysis.openSaved")}</span>
              <ExternalLink className="size-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          {submitError && (
            <div
              role="alert"
              className="rounded-lg border border-rose/30 bg-rose-soft p-3 text-xs font-medium text-rose"
            >
              {submitError}
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor={inputId} className="block text-xs font-semibold text-foreground">
              {t("saveAnalysis.nameLabel")}
            </label>
            <input
              id={inputId}
              type="text"
              value={title}
              disabled={submitting}
              maxLength={220}
              placeholder={t("saveAnalysis.namePlaceholder")}
              aria-invalid={Boolean(validationError)}
              aria-describedby={validationError ? errorId : undefined}
              onChange={(event) => {
                setTitle(event.target.value);
                if (validationError) setValidationError(null);
              }}
              className="w-full rounded-lg border border-line-strong bg-surface px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-60"
            />
            {validationError && (
              <p id={errorId} role="alert" className="text-xs font-medium text-rose">
                {validationError}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
            <button
              type="button"
              disabled={submitting}
              onClick={onClose}
              className="min-h-[36px] rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-50 motion-reduce:transition-none"
            >
              {t("common.cancel")}
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-bold text-white transition hover:bg-primary-strong focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-60 motion-reduce:transition-none"
            >
              {submitting ? (
                <>
                  <Loader2 className="size-3.5 animate-spin motion-reduce:animate-none" aria-hidden="true" />
                  <span>{t("saveAnalysis.saving")}</span>
                </>
              ) : (
                <>
                  <BookmarkCheck className="size-3.5" aria-hidden="true" />
                  <span>{t("saveAnalysis.submit")}</span>
                </>
              )}
            </button>
          </div>
        </form>
      )}
    </ModalDialog>
  );
}
