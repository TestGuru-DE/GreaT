// Pruefstand eines Laufs: Annahmequote und Ablehnungsgruende (G2).
import { useTranslation } from "react-i18next";
import type { AiSuggestion, AiSuggestionKind } from "../../api/client";
import { AI_REJECT_REASONS } from "./rejectReasons";

/** Noch nicht angenommene Vorschlaege ohne Beleg im Text (optional nur bestimmte Arten). */
export function countUnquoted(suggestions: AiSuggestion[], kinds?: AiSuggestionKind[]): number {
  return suggestions.filter((s) => s.status !== "accepted" && s.quote_start == null
    && (!kinds || kinds.includes(s.kind))).length;
}

/** Annahmequote in Prozent der geprueften Vorschlaege; null, solange nichts geprueft ist. */
export function acceptanceRate(suggestions: Pick<AiSuggestion, "status">[]): number | null {
  const accepted = suggestions.filter((s) => s.status === "accepted").length;
  const rejected = suggestions.filter((s) => s.status === "rejected").length;
  return accepted + rejected === 0 ? null : Math.round((100 * accepted) / (accepted + rejected));
}

export default function ReviewStats({ suggestions }: { suggestions: Pick<AiSuggestion, "status" | "reject_reason">[] }) {
  const { t } = useTranslation();
  const rate = acceptanceRate(suggestions);
  if (rate === null) return null;
  const rejected = suggestions.filter((s) => s.status === "rejected");
  const parts = AI_REJECT_REASONS
    .map((r) => ({ label: t(`analysis.review.reasons.${r}`), n: rejected.filter((s) => s.reject_reason === r).length }))
    .filter((x) => x.n > 0);
  const without = rejected.filter((s) => !s.reject_reason).length;
  if (without > 0 && parts.length > 0) parts.push({ label: t("analysis.review.noReason"), n: without });
  return (
    <p className="text-xs text-theme-text-muted mb-2" data-testid="run-review-stats">
      <span className="font-medium text-theme-text-secondary">{t("analysis.review.rate", { rate })}</span>
      {parts.length > 0 && (
        <span data-testid="run-reasons"> · {t("analysis.review.reasonsList", { list: parts.map((x) => `${x.label} ${x.n}`).join(", ") })}</span>
      )}
    </p>
  );
}
