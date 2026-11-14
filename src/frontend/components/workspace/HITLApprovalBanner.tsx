"use client";

import { useLanguage } from "@/context/LanguageContext";
import type { ApprovalPreview } from "@/types/api";

interface HITLApprovalBannerProps {
  preview: ApprovalPreview;
  onApprove: (preview: ApprovalPreview, approved: boolean) => void;
  isApproving: boolean;
}

export function HITLApprovalBanner({ preview, onApprove, isApproving }: HITLApprovalBannerProps) {
  const { t, locale } = useLanguage();
  const number = new Intl.NumberFormat(locale);
  const expiry = new Date(preview.expires_at);

  return (
    <section aria-label={t("workspace.hitlTitle")} className="min-w-0 space-y-3 rounded-xl border border-amber/40 bg-amber-soft p-4 text-sm">
      <div>
        <h3 className="font-semibold text-foreground">{t("workspace.hitlTitle")}</h3>
        {preview.reason && <p className="mt-1 break-words">{preview.reason}</p>}
      </div>
      <dl className="flex flex-wrap gap-x-5 gap-y-2 text-muted">
        {preview.estimated_bytes != null && <div><dt>{t("workspace.hitlBytes")}</dt><dd>{number.format(preview.estimated_bytes)} B</dd></div>}
        {preview.estimated_rows != null && <div><dt>{t("workspace.hitlRows")}</dt><dd>{number.format(preview.estimated_rows)}</dd></div>}
        {Number.isFinite(expiry.getTime()) && <div><dt>{t("workspace.hitlExpiry")}</dt><dd><time dateTime={preview.expires_at}>{expiry.toLocaleString(locale)}</time></dd></div>}
      </dl>
      {preview.sql_preview && (
        <details>
          <summary className="w-fit cursor-pointer rounded text-primary focus-visible:outline focus-visible:outline-2">{t("workspace.hitlSql")}</summary>
          <pre className="mt-2 max-h-48 overflow-auto rounded border border-line bg-surface p-3 text-xs" tabIndex={0}>{preview.sql_preview}</pre>
        </details>
      )}
      <div className="flex flex-wrap items-center gap-2">
        <button type="button" disabled={isApproving} onClick={() => onApprove(preview, true)}
          className="min-h-10 rounded-lg border border-primary bg-primary-soft px-4 font-semibold text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50">
          {t("workspace.hitlApprove")}
        </button>
        <button type="button" disabled={isApproving} onClick={() => onApprove(preview, false)}
          className="min-h-10 rounded-lg border border-line bg-surface px-4 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50">
          {t("workspace.hitlReject")}
        </button>
        <span role="status">{isApproving ? t("workspace.hitlSubmitting") : ""}</span>
      </div>
    </section>
  );
}
