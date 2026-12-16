// Optionaler Ablehnungsgrund eines KI-Vorschlags: Schnellwahl plus Notiz, nachtraeglich aenderbar.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useTranslation } from "react-i18next";
import { Tag } from "lucide-react";
import type { AiRejectReason } from "../../api/client";
import { AI_REJECT_REASONS } from "./rejectReasons";

interface Props {
  /** KI-Vorschlag der Analyse oder Befund eines KI-Reviews */
  s: { id: number; reject_reason?: AiRejectReason | null; reject_note?: string | null };
  label: string;
  onSave: (reason: AiRejectReason | "", note: string) => void;
}

export default function RejectReason({ s, label, onSave }: Props) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<AiRejectReason | "">(s.reject_reason ?? "");
  const [note, setNote] = useState(s.reject_note ?? "");
  const box = useRef<HTMLDivElement>(null);   // Feld (im Portal, ausserhalb der Zeile)
  const btn = useRef<HTMLButtonElement>(null);
  // Feste Position neben dem Knopf: die Vorschlagsliste scrollt und wuerde ein absolut platziertes Feld abschneiden
  const [pos, setPos] = useState<{ top: number; left: number }>({ top: 0, left: 0 });

  // Beim Oeffnen den gespeicherten Stand uebernehmen (nicht im Effekt, der nur vom Oeffnen abhaengen soll)
  const toggle = () => {
    if (!open) {
      setReason(s.reject_reason ?? "");
      setNote(s.reject_note ?? "");
    }
    setOpen(!open);
  };

  useEffect(() => {
    if (!open) return;
    const r = btn.current?.getBoundingClientRect();
    if (r) {
      const width = 288, height = 230;
      const below = r.bottom + 4 + height <= window.innerHeight;
      setPos({ top: below ? r.bottom + 4 : Math.max(8, r.top - height - 4),
        left: Math.max(8, Math.min(r.right - width, window.innerWidth - width - 8)) });
    }
    const close = (e: MouseEvent) => {
      const target = e.target as Node;
      if (!box.current?.contains(target) && !btn.current?.contains(target)) setOpen(false);
    };
    const onScroll = (e: Event) => { if (!(box.current && box.current.contains(e.target as Node))) setOpen(false); };
    document.addEventListener("mousedown", close);
    window.addEventListener("scroll", onScroll, true);
    return () => { document.removeEventListener("mousedown", close); window.removeEventListener("scroll", onScroll, true); };
  }, [open]);

  const current = s.reject_reason ? t(`analysis.review.reasons.${s.reject_reason}`) : null;
  const save = (r: AiRejectReason | "", n: string) => { onSave(r, n.trim()); setOpen(false); };

  return (
    <div className="relative">
      <button type="button" ref={btn} className="btn-ghost !px-1.5 !py-0.5 text-xs inline-flex items-center gap-1 text-theme-text-secondary"
        onClick={toggle} aria-expanded={open} data-testid={`sugg-reason-${s.id}`}
        title={s.reject_note || t("analysis.review.reasonTitle")}
        aria-label={t("analysis.review.reasonFor", { name: label })}>
        <Tag className="w-3.5 h-3.5" aria-hidden="true" />{current ?? t("analysis.review.reason")}
      </button>
      {/* Portal: abgelehnte Zeilen sind halbtransparent, das Feld soll es nicht sein */}
      {open && createPortal(
        <div role="dialog" ref={box} aria-label={t("analysis.review.reasonFor", { name: label })} data-testid={`sugg-reason-box-${s.id}`}
          style={{ top: pos.top, left: pos.left }}
          className="fixed z-50 w-72 rounded-lg border border-theme-border bg-theme-surface p-3 shadow-lg space-y-2"
          onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}>
          <p className="text-xs text-theme-text-secondary">{t("analysis.review.reasonHint")}</p>
          <div className="flex flex-wrap gap-1" role="group" aria-label={t("analysis.review.reason")}>
            {AI_REJECT_REASONS.map((r) => (
              <button key={r} type="button" aria-pressed={reason === r} data-testid={`reason-${r}`}
                className={"rounded-full border px-2 py-0.5 text-xs " + (reason === r
                  ? "border-theme-accent bg-theme-accent text-white" : "border-theme-border text-theme-text hover:bg-theme-surface-hover")}
                onClick={() => setReason(reason === r ? "" : r)}>
                {t(`analysis.review.reasons.${r}`)}
              </button>
            ))}
          </div>
          <label className="flex flex-col gap-1">
            <span className="field-label">{t("analysis.review.note")}</span>
            <input className="input text-sm" value={note} maxLength={500} data-testid="reason-note"
              onChange={(e) => setNote(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") save(reason, note); }} />
          </label>
          <div className="flex justify-end gap-2">
            {(s.reject_reason || s.reject_note) && (
              <button type="button" className="btn-secondary text-xs" onClick={() => save("", "")}>{t("analysis.review.reasonClear")}</button>
            )}
            <button type="button" className="btn-primary text-xs" onClick={() => save(reason, note)} data-testid="reason-save">
              {t("analysis.review.reasonSave")}
            </button>
          </div>
        </div>,
        document.body,
      )}
    </div>
  );
}
