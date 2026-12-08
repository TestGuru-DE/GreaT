// Belegstelle eines Vorschlags: Zitat, "ohne Beleg" oder Warnung, wenn das Zitat nicht im Text steht.
import { useTranslation } from "react-i18next";
import { TriangleAlert } from "lucide-react";
import type { AiSuggestion } from "../../api/client";

export default function SourceInfo({ s }: { s: AiSuggestion }) {
  const { t } = useTranslation();
  if (!s.source_quote) return <span className="text-xs text-theme-text-muted">{t("analysis.run.noSource")}</span>;
  if (s.quote_start == null) {
    return (
      <span className="text-xs text-theme-warning inline-flex items-center gap-1" data-testid={`sugg-missing-${s.id}`}
        title={t("analysis.run.sourceMissingHint")}>
        <TriangleAlert className="w-3.5 h-3.5" aria-hidden="true" />{t("analysis.run.sourceMissing", { quote: s.source_quote })}
      </span>
    );
  }
  return <span className="text-xs text-theme-text-muted italic">„{s.source_quote}“</span>;
}
