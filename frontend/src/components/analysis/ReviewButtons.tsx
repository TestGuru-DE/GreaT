// Pruef-Schaltflaechen eines KI-Vorschlags: annehmen, ablehnen, wieder offen, bearbeiten.
import { useTranslation } from "react-i18next";
import { Check, Pencil, RotateCcw, X } from "lucide-react";
import type { AiSuggestion, AiSuggestionStatus } from "../../api/client";

interface Props {
  s: AiSuggestion;
  label: string;
  onStatus: (status: AiSuggestionStatus) => void;
  onEdit?: () => void;
}

export default function ReviewButtons({ s, label, onStatus, onEdit }: Props) {
  const { t } = useTranslation();
  return (
    <div className="flex items-center gap-0.5 shrink-0">
      {s.status !== "accepted" && (
        <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-success" onClick={() => onStatus("accepted")}
          title={t("analysis.run.accept")} aria-label={t("analysis.run.acceptName", { name: label })}
          data-testid={`sugg-accept-${s.id}`}><Check className="w-4 h-4" aria-hidden="true" /></button>
      )}
      {s.status !== "rejected" && (
        <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" onClick={() => onStatus("rejected")}
          title={t("analysis.run.reject")} aria-label={t("analysis.run.rejectName", { name: label })}
          data-testid={`sugg-reject-${s.id}`}><X className="w-4 h-4" aria-hidden="true" /></button>
      )}
      {s.status !== "open" && (
        <button type="button" className="btn-ghost btn-icon !p-1" onClick={() => onStatus("open")}
          title={t("analysis.run.reopen")} aria-label={t("analysis.run.reopenName", { name: label })}
          data-testid={`sugg-reopen-${s.id}`}><RotateCcw className="w-4 h-4" aria-hidden="true" /></button>
      )}
      {onEdit && (
        <button type="button" className="btn-ghost btn-icon !p-1" onClick={onEdit}
          title={t("analysis.run.edit")} aria-label={t("analysis.run.editName", { name: label })}
          data-testid={`sugg-edit-${s.id}`}><Pencil className="w-4 h-4" aria-hidden="true" /></button>
      )}
    </div>
  );
}

/** Rahmen eines Vorschlags je nach Pruefstatus. */
export function statusFrame(status: AiSuggestionStatus): string {
  if (status === "accepted") return "border-theme-success-border bg-theme-success-soft";
  if (status === "rejected") return "border-theme-border opacity-60";
  return "border-theme-border";
}
