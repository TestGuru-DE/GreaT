// Liste der KI-Laeufe einer Analyse. Laeuft noch etwas, wird die Liste regelmaessig neu geladen.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Trash2 } from "lucide-react";
import { analysisApi, type AiRunSummary } from "../../api/client";
import { useFormattedDate } from "../../hooks/useFormattedDate";
import { analysisErrorText, runErrorText } from "./analysisErrors";

export const POLL_MS = 2000;

interface Props {
  analysisId: number;
  canWrite: boolean;
}

export function RunStatusBadge({ run }: { run: Pick<AiRunSummary, "status" | "steps_done" | "step_count"> }) {
  const { t } = useTranslation();
  const cls = run.status === "done" ? "badge !bg-theme-success-soft !text-theme-text"
    : run.status === "failed" ? "badge !bg-theme-danger-soft !text-theme-text" : "badge !bg-theme-accent-soft !text-theme-text";
  return (
    <span className={cls} data-testid="run-status">
      {run.status === "running"
        ? t("analysis.run.status.running", { done: run.steps_done, total: run.step_count })
        : t(`analysis.run.status.${run.status}`)}
    </span>
  );
}

export default function RunList({ analysisId, canWrite }: Props) {
  const { t } = useTranslation();
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const [runs, setRuns] = useState<AiRunSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => analysisApi.runs(analysisId).then(setRuns).catch((e) => setError(analysisErrorText(e, t)));
  useEffect(() => { void load(); }, [analysisId]); // eslint-disable-line react-hooks/exhaustive-deps

  const running = runs?.some((r) => r.status === "running") ?? false;
  useEffect(() => {
    if (!running) return;
    const h = window.setInterval(() => void load(), POLL_MS);
    return () => window.clearInterval(h);
  }, [running]); // eslint-disable-line react-hooks/exhaustive-deps

  const remove = async (r: AiRunSummary) => {
    if (!window.confirm(t("analysis.run.deleteConfirm", { title: r.requirement_title }))) return;
    setError(null);
    try {
      await analysisApi.deleteRun(analysisId, r.id);
      await load();
    } catch (e) {
      setError(analysisErrorText(e, t));
    }
  };

  if (runs === null && !error) return null;
  return (
    <section className="card bg-theme-surface p-4 mt-4" aria-labelledby="run-list-title" data-testid="run-list">
      <h2 id="run-list-title" className="text-base font-semibold text-theme-text mb-2">{t("analysis.run.listTitle")}</h2>
      {error && <div role="alert" className="banner banner-warning text-sm mb-3">{error}</div>}
      {runs && runs.length === 0 ? (
        <p className="text-sm text-theme-text-muted" data-testid="run-list-empty">
          {canWrite ? t("analysis.run.emptyWriter") : t("analysis.run.emptyReader")}
        </p>
      ) : (
        <ul className="flex flex-col divide-y divide-theme-border">
          {runs?.map((r) => (
            <li key={r.id} className="flex items-center gap-3 py-2 flex-wrap" data-testid={`run-${r.id}`}>
              <div className="flex-1 min-w-[14rem]">
                <Link to={`/analysis/${analysisId}/runs/${r.id}`} className="text-sm font-medium text-theme-link hover:underline">
                  {r.requirement_title}
                </Link>
                {r.kind === "rules" && <span className="badge ml-1.5" data-testid={`run-kind-${r.id}`}>{t("analysis.rules.badge")}</span>}
                <p className="text-xs text-theme-text-muted">
                  {[r.provider_name, r.model].filter(Boolean).join(" · ")}
                  {" · "}{t("analysis.createdBy", { user: r.created_by_name ?? "–", date: formatDate(r.created_at) })}
                </p>
                {r.status === "failed" && r.error_code && (
                  <p className="text-xs text-theme-danger">{runErrorText(r.error_code, t)}</p>
                )}
              </div>
              <RunStatusBadge run={r} />
              {r.status === "done" && (
                <span className="text-xs text-theme-text-muted">{t("analysis.run.suggestionCount", { count: r.suggestion_count })}</span>
              )}
              {canWrite && r.status !== "running" && (
                <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" onClick={() => void remove(r)}
                  title={t("analysis.run.delete")} aria-label={t("analysis.run.delete")}>
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
