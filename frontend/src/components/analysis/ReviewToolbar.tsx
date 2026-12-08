// Sammel-Aktionen fuer die Pruefung: alle (bzw. alle einer Art) annehmen, ablehnen oder zuruecksetzen.
import { useTranslation } from "react-i18next";
import { Check, RotateCcw, X } from "lucide-react";
import type { AiSuggestionStatus } from "../../api/client";

interface Props {
  onReview: (status: AiSuggestionStatus) => void;
  busy?: boolean;
  /** Kurzer Name des Bereichs fuer Screenreader, z. B. "Constraints". */
  scope?: string;
  testid?: string;
}

export default function ReviewToolbar({ onReview, busy, scope, testid = "review-all" }: Props) {
  const { t } = useTranslation();
  const label = (key: string) => (scope ? `${t(key)} (${scope})` : t(key));
  const btn = "inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium border border-theme-border bg-theme-surface hover:bg-theme-surface-hover disabled:opacity-50";
  return (
    <div className="inline-flex items-center gap-1 flex-wrap" role="group" aria-label={label("analysis.review.group")} data-testid={testid}>
      <button type="button" className={`${btn} text-theme-text`} disabled={busy} onClick={() => onReview("accepted")}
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
