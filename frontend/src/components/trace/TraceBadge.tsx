// Herkunfts-Symbol an einem Projektelement, das aus der Anforderungs-Analyse uebernommen wurde.
// Klick zeigt Anforderung, Textstelle und den Weg zurueck zum Analyselauf.
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { ScrollText } from "lucide-react";
import type { AiTrace, AiTraceElement } from "../../api/client";
import { tracesOf, useProjectTraces } from "../../store/traceStore";

export function TraceDetails({ trace }: { trace: AiTrace }) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-xs font-medium text-theme-text">
        {t("trace.requirement", { title: trace.requirement_title || "–", analysis: trace.analysis_title || "–" })}
      </span>
      {trace.source_quote
        ? <q className="text-xs text-theme-text-secondary italic">{trace.source_quote}</q>
        : <span className="text-xs text-theme-text-muted">{t("trace.noQuote")}</span>}
      {trace.note === "boundary" && <span className="text-xs text-theme-warning">{t("trace.boundary")}</span>}
      {trace.analysis_id != null && trace.run_id != null ? (
        <Link to={`/analysis/${trace.analysis_id}/runs/${trace.run_id}`} className="text-xs text-theme-link hover:underline">
          {t("trace.openRun")}
        </Link>
      ) : (
        <span className="text-xs text-theme-text-muted">{t("trace.analysisDeleted")}</span>
      )}
    </div>
  );
}

interface Props {
  projectId: number;
  type: AiTraceElement;
  id: number;
  name: string;
}

export default function TraceBadge({ projectId, type, id, name }: Props) {
  const { t } = useTranslation();
  const traces = tracesOf(useProjectTraces(projectId), type, id);
  const [pos, setPos] = useState<{ left: number; top: number } | null>(null);
  const ref = useRef<HTMLButtonElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const open = pos !== null;

  // Fenster liegt ueber der Seite (Portal), damit Karten mit overflow es nicht abschneiden
  const toggle = () => {
    if (open) { setPos(null); return; }
    const r = ref.current?.getBoundingClientRect();
    const width = Math.min(288, window.innerWidth - 16);
    setPos({ left: Math.max(8, Math.min((r?.left ?? 0), window.innerWidth - width - 8)), top: (r?.bottom ?? 0) + 4 });
  };

  useEffect(() => {
    if (!open) return;
    const inside = (n: Node) => !!(ref.current?.contains(n) || box.current?.contains(n));
    const onDown = (e: MouseEvent) => { if (!inside(e.target as Node)) setPos(null); };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setPos(null); };
    const onMove = () => setPos(null);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    window.addEventListener("resize", onMove);
    window.addEventListener("scroll", onMove, true);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("resize", onMove);
      window.removeEventListener("scroll", onMove, true);
    };
  }, [open]);

  if (!traces.length) return null;
  return (
    <span className="inline-flex flex-shrink-0">
      <button ref={ref} type="button" className="text-theme-text-muted hover:text-theme-link p-0.5 rounded"
        aria-label={t("trace.badge", { name })} aria-expanded={open} title={t("trace.badge", { name })}
        data-testid={`trace-${type}-${id}`}
        onClick={(e) => { e.stopPropagation(); toggle(); }}>
        <ScrollText className="w-3.5 h-3.5" aria-hidden="true" />
      </button>
      {pos && createPortal(
        <div ref={box} role="dialog" aria-label={t("trace.title")} onClick={(e) => e.stopPropagation()}
          style={{ left: pos.left, top: pos.top }}
          className="fixed z-50 w-72 max-w-[calc(100vw-1rem)] rounded-lg border border-theme-border bg-theme-surface shadow-lg p-3 flex flex-col gap-2 text-left whitespace-normal">
          <p className="text-xs font-semibold text-theme-text">{t("trace.title")}</p>
          {traces.map((x) => <TraceDetails key={x.id} trace={x} />)}
        </div>,
        document.body,
      )}
    </span>
  );
}
