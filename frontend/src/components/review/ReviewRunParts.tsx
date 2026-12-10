// Bausteine des KI-Reviews: Status eines Laufs, Schweregrad, Bewertung 1..5 als Balken.
import { useTranslation } from "react-i18next";
import type { ReviewRunSummary, ReviewSeverity } from "../../api/client";

/** Kriterien nach INVEST (nur User Stories); alle anderen gehoeren zu ISO 29148. */
export const INVEST = ["independent", "negotiable", "valuable", "estimable", "small", "testable"];

export function ReviewRunBadge({ run }: { run: Pick<ReviewRunSummary, "status" | "steps_done" | "step_count"> }) {
  const { t } = useTranslation();
  const cls = run.status === "done" ? "badge !bg-theme-success-soft !text-theme-text"
    : run.status === "failed" ? "badge !bg-theme-danger-soft !text-theme-text" : "badge !bg-theme-accent-soft !text-theme-text";
  return (
    <span className={cls} data-testid="review-run-status">
      {run.status === "running"
        ? t("analysis.run.status.running", { done: run.steps_done, total: run.step_count })
        : t(`reviews.ai.status.${run.status}`)}
    </span>
  );
}

const SEVERITY_CLS: Record<ReviewSeverity, string> = {
  critical: "!bg-theme-danger-soft !text-theme-text border border-theme-danger-border",
  high: "!bg-theme-warning-soft !text-theme-text border border-theme-warning-border",
  medium: "!bg-theme-accent-soft !text-theme-text",
  low: "",
};

export function SeverityBadge({ severity }: { severity: ReviewSeverity }) {
  const { t } = useTranslation();
  return (
    <span className={`badge ${SEVERITY_CLS[severity] ?? ""}`} data-testid="finding-severity">
      {t(`reviews.ai.severity.${severity}`)}
    </span>
  );
}

/** Bewertung 1 (nicht erfuellt) bis 5 (voll erfuellt) als fuenf Felder mit Zahl. */
export function RatingBar({ label, value, testid }: { label: string; value: number | null; testid?: string }) {
  const { t } = useTranslation();
  const tone = value == null ? "" : value <= 2 ? "bg-theme-danger" : value === 3 ? "bg-theme-warning" : "bg-theme-success";
  return (
    <div className="grid grid-cols-[minmax(7rem,10rem)_1fr_2.5rem] items-center gap-2 text-sm" data-testid={testid}>
      <span className="text-theme-text truncate">{label}</span>
      <span className="flex gap-0.5" role="img"
        aria-label={value == null ? t("reviews.ai.notRated") : t("reviews.ai.ratingOf", { value })}>
        {[1, 2, 3, 4, 5].map((i) => (
          <span key={i} className={`h-2 flex-1 rounded-sm ${value != null && i <= value ? tone : "bg-theme-surface-2"}`} />
        ))}
      </span>
      <span className="text-xs tabular-nums text-theme-text-secondary text-right">{value == null ? "–" : `${value}/5`}</span>
    </div>
  );
}
