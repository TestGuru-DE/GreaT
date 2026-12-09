// REQ-4024: Audit-Trail – wer hat zuletzt geändert und wann
// Kleines Uhr-Symbol neben Kategorie, Wert oder Testfall; Tooltip und Screenreader-Text
// "Zuletzt geändert von X am Y". Ohne Änderung (beide Angaben leer) wird nichts angezeigt.

import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { History } from "lucide-react";
import { useFormattedDate } from "../hooks/useFormattedDate";

interface AuditTooltipProps {
  /** Benutzername des letzten Bearbeiters (optional) */
  lastModifiedBy?: string | null;
  /** ISO-Zeitpunkt der letzten Änderung (optional) */
  lastModifiedAt?: string | null;
  /** Zusätzliche CSS-Klassen, z. B. Abstand */
  className?: string;
}

export function auditText(
  t: TFunction,
  by: string | null | undefined,
  at: string | null,
): string {
  if (by && at) return t("audit.byAt", { name: by, date: at });
  if (by) return t("audit.by", { name: by });
  return t("audit.at", { date: at ?? "" });
}

export default function AuditTooltip({ lastModifiedBy, lastModifiedAt, className = "" }: AuditTooltipProps) {
  const { t } = useTranslation();
  const { formatDate } = useFormattedDate({ style: "datetime" });

  if (!lastModifiedBy && !lastModifiedAt) return null;

  const text = auditText(t, lastModifiedBy, lastModifiedAt ? formatDate(lastModifiedAt) : null);

  return (
    <span
      role="img"
      aria-label={text}
      title={text}
      data-testid="audit-info"
      className={"inline-flex flex-shrink-0 items-center text-theme-text-muted cursor-help " + className}
    >
      <History className="w-3.5 h-3.5" aria-hidden="true" />
    </span>
  );
}
