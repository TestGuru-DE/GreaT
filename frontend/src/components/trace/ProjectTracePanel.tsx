// Uebersicht "Herkunft": welche Projektelemente aus welcher Anforderung und Textstelle stammen.
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import type { AiTrace } from "../../api/client";
import { useFormattedDate } from "../../hooks/useFormattedDate";
import { useProjectTraces } from "../../store/traceStore";

function matches(x: AiTrace, q: string): boolean {
  const all = [x.element_name, x.requirement_title, x.analysis_title, x.source_quote ?? ""].join(" ").toLowerCase();
  return all.includes(q);
}

export default function ProjectTracePanel({ projectId }: { projectId: number }) {
  const { t } = useTranslation();
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const traces = useProjectTraces(projectId);
  const [query, setQuery] = useState("");
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? traces.filter((x) => matches(x, q)) : traces;
  }, [traces, query]);

  return (
    <section className="px-6 md:px-8 py-4" aria-labelledby="trace-panel-title" data-testid="trace-panel">
      <div className="card bg-theme-surface rounded-2xl p-4">
        <h2 id="trace-panel-title" className="text-lg font-bold text-theme-text mb-1">{t("trace.panelTitle")}</h2>
        <p className="text-xs text-theme-text-muted mb-3">{t("trace.panelHint")}</p>
        {traces.length === 0 ? (
          <p className="text-sm text-theme-text-muted">{t("trace.empty")}</p>
        ) : (
          <>
            <input className="input text-sm max-w-sm mb-3" value={query} onChange={(e) => setQuery(e.target.value)}
              placeholder={t("trace.search")} aria-label={t("trace.search")} data-testid="trace-search" />
            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse" data-testid="trace-table">
                <thead>
                  <tr className="text-left text-xs text-theme-text-muted">
                    <th scope="col" className="py-1.5 pr-3 font-medium">{t("trace.cols.element")}</th>
                    <th scope="col" className="py-1.5 pr-3 font-medium">{t("trace.cols.requirement")}</th>
                    <th scope="col" className="py-1.5 pr-3 font-medium">{t("trace.cols.quote")}</th>
                    <th scope="col" className="py-1.5 pr-3 font-medium">{t("trace.cols.source")}</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map((x) => (
                    <tr key={x.id} className="border-t border-theme-border align-top" data-testid={`trace-row-${x.id}`}>
                      <td className="py-1.5 pr-3">
                        <span className="badge mr-1.5">{t(`trace.types.${x.element_type}`)}</span>
                        <span className={x.exists ? "text-theme-text" : "text-theme-text-muted line-through"}>{x.element_name}</span>
                        {!x.exists && <span className="block text-xs text-theme-text-muted">{t("trace.deleted")}</span>}
                        {x.note === "boundary" && <span className="block text-xs text-theme-warning">{t("trace.boundary")}</span>}
                      </td>
                      <td className="py-1.5 pr-3 text-theme-text-secondary">
                        {x.requirement_title || "–"}
                        <span className="block text-xs text-theme-text-muted">{x.analysis_title}</span>
                      </td>
                      <td className="py-1.5 pr-3 text-theme-text-secondary italic">
                        {x.source_quote ? <q>{x.source_quote}</q> : "–"}
                      </td>
                      <td className="py-1.5 pr-3 text-xs whitespace-nowrap">
                        {x.analysis_id != null && x.run_id != null ? (
                          <Link to={`/analysis/${x.analysis_id}/runs/${x.run_id}`} className="text-theme-link hover:underline">
                            {t("trace.openRun")}
                          </Link>
                        ) : <span className="text-theme-text-muted">{t("trace.analysisDeleted")}</span>}
                        <span className="block text-theme-text-muted">
                          {[x.created_by_name, x.created_at ? formatDate(x.created_at) : null].filter(Boolean).join(" · ")}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
