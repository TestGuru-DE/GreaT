// Sammel-Aktionen fuer die Pruefung: alle (bzw. alle einer Art) annehmen, ablehnen oder zuruecksetzen.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { AlertTriangle, Check, RotateCcw, X } from "lucide-react";
import type { AiSuggestionStatus } from "../../api/client";

interface Props {
  /** onlyQuoted: nur Vorschlaege mit Beleg im Text annehmen */
  onReview: (status: AiSuggestionStatus, onlyQuoted?: boolean) => void;
  /** Noch nicht angenommene Vorschlaege ohne Beleg im Text: "Alle annehmen" fragt dann nach. */
  unquoted?: number;
  busy?: boolean;
  /** Kurzer Name des Bereichs fuer Screenreader, z. B. "Constraints". */
  scope?: string;
  testid?: string;
}

export default function ReviewToolbar({ onReview, busy, scope, unquoted = 0, testid = "review-all" }: Props) {
  const { t } = useTranslation();
  const [asking, setAsking] = useState(false);
  const label = (key: string) => (scope ? `${t(key)} (${scope})` : t(key));
  const btn = "inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium border border-theme-border bg-theme-surface hover:bg-theme-surface-hover disabled:opacity-50";
  const accept = () => { if (unquoted > 0) setAsking(true); else onReview("accepted"); };
  const decide = (onlyQuoted: boolean) => { setAsking(false); onReview("accepted", onlyQuoted); };
  return (
    <div className="inline-flex items-center gap-1 flex-wrap" role="group" aria-label={label("analysis.review.group")} data-testid={testid}>
      {asking && (
        <div role="alertdialog" aria-label={t("analysis.review.unquotedTitle")} data-testid={`${testid}-unquoted`}
          className="basis-full order-last mt-1 rounded-lg border border-theme-warning-border bg-theme-warning-soft p-2 text-xs text-theme-text space-y-2">
          <p className="flex items-start gap-1.5">
            <AlertTriangle className="w-4 h-4 shrink-0 text-theme-warning" aria-hidden="true" />
            {t("analysis.review.unquotedWarn", { count: unquoted })}
          </p>
          <div className="flex flex-wrap gap-1.5 justify-end">
            <button type="button" className="btn-secondary text-xs" onClick={() => setAsking(false)}>{t("analysis.review.cancel")}</button>
            <button type="button" className="btn-secondary text-xs" onClick={() => decide(false)} data-testid={`${testid}-accept-anyway`}>
              {t("analysis.review.acceptAnyway")}
            </button>
            <button type="button" className="btn-primary text-xs" onClick={() => decide(true)} autoFocus data-testid={`${testid}-accept-quoted`}>
              {t("analysis.review.acceptQuoted")}
            </button>
          </div>
        </div>
      )}
      <button type="button" className={`${btn} text-theme-text`} disabled={busy} onClick={accept}
        aria-label={label("analysis.review.acceptAll")} data-testid={`${testid}-accept`}>
        <Check className="w-3.5 h-3.5 text-theme-success" aria-hidden="true" />{t("analysis.review.acceptAll")}
      </button>
      <button type="button" className={`${btn} text-theme-text`} disabled={busy} onClick={() => onReview("rejected")}
        aria-label={label("analysis.review.rejectAll")} data-testid={`${testid}-reject`}>
        <X className="w-3.5 h-3.5 text-theme-danger" aria-hidden="true" />{t("analysis.review.rejectAll")}
      </button>
      <button type="button" className={`${btn} text-theme-text-secondary`} disabled={busy} onClick={() => onReview("open")}
        aria-label={label("analysis.review.reset")} data-testid={`${testid}-reset`}>
        <RotateCcw className="w-3.5 h-3.5" aria-hidden="true" />{t("analysis.review.reset")}
      </button>
    </div>
  );
}
