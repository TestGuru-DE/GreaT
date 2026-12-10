// Pruef-Schaltflaechen eines KI-Vorschlags: annehmen, ablehnen, wieder offen, bearbeiten.
import { useTranslation } from "react-i18next";
import { Check, Pencil, RotateCcw, X } from "lucide-react";
import type { AiRejectReason, AiSuggestion, AiSuggestionStatus } from "../../api/client";
import { useFormattedDate } from "../../hooks/useFormattedDate";
import RejectReason from "./RejectReason";

interface Props {
  /** KI-Vorschlag der Analyse oder Befund eines KI-Reviews */
  s: Pick<AiSuggestion, "id" | "status" | "reviewed_by_name" | "reviewed_at" | "reject_reason" | "reject_note">;
  label: string;
  onStatus: (status: AiSuggestionStatus) => void;
  onEdit?: () => void;
  /** Optionaler Ablehnungsgrund (nur bei abgelehnten Vorschlaegen sichtbar) */
  onReason?: (reason: AiRejectReason | "", note: string) => void;
}

export default function ReviewButtons({ s, label, onStatus, onEdit, onReason }: Props) {
  const { t } = useTranslation();
  const { formatDate } = useFormattedDate();
  const reviewed = s.status !== "open" && s.reviewed_by_name
    ? t("analysis.review.reviewedBy", { user: s.reviewed_by_name, date: s.reviewed_at ? formatDate(s.reviewed_at) : "–" })
    : undefined;
  return (
    <div className="flex items-center gap-0.5 shrink-0" title={reviewed} data-testid={`sugg-buttons-${s.id}`}>
      {reviewed && <span className="sr-only">{reviewed}</span>}
      {s.status === "rejected" && onReason && <RejectReason s={s} label={label} onSave={onReason} />}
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
